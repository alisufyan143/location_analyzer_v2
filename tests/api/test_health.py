"""
API health-check contract tests.

Does not require live scrapers or real model weights when lifespan fails gracefully.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

pytestmark = [pytest.mark.api, pytest.mark.unit]


@pytest.fixture
def client_no_lifespan_db():
    """
    Patch PredictionService so TestClient startup does not need DVC models.
    DB init may still fail; health must remain 200 with structured fields.
    """
    with patch("location_analyzer.api.main.PredictionService") as mock_ps:
        mock_instance = MagicMock()
        mock_instance.model_version = "v4-mock"
        mock_ps.return_value = mock_instance
        with patch("location_analyzer.api.main.create_db_engine") as mock_engine:
            mock_engine.side_effect = Exception("db unavailable in unit test")
            from location_analyzer.api.main import app

            with TestClient(app) as client:
                yield client


def test_health_returns_200(client_no_lifespan_db):
    response = client_no_lifespan_db.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"healthy", "degraded", "unhealthy"}
    assert "model_loaded" in body
    assert isinstance(body["model_loaded"], bool)


def test_health_includes_expanded_fields(client_no_lifespan_db):
    """Expanded schema for Phase 4 monitoring (db / redis / model_version)."""
    body = client_no_lifespan_db.get("/health").json()
    for key in ("db", "redis", "model_loaded", "model_version"):
        assert key in body, f"missing health field: {key}"
