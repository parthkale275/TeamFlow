# TeamFlow

A team-based task management backend built with Python and FastAPI. It started as a command-line app and is being developed step by step into a production-style backend.

## Features (current)

- Create, view, update, and delete tasks
- Task statuses: `pending`, `in_progress`, `completed`
- REST API built with FastAPI (auto-generated docs at `/docs`)
- Interactive command-line interface
- JSON file storage (PostgreSQL coming next)
- Automated tests with pytest

## Architecture

```
CLI / API  ->  Service  ->  Repository (interface)  ->  Storage
                 |
               Models
```

- **Models** - `Task` and `TaskStatus`, with validation
- **Repositories** - persistence behind an interface, so storage can be swapped
- **Services** - business logic, raises custom exceptions
- **API** - FastAPI routes and Pydantic schemas
- **CLI** - terminal interface

## Getting started

Requires Python 3.10+.

```bash
git clone https://github.com/parthkale275/TeamFlow.git
cd TeamFlow
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

### Run the API

```bash
uvicorn teamflow.api.main:app --reload
```

Then open http://127.0.0.1:8000/docs for the interactive API docs.

### Run the CLI

```bash
teamflow
```

### Run the tests

```bash
pytest
```

By default, data is stored in `data/tasks.json`. Set the `TEAMFLOW_DATA_FILE` environment variable to use a different file.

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
- [ ] PostgreSQL with SQLAlchemy and Alembic
- [ ] Authentication (JWT, password hashing)
- [ ] Workspaces, memberships, assignment, comments, permissions
- [ ] Redis caching and rate limiting
- [ ] Docker and CI/CD with GitHub Actions
- [ ] Cloud deployment
- [ ] AI feature (natural-language task creation)