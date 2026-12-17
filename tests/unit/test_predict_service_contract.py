"""
Unit contract tests for PredictionService.

Uses a mocked service — no joblib artifacts or real ensemble weights required.
"""

from __future__ import annotations

from typing import Any, Dict, List
from unittest.mock import MagicMock, patch

import pytest

pytestmark = pytest.mark.unit


class FakePredictionService:
    """Minimal stand-in matching the API contract used by routes/pipeline."""

    model_version = "v4-test"

    def __init__(self, model_dir: str = "models/v4"):
        self.model_dir = model_dir

    def predict(self, raw_data: List[Dict[str, Any]]) -> List[float]:
        if not raw_data:
            return []
        return [1234.56 for _ in raw_data]


def test_fake_predict_service_empty_input():
    svc = FakePredictionService()
    assert svc.predict([]) == []


def test_fake_predict_service_returns_floats():
    svc = FakePredictionService()
    out = svc.predict([{"postcode": "SW1A 1AA"}])
    assert len(out) == 1
    assert isinstance(out[0], float)
    assert out[0] > 0


def test_prediction_service_init_failure_propagates():
    """Constructor must raise RuntimeError when artifacts are missing."""
    from location_analyzer.ml.predict import PredictionService

    with patch.object(PredictionService, "_load_artifacts", side_effect=RuntimeError("missing")):
        with pytest.raises(RuntimeError, match="missing"):
            PredictionService(model_dir="/nonexistent/models/v4")


def test_prediction_service_predict_delegates_to_ensemble():
    """
    Contract: predict(list[dict]) -> list[float] after align/preprocess/ensemble.
    Mocks heavy artifacts so CI does not need DVC models.
    """
    from location_analyzer.ml.predict import PredictionService
    import pandas as pd
    import numpy as np

    svc = PredictionService.__new__(PredictionService)
    svc.model_dir = "models/v4"
    svc.preprocessor = MagicMock()
    svc.preprocessor.transform.return_value = pd.DataFrame(
        {"avg_household_income": [1.0], "Month": [1]}
    )
    svc.ensemble = MagicMock()
    svc.ensemble.predict.return_value = np.array([2500.0])
    svc.cpi_df = None
    svc.base_cpi = 144.03

    with patch.object(
        PredictionService,
        "_align_features",
        return_value=pd.DataFrame({"avg_household_income": [40000], "Month": [1]}),
    ):
        result = PredictionService.predict(svc, [{"avg_household_income": 40000, "Month": 1}])

    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0] == pytest.approx(2500.0)
    svc.ensemble.predict.assert_called_once()
