# TeamFlow

A collaborative task management backend built with **Python, FastAPI, and PostgreSQL**. TeamFlow supports authenticated users, shared workspaces, role-based membership management, task assignment, and workspace-scoped task access.

The project follows a layered architecture with separate API, service, domain, and repository layers. It also supports JSON-based persistence for its CLI and PostgreSQL persistence for the REST API.

## Features

### Task Management
- Create, view, update, and delete tasks
- Task statuses: `pending`, `in_progress`, `completed`
- Assign tasks to workspace members
- Filter tasks by status and workspace
- Paginated task listing
- Workspace-scoped task visibility
- Optional due dates for tasks

### Workspaces and Collaboration
- Create and manage workspaces
- Workspace creators automatically become owners
- Add existing registered users by email
- Membership roles: `owner`, `admin`, and `member`
- Role-based authorization for workspace operations
- Prevent removal or demotion of the last owner
- Restrict task assignment to workspace members
- Prevent users from accessing workspaces they do not belong to

### Authentication and Security
- User registration and login
- Argon2 password hashing
- JWT-based authentication
- Protected task and workspace endpoints
- Authenticated user identity assigned automatically during task creation
- Centralized exception handling


### Engineering
- Layered architecture and repository pattern
- PostgreSQL persistence using SQLAlchemy
- Alembic database migrations
- JSON repository for CLI usage
- Pydantic request and response validation
- Automated tests using pytest
- Separate PostgreSQL test database
- Docker Compose for local PostgreSQL setup

## Architecture

```text
                   Client
                 /       \
                /         \
               CLI        FastAPI
                |            |
                |            v
                |        API Routes
                |            |
                |            v
                |         Services
                |            |
                |            v
                |    Repository Protocol
                |        /        \
                |       /          \
                v      v            v
              JSON Repository   PostgreSQL Repository
                                     |
                                     v
                                 SQLAlchemy
                                     |
                                     v
                                  PostgreSQL
```

Authentication is handled through FastAPI dependencies. Protected routes validate JWTs and resolve the current user before executing application operations.

### Project Structure

```text
TeamFlow/
├── src/teamflow/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── auth.py
│   │   │   ├── tasks.py
│   │   │   └── workspaces.py
│   │   ├── schemas/
│   │   │   ├── auth.py
│   │   │   ├── task.py
│   │   │   └── workspace.py
│   │   ├── dependencies.py
│   │   └── main.py
│   ├── cli/
│   ├── config/
│   ├── db/
│   │   ├── models.py
│   │   └── session.py
│   ├── models/
│   ├── repositories/
│   │   ├── base.py
│   │   ├── task_repository.py
│   │   ├── postgres_task_repository.py
│   │   ├── user_repository.py
│   │   └── workspace_repository.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── task_service.py
│   │   └── workspace_service.py
│   ├── security.py
│   ├── exceptions.py
│   └── main.py
├── migrations/
│   └── versions/
├── tests/
├── docker/
│   └── init-test-db.sql
├── data/
├── docker-compose.yml
├── alembic.ini
├── pyproject.toml
└── README.md
```

### Architectural Responsibilities

- **Models:** Domain entities such as tasks, users, workspaces, and memberships.
- **Repositories:** Persistence operations, separated from business logic.
- **Services:** Business rules, validation, and authorization.
- **API:** FastAPI routes, dependency injection, and Pydantic schemas.
- **Database:** SQLAlchemy ORM models and database sessions.
- **Migrations:** Alembic-managed database schema changes.
- **Security:** Password hashing, JWT creation, and token validation.
- **CLI:** Command-line task management using JSON persistence.

## Getting Started

### Requirements

- Python 3.10+
- Docker and Docker Compose
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/parthkale275/TeamFlow.git
cd TeamFlow
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -e ".[dev]"
```

### 4. Configure Environment Variables

Create your local environment file:

```bash
cp .env.example .env
```

Configure the database credentials and application settings:

```env
POSTGRES_DB=teamflow
POSTGRES_USER=teamflow_user
POSTGRES_PASSWORD=your_local_password

DATABASE_URL=postgresql+psycopg://teamflow_user:your_local_password@localhost:5432/teamflow

TEST_DATABASE_URL=postgresql+psycopg://teamflow_user:your_local_password@localhost:5432/teamflow_test

JWT_SECRET_KEY=change_me_to_a_long_random_string_32chars_min
REDIS_URL=redis://localhost:6379/0
```

Generate a secure JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Use the same database password in both connection URLs as the `POSTGRES_PASSWORD` value.

Never commit `.env` or real credentials.

### 5. Start PostgreSQL

```bash
docker compose up -d
```

Check the container:

```bash
docker compose ps
```

The database is exposed locally on `localhost:5432`.

### 6. Create the Test Database

The Docker initialization script creates the dedicated `teamflow_test` database when PostgreSQL initializes a new data volume.

For an existing volume, the initialization script does not run again. If the test database is missing, create it manually:

```bash
docker compose exec postgres psql -U teamflow_user -d postgres \
  -c "CREATE DATABASE teamflow_test OWNER teamflow_user;"
```

Skip this step if the test database already exists.

### 7. Apply Database Migrations

```bash
alembic upgrade head
```

Verify the current migration:

```bash
alembic current
```

Check that the database schema matches the SQLAlchemy models:

```bash
alembic check
```

## Running the Application

### Start the REST API

```bash
uvicorn teamflow.api.main:app --reload
```

The API is available at:

`http://127.0.0.1:8000`

Interactive Swagger documentation:

`http://127.0.0.1:8000/docs`

### Run the CLI

```bash
teamflow
```

The CLI uses JSON persistence, while the FastAPI application uses PostgreSQL.

## Authentication

TeamFlow uses JWT-based authentication.

### Register

`POST /auth/register`

```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

### Login

`POST /auth/login`

```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

A successful login returns:

```json
{
  "access_token": "<jwt-token>",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Get the Authenticated User

`GET /auth/me`

Include the access token:

```http
Authorization: Bearer <jwt-token>
```

All task and workspace endpoints require authentication.

Passwords are hashed using Argon2. JWT signatures and expiration are validated on protected requests.

### Rate Limiting

Authentication and AI parsing endpoints use Redis-backed, IP-based rate limiting with fixed 60-second windows:

| Endpoint | Limit |
|---|---|
| `POST /auth/login` | 10 requests per IP |
| `POST /auth/register` | 5 requests per IP |
| `POST /workspaces/{workspace_id}/tasks/parse` | 10 requests per IP |

Requests exceeding these limits receive `429 Too Many Requests` with a `Retry-After` header.

Rate limiting fails open if Redis is unavailable, allowing requests to continue rather than making Redis availability a requirement for API availability.

## API Reference

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register` | Register a user |
| `POST` | `/auth/login` | Login and obtain a JWT |
| `GET` | `/auth/me` | Get the authenticated user |

### Tasks

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/tasks` | List accessible tasks |
| `GET` | `/tasks/{task_id}` | Get a task |
| `POST` | `/tasks` | Create a task |
| `PATCH` | `/tasks/{task_id}/title` | Update task title |
| `PATCH` | `/tasks/{task_id}/status` | Update task status |
| `DELETE` | `/tasks/{task_id}` | Delete a task |

Example task creation:

`POST /tasks`

```json
{
  "title": "Implement authentication",
  "description": "Add JWT-based authentication",
  "workspace_id": 1,
  "assignee_id": 2
}
```

`assignee_id` is optional. If provided, the assignee must belong to the same workspace.

The task creator is derived from the authenticated user, not supplied by the client.

Task listing supports query parameters:

```http
GET /tasks?workspace_id=1&status=pending&limit=20&offset=0
```

- `workspace_id`: Optional workspace filter
- `status`: Optional task status filter
- `limit`: Number of results, from 1 to 100 (default 100)
- `offset`: Number of results to skip (default 0)

### AI Task Parsing

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/workspaces/{workspace_id}/tasks/parse` | Parse natural language into a task draft |

Example request:

`POST /workspaces/1/tasks/parse`

```json
{
  "text": "Ask Riya to review the PR by Friday"
}
```

The endpoint returns a structured draft containing:

- `title`: Extracted task title
- `description`: Extracted task description
- `assignee_id`: Resolved workspace member ID, if available
- `due_date`: Parsed due date, if available
- `warnings`: Information about ambiguous or unresolved fields

The endpoint does not create a task. The client must obtain user confirmation
and then submit the draft through `POST /tasks`.

AI parsing requires `GEMINI_API_KEY` to be configured. If it is unavailable,
the endpoint returns `503 Service Unavailable`.

#### AI Provider and Data Privacy

TeamFlow's live AI task parsing integration uses Google's Gemini API
with its free usage tier.

Under Google's terms for unpaid Gemini API services, prompts and responses
may be used to improve Google products and may be reviewed by human reviewers.

Do not submit passwords, confidential business information, personal data,
or other sensitive information through the AI task parsing feature.

See [Google's Gemini API Additional Terms](https://ai.google.dev/gemini-api/terms).

### Workspaces

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/workspaces` | Create a workspace |
| `GET` | `/workspaces` | List the user's workspaces |
| `GET` | `/workspaces/{workspace_id}` | Get a workspace |
| `DELETE` | `/workspaces/{workspace_id}` | Delete a workspace |
| `POST` | `/workspaces/{workspace_id}/members` | Add an existing user |
| `GET` | `/workspaces/{workspace_id}/members` | List workspace members |
| `PATCH` | `/workspaces/{workspace_id}/members/{user_id}` | Update a member's role |
| `DELETE` | `/workspaces/{workspace_id}/members/{user_id}` | Remove a member |

Create a workspace:

`POST /workspaces`

```json
{
  "name": "Engineering"
}
```

Add a member:

`POST /workspaces/1/members`

```json
{
  "email": "member@example.com",
  "role": "member"
}
```

Available roles:

- `owner`
- `admin`
- `member`

Update a member's role:

`PATCH /workspaces/1/members/2`

```json
{
  "role": "admin"
}
```

### Authorization Rules

| Operation | Owner | Admin | Member |
|---|---|---|---|
| View workspace | Yes | Yes | Yes |
| List workspace members | Yes | Yes | Yes |
| Create tasks | Yes | Yes | Yes |
| Update own tasks | Yes | Yes | Yes |
| Update another member's tasks | Yes | Yes | No |
| Delete another member's tasks | Yes | Yes | No |
| Add members | Yes | Yes | No |
| Remove members | Yes | Yes, with restrictions | No |
| Change member roles | Yes | No | No |
| Delete workspace | Yes | No | No |

Additional authorization behavior:

- Users cannot access workspaces they do not belong to.
- Non-member workspace and task access returns `404`.
- Unauthorized operations within a workspace return `403`.
- Admins cannot assign the owner role or manage other admins.
- The last workspace owner cannot be removed or demoted.
- Only existing registered users can be added.

## Database Management

SQLAlchemy manages database persistence, while Alembic manages schema migrations.

Generate a migration after changing database models:

```bash
alembic revision --autogenerate -m "describe your changes"
```

Review the generated migration before applying it.

Apply migrations:

```bash
alembic upgrade head
```

Inspect migration status:

```bash
alembic current
alembic history
alembic check
```

Roll back one migration when appropriate:

```bash
alembic downgrade -1
```

Always review downgrade operations before running them, especially against databases containing data.

## Running Tests

Run the complete suite:

```bash
pytest -v
```

Run quietly:

```bash
pytest -q
```

Run with coverage:

```bash
pytest --cov=teamflow --cov-report=term-missing -q
```

The test suite covers:

- CLI functionality
- Domain and service-layer behavior
- JSON repository operations
- PostgreSQL repository operations
- FastAPI endpoints and validation
- User registration and authentication
- JWT validation and authentication failures
- Workspace creation and membership management
- Role-based authorization
- Task and workspace access isolation
- PostgreSQL integration

PostgreSQL integration tests use a separate `teamflow_test` database. Each test runs inside a transaction that is rolled back afterward.

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python |
| API framework | FastAPI |
| Validation | Pydantic |
| Authentication | PyJWT |
| Password hashing | Argon2 via pwdlib |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Testing | pytest, HTTPX |
| Infrastructure | Docker Compose |
| Rate limiting | Redis |

## Roadmap

- [x] CLI with JSON persistence
- [x] REST API with FastAPI
- [x] Layered architecture and repository pattern
- [x] PostgreSQL integration
- [x] Alembic migrations
- [x] JWT authentication and password hashing
- [x] Workspaces and memberships
- [x] Role-based workspace permissions
- [x] Workspace-scoped task access
- [x] Task assignment and membership validation
- [x] Dockerized API application
- [x] GitHub Actions CI pipeline
- [x] Redis-backed authentication rate limiting
- [ ] Cloud deployment
- [ ] Comments and activity history
- [x] AI-powered natural-language task parsing

---

**TeamFlow** — a hands-on backend engineering project focused on API design, layered architecture, authentication, database transactions, and authorization.