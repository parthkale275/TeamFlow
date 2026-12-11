# TeamFlow

[![CI](https://github.com/parthkale275/TeamFlow/actions/workflows/ci.yml/badge.svg)](https://github.com/parthkale275/TeamFlow/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Tests](https://img.shields.io/badge/tests-191%20passing-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-91%25-brightgreen)

A multi-tenant task management backend built with **FastAPI, PostgreSQL, Redis, and Docker**. TeamFlow supports JWT authentication, shared workspaces with role-based permissions, task assignment, Redis rate limiting, and an LLM-powered natural-language task parser.

**Live demo:** <https://teamflow-api-21fb.onrender.com/docs>
Hosted on free tiers (Render, Neon, Upstash), so the first request after a quiet period can take up to a minute while the service wakes up.

## Highlights

- **Layered architecture:** routes → services → repository interface → storage, with domain exceptions translated to HTTP errors in one place.
- **Workspaces and RBAC:** `owner`, `admin`, and `member` roles. Non-members get `404`, so a workspace's existence is never leaked.
- **Safe membership changes:** workspace row locking serializes concurrent changes, and the last owner can never be removed or demoted.
- **Authentication:** Argon2 password hashing and short-lived JWTs.
- **Redis rate limiting:** fixed-window limits that fail open if Redis is down.
- **AI task parsing:** turns text such as "ask Riya to review the PR by Friday" into a draft task. The model only suggests; your code validates and resolves everything.
- **Production setup:** Docker image, GitHub Actions CI (lint, tests, migrations, image build), Alembic migrations, deployed to Render with Neon PostgreSQL.
- **191 tests at 91% coverage**, run against a real PostgreSQL database.

## Architecture

```mermaid
flowchart LR
    Client --> API[FastAPI routes]
    API --> Service[Services]
    Service --> Repo[Repository interface]
    Repo --> PG[(PostgreSQL)]
    Repo --> JSON[(JSON file, CLI only)]
    API --> Redis[(Redis rate limits)]
    Service --> LLM[Gemini API]
```

Dependency direction: **API → service → repository → storage**. Services raise domain exceptions and never touch HTTP or print; `api/main.py` maps them to status codes.

| Layer | Responsibility |
|---|---|
| `api/` | Routes, Pydantic schemas, FastAPI dependencies, exception handlers |
| `services/` | Business rules, authorization, AI parsing workflow |
| `repositories/` | Persistence (PostgreSQL via SQLAlchemy, JSON for the CLI) |
| `models/` | Domain objects: tasks, users, workspaces, task drafts |
| `db/` | SQLAlchemy tables and sessions |
| `security.py`, `rate_limit.py` | Password hashing and JWTs; Redis rate limiter |

### Design decisions

- **The AI never decides who gets assigned.** The model returns only a name hint. Application code matches it against the workspace's members, and an ambiguous or unknown hint yields `null` plus a warning. User text is treated as data, and the model's output is validated before use.
- **The parser returns a draft and creates nothing.** The client confirms, then calls `POST /tasks`, which keeps a human in the loop.
- **Concurrent membership changes** run under a row lock on the workspace, so two admins cannot race the last owner out.
- **Rate limiting fails open.** A Redis outage must not take login down.

## Project structure

```text
TeamFlow/
├── .github/workflows/ci.yml      # lint, tests, migration check, Docker build
├── docker/init-test-db.sql       # creates the test database on first start
├── migrations/versions/          # Alembic: tasks, users, workspaces + memberships
├── src/teamflow/
│   ├── api/
│   │   ├── routes/               # auth, tasks, workspaces, ai
│   │   ├── schemas/              # request/response models
│   │   ├── dependencies.py       # DI: services, current user, parser
│   │   └── main.py               # app, error handlers, health checks
│   ├── cli/                      # interactive CLI (JSON storage)
│   ├── config/settings.py        # environment-based configuration
│   ├── db/                       # SQLAlchemy models and sessions
│   ├── models/                   # task, user, workspace, task_draft
│   ├── repositories/             # task (JSON + Postgres), user, workspace
│   ├── services/                 # auth, task, workspace, ai_task_parser/service
│   ├── exceptions.py
│   ├── rate_limit.py
│   ├── security.py
│   └── main.py                   # CLI entry point (`teamflow` command)
├── tests/                        # unit, API, and PostgreSQL integration tests
├── Dockerfile
├── docker-compose.yml            # api + postgres + redis
├── alembic.ini
├── pyproject.toml
└── .env.example
```

## Quick start

### Whole stack with Docker

```bash
cp .env.example .env              # then set JWT_SECRET_KEY (see below)
docker compose up --build
```

The API starts at <http://localhost:8000> (docs at `/docs`). The container applies migrations on startup.

### Local development

Requires Python 3.10+ and Docker.

```bash
git clone https://github.com/parthkale275/TeamFlow.git && cd TeamFlow
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env              # set JWT_SECRET_KEY and passwords
docker compose up -d postgres redis
alembic upgrade head
uvicorn teamflow.api.main:app --reload
```

Generate a secret: `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Never commit `.env`.

The test database (`teamflow_test`) is created automatically the first time the Postgres volume is initialised. If your volume already existed, create it once:

```bash
docker compose exec postgres psql -U teamflow_user -d postgres -c "CREATE DATABASE teamflow_test;"
```

### Configuration

| Variable | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | yes | `postgresql+psycopg://user:pass@host:5432/db` |
| `JWT_SECRET_KEY` | yes | 32+ character signing key |
| `TEST_DATABASE_URL` | tests | Database name must end in `_test`; Postgres tests are skipped without it |
| `REDIS_URL` | no | Enables rate limiting; unset means rate limiting is off |
| `GEMINI_API_KEY` | no | Enables AI parsing; unset returns `503` on that endpoint |
| `GEMINI_MODEL` | no | Defaults to `gemini-3.5-flash-lite` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | Defaults to `30` |

## API overview

Full interactive documentation is at `/docs`. All task, workspace, and AI endpoints require `Authorization: Bearer <token>`.

| Area | Endpoints |
|---|---|
| Health | `GET /` · `GET /health/ready` (checks the database) |
| Auth | `POST /auth/register` · `POST /auth/login` · `GET /auth/me` |
| Tasks | `GET /tasks` (filters: `status`, `workspace_id`; paging: `limit`, `offset`) · `GET /tasks/{id}` · `POST /tasks` · `PATCH /tasks/{id}/title` · `PATCH /tasks/{id}/status` · `DELETE /tasks/{id}` |
| Workspaces | `POST /workspaces` · `GET /workspaces` · `GET/DELETE /workspaces/{id}` |
| Members | `POST/GET /workspaces/{id}/members` · `PATCH/DELETE /workspaces/{id}/members/{user_id}` |
| AI | `POST /workspaces/{id}/tasks/parse` |

Quick try:

```bash
B=http://localhost:8000
curl -X POST $B/auth/register -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"a-strong-password"}'
TOKEN=$(curl -s -X POST $B/auth/login -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"a-strong-password"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
curl -X POST $B/workspaces -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"name":"Engineering"}'
```

### Permissions

| Action | Owner | Admin | Member |
|---|---|---|---|
| View workspace, list members, create tasks | ✓ | ✓ | ✓ |
| Update status of a task assigned to you | ✓ | ✓ | ✓ |
| Rename or delete your own tasks | ✓ | ✓ | ✓ |
| Rename, delete, or update others' tasks | ✓ | ✓ | – |
| Add members | ✓ | ✓ | – |
| Remove members | ✓ | ordinary members only | leave yourself |
| Change roles, delete workspace | ✓ | – | – |

- Non-members receive `404`; members lacking permission receive `403`.
- A task's assignee must be a member of its workspace. Removing a member clears their assignments.
- The last owner cannot be removed or demoted.

### AI task parsing

`POST /workspaces/1/tasks/parse`

```json
{ "text": "Ask Riya to review the PR by Friday", "timezone": "Asia/Kolkata" }
```

Returns a draft (`title`, `description`, `assignee_id`, `due_date`, `warnings`). Text is limited to 500 characters; `timezone` is optional and used to resolve relative dates like "Friday". Provider failures return `503`, and the model call is bounded by a timeout and one retry.

> **Data privacy:** the live demo uses Google's free Gemini API tier. Under Google's terms for unpaid services, prompts and responses may be used to improve Google products and may be reviewed by humans. Do not enter passwords, confidential, or personal information. See [Google's Gemini API terms](https://ai.google.dev/gemini-api/terms).

### Rate limits

Fixed 60-second windows, backed by Redis. Exceeding a limit returns `429` with a `Retry-After` header.

| Endpoint | Limit |
|---|---|
| `POST /auth/login` | 10 per client IP |
| `POST /auth/register` | 5 per client IP |
| `POST /workspaces/{id}/tasks/parse` | 10 per user |

Behind Render, the client IP is read from Cloudflare's `CF-Connecting-IP` header. If you deploy somewhere without Cloudflare in front, change `_client_ip` in `rate_limit.py`, or the header could be spoofed.

## Database migrations

```bash
alembic upgrade head                                   # apply
alembic revision --autogenerate -m "describe change"   # create (review the file!)
alembic check                                          # models and migrations agree?
alembic downgrade -1                                   # roll back one step
```

## Testing and CI

```bash
pytest -q                                  # all tests
pytest --cov=teamflow --cov-report=term-missing
```

- PostgreSQL tests use the separate `teamflow_test` database, with each test rolled back in a transaction. Without `TEST_DATABASE_URL` they are skipped.
- Redis and the Gemini API are replaced with fakes, so no network or keys are needed.
- GitHub Actions runs `ruff`, the test suite with coverage, `alembic upgrade head`, `alembic check`, and a Docker build on every push.

## Deployment

The live demo runs as a Docker web service on **Render**, with **Neon** PostgreSQL and **Upstash** Redis, all on free tiers. The container runs `alembic upgrade head` and then starts uvicorn on `$PORT`. Secrets (`DATABASE_URL`, `JWT_SECRET_KEY`, `REDIS_URL`, `GEMINI_API_KEY`) are set as environment variables in the platform, not in the repository.

## Tech stack

Python 3.12 · FastAPI · Pydantic · SQLAlchemy 2 · Alembic · PostgreSQL 16 · Redis · PyJWT · pwdlib (Argon2) · Google Gemini API · pytest · Ruff · Docker · GitHub Actions

## Roadmap

- [x] CLI, REST API, layered architecture, PostgreSQL, Alembic migrations
- [x] JWT authentication, workspaces, memberships, role-based permissions
- [x] Docker, GitHub Actions CI, cloud deployment
- [x] Redis rate limiting
- [x] AI natural-language task parsing
- [ ] Comments and activity history
- [ ] Refresh tokens and per-account login throttling