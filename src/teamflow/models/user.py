
from datetime import datetime


class User:
    def __init__(
        self,
        user_id: int | None,
        email: str,
        password_hash: str,
        created_at: datetime | None = None,
    ):
        self.user_id = user_id
        self.email = email
        self.password_hash = password_hash
        self.created_at = created_at
