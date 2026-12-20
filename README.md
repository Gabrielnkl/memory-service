# MCP Memory Service

A memory service for AI agents with a FastAPI REST interface and an MCP stdio
server. It stores messages in PostgreSQL, indexes them in Chroma for semantic
search, and provides an experimental, non-destructive dreaming proposal.

## Overview

Memory Service provides interfaces for AI agents to:
- **Store** chat history and messages persistently
- **Recall** recent context from PostgreSQL
- **Search** semantically similar messages using vector embeddings
- **Manage** user memory across multiple conversation sessions

## Architecture

```
┌─────────────┐
│   FastAPI   │  REST API endpoints
└──────┬──────┘
       │
    ┌──────┴─────────┬───────────┐
    ▼                ▼           ▼
┌──────────┐    ┌────────┐  ┌──────────┐
│PostgreSQL│    │ Chroma │  │Embeddings│
│(messages)│    │(search)│  │(OpenAI)  │
└──────────┘    └────────┘  └──────────┘
```

- **PostgreSQL**: Persistent storage for full chat history
- **Redis**: Included in Compose, but not currently used by the memory service
- **Chroma**: Vector database for semantic search
- **LangChain**: Chroma integration and OpenAI embeddings

## Tech Stack

- **Framework**: FastAPI 0.104+
- **Server**: Uvicorn
- **Database**: PostgreSQL 15 + asyncpg
- **Cache**: Redis 7
- **Vector DB**: Chroma 1.3+
- **LangChain**: 1.2+ with OpenAI & HuggingFace embeddings
- **Python**: 3.11+

## Quick Start

### Prerequisites

- Docker & Docker Compose (recommended)
- Python 3.11+ (for local development)
- PostgreSQL 15+ (for local dev)
- Redis 7+ (for local dev)
- OpenAI API key for semantic storage and search

### Option 1: Docker Compose (Recommended)

```bash
# Clone/setup project
cd memory-service

# Build and start all services
docker compose up --build
```

The REST API will be available at `http://localhost:8000`. The current app
container starts the REST server; run the MCP server separately as described
below.

### Option 2: Local Development

#### 1. Set up environment

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

#### 2. Configure environment variables

```bash
# Create .env and set the required values shown below
touch .env
```

#### 3. Start services

```bash
# Terminal 1: PostgreSQL (if not running)
# Terminal 2: FastAPI app
uvicorn app.main:app --reload
```

API will be at `http://localhost:8000`.

## MCP server and dreaming

Run the MCP server over stdio with `python -m app.mcp_server`. Configure an MCP
client to launch that command from the project directory. PostgreSQL settings
are read from the existing environment variables; semantic tools also require
`OPENAI_API_KEY` is required by the current Chroma embedding configuration.
For a local MCP client, use the absolute path to this project as its working
directory and launch `python -m app.mcp_server` there. PostgreSQL must already
be running and reachable.

The server exposes `store_memory`, `search_memories`, `recall_recent`, and
`dream`. Dreaming is currently a deterministic, non-destructive proposal: it
deduplicates exact normalized text, reports common terms, and lists source IDs.
It does not update or delete memories. This keeps consolidation inspectable
while the architecture is being evaluated.

### MCP tools

| Tool | Purpose |
| --- | --- |
| `store_memory` | Persist text for a user and index it for semantic search |
| `search_memories` | Search semantic memories scoped to a user |
| `recall_recent` | Return recent messages and assembled context |
| `dream` | Return a non-destructive consolidation proposal |

The `dream` tool deduplicates exact normalized text, reports common terms, and
lists source IDs. It does not update or delete memories. GitHub Actions installs
dependencies and compiles the Python source on pushes and pull requests.

## REST API

### Health Check
```bash
GET /health
```
Returns service status.

### Store Message
```bash
POST /api/v1/memories
Content-Type: application/json

{
  "user_id": "user123",
  "text": "Hello, remember this for later"
}
```

### Recall Memory
```bash
GET /api/v1/memories/user123/recall?limit=10
```
Returns recent messages from cache and database.

### Search Memory
```bash
GET /api/v1/memories/search?user_id=user123&q=What%20did%20I%20say%20about%20budgets%3F&limit=5
```
Returns semantically similar messages using vector search.

## Environment Variables

```env
# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=memory_user
POSTGRES_PASSWORD=memory_pass
POSTGRES_DB=memory_db

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
REDIS_TTL=3600
REDIS_MAX_MESSAGES=10

# LangChain / Embeddings
OPENAI_API_KEY=sk-...  # Required for semantic memory

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
```

## Project Structure

```
memory-service/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── api/
│   │   └── routes.py        # API endpoint definitions
│   ├── services/
│   │   ├── memory_service.py    # Orchestrates all storage layers
│   │   └── embedding_service.py # LangChain text embeddings
│   ├── db/
│   │   ├── postgres.py      # PostgreSQL operations
│   │   ├── redis.py         # Redis cache operations
│   │   └── vector_db.py     # Chroma vector store
│   └── models/
│       └── schemas.py       # Pydantic request/response models
├── Dockerfile               # Container build spec
├── docker-compose.yml       # Multi-service orchestration
├── requirements.txt         # Python dependencies
├── pyproject.toml          # Project metadata
├── .env                    # Environment variables
└── README.md               # This file
```

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Database Migrations

Alembic is not yet configured. For now, tables are created automatically on first connection via `async create_tables()`.

### Adding New Endpoints

1. Create handler in `app/api/routes.py`
2. Define request/response models in `app/models/schemas.py`
3. Use `MemoryService` for data operations

Example:
```python
from fastapi import APIRouter
from app.models.schemas import MessageStoreRequest
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/api", tags=["memory"])

@router.post("/store")
async def store_message(req: MessageStoreRequest):
    service = MemoryService()
    await service.store_message(req.user_id, req.text)
    return {"status": "stored"}
```

## Runtime notes

- PostgreSQL is the durable source of truth for messages.
- Chroma holds vectors for semantic search and is scoped by user.
- Redis is present in Compose for legacy compatibility but is not used by the
  current request path.
- `/ready` checks PostgreSQL connectivity; `/health` reports process health.

## Common Issues

### Port Already In Use
If Redis port 6379 is taken:
```bash
# Stop existing Redis
sudo systemctl stop redis-server

# Or change docker-compose.yml port mapping
```

### Database Connection Refused
Ensure PostgreSQL is running:
```bash
# Check status
sudo systemctl status postgresql

# Start if needed
sudo systemctl start postgresql
```

### Slow Embedding Generation
Switch to OpenAI embeddings in `.env` for faster, higher-quality embeddings:
```env
OPENAI_API_KEY=sk-...
```

## Learning Goals

This project demonstrates:
- ✅ FastAPI + async request handling
- ✅ LangChain integration for AI workflows
- ✅ Multi-layer storage (cache, database, vector DB)
- ✅ REST API design patterns
- ✅ Docker containerization
- ✅ Service-oriented architecture
- ✅ Pydantic data validation
- ✅ Environment-based configuration

## Future Enhancements

- [ ] Database migrations with Alembic
- [ ] User authentication & authorization
- [ ] Message tagging and categorization
- [ ] Conversation sessions/threads
- [ ] WebSocket support for real-time updates
- [ ] GraphQL API alternative
- [ ] Advanced filtering & aggregations
- [ ] Distributed tracing (OpenTelemetry)
- [ ] Rate limiting & quotas

## License

MIT

## Author

Gabriel Caramori
