"""
Shared pytest fixtures and markers helpers.

Postgres-only runtime: integration/e2e DB tests skip when DATABASE_URL is sqlite
or unset/non-postgres.
"""

from __future__ import annotations

import os
import sys

import pytest

# Append the project `src/` directory so pytest can find the package without install.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))


def _database_url() -> str:
    try:
        from location_analyzer.config import settings

        return (settings.database.url or "").strip()
    except Exception:
        return (os.environ.get("DATABASE_URL") or "").strip()


def is_postgres_url(url: str | None) -> bool:
    if not url:
        return False
    return url.startswith("postgresql://") or url.startswith("postgresql+")


@pytest.fixture
def require_postgres():
    """Skip the calling test unless DATABASE_URL points at PostgreSQL."""
    url = _database_url()
    if not is_postgres_url(url):
        pytest.skip("DATABASE_URL must be PostgreSQL (sqlite / missing URL not supported)")
    return url


def pytest_configure(config):
    # Markers are declared in pyproject.toml; keep a no-op hook for older pytest.
    pass
