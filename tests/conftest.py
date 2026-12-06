import os

# Lets non-Postgres tests import the app without a .env (e.g. in CI).
# Never connects: the engine is lazy and these tests use fake repos.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://placeholder:placeholder@localhost:5432/placeholder",
)
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-not-for-production-use")
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from teamflow.api.main import app
from teamflow.config.settings import settings
from teamflow.db.models import Base
from teamflow.repositories.postgres_task_repository import PostgresTaskRepository
from teamflow.repositories.task_repository import TaskRepository
from teamflow.services.task_service import TaskService
from teamflow.db.session import get_db
from teamflow.models.user import User
from teamflow.api.dependencies import get_task_service, get_current_user


@pytest.fixture
def client(tmp_path):
    """API client using the JSON repository and an authenticated test user."""

    repository = TaskRepository(tmp_path / "tasks.json")
    service = TaskService(repository)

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

    # Safety checks: never run tests against the development database.
    if test_url == development_url:
        raise RuntimeError("Test database URL must differ from development URL")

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
def postgres_repository(db_session):
    return PostgresTaskRepository(db_session)



@pytest.fixture
def real_auth_postgres_client(db_session):
    """API client using PostgreSQL and real JWT authentication."""

    repository = PostgresTaskRepository(db_session)
    service = TaskService(repository)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_task_service] = lambda: service
    app.dependency_overrides[get_db] = override_get_db

    # Intentionally do NOT override get_current_user.
    # Authentication must happen through the actual JWT dependency.

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def postgres_client(db_session):
    """API client using PostgreSQL with a test user."""

    repository = PostgresTaskRepository(db_session)
    service = TaskService(repository)

    test_user = User(
        user_id=1,
        email="test@example.com",
        password_hash="not-used",
    )

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_task_service] = lambda: service
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: test_user

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()