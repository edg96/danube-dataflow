"""
Module responsible for setting up the PostgreSQL database connection using SQLAlchemy.

Functions:
- get_session: Provide a transactional database session with automatic rollback on exceptions and proper session closure.
- _make_engine: Create a SQLAlchemy Engine based on the application settings.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from app.config import settings


@contextmanager
def get_session() -> Iterator[Session]:
    """
    Provide a transactional database session.
    Rolls back automatically on any exception and always closes the session.

    Yields:
        A SQLAlchemy Session object for database operations.
    """

    session: Session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _make_engine() -> Engine:
    """
    Create a SQLAlchemy Engine based on the application settings.

    Returns:
        An instance of sqlalchemy.Engine configured for the application's database.
    """

    if settings.is_cloud:
        return create_engine(
            settings.database_url,
            poolclass=NullPool,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 10},
        )

    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_recycle=1800,
    )


engine = _make_engine()
SessionLocal = sessionmaker(bind=engine)
