# Magari AiGENT

**Private, on-premises AI knowledge assistant for Magari Premium Furniture.**

Magari AiGENT ingests product catalogs, material specs, design guidelines, and SOPs into a RAG-powered knowledge base — enabling sales, design, and operations teams to query furniture knowledge via a conversational interface with cited answers and product images.

**No OpenAI. No cloud APIs. 100% local LLM inference.**

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688)
![Next.js](https://img.shields.io/badge/Next.js-14-black)
![Ollama](https://img.shields.io/badge/LLM-Ollama-white)
![PostgreSQL](https://img.shields.io/badge/DB-PostgreSQL-336791)
![ChromaDB](https://img.shields.io/badge/VectorDB-ChromaDB-orange)

---

## Architecture

```
Browser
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
| Search | BM25Okapi | In-memory keyword-based retrieval |
| Agent | LangGraph | Multi-node routing (router → rag/direct/api) |
| Cache | Redis | OTP storage, short-lived caches |
| Python | 3.12 | Required (ChromaDB compatibility) |

---

## RAG Pipeline

### Document Ingestion

```
Upload file (PDF/DOCX/XLSX/CSV/TXT/JSON)
    → Parse (PyMuPDF for PDFs, standard parsers for others)
    → Semantic chunking (500 tokens, 50-token overlap)
    → Embed via nomic-embed-text (384 dimensions)
    → Store in ChromaDB + PostgreSQL + rebuild BM25 index
```

### Query Pipeline

```
User question
    → Intent classification (LLM)
    → Hybrid retrieval:
        1. Vector search (ChromaDB) — weight 0.7
        2. BM25 keyword search — weight 0.3
        3. Content keyword search (PostgreSQL)
    → Merge, deduplicate, rerank → Top 5 chunks
    → Generate answer with citations (LLM)
    → Response with text, source citations, product images, confidence score
```

---

## Knowledge Brains

The system organizes knowledge into 6 separate brains:

| Brain | Content |
|-------|---------|
| **product** | Furniture catalogs, pricing, dimensions, images |
| **materials** | Material specs, care instructions |
| **ergonomics** | Ergonomic guidelines |
| **design** | Design principles, guidelines |
| **sops** | Standard operating procedures |
| **training** | Training materials |

Users can select a specific brain or let the LLM auto-classify which brain to query.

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

---

## Quick Start

### Prerequisites

- Python 3.12
- Node.js 18+
- Docker & Docker Compose (for PostgreSQL, Redis)
- [Ollama](https://ollama.ai) installed locally

### 1. Start Infrastructure

```bash
docker-compose up -d db redis
```

### 2. Pull Ollama Models

```bash
ollama pull llama3.1:8b
ollama pull nomic-embed-text
```

### 3. Start Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
```

### 4. Start Frontend

```bash
cd frontend
npm install
npm run dev  # runs on port 3005
```

### 5. Seed Demo Users

```bash
cd backend
source .venv/bin/activate
python -m scripts.seed_users
```

---

## Docker Compose (Full Stack)

```bash
docker-compose up -d
```

Services:
- **API**: http://localhost:8002
- **Web**: http://localhost:3005
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379
- **Ollama**: localhost:11434

---

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | Email + password → JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/logout` | Logout |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/chat/send` | Send message, get AI response with citations |
| GET | `/api/v1/chat/conversation/{id}` | Get conversation history |

### Knowledge Base
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/knowledge/documents/upload` | Upload & ingest document |
| GET | `/api/v1/knowledge/documents` | List documents |
| GET | `/api/v1/knowledge/documents/{id}` | Document details |
| DELETE | `/api/v1/knowledge/documents/{id}` | Delete document |
| POST | `/api/v1/knowledge/documents/{id}/reprocess` | Re-ingest document |
| GET | `/api/v1/knowledge/brains` | List all brains with stats |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/usage` | Query volume, response times |
| GET | `/api/v1/analytics/brains` | Per-brain statistics |
| GET | `/api/v1/analytics/quality` | Confidence distribution |

---

## Frontend Pages

- **Landing** (`/`) — Hero page showcasing brains, features, and CTAs
- **Chat** (`/chat`) — Conversational interface with brain selector, citations, product images, confidence indicator
- **Knowledge Base** (`/knowledge`) — Upload documents, view processing pipeline, browse chunks
- **Analytics** (`/analytics`) — Usage metrics, brain distribution, confidence charts
- **Settings** (`/settings`) — User profile and brain access

---

## Role-Based Access

| Role | Brains | Dashboard | Analytics | Admin |
|------|--------|-----------|-----------|-------|
| sales | product, materials, ergonomics | Yes | No | No |
| design | product, materials, ergonomics, design | Yes | No | No |
| operations | product, materials, sops, training | Yes | No | No |
| leadership | All | Yes | Yes | No |
| admin / super_admin | All | Yes | Yes | Yes |

---

## Project Structure

```
Magari-AIAgent/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, lifespan, middleware
│   │   ├── core/                # Config, security (JWT, bcrypt)
│   │   ├── db/                  # Async SQLAlchemy + Redis
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── api/v1/              # REST endpoints
│   │   └── services/
│   │       ├── rag/             # Document parser, chunker, vector store,
│   │       │                    # BM25, retriever, knowledge service
│   │       ├── llm/             # Ollama client, LLM service
│   │       └── agent/           # LangGraph multi-node agent
│   ├── scripts/                 # DB init, seed data
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js App Router pages
│   │   ├── components/          # Chat UI components
│   │   ├── lib/                 # API client, utilities
│   │   ├── store/               # Zustand auth store
│   │   └── types/               # TypeScript interfaces
│   ├── tailwind.config.ts
│   └── package.json
├── docker-compose.yml
└── AGENTS.md                    # Detailed project documentation
```

---

## Configuration

The backend reads environment variables (see `backend/app/core/config.py`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | PostgreSQL connection |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection |
| `SECRET_KEY` | — | JWT signing key |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_MODEL` | `llama3.1:8b` | Chat model |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `CHROMADB_PERSIST_DIR` | `./chromadb_data` | ChromaDB storage path |
| `DOCUMENT_STORE_DIR` | `./document_store` | Uploaded files path |

---

## Key Design Decisions

1. **100% Local LLM** — Ollama runs on-premises; no data leaves the network. Critical for furniture industry IP.
2. **Hybrid Retrieval** — Vector + BM25 + keyword search ensures both semantic and exact-match retrieval.
3. **Multi-Brain Organization** — Separate knowledge bases prevent cross-contamination and enable role-based access.
4. **Image Extraction** — PyMuPDF extracts images from PDF catalogs, served alongside chat responses.
5. **Hash-Chained Audit Trail** — SHA256 hash chain for tamper-evident compliance logging.
6. **Background Ingestion** — Document processing happens asynchronously; frontend polls for status.
7. **Guest Chat** — Works without authentication for quick demos.

---

## License

Private — All rights reserved.
