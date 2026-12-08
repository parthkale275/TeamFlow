
import os

# Lets non-Postgres tests import the app without a .env (e.g. in CI).
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://placeholder:placeholder@localhost:5432/placeholder",
)
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-only-secret-key-not-for-production-use",
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from teamflow.api.dependencies import get_current_user, get_task_service
from teamflow.api.main import app
from teamflow.config.settings import settings
from teamflow.db.models import Base, UserRow
from teamflow.db.session import get_db
from teamflow.models.user import User
from teamflow.models.workspace import Workspace
from teamflow.repositories.postgres_task_repository import (
    PostgresTaskRepository,
)
from teamflow.repositories.task_repository import TaskRepository
from teamflow.repositories.workspace_repository import (
    WorkspaceRepository,
)
from teamflow.services.task_service import TaskService


@pytest.fixture(autouse=True)
def disable_rate_limiting(monkeypatch):
    from teamflow import rate_limit

    monkeypatch.setattr(rate_limit.settings, "REDIS_URL", None)
    monkeypatch.setattr(rate_limit, "_client", None)

@pytest.fixture
def client(tmp_path):
    """API client using the JSON repository and an authenticated test user."""

    repository = TaskRepository(tmp_path / "tasks.json")
    service = TaskService(repository, allow_legacy_access=True)

    test_user = User(
        user_id=1,
        email="test@example.com",
        password_hash="not-used",
    )

    app.dependency_overrides[get_task_service] = lambda: service
    app.dependency_overrides[get_current_user] = lambda: test_user

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def test_engine():
    """Engine connected exclusively to the dedicated test database."""

    if not settings.TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL not set; skipping PostgreSQL tests")

    test_url = make_url(settings.TEST_DATABASE_URL)
    development_url = make_url(settings.DATABASE_URL)

    if test_url == development_url:
        raise RuntimeError(
            "Test database URL must differ from development URL"
        )

    if not test_url.database or not test_url.database.endswith("_test"):
        raise RuntimeError("Test database name must end with '_test'")

    engine = create_engine(
        settings.TEST_DATABASE_URL,
        pool_pre_ping=True,
    )

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):
    """Give each test a transaction that is rolled back afterward."""

    connection = test_engine.connect()
    outer_transaction = connection.begin()

    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        expire_on_commit=False,
    )

    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def postgres_task_context(db_session):
    """
    Create a real user and workspace for direct PostgreSQL repository tests.
    """

    user = UserRow(
        email="repository-owner@example.com",
        password_hash="test-hash",
    )
    db_session.add(user)
    db_session.flush()

    workspace_repository = WorkspaceRepository(db_session)

    workspace = workspace_repository.create(
        Workspace(
            workspace_id=None,
            name="Repository Test Workspace",
            created_by=user.user_id,
        ),
        owner_id=user.user_id,
    )

    return {
        "repository": PostgresTaskRepository(db_session),
        "user_id": user.user_id,
        "workspace_id": workspace.workspace_id,
    }


@pytest.fixture
def postgres_repository(postgres_task_context):
    return postgres_task_context["repository"]


@pytest.fixture
def real_auth_postgres_client(db_session):
    """API client using PostgreSQL and real JWT authentication."""

    repository = PostgresTaskRepository(db_session)
    workspace_repository = WorkspaceRepository(db_session)
    service = TaskService(repository, workspace_repository)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_task_service] = lambda: service
    app.dependency_overrides[get_db] = override_get_db

    # Do not override get_current_user.
    # Authentication must happen through the actual JWT dependency.

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def postgres_client(db_session):
    """API client using PostgreSQL with a real test user and two workspaces."""

    user_row = UserRow(
        email="api-test-owner@example.com",
        password_hash="test-hash",
    )
    db_session.add(user_row)
    db_session.flush()

    test_user = User(
        user_id=user_row.user_id,
        email=user_row.email,
        password_hash=user_row.password_hash,
    )

    workspace_repository = WorkspaceRepository(db_session)

    workspace_one = workspace_repository.create(
        Workspace(
            workspace_id=None,
            name="API Test Workspace One",
            created_by=user_row.user_id,
        ),
        owner_id=user_row.user_id,
    )

    workspace_two = workspace_repository.create(
        Workspace(
            workspace_id=None,
            name="API Test Workspace Two",
            created_by=user_row.user_id,
        ),
        owner_id=user_row.user_id,
    )

    repository = PostgresTaskRepository(db_session)
    service = TaskService(repository, workspace_repository)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_task_service] = lambda: service
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: test_user

    try:
        with TestClient(app) as test_client:
            # Expose generated IDs on the client used by the tests.
            test_client.workspace_one_id = workspace_one.workspace_id
            test_client.workspace_two_id = workspace_two.workspace_id

            yield test_client
    finally:
        app.dependency_overrides.clear()
