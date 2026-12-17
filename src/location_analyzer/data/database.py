"""
Database engine and session management.

Runtime is PostgreSQL only (schemas app + geo via DATABASE_URL).
Uses a single SQLAlchemy engine/pool shared by the API and geo resolvers.
Schema changes are Alembic-managed — create_all is DEV-only.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator, Optional

from psycopg2.extras import RealDictCursor
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session, DeclarativeBase

from location_analyzer.config import settings
from location_analyzer.logging_config import get_logger
from location_analyzer.exceptions import DatabaseConnectionError

logger = get_logger(__name__)

# Process-wide engine — set by create_db_engine / set_engine so resolvers share the pool.
_engine: Optional[Engine] = None


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


def set_engine(engine: Engine) -> None:
    """Register the shared engine used by sessions and geo resolvers."""
    global _engine
    _engine = engine


def normalize_database_url(url: str) -> str:
    """
    Force the psycopg2 dialect.

    Plain ``postgresql://`` defaults to psycopg v3 on SQLAlchemy 2.1+, but this
    codebase (and the API image) ships ``psycopg2-binary``.
    """
    if url.startswith("postgresql+psycopg2://") or url.startswith("postgresql+psycopg://"):
        return url
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    return url


def get_engine() -> Engine:
    """
    Return the shared SQLAlchemy engine.

    Creates one from settings if lifespan has not attached one yet
    (e.g. scripts / resolvers used outside the API).
    """
    global _engine
    if _engine is None:
        return create_db_engine()
    return _engine


def create_db_engine(database_url: str | None = None) -> Engine:
    """
    Create a SQLAlchemy engine for PostgreSQL and register it as the shared pool.

    Args:
        database_url: Override the URL from settings. Useful for testing.

    Returns:
        SQLAlchemy Engine instance
    """
    url = normalize_database_url(database_url or settings.database.url)
    if url.startswith("sqlite"):
        raise DatabaseConnectionError(
            message=(
                "SQLite is not supported at runtime. "
                "Set DATABASE_URL to PostgreSQL (schemas app + geo)."
            ),
            details={"url": url},
        )

    # Avoid logging credentials; show host/db only.
    safe_url = url.split("@")[-1] if "@" in url else url
    logger.info("Creating database engine — PostgreSQL (%s)", safe_url)

    try:
        engine = create_engine(
            url,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            echo=False,
            connect_args={"options": "-csearch_path=app,geo,public"},
        )

        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Database connection verified successfully")

        set_engine(engine)
        return engine

    except DatabaseConnectionError:
        raise
    except Exception as e:
        raise DatabaseConnectionError(
            message=f"Failed to connect to database: {e}",
            details={"url": safe_url},
        ) from e


def create_session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    """
    Create a session factory bound to the given engine.

    Args:
        engine: SQLAlchemy engine. If None, uses the shared engine.

    Returns:
        Configured sessionmaker
    """
    if engine is None:
        engine = get_engine()
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_raw_connection():
    """
    Checkout a DBAPI connection from the shared SQLAlchemy pool.

    Cursor factory defaults to RealDictCursor so resolvers keep dict-like rows.
    Caller MUST close() the connection to return it to the pool.
    """
    engine = get_engine()
    conn = engine.raw_connection()
    try:
        conn.autocommit = True
    except Exception:
        pass

    _orig_cursor = conn.cursor

    def _cursor(*args, **kwargs):
        kwargs.setdefault("cursor_factory", RealDictCursor)
        return _orig_cursor(*args, **kwargs)

    conn.cursor = _cursor  # type: ignore[method-assign]
    return conn


@contextmanager
def raw_connection() -> Generator:
    """Context manager that returns a pooled raw connection with RealDict rows."""
    conn = get_raw_connection()
    try:
        yield conn
    finally:
        conn.close()


def init_db(engine: Engine | None = None, *, force_create: bool = False) -> None:
    """
    Optionally create ORM tables via metadata.create_all.

    Production schemas are managed by Alembic. create_all runs only when
    ``force_create=True`` or ``DATABASE_DEV_CREATE_ALL=true``.
    """
    if engine is None:
        engine = get_engine()

    if not force_create and not settings.database.dev_create_all:
        logger.info(
            "Skipping Base.metadata.create_all "
            "(Alembic-managed schema; set DATABASE_DEV_CREATE_ALL=true for local bootstrap)"
        )
        return

    import location_analyzer.data.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.warning(
        "Database tables created via create_all (DEV only — prefer Alembic in production)"
    )
