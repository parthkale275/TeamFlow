
import pytest
from sqlalchemy.exc import IntegrityError

from teamflow.models.user import User
from teamflow.repositories.user_repository import UserRepository


def test_add_user(db_session):
    repository = UserRepository(db_session)

    user = User(
        user_id=None,
        email="parth@example.com",
        password_hash="test_hash",
    )

    saved_user = repository.add(user)

    assert saved_user.user_id is not None
    assert saved_user.email == "parth@example.com"
    assert saved_user.password_hash == "test_hash"
    assert saved_user.created_at is not None


def test_get_user_by_email(db_session):
    repository = UserRepository(db_session)

    user = User(
        user_id=None,
        email="parth@example.com",
        password_hash="test_hash",
    )

    saved_user = repository.add(user)

    found_user = repository.get_by_email("parth@example.com")

    assert found_user is not None
    assert found_user.user_id == saved_user.user_id


def test_get_user_by_email_not_found(db_session):
    repository = UserRepository(db_session)

    assert repository.get_by_email("missing@example.com") is None


def test_get_user_by_id(db_session):
    repository = UserRepository(db_session)

    user = User(
        user_id=None,
        email="parth@example.com",
        password_hash="test_hash",
    )

    saved_user = repository.add(user)

    found_user = repository.get_by_id(saved_user.user_id)

    assert found_user is not None
    assert found_user.email == "parth@example.com"


def test_get_user_by_id_not_found(db_session):
    repository = UserRepository(db_session)

    assert repository.get_by_id(999999) is None


def test_duplicate_email_rejected(db_session):
    repository = UserRepository(db_session)

    user = User(
        user_id=None,
        email="parth@example.com",
        password_hash="test_hash",
    )

    repository.add(user)

    duplicate = User(
        user_id=None,
        email="parth@example.com",
        password_hash="another_hash",
    )

    with pytest.raises(IntegrityError):
        repository.add(duplicate)
