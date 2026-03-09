"""
Magari AiGENT Document Parser

Parse PDF, DOCX, XLSX, CSV files preserving tables and structure.
"""

import json
import os
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class ParsedSection:
    """A section of a parsed document."""
    title: Optional[str] = None
    content: str = ""
    page_number: Optional[int] = None
    is_table: bool = False
    table_data: Optional[Dict[str, Any]] = None
    images: List[str] = field(default_factory=list)


@dataclass
class ParsedDocument:
    """Result of parsing a document."""
    text: str = ""
    sections: List[ParsedSection] = field(default_factory=list)
    tables: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    page_count: int = 0
    images: List[Dict[str, Any]] = field(default_factory=list)


class DocumentParser:
    """Parse various document formats."""

    async def parse(self, file_path: str, file_type: str, document_id: Optional[str] = None) -> ParsedDocument:
        """Parse a document based on its type."""
        file_type = file_type.lower().strip(".")

        if file_type == "pdf":
            return await self.parse_pdf(file_path, document_id=document_id)
        elif file_type in ("docx", "doc"):
            return await self.parse_docx(file_path)
        elif file_type in ("xlsx", "xls"):
            return await self.parse_xlsx(file_path)
        elif file_type == "csv":
            return await self.parse_csv(file_path)
        elif file_type == "txt":
            return await self.parse_txt(file_path)
        elif file_type == "json":
            return await self.parse_product_json(file_path, document_id=document_id)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

    async def parse_pdf(self, file_path: str, document_id: Optional[str] = None) -> ParsedDocument:
        """Parse PDF using PyMuPDF."""
        import fitz  # pymupdf

        doc = fitz.open(file_path)
        page_count = len(doc)
        sections = []
        full_text_parts = []
        tables = []
        all_images = []

        # Set up image output directory if document_id provided
        images_dir = None
        if document_id:
            from app.core.config import settings
            images_dir = os.path.join(settings.DOCUMENT_STORE_DIR, document_id, "images")
            os.makedirs(images_dir, exist_ok=True)

        for page_num in range(page_count):
            try:
                page = doc[page_num]
                text = page.get_text("text")
                page_images = []

                # Extract images from this page
                if images_dir:
                    try:
                        image_list = page.get_images(full=True)
                        for img_idx, img_info in enumerate(image_list):
                            xref = img_info[0]
                            try:
                                pix = fitz.Pixmap(doc, xref)
                                # Skip very small images (likely icons/decorations)
                                if pix.width < 50 or pix.height < 50:
                                    pix = None
                                    continue
                                # Convert CMYK to RGB if needed
                                if pix.n - pix.alpha > 3:
                                    pix = fitz.Pixmap(fitz.csRGB, pix)
                                img_filename = f"page_{page_num + 1}_img_{img_idx}.png"
                                img_path = os.path.join(images_dir, img_filename)
                                pix.save(img_path)
                                relative_path = f"{document_id}/images/{img_filename}"
                                page_images.append(relative_path)
                                all_images.append({
                                    "path": relative_path,
                                    "page_number": page_num + 1,
                                    "width": pix.width,
                                    "height": pix.height,
                                })
                                pix = None
                            except Exception as img_err:
                                logger.debug("image_extract_failed", page=page_num + 1, idx=img_idx, error=str(img_err))
                                continue
                    except Exception as img_list_err:
                        logger.debug("page_image_list_failed", page=page_num + 1, error=str(img_list_err))

                if text.strip():
                    full_text_parts.append(text)
                    sections.append(ParsedSection(
                        content=text,
                        page_number=page_num + 1,
                        images=page_images,
                    ))

                # Extract tables (skip on error for image-heavy pages)
                try:
                    page_tables = page.find_tables()
                    if page_tables and page_tables.tables:
                        for table in page_tables.tables:
                            table_data = table.extract()
                            if table_data:
                                headers = table_data[0] if table_data else []
                                rows = table_data[1:] if len(table_data) > 1 else []
                                table_dict = {"headers": headers, "rows": rows}
                                tables.append(table_dict)
                                table_text = self._table_to_text(headers, rows)
                                sections.append(ParsedSection(
                                    content=table_text,
                                    page_number=page_num + 1,
                                    is_table=True,
                                    table_data=table_dict,
                                    images=page_images,
                                ))
                except Exception:
                    pass  # Skip table extraction for problematic pages
            except Exception as e:
                logger.warning("pdf_page_parse_error", page=page_num + 1, error=str(e))
                continue

        doc.close()

        if all_images:
            logger.info("pdf_images_extracted", count=len(all_images), document_id=document_id)

        return ParsedDocument(
            text="\n\n".join(full_text_parts),
            sections=sections,
            tables=tables,
            metadata={"file_type": "pdf", "file_path": file_path},
            page_count=page_count,
            images=all_images,
        )

    async def parse_docx(self, file_path: str) -> ParsedDocument:
        """Parse DOCX using python-docx."""
        from docx import Document

        doc = Document(file_path)
        sections = []
        full_text_parts = []
        tables = []
        current_section_title = None

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue

            # Detect headings
            if para.style.name.startswith("Heading"):
                current_section_title = text
                continue

            full_text_parts.append(text)
            sections.append(ParsedSection(
                title=current_section_title,
                content=text,
            ))

        # Extract tables
        for table in doc.tables:
            headers = [cell.text for cell in table.rows[0].cells] if table.rows else []
            rows = []
            for row in table.rows[1:]:
                rows.append([cell.text for cell in row.cells])

            table_dict = {"headers": headers, "rows": rows}
            tables.append(table_dict)
            table_text = self._table_to_text(headers, rows)
            sections.append(ParsedSection(
                content=table_text,
                is_table=True,
                table_data=table_dict,
            ))

        return ParsedDocument(
            text="\n\n".join(full_text_parts),
            sections=sections,
            tables=tables,
            metadata={"file_type": "docx", "file_path": file_path},
        )

    async def parse_xlsx(self, file_path: str) -> ParsedDocument:
        """Parse XLSX using openpyxl."""
        from openpyxl import load_workbook

        wb = load_workbook(file_path, read_only=True, data_only=True)
        sections = []
        full_text_parts = []
        tables = []

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows_data = []
            for row in ws.iter_rows(values_only=True):
                row_strs = [str(cell) if cell is not None else "" for cell in row]
                if any(cell.strip() for cell in row_strs):
                    rows_data.append(row_strs)

            if rows_data:
                headers = rows_data[0]
                data_rows = rows_data[1:]
                table_dict = {"headers": headers, "rows": data_rows, "sheet": sheet_name}
                tables.append(table_dict)
                table_text = f"Sheet: {sheet_name}\n" + self._table_to_text(headers, data_rows)
                full_text_parts.append(table_text)
                sections.append(ParsedSection(
                    title=f"Sheet: {sheet_name}",
                    content=table_text,
                    is_table=True,
                    table_data=table_dict,
                ))

        wb.close()

        return ParsedDocument(
            text="\n\n".join(full_text_parts),
            sections=sections,
            tables=tables,
            metadata={"file_type": "xlsx", "file_path": file_path},
        )

    async def parse_csv(self, file_path: str) -> ParsedDocument:
        """Parse CSV file."""
        import csv

        sections = []
        tables = []
        rows_data = []

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            for row in reader:
                rows_data.append(row)

        if rows_data:
            headers = rows_data[0]
            data_rows = rows_data[1:]
            table_dict = {"headers": headers, "rows": data_rows}
            tables.append(table_dict)
            table_text = self._table_to_text(headers, data_rows)
            sections.append(ParsedSection(
                content=table_text,
                is_table=True,
                table_data=table_dict,
            ))

        return ParsedDocument(
            text=table_text if rows_data else "",
            sections=sections,
            tables=tables,
            metadata={"file_type": "csv", "file_path": file_path},
        )

    async def parse_txt(self, file_path: str) -> ParsedDocument:
        """Parse plain text file."""
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()

        sections = [ParsedSection(content=text)]
        return ParsedDocument(
            text=text,
            sections=sections,
            metadata={"file_type": "txt", "file_path": file_path},
        )

    async def parse_product_json(self, file_path: str, document_id: Optional[str] = None) -> ParsedDocument:
        """Parse a JSON product dataset into one section per product."""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Support both a JSON array and a single object
        if isinstance(data, dict):
            data = [data]

        sections = []
        full_text_parts = []
        all_images = []

        # Resolve images directory
        images_dir = None
        if document_id:
            from app.core.config import settings
            images_dir = os.path.join(settings.DOCUMENT_STORE_DIR, str(document_id), "images")

        for idx, product in enumerate(data):
            product_text = self._format_product(product)
            full_text_parts.append(product_text)

            # Check for a matching image file
            section_images = []
            image_filename = product.get("image_filename")
            if image_filename and images_dir:
                img_path = os.path.join(images_dir, image_filename)
                if os.path.isfile(img_path):
                    relative_path = f"{document_id}/images/{image_filename}"
                    section_images.append(relative_path)
                    all_images.append({
                        "path": relative_path,
                        "product": product.get("name", f"product_{idx}"),
                    })

            sections.append(ParsedSection(
                title=product.get("name", f"Product {idx + 1}"),
                content=product_text,
                page_number=idx + 1,
                images=section_images,
            ))

        if all_images:
            logger.info("json_product_images_found", count=len(all_images), document_id=document_id)

        return ParsedDocument(
            text="\n\n".join(full_text_parts),
            sections=sections,
            metadata={"file_type": "json", "file_path": file_path, "product_count": len(data)},
            page_count=len(data),
            images=all_images,
        )

    @staticmethod
    def _format_product(product: Dict[str, Any]) -> str:
        """Convert a product dict into rich searchable text."""
        lines = []
        name = product.get("name", "Unknown Product")
        lines.append(f"Product: {name}")

        if product.get("category"):
            lines.append(f"Category: {product['category']}")

        if product.get("price") is not None:
            currency = product.get("currency", "INR")
            lines.append(f"Price: {currency} {product['price']:,}")

        if product.get("description"):
            lines.append(f"\n{product['description']}")

        # Dimensions
        dims = product.get("dimensions_cm")
        if dims:
            parts = []
            for key in ("length", "breadth", "height", "seat_height"):
                if key in dims:
                    label = key.replace("_", " ").title()
                    parts.append(f"{label}: {dims[key]} cm")
            if parts:
                lines.append(f"\nDimensions: {', '.join(parts)}")

        # Materials
        materials = product.get("materials")
        if materials:
            mat_parts = [f"{k.title()}: {v}" for k, v in materials.items()]
            lines.append(f"Materials: {'; '.join(mat_parts)}")

        # Variants
        variants = product.get("variants", [])
        if variants:
            lines.append(f"\nAvailable Variants ({len(variants)}):")
            for v in variants:
                sku_part = f" (SKU: {v['sku']})" if v.get("sku") else ""
                lines.append(f"  - {v['name']}{sku_part}")

        # Finish and fabric options
        if product.get("finish_options"):
            lines.append(f"Finish Options: {', '.join(product['finish_options'])}")
        if product.get("fabric_options"):
            lines.append(f"Fabric Options: {', '.join(product['fabric_options'])}")

        if product.get("polish_brand"):
            lines.append(f"Polish: {product['polish_brand']}")

        # Maintenance
        maintenance = product.get("maintenance", [])
        if maintenance:
            lines.append("\nMaintenance:")
            for tip in maintenance:
                lines.append(f"  - {tip}")

        if product.get("warranty"):
            lines.append(f"\nWarranty: {product['warranty']}")

        return "\n".join(lines)

    @staticmethod
    def _table_to_text(headers: List, rows: List[List]) -> str:
        """Convert table to readable text format."""
        lines = []
        if headers:
            lines.append(" | ".join(str(h) for h in headers))
            lines.append("-" * len(lines[0]))
        for row in rows:
            lines.append(" | ".join(str(cell) for cell in row))
        return "\n".join(lines)


document_parser = DocumentParser()
