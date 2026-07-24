# Simelabs Enterprise AI Assistant

A Retrieval-Augmented Generation (RAG) chatbot that answers questions using content scraped from the [Simelabs](https://www.simelabs.com) website. It combines a scheduled web-ingestion pipeline, a Pinecone vector store, a LangChain-based conversational RAG chain, a FastAPI backend, and a Streamlit chat frontend — all containerized with Docker Compose.

---

## Table of Contents

- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Environment Variables](#environment-variables)
  - [Run with Docker Compose](#run-with-docker-compose)
  - [Run Locally (without Docker)](#run-locally-without-docker)
- [API Reference](#api-reference)
- [Data Ingestion Pipeline](#data-ingestion-pipeline)
- [Scheduled Re-ingestion](#scheduled-re-ingestion)
- [Logging](#logging)
- [Known Issues & Limitations](#known-issues--limitations)
- [Roadmap / Suggested Improvements](#roadmap--suggested-improvements)

---

## Architecture

```
                         ┌─────────────────────────┐
                         │   Scheduler (Ofelia)     │
                         │  cron: every 4 hours     │
                         └────────────┬─────────────┘
                                      │ triggers
                                      ▼
   simelabs.com/sitemap.xml ──▶ ┌───────────┐   extract   ┌───────────┐   embed+upsert   ┌────────────┐
                                │ ingestor   │──────────▶  │ trafilatura│──────────────▶  │ Pinecone   │
                                │ (one-shot) │             │  scraping  │                  │ vector DB  │
                                └───────────┘             └───────────┘                  └─────┬──────┘
                                                                                                 │
                                                                                                 │ similarity search
                                                                                                 ▼
┌─────────────┐   REST (SSE stream)   ┌──────────────┐   LangChain RAG chain    ┌──────────────────────┐
│  Streamlit   │◀─────────────────────│  FastAPI      │◀────────────────────────│ OpenRouter (DeepSeek) │
│  frontend    │──────────────────────▶│  api service │                         │ + HuggingFace embed.  │
└──────┬───────┘                       └──────┬───────┘                         └──────────────────────┘
       │ cookies (user_id, conversation_id)    │
       ▼                                       ▼
  browser session                         ┌──────────┐
                                           │  Redis   │  chat history / conversation metadata
                                           └──────────┘
```

**Zero-downtime index refresh:** the ingestion pipeline writes to an alternating Pinecone namespace (`v1` / `v2`) and only deletes the previous namespace after the new one is fully populated, so the chatbot never serves from a half-written index.

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | DeepSeek `deepseek-chat-v3` via [OpenRouter](https://openrouter.ai) |
| Embeddings | `BAAI/bge-small-en-v1.5` (HuggingFace, local inference) |
| Vector store | Pinecone |
| Orchestration | LangChain (`create_history_aware_retriever`, `create_retrieval_chain`) |
| Backend API | FastAPI + Uvicorn (Server-Sent Events for streaming) |
| Frontend | Streamlit + encrypted cookies for session persistence |
| Session / chat history store | Redis |
| Scraping | `requests`, `BeautifulSoup` (sitemap parsing), `trafilatura` (content extraction) |
| Scheduling | [Ofelia](https://github.com/mcuadros/ofelia) (Docker-native cron) |
| Containerization | Docker, Docker Compose |

## Project Structure

```
.
├── api/                        # FastAPI backend
│   ├── main.py                 # Route definitions (chat-stream, history, conversations)
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                    # Streamlit chat UI
│   ├── trystreamlit.py         # Main Streamlit app
│   ├── cookie_manager.py       # User/conversation ID persistence via cookies
│   ├── Dockerfile
│   └── requirements.txt
├── langchain_config/            # RAG chain configuration
│   ├── config.py                # Env var loading
│   ├── embedding.py             # HuggingFace embedding model
│   ├── llm.py                   # OpenRouter/DeepSeek LLM client
│   ├── prompt.py                # Contextualization + QA prompts
│   ├── retriever.py             # History-aware retriever + RAG chain assembly
│   └── vector_store.py          # Pinecone vector store client
├── models/                       # Pydantic request schemas
│   ├── chatrequest.py
│   ├── conversationRequest.py
│   └── useronly.py
├── services/                     # Business logic
│   ├── chatbot_Services.py      # get_answer / stream_answer (RAG invocation)
│   ├── redis_trail.py           # Chat history & conversation persistence (Redis)
│   └── session_services.py      # UUID generation for users/conversations
├── sitemap_ingestion.py          # Step 1: crawl sitemap.xml → simelabs_urls.csv
├── extract_content.py            # Step 2: scrape + clean content → simelabs_knowledge_base.csv
├── pipeline.py                   # Step 3: chunk, embed, upsert to Pinecone (blue/green namespace swap)
├── updated_pipeline.py           # Orchestrates steps 1–3 end-to-end
├── logger_config.py              # Centralized rotating-file logging (async via QueueHandler)
├── Docker-compose.yml            # Local build-from-source stack
├── Docker-compose.prod.yaml      # Production stack (pre-built images)
├── Dockerfile.updated_pipeline   # Ingestion job image
├── simelabs_urls.csv             # Generated: URLs discovered from sitemap
├── simelabs_knowledge_base.csv   # Generated: scraped page content
└── active_namespace.txt          # Generated: tracks the currently live Pinecone namespace
```

## How It Works

1. **Ingestion** (`sitemap_ingestion.py`): Crawls `simelabs.com/sitemap.xml`, filters out non-content sitemaps (categories, tags, authors), and writes all discovered URLs to `simelabs_urls.csv`.
2. **Extraction** (`extract_content.py`): Fetches each URL and uses `trafilatura` to strip boilerplate/navigation and extract clean article text into `simelabs_knowledge_base.csv`.
3. **Indexing** (`pipeline.py`): Tags each page by type (`service`, `career`, `industry`, `company`, `general`), chunks it (1000 chars, 200 overlap) with `RecursiveCharacterTextSplitter`, embeds it with `bge-small-en-v1.5`, and upserts to Pinecone using an alternating namespace so the index is never briefly empty.
4. **Serving**: The FastAPI `api` service builds a LangChain **history-aware retriever** (rewrites follow-up questions into standalone queries using chat history) piped into a **retrieval-augmented QA chain** that is instructed to answer only from retrieved context, and streams tokens back over SSE.
5. **Frontend**: Streamlit assigns each browser an encrypted-cookie `user_id` and `conversation_id`, lists past conversations in a sidebar, and renders the streamed answer live along with cited source URLs.
6. **Persistence**: Redis stores per-conversation message history (used to feed the chain's chat memory) and conversation metadata (auto-generated titles from the first question).

## Getting Started

### Prerequisites

- Docker & Docker Compose
- A [Pinecone](https://www.pinecone.io) account and index
- An [OpenRouter](https://openrouter.ai) API key

### Environment Variables

Create a `.env` file in the project root:

```env
# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=your_pinecone_index_name

# LLM (OpenRouter)
OPENROUTER_API_KEY=your_openrouter_api_key

# Frontend → API routing
Base_url_trail=http://api:8000
Base_url=http://api:8000
```

> ⚠️ **Security note:** `frontend/trystreamlit.py` currently hardcodes the cookie encryption password (`"change-this-secret-key"`). Override this with a securely generated secret loaded from an environment variable before deploying — see [Known Issues](#known-issues--limitations).

### Run with Docker Compose

**Local build (build images from source):**

```bash
docker compose -f Docker-compose.yml up --build
```

**Production (pull pre-built images):**

```bash
docker compose -f Docker-compose.prod.yaml up -d
```

This brings up:

| Service | Port | Description |
|---|---|---|
| `frontend` | `8501` | Streamlit chat UI |
| `api` | `8000` | FastAPI backend |
| `redis` | internal | Chat history store |
| `ingestor` | one-shot | Runs the scrape → embed → upsert pipeline once, on demand |
| `scheduler` | internal | Ofelia — re-triggers `ingestor` every 4 hours |

Then open **http://localhost:8501**.

### Run Locally (without Docker)

```bash
# 1. Create a virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r api/requirements.txt
pip install -r frontend/requirements.txt

# 3. Start Redis (required)
redis-server

# 4. Run the initial ingestion (populates Pinecone)
python updated_pipeline.py

# 5. Start the API
uvicorn api.main:api --reload --port 8000

# 6. In a separate terminal, start the frontend
streamlit run frontend/trystreamlit.py
```

## API Reference

Base URL: `http://localhost:8000`

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/chat-stream` | Streams an assistant response via SSE. Body: `{ "user_id", "question", "conversation_id" }`. Emits `token`, `sources`, and `done` events. |
| `POST` | `/new_chat` | Creates a new conversation for a user. Body: `{ "user_id" }`. Returns `{ "conversation_id" }`. |
| `POST` | `/create_conversation` | Registers an existing conversation ID for a user. Body: `{ "user_id", "conversation_id" }`. |
| `GET` | `/get_conversation/{user_id}` | Lists all conversations for a user (id, title, created-at). |
| `GET` | `/history/{user_id}/{conversation_id}` | Returns the full message history for a conversation. |

**SSE event format** (`/chat-stream`):
```
event: token
data: {"text": "partial answer chunk"}

event: sources
data: {"sources": ["https://simelabs.com/..."]}

event: done
data: {}
```

## Data Ingestion Pipeline

Run the full pipeline manually:

```bash
python updated_pipeline.py
```

Or run each stage independently for debugging:

```bash
python sitemap_ingestion.py   # → simelabs_urls.csv
python extract_content.py     # → simelabs_knowledge_base.csv
python pipeline.py            # → upserts to Pinecone, flips active_namespace.txt
```

## Scheduled Re-ingestion

In the Docker Compose stack, the `scheduler` service (Ofelia) re-runs the `ingestor` container every 4 hours, keeping the knowledge base in sync with the live Simelabs website without downtime, thanks to the namespace-swap strategy in `pipeline.py`.

## Logging

All services share a centralized logger (`logger_config.py`) that writes to a rotating file at `logs/app.log` (1 MB per file, 5 backups) via a background `QueueListener` so logging never blocks request handling. Noisy third-party loggers (`httpx`, `urllib3`, `huggingface_hub`, `sentence_transformer`) are suppressed to `WARNING`.

## Known Issues & Limitations

This project is under active development. Notable gaps a reviewer should be aware of:

- **Hardcoded cookie secret** — `frontend/trystreamlit.py` uses a static `"change-this-secret-key"` password for `EncryptedCookieManager`. Move this to an environment variable.
- **Hardcoded Redis host** — `services/redis_trail.py` connects to `Redis(host="localhost", ...)` with the `os.getenv("REDIS_HOST", ...)` alternative commented out, which will break the `redis` hostname resolution used in Docker Compose. Uncomment/fix before deploying via Compose.
- **`/chat` (non-streaming) endpoint** is commented out in `api/main.py`; only the streaming endpoint is currently live.
- **Minor bugs to fix:**
  - `get_conversation_api` in `api/main.py` calls `raise HTTPException(..., details=...)` — should be `detail=`.
  - `get_answer()` in `services/chatbot_Services.py` calls `save_message(user_id, "user", question)` with the wrong signature (missing `conversation_id`); only `stream_answer()` is exercised in practice.
  - `extract_content.py` guards its `__main__` block with `if __name__=="main"` (missing underscores), so running the file directly won't trigger `extract()` — it currently only runs via `updated_pipeline.py`.
- **No automated tests.** Consider adding unit tests for the RAG chain, Redis service functions, and API routes (e.g., with `pytest` + `httpx.AsyncClient`).
- **No CI/CD pipeline** defined (e.g., GitHub Actions) for linting, testing, or automated image builds.
- **Secrets in Compose files** — ensure `.env` is never committed (already covered by `.gitignore`) and use a secrets manager in production rather than plain `.env` files on the host.
- **Rate limiting / abuse protection** is not implemented on the FastAPI endpoints.

## Roadmap / Suggested Improvements

- [ ] Fix the Redis host resolution for containerized deployments
- [ ] Externalize the cookie encryption secret
- [ ] Add request validation / rate limiting on the API layer
- [ ] Add automated tests and a CI workflow
- [ ] Add a health-check endpoint (`/healthz`) for orchestration
- [ ] Support multi-tenant knowledge bases beyond simelabs.com
- [ ] Add observability (structured logs, metrics, tracing) beyond file-based logging

---

**Maintainer:** [vishnusajimon14-beep](https://github.com/vishnusajimon14-beep)
