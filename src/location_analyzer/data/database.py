"""
Database engine and session management.

Runtime is PostgreSQL only (schemas app + geo via DATABASE_URL).
Uses SQLAlchemy with connection pooling and health checks.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session, DeclarativeBase

from location_analyzer.config import settings
from location_analyzer.logging_config import get_logger
from location_analyzer.exceptions import DatabaseConnectionError

logger = get_logger(__name__)


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


def create_db_engine(database_url: str | None = None):
    """
    Create a SQLAlchemy engine for PostgreSQL.

    Args:
        database_url: Override the URL from settings. Useful for testing.

    Returns:
        SQLAlchemy Engine instance
    """
    url = database_url or settings.database.url
    if url.startswith("sqlite"):
        raise DatabaseConnectionError(
            message=(
                "SQLite is not supported at runtime. "
                "Set DATABASE_URL to PostgreSQL (schemas app + geo)."
            ),
            details={"url": url},
        )

    logger.info("Creating database engine — PostgreSQL")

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

        return engine

    except DatabaseConnectionError:
        raise
    except Exception as e:
        raise DatabaseConnectionError(
            message=f"Failed to connect to database: {e}",
            details={"url": url.split("@")[-1] if "@" in url else url},
        ) from e


def create_session_factory(engine=None) -> sessionmaker[Session]:
    """
    Create a session factory bound to the given engine.

    Args:
        engine: SQLAlchemy engine. If None, creates one from settings.

    Returns:
        Configured sessionmaker
    """
    if engine is None:
        engine = create_db_engine()
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db(engine=None) -> None:
    """
    Initialize the database — create all tables.

    Args:
        engine: SQLAlchemy engine. If None, creates one from settings.
    """
    if engine is None:
        engine = create_db_engine()

    # Import all models so they register with Base.metadata
    import location_analyzer.data.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
