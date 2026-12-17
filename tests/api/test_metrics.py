"""Smoke check that /metrics is wired (Phase 4)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

pytestmark = [pytest.mark.api, pytest.mark.unit]


def test_metrics_endpoint_exposes_prometheus_text():
    with patch("location_analyzer.api.main.PredictionService") as mock_ps:
        mock_ps.return_value = MagicMock()
        with patch("location_analyzer.api.main.create_db_engine", side_effect=Exception("no db")):
            from location_analyzer.api.main import app

            with TestClient(app) as client:
                client.get("/health")
                resp = client.get("/metrics")
                assert resp.status_code == 200
                assert "http_requests_total" in resp.text
