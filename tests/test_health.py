from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from teamflow.api.main import app
from teamflow.db.session import get_db


class FakeDatabase:
    def execute(self, statement):
        assert str(statement) == "SELECT 1"


def test_readiness_returns_ready_when_database_is_available():
    def override_get_db():
        yield FakeDatabase()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.get("/health/ready")

        assert response.status_code == 200
        assert response.json() == {
            "status": "ready",
            "database": "connected",
        }
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_readiness_returns_503_when_database_is_unavailable():
    class BrokenDatabase:
        def execute(self, statement):
            raise SQLAlchemyError("Database connection failed")

    def override_get_db():
        yield BrokenDatabase()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            response = client.get("/health/ready")

        assert response.status_code == 503
        assert response.json()["detail"] == "Database unavailable"
    finally:
        app.dependency_overrides.pop(get_db, None)