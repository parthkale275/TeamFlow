
import pytest

from teamflow.exceptions import (
    EmailAlreadyRegistered,
    InvalidCredentials,
)
from teamflow.repositories.user_repository import UserRepository
from teamflow.services.auth_service import AuthService


def test_register_user(db_session):
    service = AuthService(UserRepository(db_session))

    user = service.register("PARTH@example.com", "password123")

    assert user.user_id is not None
    assert user.email == "parth@example.com"
    assert user.password_hash != "password123"


def test_register_duplicate_email(db_session):
    service = AuthService(UserRepository(db_session))

    service.register("parth@example.com", "password123")

    with pytest.raises(EmailAlreadyRegistered):
        service.register("PARTH@example.com", "anotherpassword")


def test_login_success(db_session):
    service = AuthService(UserRepository(db_session))

    service.register("parth@example.com", "password123")

    user = service.login("PARTH@example.com", "password123")

    assert user.email == "parth@example.com"


def test_login_wrong_password(db_session):
    service = AuthService(UserRepository(db_session))

    service.register("parth@example.com", "password123")

    with pytest.raises(InvalidCredentials):
        service.login("parth@example.com", "wrongpassword")


def test_login_unknown_email(db_session):
    service = AuthService(UserRepository(db_session))

    with pytest.raises(InvalidCredentials):
        service.login("unknown@example.com", "password123")
