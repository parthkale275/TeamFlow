
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from teamflow.db.models import UserRow
from teamflow.exceptions import StorageError
from teamflow.models.user import User


class UserRepository:

    def __init__(self, db: Session):
        self.db = db

    def add(self, user: User) -> User:
        try:
            user_row = UserRow(
                email=user.email,
                password_hash=user.password_hash,
            )

            self.db.add(user_row)
            self.db.commit()
            self.db.refresh(user_row)

            return User(
                user_id=user_row.user_id,
                email=user_row.email,
                password_hash=user_row.password_hash,
                created_at=user_row.created_at,
            )

        except IntegrityError:
            self.db.rollback()
            raise

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to save user") from exc

    def get_by_email(self, email: str) -> User | None:
        try:
            statement = select(UserRow).where(
                UserRow.email == email
            )

            user_row = self.db.scalar(statement)

            if user_row is None:
                return None

            return User(
                user_id=user_row.user_id,
                email=user_row.email,
                password_hash=user_row.password_hash,
                created_at=user_row.created_at,
            )

        except SQLAlchemyError as exc:
            raise StorageError("Unable to retrieve user") from exc

    def get_by_id(self, user_id: int) -> User | None:
        try:
            user_row = self.db.get(UserRow, user_id)

            if user_row is None:
                return None

            return User(
                user_id=user_row.user_id,
                email=user_row.email,
                password_hash=user_row.password_hash,
                created_at=user_row.created_at,
            )

        except SQLAlchemyError as exc:
            raise StorageError("Unable to retrieve user") from exc
