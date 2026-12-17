import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from location_analyzer.api.main import app

pytestmark = pytest.mark.api


@pytest.fixture
def mock_scrapers():
    # Legacy fixture kept for compatibility; /predict hot path is offline-only.
    yield None, None


@pytest.fixture
def mock_model():
    pass


def test_health_check():
    with TestClient(app) as client:
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] in {"healthy", "degraded", "unhealthy"}
        assert "model_loaded" in body
        assert "model_version" in body
        assert "X-Request-ID" in response.headers


@pytest.mark.slow
def test_predict_endpoint_success(mock_scrapers, mock_model):
    mock_features = {
        "population": 50000,
        "households": 20000,
        "avg_household_income": 40000,
        "working": 0.60,
        "unemployed": 0.04,
        "unemployment_rate": 0.04,
        "ab": 0.16,
        "c1/c2": 0.30,
        "de": 0.10,
        "white": 0.85,
        "non-white": 0.15,
        "percent_muslim": 0.05,
        "rateable_value": 10000,
        "workplace_to_resident_ratio": 1.0,
        "ethnic_diversity_index": 0.5,
        "distance_to_mosque_mi": 1.0,
        "distance_to_university_mi": 2.0,
        "distance_to_mcdonalds_kfc_mi": 0.5,
        "distance_to_nearest_station_mi": 0.3,
        "Distance_to_Nearest_Station": 0.3,
        "Nearest_Station_Type": "Underground Station",
        "Transport_Accessibility_Score": 5,
        "lat": 51.5,
        "lng": -0.1,
        "_display": {"transport": {"score": 5, "stations": []}},
    }

    with patch(
        "location_analyzer.application.predict_service.PostcodeRepository"
    ) as mock_repo_cls, patch(
        "location_analyzer.application.predict_service.InferencePipeline"
    ) as mock_pipeline_cls:
        mock_repo = MagicMock()
        mock_repo.get_features_for_postcode.return_value = None
        mock_repo.save_scraped_result.return_value = None
        mock_repo.upsert_postcode.return_value = MagicMock()
        mock_repo_cls.return_value = mock_repo
        mock_pipeline_cls.return_value.run.return_value = dict(mock_features)

        with TestClient(app) as client:
            if not getattr(client.app.state, "model_service", None):
                pytest.skip("V4 model artifacts not loaded")

            payload = {
                "postcode": "SW1A 1AA",
                "branch_name": "Test Branch",
            }
            response = client.post("/predict", json=payload)

            assert response.status_code == 200
            data = response.json()
            assert data["postcode"] == "SW1A 1AA"
            assert isinstance(data["predicted_sales"], float)
            assert data["predicted_sales"] >= 0
            assert data["currency"] == "£"
            assert data["source"] == "offline_resolve"
            assert data.get("model_version")

            time_series = data["time_series"]
            assert isinstance(time_series, dict)
            assert "monthly" in time_series
            assert len(time_series["monthly"]) >= 1
            assert time_series["monthly"][0]["predicted_sales"] == data["predicted_sales"]

            features = data["features"]
            assert "c1/c2" in features
            assert "non-white" in features
            assert features["Branch Name"] == "Test Branch"


def test_predict_endpoint_missing_postcode(mock_scrapers, mock_model):
    with TestClient(app) as client:
        payload = {"branch_name": "Test Branch"}
        response = client.post("/predict", json=payload)
        assert response.status_code == 422
