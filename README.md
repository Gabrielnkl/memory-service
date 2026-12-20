# MCP Memory Service

A small memory backend for AI agents. It exposes the same application use cases
through a REST API and an MCP stdio server. PostgreSQL stores the source
messages; Chroma supports user scoped semantic search. A deterministic dreaming
operation returns a reviewable consolidation proposal and never edits source
memories.

## Architecture

```text
FastAPI REST ─┐
              ├─> MemoryApplication ─> MemoryService ─┬─> PostgreSQL
MCP stdio ────┘                                       └─> Chroma + OpenAI embeddings
```

`MemoryApplication` is the shared application boundary. The REST and MCP
adapters call it rather than implementing memory behavior themselves.

REST uses per-user bearer tokens configured through `API_KEYS`. The MCP stdio
server runs as the single user configured by `MCP_USER_ID`. Redis remains in
Compose but is not used by the request path.

## Requirements

- Python 3.11 or newer
- PostgreSQL 15 or newer
- An OpenAI API key for embedding and semantic search
- Docker Compose is optional

## Quick start

Install the dependencies and configure the environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Copy the example settings, then replace the placeholder with your OpenAI API
key and API token in `.env`:

```env
# after running: cp .env.example .env
OPENAI_API_KEY=your-key
API_KEYS=demo-user:replace-with-a-long-random-token
MCP_USER_ID=demo-user
```

Start PostgreSQL, then run the REST API:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

The API is at `http://localhost:8000`; interactive docs are at
`http://localhost:8000/docs`.

### Docker Compose

The Compose setup starts the REST API, PostgreSQL, and currently unused Redis.
Set `OPENAI_API_KEY` in `.env` before starting it, since Compose loads that
file into the app container.

```bash
docker compose up --build
```

### Database migrations

Alembic owns schema changes. Application startup only verifies database
connectivity. To create a revision after changing SQLAlchemy models, run
`alembic revision --autogenerate -m "describe change"` and review the generated
migration before applying it.

For an existing database created by the older app, back it up first. The
initial migration represents the existing users/messages schema, so record it
as the baseline with `alembic stamp 20261220_0001` instead of running
`alembic upgrade head` against tables that already exist. Use `alembic current`
to inspect the recorded revision.

## REST API

All memory routes are under `/api/v1/memories`.

### Store a memory

```bash
curl -X POST http://localhost:8000/api/v1/memories \
  -H 'Authorization: Bearer replace-with-a-long-random-token' \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"demo-user","text":"I prefer concise answers"}'
```

### Recall recent context

```bash
curl -H 'Authorization: Bearer replace-with-a-long-random-token' \
  'http://localhost:8000/api/v1/memories/demo-user/recall?limit=10'
```

### Search memories

```bash
curl --get http://localhost:8000/api/v1/memories/search \
  -H 'Authorization: Bearer replace-with-a-long-random-token' \
  --data-urlencode 'user_id=demo-user' \
  --data-urlencode 'q=What answer style do I prefer?' \
  --data-urlencode 'limit=5'
```

Every REST request needs a bearer token mapped to its user in `API_KEYS`.
Requests that name a different `user_id` are rejected. Search results are
scoped to the authenticated user. Recall accepts a limit from 1 to 100; search
accepts a limit from 1 to 50.

### Health

- `GET /health` reports that the process is running.
- `GET /ready` checks PostgreSQL connectivity and returns 503 if it is
  unavailable.

## MCP server

Run the MCP server over stdio from the project directory:

```bash
python -m app.mcp_server
```

Configure an MCP client to launch that command with this repository as its
working directory and pass the required environment variables. MCP tools act
only as `MCP_USER_ID`; clients cannot select another user's data. PostgreSQL
must be reachable before the server starts.

| Tool | Description |
| --- | --- |
| `store_memory` | Store and index text for a user |
| `search_memories` | Search semantic memories for one user |
| `recall_recent` | Return recent messages and assembled context |
| `dream` | Return a non destructive consolidation proposal |

Dreaming currently normalizes text for exact deduplication, counts common
terms, and returns source IDs. It does not update or delete memories, and the
proposal is not persisted.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `POSTGRES_HOST` | `localhost` | PostgreSQL hostname |
| `POSTGRES_PORT` | `5432` | PostgreSQL port |
| `POSTGRES_USER` | `postgres` | PostgreSQL username |
| `POSTGRES_PASSWORD` | empty | PostgreSQL password |
| `POSTGRES_DB` | `postgres` | Database name |
| `OPENAI_API_KEY` | unset | Required for semantic memory |
| `API_KEYS` | empty | Comma-separated `user_id:token` pairs required by REST |
| `MCP_USER_ID` | `local` | Fixed user identity used by MCP tools |
| `CHROMA_PERSIST_DIR` | `./chroma_db` | Local Chroma persistence directory |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma separated browser origins |

## Development

Run the current unit tests with:

```bash
python -m pytest
```

The tests use fakes and do not require PostgreSQL or OpenAI. GitHub Actions
currently installs dependencies and compiles the application source.

### Project layout

```text
app/
  api/routes.py             REST adapter
  application/memory.py     Shared application use cases
  config.py                 Typed environment settings
  db/                       PostgreSQL, Redis, and Chroma adapters
  mcp_server.py             MCP stdio adapter
  models/schemas.py         REST request and response schemas
  services/                 Memory and dreaming logic
tests/                      Unit tests
```

## License

MIT

## Author

Gabriel Caramori
