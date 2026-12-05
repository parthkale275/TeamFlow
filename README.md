
# TeamFlow

A team-based task management backend built with Python, FastAPI, and PostgreSQL. It started as a command-line application and is evolving into a production-style backend with modular architecture, database persistence, and automated testing.

## Features

- Create, view, update, and delete tasks
- Task statuses: `pending`, `in_progress`, `completed`
- REST API built with FastAPI
- Interactive command-line interface
- PostgreSQL persistence using SQLAlchemy
- Database schema management with Alembic migrations
- JSON file storage as an alternative repository implementation
- Repository pattern for interchangeable storage backends
- Pydantic request and response validation
- Centralized exception handling
- Automated tests using pytest
- Separate PostgreSQL test database for integration tests
- Docker Compose for local PostgreSQL setup

## Architecture

```text
                  CLI
                   |
                   v
API ----------> Service
                   |
                   v
          Repository Protocol
              /        \
             /          \
     JSON Repository   PostgreSQL Repository
                            |
                            v
                       SQLAlchemy
                            |
                            v
                        PostgreSQL
```

### Project structure

```text
TeamFlow/
├── src/teamflow/
│   ├── api/
│   │   ├── routes/
│   │   ├── schemas/
│   │   ├── dependencies.py
│   │   └── main.py
│   ├── cli/
│   ├── config/
│   │   └── settings.py
│   ├── db/
│   │   ├── models.py
│   │   └── session.py
│   ├── models/
│   ├── repositories/
│   │   ├── base.py
│   │   ├── task_repository.py
│   │   └── postgres_task_repository.py
│   ├── services/
│   └── exceptions.py
├── migrations/
│   └── versions/
├── tests/
├── data/
├── docker-compose.yml
├── alembic.ini
├── pyproject.toml
└── README.md
```

### Architecture components

- **Models:** Domain entities such as `Task` and `TaskStatus`, with validation.
- **Repositories:** Persistence implementations following a common repository protocol.
- **Services:** Business logic independent of the storage implementation.
- **API:** FastAPI routes, Pydantic schemas, and dependency injection.
- **Database:** SQLAlchemy ORM models, sessions, and PostgreSQL connectivity.
- **Migrations:** Alembic-managed database schema changes.
- **CLI:** Command-line interface for task management.

## Getting started

### Requirements

- Python 3.10+
- Docker and Docker Compose
- PostgreSQL 16 (provided through Docker Compose)

### 1. Clone the repository

```bash
git clone https://github.com/parthkale275/TeamFlow.git
cd TeamFlow
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -e ".[dev]"
```

### 4. Configure environment variables

Create a local `.env` file:

```bash
cp .env.example .env
```

Configure the database credentials and connection URLs:

```env
POSTGRES_DB=teamflow
POSTGRES_USER=teamflow_user
POSTGRES_PASSWORD=your_password

DATABASE_URL=postgresql+psycopg://teamflow_user:your_password@localhost:5432/teamflow

TEST_DATABASE_URL=postgresql+psycopg://teamflow_user:your_password@localhost:5432/teamflow_test
```

Use your own local password. Ensure the password in both connection URLs matches POSTGRES_PASSWORD.

Never commit `.env` or actual credentials.

### 5. Start PostgreSQL

Start the PostgreSQL container:

```bash
docker compose up -d
```

Check that the database is healthy:

```bash
docker compose ps
```

PostgreSQL is accessible locally at localhost:5432.


### 6. Initialize the test database

The project includes docker/init-test-db.sql, which automatically creates the dedicated teamflow_test database when PostgreSQL initializes a new Docker data volume.

For an existing Docker volume, the initialization script does not run again. If the test database does not already exist, create it manually once:

```bash
docker compose exec postgres psql -U teamflow_user -d postgres \
  -c "CREATE DATABASE teamflow_test OWNER teamflow_user;"
```

If teamflow_test already exists, skip this step.


### 7. Apply database migrations

Apply the migrations to the development database:

```bash
alembic upgrade head
```

Check the current migration:

```bash
alembic current
```

Verify that the database schema matches the SQLAlchemy models:

```bash
alembic check
```


## Running the application

### Run the API

```bash
uvicorn teamflow.api.main:app --reload
```

Open the interactive API documentation:

http://127.0.0.1:8000/docs

### Run the CLI

```bash
teamflow
```

The CLI uses the JSON repository, while the FastAPI application currently uses PostgreSQL.

## Database management

TeamFlow uses SQLAlchemy for database operations and Alembic for schema migrations.

### Create a migration

After modifying the SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe your changes"
```

Review the generated migration before applying it.

### Apply migrations

```bash
alembic upgrade head
```

### Roll back one migration

```bash
alembic downgrade -1
```

### Check migration status

```bash
alembic current
alembic history
alembic check
```

## Running tests

Run the complete test suite:

```bash
pytest -v
```

The test suite covers:

- CLI functionality
- Service-layer business logic
- JSON repository operations
- FastAPI endpoints and validation
- PostgreSQL repository CRUD operations
- FastAPI integration with PostgreSQL

PostgreSQL integration tests use a separate `teamflow_test` database. Each test runs inside an isolated transaction that is rolled back afterward.

## API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| GET | `/tasks` | List all tasks |
| GET | `/tasks/{id}` | Get one task |
| POST | `/tasks` | Create a task |
| PATCH | `/tasks/{id}/title` | Update the title |
| PATCH | `/tasks/{id}/status` | Update the status |
| DELETE | `/tasks/{id}` | Delete a task |

## Roadmap

- [x] CLI with JSON persistence
- [x] REST API with FastAPI
- [x] Repository pattern and service layer
- [x] PostgreSQL integration with SQLAlchemy
- [x] Database migrations with Alembic
- [x] Separate PostgreSQL integration testing
- [ ] Authentication (JWT, password hashing)
- [ ] Workspaces, memberships, assignment, comments, and permissions
- [ ] Redis caching and rate limiting
- [ ] Dockerized application and CI/CD with GitHub Actions
- [ ] Cloud deployment
- [ ] AI feature (natural-language task creation)

## Tech stack

- **Language:** Python
- **API:** FastAPI
- **Validation:** Pydantic
- **Database:** PostgreSQL
- **ORM:** SQLAlchemy
- **Migrations:** Alembic
- **Testing:** pytest
- **Infrastructure:** Docker Compose
