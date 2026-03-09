# Magari AiGENT — Project Documentation

## What Is This?

Magari AiGENT is a **private, on-premises AI knowledge assistant** built for Magari (a luxury furniture company). It lets employees ask questions about products, materials, SOPs, and more — and get accurate, cited answers with product images — all powered by a local LLM with zero data leaving the network.

**No OpenAI. No cloud APIs. 100% local.**

---

## Architecture Overview

```
Browser (https://magari.xappy.io)
    │
    ├── / ──────────────► Next.js 14 (port 3005)
    │                      App Router + Zustand + Tailwind
    │
    └── /api/ ──────────► FastAPI (port 8002)
                           Async SQLAlchemy + Pydantic v2
                               │
                ┌──────────────┼──────────────┐
                ▼              ▼              ▼
           PostgreSQL      ChromaDB        Ollama
           (asyncpg)     (vector store)   (local LLM)
                                          llama3.1:8b
                                          nomic-embed-text
```

**Nginx** reverse-proxies everything through a single domain with path-based routing.

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | Next.js 14 (App Router) | Pages, routing, SSR |
| State | Zustand | Auth state, persisted to localStorage |
| Styling | Tailwind CSS | Dark theme, gold (#C8A951) brand accent |
| Backend | FastAPI | Async REST API |
| ORM | SQLAlchemy 2.0 (async) | Database models, queries |
| Database | PostgreSQL (asyncpg) | Users, documents, conversations, audit |
| Vector DB | ChromaDB | Embedding storage, cosine similarity search |
| LLM | Ollama (llama3.1:8b) | Chat, intent classification, answer generation |
| Embeddings | Ollama (nomic-embed-text) | 384-dim vectors for semantic search |
| Search | BM25Okapi (in-memory) | Keyword-based retrieval |
| Agent | LangGraph | Multi-node routing (router → rag/direct/api) |
| Cache | Redis | OTP storage, short-lived caches |
| Proxy | Nginx | HTTPS termination, path routing |
| Python | 3.12 | Required (ChromaDB breaks on 3.14) |

---

## How the RAG Pipeline Works

### Document Ingestion (Upload → Ready)

```
User uploads file (PDF/DOCX/XLSX/CSV/TXT/JSON)
    │
    ▼
1. UPLOADING — Save file to ./document_store/{doc_id}/
    │
    ▼
2. PROCESSING — Parse document
    │  PDF: PyMuPDF extracts text, tables, images per page
    │  JSON: Formats product catalog (name, price, dimensions, variants)
    │  DOCX/XLSX/CSV/TXT: Standard parsers
    │
    ▼
3. CHUNKING — Semantic chunker
    │  • 500 tokens per chunk, 50-token overlap
    │  • Tables never split (kept as single chunk)
    │  • Preserves page numbers, section titles, image paths
    │
    ▼
4. EMBEDDING — Generate vectors via Ollama
    │  • nomic-embed-text model (384 dimensions)
    │  • Batch embedding for efficiency
    │
    ▼
5. READY — Stored in ChromaDB + PostgreSQL + BM25 rebuilt
```

### Query Pipeline (Question → Answer)

```
User asks: "Tell me about the Apamea Armchair"
    │
    ▼
┌─ Intent Classification (LLM) ─┐
│  Determines: product_inquiry   │
│  Routes to: RAG pipeline       │
│  Brain: product                │
└────────────────────────────────┘
    │
    ▼
┌─ Hybrid Retrieval (3 sources) ────────────────────┐
│                                                     │
│  1. Vector Search (ChromaDB)                       │
│     • Embed query → cosine similarity              │
│     • Weight: 0.7                                  │
│                                                     │
│  2. BM25 Search (in-memory)                        │
│     • Keyword matching with TF-IDF scoring         │
│     • Weight: 0.3                                  │
│                                                     │
│  3. Content Keyword Search (PostgreSQL)            │
│     • Case-insensitive text matching               │
│     • Multi-keyword scoring:                       │
│       score = min(1.0, 0.65 + 0.15 × match_count) │
│     • Expanded stopword filtering                  │
│                                                     │
└─────────────────────────────────────────────────────┘
    │
    ▼
Merge & Deduplicate
    │  • Weighted score fusion
    │  • Multi-source overlap boosting
    │  • max(boosted, keyword_score) — never reduce
    │
    ▼
Re-rank → Top 5 chunks
    │
    ▼
Generate Answer (LLM)
    │  • Context: top chunks concatenated
    │  • System: "Answer ONLY from provided context, cite sources"
    │  • Model: llama3.1:8b
    │
    ▼
Response with:
    • Text answer with source citations
    • Product images from cited chunks
    • Confidence score (avg of chunk relevance)
    • Processing time
```

---

## Knowledge Brains

The system organizes knowledge into 6 separate "brains":

| Brain | Content | Status |
|-------|---------|--------|
| **product** | Furniture catalogs, pricing, dimensions, images | Active (8 docs, 570+ chunks) |
| **materials** | Material specs, care instructions | Empty (no docs uploaded) |
| **ergonomics** | Ergonomic guidelines | Empty |
| **design** | Design principles, guidelines | Empty |
| **sops** | Standard operating procedures | Empty |
| **training** | Training materials | Empty |

Users can select a specific brain or let the LLM auto-classify which brain to query.

### Current Documents (Product Brain)

| Document | Type | Chunks | Content |
|----------|------|--------|---------|
| TIMELESS COLLECTION | PDF | 210 | Armchairs, sofas, beds, tables, consoles |
| EKO MAGARI Catalog | PDF | 157 | Amazon, Turin, Chester sofas, dining chairs |
| IVAI | PDF | 140 | Rua Credenza, Nami Media Unit, Soma, Kibo |
| BESPOKE COLLECTION | PDF | 126 | Custom armchairs, sofas, dining chairs |
| Magari Products | JSON | 3 | Apamea Armchair, Elche Bedside, Warsaw Sofa |
| IDC AI - Magari AiGENT | PDF | 4 | System documentation |

---

## Agent System (LangGraph)

```
                    ┌──────────┐
         ┌─────────│  Router  │─────────┐
         │         └──────────┘         │
         │              │               │
    ┌────▼───┐    ┌────▼───┐     ┌─────▼─────┐
    │ Direct │    │  RAG   │     │ Reasoning │
    └────────┘    └────────┘     └───────────┘
    greetings     knowledge      multi-brain
    small talk    products       synthesis
    out-of-scope  SOPs, etc.
```

- **Router Node**: Classifies intent via LLM, routes to appropriate handler
- **RAG Node**: Runs the full retrieval pipeline, returns cited answer
- **Direct Node**: Handles greetings and small talk without RAG
- **Reasoning Node**: Queries multiple brains and synthesizes (future use)

---

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | Email + password → JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh token → new access token |
| POST | `/api/v1/auth/logout` | Client-side logout |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chat/send` | Send message, get AI response with citations |
| GET | `/api/v1/chat/conversation/{id}` | Get full conversation history |

### Knowledge Base
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/knowledge/documents/upload` | Upload & ingest document |
| GET | `/api/v1/knowledge/documents` | List documents (paginated, filterable) |
| GET | `/api/v1/knowledge/documents/{id}` | Get document details |
| GET | `/api/v1/knowledge/documents/{id}/chunks` | Get all parsed chunks |
| DELETE | `/api/v1/knowledge/documents/{id}` | Delete document |
| POST | `/api/v1/knowledge/documents/{id}/reprocess` | Re-ingest document |
| GET | `/api/v1/knowledge/brains` | List all brains with stats |
| GET | `/api/v1/knowledge/diagnostics` | RAG pipeline health check |

### Analytics (Leadership/Admin only)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/usage` | Query volume, response times |
| GET | `/api/v1/analytics/brains` | Per-brain statistics |
| GET | `/api/v1/analytics/quality` | Confidence distribution |

### Users
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users/me` | Current user profile |
| PUT | `/api/v1/users/me` | Update own profile |
| GET | `/api/v1/users` | List all users (admin) |

---

## Frontend Pages

### Public Pages

**Landing Page** (`/`) — Hero page showcasing 6 brains, features, and CTAs

**Chat** (`/chat`) — The main chat interface
- Brain selector dropdown (Auto + 6 brains)
- Suggestion chips for quick queries
- Word-by-word text reveal animation
- Citations with product images (horizontally scrollable)
- Confidence indicator and processing time
- Works without login (guest mode)

**Login** (`/auth/login`) — Email/password authentication

### Dashboard Pages (Authenticated)

**Knowledge Base** (`/knowledge`)
- Brain stats cards with document counts
- Document list with status indicators
- Upload button (PDF, DOCX, XLSX, CSV, TXT, JSON)
- 5-step processing pipeline visualization
- Slide-out document viewer with Preview + Chunks tabs

**Analytics** (`/analytics`) — Leadership/admin only
- Query volume, response time, confidence metrics
- Brain usage distribution chart
- Confidence distribution (high/medium/low)

**Settings** (`/settings`) — User profile and brain access display

---

## Database Models

```
users
  ├── conversations
  │     └── messages (with citations, confidence, brain_used)
  ├── knowledge_documents
  │     └── document_chunks (with embeddings, images, keywords)
  ├── query_logs (query text, response, confidence, user rating)
  └── audit_trails (hash-chained for tamper evidence)
```

### Key Model Details

- **User**: Roles (sales, design, operations, leadership, admin, super_admin), brain access control
- **Conversation**: Status tracking, context classification, turn counting
- **Message**: Direction (inbound/outbound), citations (JSONB), confidence score
- **KnowledgeDocument**: Processing status pipeline, brain classification, sensitivity level
- **DocumentChunk**: Content, token count, page number, table data, image paths, embedding ID
- **QueryLog**: Query text, response, confidence, processing time, user rating
- **AuditTrail**: SHA256 hash chain for compliance

---

## Authentication & Authorization

### JWT Flow
1. Login with email + password → access token (30 min) + refresh token (7 days)
2. Access token sent as `Authorization: Bearer {token}` header
3. On 401, frontend clears auth and redirects to login

### Role-Based Access
| Role | Brains | Dashboard | Analytics | Admin |
|------|--------|-----------|-----------|-------|
| sales | product, materials, ergonomics | Yes | No | No |
| design | product, materials, ergonomics, design | Yes | No | No |
| operations | product, materials, sops, training | Yes | No | No |
| leadership | All | Yes | Yes | No |
| admin | All | Yes | Yes | Yes |
| super_admin | All | Yes | Yes | Yes |

---

## Running the Project

### Prerequisites
- Python 3.12 with venv at `backend/.venv`
- Node.js 18+ for Next.js
- PostgreSQL running on localhost:5432
- Redis running on localhost:6379
- Ollama running on localhost:11434 with `llama3.1:8b` and `nomic-embed-text` pulled

### Start Backend
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```

### Start Frontend
```bash
cd frontend
npm run dev  # runs on port 3005
```

### Seed Demo Users
```bash
cd backend
source .venv/bin/activate
python -m scripts.seed_users
```

All users have password: `magari2024`

### Domain Access (via Nginx)
- Frontend: `https://magari.xappy.io`
- API: `https://magari.xappy.io/api/`
- API Docs: `https://magari.xappy.io/docs`
- Health: `https://magari.xappy.io/health`

---

## Key Design Decisions

1. **100% Local LLM**: Ollama runs on-premises — no data leaves the network. Critical for furniture industry IP (designs, pricing, SOPs).

2. **Hybrid Retrieval**: Vector search alone misses keyword-specific queries ("Apamea Armchair"). Combining vector + BM25 + content keyword search ensures both semantic and exact-match retrieval.

3. **Multi-Brain Organization**: Separate knowledge bases prevent cross-contamination (product info shouldn't mix with SOPs) and enable role-based access.

4. **Image Extraction**: PyMuPDF extracts images from PDF catalogs. Product images are stored alongside chunks and served via `/static/documents/`. Chat responses include relevant product photos.

5. **Hash-Chained Audit Trail**: Every action is logged with SHA256 hash linking to the previous entry — tamper-evident compliance logging.

6. **Background Ingestion**: Document upload returns immediately. Parsing, chunking, and embedding happen asynchronously. Frontend polls for status updates.

7. **Guest Chat**: The `/chat` page works without authentication, enabling quick demos. Authenticated users get conversation history and brain access control.

---

## File Structure

```
Magari-AIAgent/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, lifespan, middleware
│   │   ├── core/
│   │   │   ├── config.py              # Pydantic settings (env-based)
│   │   │   └── security.py            # JWT, bcrypt, OTP
│   │   ├── db/
│   │   │   ├── session.py             # Async SQLAlchemy engine + sessions
│   │   │   └── redis.py               # Async Redis client
│   │   ├── models/                    # SQLAlchemy models
│   │   │   ├── user.py
│   │   │   ├── conversation.py        # Conversation + Message
│   │   │   ├── knowledge_document.py
│   │   │   ├── document_chunk.py
│   │   │   ├── query_log.py
│   │   │   └── audit_trail.py
│   │   ├── schemas/                   # Pydantic request/response schemas
│   │   ├── api/v1/
│   │   │   ├── router.py             # Aggregates all endpoint routers
│   │   │   ├── deps.py               # Auth dependencies, role checks
│   │   │   └── endpoints/
│   │   │       ├── auth.py           # Login, refresh, logout
│   │   │       ├── chat.py           # Send message, get conversation
│   │   │       ├── users.py          # Profile, list users
│   │   │       ├── knowledge.py      # Upload, list, chunks, brains
│   │   │       └── analytics.py      # Usage, brain stats, quality
│   │   ├── services/
│   │   │   ├── rag/
│   │   │   │   ├── document_parser.py # PDF/DOCX/XLSX/CSV/TXT/JSON parsing
│   │   │   │   ├── chunker.py        # Semantic chunking with overlap
│   │   │   │   ├── vector_store.py   # ChromaDB wrapper
│   │   │   │   ├── bm25_search.py    # In-memory BM25 index
│   │   │   │   ├── retriever.py      # Hybrid retrieval + merge + rerank
│   │   │   │   └── knowledge_service.py # RAG orchestrator
│   │   │   ├── llm/
│   │   │   │   ├── ollama_client.py  # Async HTTP wrapper for Ollama
│   │   │   │   └── llm_service.py    # Classify, generate, embed
│   │   │   ├── agent/
│   │   │   │   └── graph_agent.py    # LangGraph multi-node agent
│   │   │   └── audit.py             # Audit trail service
│   │   └── middleware/               # Request context, logging, errors
│   ├── scripts/                      # DB init, seed users, demo data
│   ├── document_store/               # Uploaded files + extracted images
│   ├── chromadb_data/                # ChromaDB persistent storage
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx              # Landing page
│   │   │   ├── layout.tsx            # Root layout (dark mode)
│   │   │   ├── globals.css           # Tailwind + custom animations
│   │   │   ├── auth/login/page.tsx   # Login page
│   │   │   ├── chat/page.tsx         # Main chat interface
│   │   │   └── (dashboard)/          # Authenticated pages
│   │   │       ├── layout.tsx        # Sidebar + auth guard
│   │   │       ├── knowledge/page.tsx # Knowledge base management
│   │   │       ├── analytics/page.tsx # Usage analytics
│   │   │       └── settings/page.tsx  # User settings
│   │   ├── components/chat/          # CitationCard, ConfidenceIndicator,
│   │   │                             # ImageLightbox, BrainSelector
│   │   ├── lib/
│   │   │   ├── api.ts               # Axios API client with interceptors
│   │   │   └── utils.ts             # cn() class merge utility
│   │   ├── store/auth.ts            # Zustand auth store (persisted)
│   │   └── types/                   # TypeScript interfaces
│   ├── tailwind.config.ts           # Magari brand colors
│   ├── next.config.js               # API rewrites, markdown transpile
│   └── package.json
├── docker-compose.yml               # PostgreSQL + Redis containers
├── AGENTS.md                        # This file
└── README.md
```

---

## Demo Users

| Email | Role | Brain Access | Password |
|-------|------|-------------|----------|
| admin@magari.com | super_admin | All brains | magari2024 |
| marco.rossi@magari.com | leadership | All brains | magari2024 |
| sofia.bianchi@magari.com | design | product, materials, ergonomics, design | magari2024 |
| luca.ferrari@magari.com | sales | product, materials, ergonomics | magari2024 |
| elena.romano@magari.com | operations | product, materials, sops, training | magari2024 |

---

## Sample Queries (Verified Working)

These queries return both text descriptions AND product images:

1. **"Tell me about the Apamea Armchair"** — INR 67,400, dimensions, 12 images
2. **"What is the Warsaw Sofa?"** — INR 126,400, dimensions, 8 images
3. **"Show me the Elche Bedside Table"** — INR 28,200, dimensions, 6 images
4. **"Tell me about the Rhodes armchair"** — Timeless Collection, 15 images
5. **"What is the Prague armchair?"** — Solidwood + paracord rope, 15 images
6. **"Tell me about the Bari daybed"** — Solidwood + cane, 10 images
7. **"Tell me about the Amazon sofa"** — EKO Collection, 16 images
8. **"What is the Birstall bedside table?"** — Solidwood + stone top, 9 images
9. **"Show me the New York centre table"** — Ply + veneer, 9 images
10. **"Tell me about the Ebony and Ivory dining chair"** — Solidwood, 13 images
