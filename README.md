# Custom AI Enterprise Structure

Spring Boot + Python AI + ChromaDB stack with an Angular 21 web UI.

## What You Get

- Angular 21 frontend at `http://localhost`
- Spring Boot API at `http://localhost:8080`
- Python AI service at `http://localhost:8000`
- ChromaDB at `http://localhost:8001`
- PostgreSQL + Redis

## Role Rules

- `ADMIN` can start web training jobs.
- All authenticated users can chat with the AI agent.
- `ADMIN` can moderate users (block chat / deactivate), delete documents, delete training jobs/URLs, and clear memory.

Default seeded admin account:

- Username: `admin`
- Password: `admin123`

Change this in production.

## Run

```bash
docker-compose up -d --build
```

Check health:

```bash
./health-check.sh
```

Stop:

```bash
docker-compose down
```

## LLM Backend (Local Real Model)

This project now defaults to a local Ollama model (no cloud API key required), which gives much more natural answers than the old template/local-small path.

Default `.env` settings:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:3b
LLM_TIMEOUT_SECONDS=180
OLLAMA_NUM_CTX=8192
OLLAMA_NUM_PREDICT=700
```

Notes:
- Pull the model once after Ollama starts (first time only):
  - `docker compose up -d ollama`
  - `docker compose exec ollama ollama pull qwen2.5:3b`
- Rebuild/restart after changing model settings:

```bash
docker compose up -d --build python-ai-service
```

If you want the previous lightweight fallback mode, set `LLM_PROVIDER=local`.

## Admin Console

Open `http://localhost` and login as admin to use:

- System stats
- Training job list + delete job
- Delete URL vector data
- Documents list + delete document
- Users list + details + block/unblock chat + activate/deactivate + delete user
- Full memory cleanup (documents/web vectors/training jobs/chat history)

## Main API Endpoints

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/chat`
- `POST /api/v1/documents/upload`
- `POST /api/v1/training/web` (admin only)
- `GET /api/v1/training/jobs` (admin only)

Swagger:

- `http://localhost:8080/swagger-ui/index.html`
