"""
Magari AiGENT Analytics Query Builder

Safe NL-to-SQL layer — validates against an allowlist, builds SQLAlchemy queries,
and NEVER executes raw SQL from the LLM.
"""

import json
import time
from typing import Any, Dict, List, Optional

import structlog
from sqlalchemy import select, func, text, cast, String, Integer, Float, Date
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.saved_query import QueryType

logger = structlog.get_logger(__name__)

# Allowlisted tables and their queryable columns
QUERYABLE_TABLES: Dict[str, Dict[str, str]] = {
    "query_logs": {
        "id": "uuid",
        "query_text": "text",
        "query_brain": "string",
        "chunks_retrieved": "int",
        "response_confidence": "float",
        "response_time_ms": "int",
        "user_rating": "int",
        "created_at": "datetime",
    },
    "knowledge_documents": {
        "id": "uuid",
        "title": "string",
        "file_name": "string",
        "file_type": "string",
        "brain": "string",
        "status": "string",
        "chunk_count": "int",
        "total_tokens": "int",
        "page_count": "int",
        "created_at": "datetime",
    },
    "conversations": {
        "id": "uuid",
        "platform": "string",
        "status": "string",
        "current_context": "string",
        "turn_count": "int",
        "created_at": "datetime",
        "last_message_at": "datetime",
    },
    "messages": {
        "id": "uuid",
        "conversation_id": "uuid",
        "direction": "string",
        "message_type": "string",
        "brain_used": "string",
        "confidence": "float",
        "intent_detected": "string",
        "created_at": "datetime",
    },
    "support_tickets": {
        "id": "uuid",
        "ticket_number": "string",
        "customer_name": "string",
        "subject": "string",
        "category": "string",
        "priority": "string",
        "status": "string",
        "product_name": "string",
        "installation_status": "string",
        "created_at": "datetime",
        "resolved_at": "datetime",
    },
    "quotes": {
        "id": "uuid",
        "quote_number": "string",
        "title": "string",
        "customer_name": "string",
        "status": "string",
        "subtotal": "float",
        "discount_percent": "float",
        "total_amount": "float",
        "created_at": "datetime",
    },
    "leads": {
        "id": "uuid",
        "lead_number": "string",
        "name": "string",
        "company": "string",
        "source": "string",
        "status": "string",
        "score": "int",
        "budget_range": "string",
        "created_at": "datetime",
    },
    "users": {
        "id": "uuid",
        "full_name": "string",
        "role": "string",
        "status": "string",
        "department": "string",
        "created_at": "datetime",
    },
}

ALLOWED_AGGREGATIONS = {"count", "sum", "avg", "min", "max"}


async def parse_nl_to_query_spec(query: str, llm) -> Dict[str, Any]:
    """Use LLM to parse NL query into a structured query spec."""
    tables_desc = json.dumps({
        table: list(cols.keys())
        for table, cols in QUERYABLE_TABLES.items()
    }, indent=2)

    prompt = (
        f"You are a query planner for a furniture CRM analytics system.\n"
        f"Available tables and columns:\n{tables_desc}\n\n"
        f"Convert the user's natural language query into a JSON query specification.\n"
        f"Return JSON: {{\n"
        f'  "table": "table_name",\n'
        f'  "columns": ["col1", "col2"],\n'
        f'  "aggregations": [{{"func": "count/sum/avg/min/max", "column": "col_or_*", "alias": "name"}}],\n'
        f'  "filters": [{{"column": "col", "op": "eq/ne/gt/gte/lt/lte/like/in", "value": "..."}}],\n'
        f'  "group_by": ["col"],\n'
        f'  "order_by": [{{"column": "col_or_alias", "desc": true/false}}],\n'
        f'  "limit": 50\n'
        f"}}\n\n"
        f"Rules:\n"
        f"- Only use tables and columns from the list above\n"
        f"- Use aggregations for summary/count/chart queries\n"
        f"- Default limit to 50 unless user asks for more (max 200)\n"
        f"- For 'how many' queries, use count aggregation\n\n"
        f"User query: {query}"
    )

    try:
        result = await llm.client.generate(prompt=prompt, temperature=0.1, format="json")
        content = result.get("response", "{}")
        return json.loads(content)
    except Exception as e:
        logger.warning("nl_parse_failed", error=str(e))
        return {}


def validate_spec(spec: Dict[str, Any]) -> tuple[bool, str]:
    """Validate query spec against the allowlist."""
    table = spec.get("table")
    if not table or table not in QUERYABLE_TABLES:
        return False, f"Table '{table}' is not queryable"

    allowed_cols = QUERYABLE_TABLES[table]

    # Validate columns
    for col in spec.get("columns", []):
        if col not in allowed_cols:
            return False, f"Column '{col}' not allowed in '{table}'"

    # Validate aggregations
    for agg in spec.get("aggregations", []):
        if agg.get("func") not in ALLOWED_AGGREGATIONS:
            return False, f"Aggregation '{agg.get('func')}' not allowed"
        if agg.get("column") != "*" and agg.get("column") not in allowed_cols:
            return False, f"Aggregation column '{agg.get('column')}' not allowed"

    # Validate filters
    for f in spec.get("filters", []):
        if f.get("column") not in allowed_cols:
            return False, f"Filter column '{f.get('column')}' not allowed"

    # Validate group_by
    for col in spec.get("group_by", []):
        if col not in allowed_cols:
            return False, f"Group by column '{col}' not allowed"

    # Validate limit
    limit = spec.get("limit", 50)
    if not isinstance(limit, int) or limit < 1 or limit > 200:
        spec["limit"] = 50

    return True, ""


async def execute_safe_query(spec: Dict[str, Any], db: AsyncSession) -> List[Dict[str, Any]]:
    """Build and execute a safe SQLAlchemy query from the validated spec."""
    table_name = spec["table"]
    allowed_cols = QUERYABLE_TABLES[table_name]

    # Build column expressions
    agg_func_map = {
        "count": func.count,
        "sum": func.sum,
        "avg": func.avg,
        "min": func.min,
        "max": func.max,
    }

    select_exprs = []
    aliases = {}

    # Add aggregation columns
    aggregations = spec.get("aggregations", [])
    if aggregations:
        for agg in aggregations:
            fn = agg_func_map[agg["func"]]
            if agg["column"] == "*":
                expr = fn(text(f'"{table_name}".id'))
            else:
                expr = fn(text(f'"{table_name}"."{agg["column"]}"'))
            alias = agg.get("alias", f'{agg["func"]}_{agg["column"]}')
            select_exprs.append(expr.label(alias))
            aliases[alias] = True

        # Add group_by columns to select
        for col in spec.get("group_by", []):
            select_exprs.append(text(f'"{table_name}"."{col}"'))
    else:
        # Regular column select
        columns = spec.get("columns", list(allowed_cols.keys())[:5])
        for col in columns:
            if col in allowed_cols:
                select_exprs.append(text(f'"{table_name}"."{col}"'))

    if not select_exprs:
        select_exprs.append(text(f'"{table_name}".id'))

    query = select(*select_exprs).select_from(text(f'"{table_name}"'))

    # Apply filters
    for f in spec.get("filters", []):
        col_expr = text(f'"{table_name}"."{f["column"]}"')
        op = f.get("op", "eq")
        val = f["value"]

        if op == "eq":
            query = query.where(col_expr == val)
        elif op == "ne":
            query = query.where(col_expr != val)
        elif op == "gt":
            query = query.where(col_expr > val)
        elif op == "gte":
            query = query.where(col_expr >= val)
        elif op == "lt":
            query = query.where(col_expr < val)
        elif op == "lte":
            query = query.where(col_expr <= val)
        elif op == "like":
            query = query.where(col_expr.like(f"%{val}%"))

    # Group by
    for col in spec.get("group_by", []):
        query = query.group_by(text(f'"{table_name}"."{col}"'))

    # Order by
    for ob in spec.get("order_by", []):
        col = ob.get("column", "created_at")
        # Check if it's an alias or a real column
        if col in aliases:
            order_expr = text(f'"{col}"')
        elif col in allowed_cols:
            order_expr = text(f'"{table_name}"."{col}"')
        else:
            continue
        if ob.get("desc"):
            order_expr = order_expr.desc()
        query = query.order_by(order_expr)

    # Limit
    query = query.limit(min(spec.get("limit", 50), 200))

    result = await db.execute(query)
    rows = result.all()

    # Convert to dicts
    columns = result.keys()
    return [dict(zip(columns, row)) for row in rows]


async def format_results(
    rows: List[Dict[str, Any]],
    spec: Dict[str, Any],
    original_query: str,
    llm,
) -> Dict[str, Any]:
    """Use LLM to summarize query results."""
    # Determine query type
    has_aggs = bool(spec.get("aggregations"))
    has_group = bool(spec.get("group_by"))

    if has_aggs and has_group:
        query_type = QueryType.CHART
    elif has_aggs:
        query_type = QueryType.COUNT
    elif len(rows) > 1:
        query_type = QueryType.TABLE
    else:
        query_type = QueryType.SUMMARY

    # Format rows for LLM (limit to prevent token overflow)
    display_rows = rows[:30]
    rows_str = json.dumps(display_rows, indent=2, default=str)

    prompt = (
        f"The user asked: \"{original_query}\"\n\n"
        f"Query results ({len(rows)} rows):\n{rows_str}\n\n"
        f"Provide a clear, concise summary of these results in 2-4 sentences. "
        f"Include key numbers and percentages. Be specific."
    )

    try:
        result = await llm.client.generate(prompt=prompt, temperature=0.3, max_tokens=300)
        summary = result.get("response", "Results retrieved successfully.")
    except Exception:
        summary = f"Found {len(rows)} results for your query."

    # Build chart config if applicable
    chart_config = None
    if query_type == QueryType.CHART and rows:
        group_col = spec.get("group_by", [None])[0]
        agg_alias = spec["aggregations"][0].get("alias", "value")
        chart_config = {
            "type": "bar",
            "labels": [str(r.get(group_col, "")) for r in display_rows],
            "values": [r.get(agg_alias, 0) for r in display_rows],
            "label_key": group_col,
            "value_key": agg_alias,
        }

    return {
        "summary": summary,
        "data_table": display_rows,
        "chart_config": chart_config,
        "query_type": query_type,
    }
