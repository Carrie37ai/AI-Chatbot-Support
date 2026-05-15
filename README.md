# AI Support Agent (RAG)

[![GitHub](https://img.shields.io/badge/GitHub-Carrie37ai-181717?logo=github)](https://github.com/Carrie37ai)

**AI agent for support** — upload knowledge-base documents (PDF, DOCX, TXT), index them with retrieval-augmented generation (RAG), and answer user questions with **cited sources**. Built for help desks, internal support, and document Q&A.

Production-oriented full-stack app: **OpenAI-compatible** chat + embeddings, **ChromaDB** vectors, **PostgreSQL** for sessions and metadata, **React** chat UI, **Docker** deployment.

## Features

- Document upload and automatic chunking + embedding
- Contextual answers grounded in uploaded files
- Chat history and session management
- Source references (filename + excerpt) on each reply
- Dark mode, responsive ChatGPT-style UI

## Architecture

| Layer | Choice | Role |
|--------|--------|------|
| Frontend | React, Vite, Tailwind | ChatGPT-style UI, dark mode, uploads, typing effect |
| Backend | FastAPI (async) | REST API, ingestion, RAG orchestration |
| Vectors | ChromaDB (HTTP) | Chunk storage and similarity search |
| Relational | PostgreSQL | Documents table, sessions, messages (incl. JSON sources) |
| LLM | `gpt-4o-mini` | Answers grounded on retrieved chunks |
| Embeddings | `text-embedding-3-small` | Query and document vectors |

**Design notes**

- **Single Chroma collection** with metadata (`document_id`, `chunk_index`, `filename`) keeps retrieval simple and deletion scoped per document.
- **Postgres** is the source of truth for chat and document rows; **Chroma** holds only chunks. Deleting a document removes vectors by `document_id` filter.
- **FastAPI lifespan** wires shared **Chroma** and **embedding** clients on `app.state` to avoid reconnecting per request.
- **Batched embedding** (100 chunks) avoids oversized OpenAI requests on large files.

## Quick start (Docker)

1. Copy environment file and set your OpenAI key:

   ```bash
   cd rag-chatbot
   cp .env.example .env
   # Edit .env — set OPENAI_API_KEY
   ```

2. Start stack:

   ```bash
   docker compose up --build
   ```

3. Open the UI: [http://localhost:5173](http://localhost:5173)  
   API base URL used by the browser: [http://localhost:8001](http://localhost:8001) (set at **frontend build** time via `VITE_API_URL` in `docker-compose.yml`).

Services:

| Service | Host port | Notes |
|---------|-----------|--------|
| Frontend (nginx) | 5173 | Static SPA |
| Backend (FastAPI) | 8001 → 8000 | REST + RAG |
| PostgreSQL | 5432 | `rag` / `rag` / `ragchat` |
| Chroma | 8002 → 8000 | Vector API |

## Local development (without Docker frontend)

**Prerequisites:** Python 3.12+, Node 20+, PostgreSQL 16+, Chroma running (e.g. `docker compose up postgres chroma` only), OpenAI API key.

1. **Chroma** (if not full compose):

   ```bash
   docker run -p 8000:8000 chromadb/chroma:latest
   ```

2. **Backend**

   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   export DATABASE_URL=postgresql+asyncpg://rag:rag@localhost:5432/ragchat
   export CHROMA_HOST=localhost
   export CHROMA_PORT=8000
   export OPENAI_API_KEY=...
   export OPENAI_BASE_URL=https://openai.vocareum.com/v1   # Vocareum lab; omit for api.openai.com
   mkdir -p uploads
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Frontend** (Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`)

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   Open [http://localhost:5173](http://localhost:5173).

## API overview

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Liveness |
| `POST` | `/api/documents` | Multipart file upload |
| `GET` | `/api/documents` | List documents |
| `DELETE` | `/api/documents/{id}` | Remove document + vectors |
| `POST` | `/api/chat/sessions` | Create session (`{"title": null}` ok) |
| `GET` | `/api/chat/sessions` | List sessions |
| `GET` | `/api/chat/sessions/{id}/messages` | Chat history |
| `POST` | `/api/chat/sessions/{id}/messages` | Send user message; returns user + assistant turns and sources |
| `GET` | `/api/diagnostics/rag` | Compare Postgres indexed chunks vs Chroma row count (detect missing vectors) |

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | **Required** for embeddings and chat |
| `OPENAI_BASE_URL` | *(empty)* | OpenAI-compatible API root (include `/v1`). Use **Vocareum**: `https://openai.vocareum.com/v1`. Empty uses `api.openai.com`. |
| `DATABASE_URL` | local Postgres DSN | Async SQLAlchemy URL (`postgresql+asyncpg://...`) |
| `CHROMA_HOST` / `CHROMA_PORT` | `localhost` / `8000` | Chroma HTTP API |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` | Chat model |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `OPENAI_EMBEDDING_BATCH_SIZE` | `16` | Strings per embedding request; use **`1`** if your gateway raises `list index out of range` or batch errors |
| `CHROMA_ADD_BATCH_SIZE` | `64` | Vectors per Chroma `add` call; lower if the vector store errors on large batches |
| `CHROMA_COLLECTION` | `document_chunks` | Collection name |
| `UPLOAD_DIR` | `./uploads` | Temp upload path |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated origins |
| `RAG_TOP_K` | `5` | Chunks retrieved per question |

Frontend:

| Variable | Description |
|----------|-------------|
| `VITE_API_URL` | **Empty (recommended in Docker):** browser calls `/api` on the same host; **nginx** proxies to the backend. **Set** (e.g. `http://localhost:8001`) only if the API is on another origin. In Vite dev, leave empty to use the dev-server proxy. |

## Troubleshooting: “Chatbot ignores my upload”

1. **Check the document row in the sidebar**  
   - **`indexed` with a chunk count** — text was extracted and embedded.  
   - **`failed`** — read the error (e.g. no extractable text, often scanned PDFs).  
2. **Call** `GET http://localhost:8001/api/diagnostics/rag` (or same path through the UI origin if you use the nginx proxy). If `possible_index_drift` is true, Postgres says you have indexed chunks but Chroma has a different count (e.g. Chroma volume reset, or **backend pointed at the wrong `CHROMA_HOST` / port**). Re-upload after fixing.  
3. **Docker UI** now proxies **`/api` and `/health` to the backend** and allows **30MB** uploads. Earlier, opening `http://localhost:5173` and calling relative `/api/...` could hit nginx without a proxy and never reach FastAPI. Rebuild the frontend image after this change: `docker compose up --build`.  
4. **Local backend + Chroma in Docker** — from the host, use `CHROMA_PORT=8002` (see compose port mapping), not `8000`.

## Project layout

```
rag-chatbot/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, lifespan
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic DTOs
│   │   ├── api/routes/          # HTTP routers
│   │   └── services/            # RAG, Chroma, embeddings, documents, chat
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/                     # React UI
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
├── .env.example
└── README.md
```

## Repository

**https://github.com/Carrie37ai/AI-Chatbot-Support**

## License

MIT — see [LICENSE](LICENSE).
