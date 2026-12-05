
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from teamflow.config.settings import settings


# Engine manages connections to PostgreSQL.
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)


# Factory that creates new database sessions.
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False,
)


# FastAPI dependency that provides a session.
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
