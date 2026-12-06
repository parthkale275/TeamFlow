
from sqlalchemy.exc import IntegrityError

from teamflow.exceptions import (
    EmailAlreadyRegistered,
    InvalidCredentials,
)
from teamflow.models.user import User
from teamflow.repositories.user_repository import UserRepository
from teamflow.security import (
    DUMMY_PASSWORD_HASH,
    hash_password,
    verify_password,
)


class AuthService:

    def __init__(self, repository: UserRepository):
        self.repository = repository

    def register(self, email: str, password: str) -> User:
        email = email.strip().lower()

        password_hash = hash_password(password)

        user = User(
            user_id=None,
            email=email,
            password_hash=password_hash,
        )

        try:
            return self.repository.add(user)
        except IntegrityError as exc:
            raise EmailAlreadyRegistered(
                "An account with this email already exists"
            ) from exc

    def login(self, email: str, password: str) -> User:
        email = email.strip().lower()

        user = self.repository.get_by_email(email)

        if user is None:
            verify_password(password, DUMMY_PASSWORD_HASH)
            raise InvalidCredentials("Invalid email or password")

        if not verify_password(password, user.password_hash):
            raise InvalidCredentials("Invalid email or password")

        return user
