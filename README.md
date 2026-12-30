# CloseLoop AI

An AI sales assistant, CRM inbox, and webhook-driven payment closing console built with **FastAPI**, **PostgreSQL**, **SQLAlchemy**, **Alembic**, **Groq + Gemini RAG**, and **React + TypeScript**.

**Live Demo:** https://closeloop-gamma.vercel.app (Split View `/`, Customer Chat `/chat`, Operator Console `/operator`)

## Key Features

- **Vector RAG Knowledge Retrieval:** Uses hybrid retrieval (Gemini `gemini-embedding-2` cosine similarity + keyword overlap scoring) over `backend/brochure.txt`, with lazy startup caching and keyword fallback if embeddings are unavailable.
- **Structured Intent & Guardrailed AI Replies:** Uses Groq (`openai/gpt-oss-20b`) with JSON-mode output (`{"reply": ..., "buy_plan": ...}`), API timeouts, `try/except` fallbacks, and output validation to prevent hallucinated plan keys.
- **Webhook Settlement & Security:** Serves a mock Razorpay checkout page (`GET /mock-checkout/{order_id}`) and verifies `POST /webhooks/razorpay` callbacks with HMAC-SHA256 signatures (`hmac.compare_digest`) plus idempotent duplicate-event handling.
- **PostgreSQL Persistence & Migrations:** Stores leads, messages, and orders in normalized PostgreSQL 16 tables via SQLAlchemy (`joinedload` eager loading, atomic `db.commit()` across orders and leads) and Alembic migrations.
- **Human-in-the-Loop Takeover:** Operators can pause/resume AI per lead and send manual replies from a multi-route React console (`/`, `/chat`, `/operator`).

## Architecture

![CloseLoop AI architecture](assets/architecture.png)

```text
React + TypeScript UI (/ , /chat , /operator)
   │  POST /chat | GET /leads | POST /toggle-ai | POST /human-reply
   ▼
FastAPI Backend (backend/app/main.py)
   ├── services/rag.py       ──► Gemini Embeddings API (brochure retrieval)
   ├── services/ai.py        ──► Groq Chat Completions (JSON reply + buy_plan)
   ├── services/payments.py  ──► Checkout URL + HMAC-SHA256 sign/verify
   ├── routes/webhooks.py    ──► /mock-checkout/{order_id} & /webhooks/razorpay
   └── store.py (Repository) ──► SQLAlchemy ──► PostgreSQL 16 (Docker / Cloud)
```

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy, Alembic, OpenAI SDK (Gemini & Groq endpoints), Pydantic
- **Database:** PostgreSQL 16 (Docker Compose)
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, React Router, Lucide Icons
- **Testing:** Pytest, FastAPI TestClient

---

## Local Setup

### 1. Start PostgreSQL with Docker
From the project root:
```bash
docker compose up -d
```

### 2. Configure & Run Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Fill in GROQ_API_KEY and GEMINI_API_KEY inside backend/.env

alembic upgrade head
uvicorn app.main:app --reload
```
Backend runs at `http://127.0.0.1:8000` (interactive API docs at `/docs`).

### 3. Configure & Run Frontend
In a second terminal:
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open:
- `http://localhost:5173/` — Split View (Customer Simulator + Operator Console)
- `http://localhost:5173/chat` — Standalone Customer Chat tab
- `http://localhost:5173/operator` — Standalone Operator CRM tab

---

## Running Tests

Backend tests mock external LLM/embedding calls and run against an isolated temporary SQLite database:
```bash
cd backend
pytest -v
```

Frontend lint & build verification:
```bash
cd frontend
npm run lint
npm run build
```

---

## Deploying Frontend to Vercel

1. Import the repository in Vercel and set **Root Directory** to `frontend`.
2. Add environment variable `VITE_API_URL` pointing to your deployed FastAPI backend URL.
3. On your backend, set `CORS_ORIGINS` to your Vercel URL (e.g. `https://closeloop.vercel.app`) instead of localhost.
4. `frontend/vercel.json` is included so refreshing `/chat` or `/operator` rewrites cleanly to `index.html`.

---

## Architecture Trade-offs & Known Limitations

This project focuses on end-to-end reliability and clean repository boundaries while keeping the setup minimal. For larger production scale, the main trade-offs and next steps are:

- **Operator Authentication:** `/leads`, `/toggle-ai`, and `/human-reply` are intentionally left unauthenticated so anyone testing the live demo can open `/chat` and `/operator` without creating accounts. Production multi-tenant use would protect operator routes with JWT/OAuth via FastAPI `Depends()`.
- **Lead Upsert Concurrency:** `get_or_create_lead` currently uses a check-then-insert pattern; concurrent first-time requests for the same phone number can collide on the primary key. In Postgres production, this should be replaced with `INSERT ... ON CONFLICT (phone) DO NOTHING`.
- **Real-Time Sync & Pagination:** The UI polls `GET /leads` every 2 seconds and loads full lead transcripts. At larger scale, this should move to Server-Sent Events (SSE) or WebSockets plus cursor/offset pagination.
- **Vector Storage & Cold Starts:** Brochure embeddings are cached lazily in Python RAM (`_CHUNK_VECTORS`). This works well for a small curated FAQ (<100 chunks) and degrades cleanly to keyword search on API errors, but scaling to thousands of documents or multi-worker deployments would move embeddings into PostgreSQL with `pgvector`.
- **Async LLM Calls:** `/chat` uses synchronous `OpenAI` clients for simplicity; migrating to `AsyncOpenAI` + `async def` routes avoids blocking worker threads during external LLM/embedding I/O.
