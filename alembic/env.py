"""Alembic environment — uses Location Analyzer SQLAlchemy models + DATABASE_URL."""

from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

# Ensure `src/` is on the path when running `alembic` from repo root
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from location_analyzer.config import settings  # noqa: E402
from location_analyzer.data.database import Base, normalize_database_url  # noqa: E402
import location_analyzer.data.models  # noqa: E402, F401  — register ORM tables

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Prefer runtime DATABASE_URL from .env / environment over alembic.ini placeholder.
# Force psycopg2 dialect (SQLAlchemy 2.1+ maps plain postgresql:// to psycopg v3).
config.set_main_option("sqlalchemy.url", normalize_database_url(settings.database.url))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
