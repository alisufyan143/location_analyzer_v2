"""
Locust baseline stub for Location Analyzer API.

  locust -f tests/load/locustfile.py --host http://127.0.0.1:8000
"""

from __future__ import annotations

import os

from locust import HttpUser, between, task


class LocationAnalyzerUser(HttpUser):
    wait_time = between(1, 2)

    @task(5)
    def health(self) -> None:
        with self.client.get("/health", catch_response=True, name="/health") as resp:
            if resp.status_code != 200:
                resp.failure(f"status={resp.status_code}")
                return
            try:
                body = resp.json()
            except Exception as exc:
                resp.failure(f"invalid json: {exc}")
                return
            if "status" not in body:
                resp.failure("missing status field")

    @task(1)
    def predict(self) -> None:
        if os.environ.get("ENABLE_PREDICT", "0") != "1":
            return
        payload = {
            "postcode": os.environ.get("POSTCODE", "SW1A 1AA"),
            "branch_name": "locust baseline",
        }
        self.client.post("/predict", json=payload, name="/predict", timeout=180)
