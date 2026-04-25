# FlowAI

[![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)
![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)
![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python)
![PostgreSQL](https://img.shields.io/badge/Postgres%20%2B%20pgvector-4169E1?logo=postgresql)
![Redis](https://img.shields.io/badge/Redis-Celery%20queue-DC382D?logo=redis)
![Docker](https://img.shields.io/badge/Docker%20Compose-local%20dev-2496ED?logo=docker)

**FlowAI** is a **Distributed AI Task Orchestration Platform**: visually author multi-step agent workflows (React Flow), execute them on **Celery** workers against **Redis**-backed queues, persist definitions and runs in **PostgreSQL** (with **pgvector** for RAG memory), and stream live progress to the UI via **WebSockets** and **SSE**.

> **Queue note:** The reference stack often pairs **BullMQ** (Node) with a JS worker. This implementation uses the **Python-native equivalent**: **Celery + Redis** for the same semantics (retries, priorities, orchestrator and agent queues, dead-letter to Redis). The orchestration layer in `orchestrator.py` and `task_queue.py` is written so you can reason about it like a priority/DLQ-capable system.

**API docs (when backend is up):** [http://localhost:8000/docs](http://localhost:8000/docs)  
Interactive OpenAPI: `/openapi.json`, ReDoc: `/redoc` (Nginx: port 80).

## Architecture

```mermaid
flowchart TB
  subgraph client["Browser"]
    N[Next.js 14 App Router]
    RF[React Flow canvas]
    RQ[TanStack Query]
    Z[Zustand]
    NA[NextAuth.js GitHub]
  end
  subgraph edge["Edge / proxy"]
    X[Nginx :80]
  end
  subgraph api["API"]
    F[FastAPI :8000]
    WS[WebSocket /ws]
    S[SSE /api/runs/id/events]
  end
  subgraph data["Data"]
    P[(PostgreSQL + pgvector)]
    R[Redis]
  end
  subgraph workers["Execution"]
    C[Celery worker]
    W[orchestrate_run / execute_workflow_node]
    A[Claude + LangChain tools]
  end
  N --> X
  X --> F
  N --> NA
  F --> P
  F --> R
  WS --> R
  C --> P
  C --> R
  W --> A
  F -->|enqueue| R
  C -->|pub/sub| R
  WS -->|subscribe run channel| R
  RF --> RQ
  RQ --> F
  Z --> RF
```

### How it works (distributed)

1. **You** design a **DAG** on the canvas (Trigger → AI / Condition / Output) and **save** it as JSON to PostgreSQL.
2. **Run** enqueues a Celery **orchestrator** task. The orchestrator walks the graph in **parallel-ready batches**, respects **condition** branches, and dispatches per-node work to the **agent** queue.
3. **Workers** run **Claude** (configurable `ANTHROPIC_MODEL`, default `claude-opus-4-6`) with **LangChain** `ChatAnthropic` and tools (Tavily search, HTTP, Python sandbox, SMTP when configured, pgvector memory when OpenAI embeddings are available).
4. **Retries** are handled in the worker with **exponential backoff** `2^n` seconds, then **dead-letter** to Redis list `flowai:dlq` + task status `dead_letter`.
5. **Events** (tokens, tool previews, task status) publish to **Redis pub/sub**; the browser opens a **WebSocket** (`/ws/{run_id}?token=...`) or **SSE** for the same stream.

## Local setup (Docker)

1. Copy [`.env.example`](./.env.example) to `.env` and fill in secrets.
2. From the `flowai/` directory:

   ```bash
   docker compose up --build
   ```

3. Open [http://localhost:3000](http://localhost:3000) (Next.js), API at [http://localhost:8000](http://localhost:8000), or everything via Nginx: [http://localhost](http://localhost).

**Services:** `frontend` (3000), `backend` (8000), `worker` (Celery), `postgres` (5432), `redis` (6379), `nginx` (80).

## Environment variables

See [`.env.example`](./.env.example). Key items:

| Variable | Purpose |
|----------|---------|
| `ANTHROPIC_API_KEY` | Claude API |
| `ANTHROPIC_MODEL` | e.g. `claude-opus-4-6` |
| `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` | GitHub OAuth (use `GITHUB_ID` / `GITHUB_SECRET` in Next too if you prefer) |
| `NEXTAUTH_SECRET` | **Must** match between Next.js and FastAPI for JWT verification |
| `NEXT_PUBLIC_API_URL` / `NEXT_PUBLIC_WS_URL` | Browser → FastAPI and WebSocket base |
| `OPENAI_API_KEY` | **Optional** — 1536-d embeddings for `save_to_memory` / `search_memory` |
| `TAVILY_API_KEY` | Web search tool |
| `FLOWAI_ENCRYPTION_KEY` | Fernet key for stored tool credentials (recommended) |

## UI preview (illustrations)

Stylized views are included for portfolio docs:

- [Workflow editor](docs/images/ui-workflow-canvas.svg)
- [Runs dashboard](docs/images/ui-runs-dashboard.svg)

Capture real screenshots in your own environment for interviews.

## Development notes

- **TypeScript** is in **strict** mode; avoid `any`.
- **Python** is fully typed; run tests with `python -m pytest` inside `backend/` (Linux or Docker; Windows may need a full toolchain for `psycopg2-binary` or use containers).
- **Celery** task names: `app.workers.tasks.orchestrate_run`, `app.workers.tasks.execute_workflow_node`.

## License

MIT (adjust for your school policy).
