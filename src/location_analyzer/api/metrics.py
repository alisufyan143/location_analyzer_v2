"""
Minimal Prometheus-style metrics middleware for the FastAPI app.

Phase 4 scaffolding: exposes GET /metrics without requiring
prometheus-fastapi-instrumentator. Phase 1 agents may swap this for the
instrumentator package — keep the attach_metrics(app) hook stable.

Counters are process-local (reset on restart). Suitable for single-VM /
single-worker demos; multi-worker needs a proper Prometheus client registry.
"""

from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response


class _MetricsStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self.request_count: dict[tuple[str, str, int], int] = defaultdict(int)
        self.request_latency_sum: dict[tuple[str, str], float] = defaultdict(float)
        self.request_latency_count: dict[tuple[str, str], int] = defaultdict(int)

    def observe(self, method: str, path: str, status: int, duration_s: float) -> None:
        # Collapse high-cardinality paths (keep route templates if available later)
        key_path = path.split("?")[0]
        with self._lock:
            self.request_count[(method, key_path, status)] += 1
            self.request_latency_sum[(method, key_path)] += duration_s
            self.request_latency_count[(method, key_path)] += 1

    def render(self) -> str:
        lines: list[str] = [
            "# HELP http_requests_total Total HTTP requests.",
            "# TYPE http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status), count in sorted(self.request_count.items()):
                lines.append(
                    f'http_requests_total{{method="{method}",path="{path}",status="{status}"}} {count}'
                )
            lines.append("# HELP http_request_duration_seconds_sum Request latency sum.")
            lines.append("# TYPE http_request_duration_seconds_sum counter")
            for (method, path), total in sorted(self.request_latency_sum.items()):
                lines.append(
                    f'http_request_duration_seconds_sum{{method="{method}",path="{path}"}} {total:.6f}'
                )
            lines.append("# HELP http_request_duration_seconds_count Request latency count.")
            lines.append("# TYPE http_request_duration_seconds_count counter")
            for (method, path), count in sorted(self.request_latency_count.items()):
                lines.append(
                    f'http_request_duration_seconds_count{{method="{method}",path="{path}"}} {count}'
                )
        return "\n".join(lines) + "\n"


METRICS = _MetricsStore()


class PrometheusMetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path == "/metrics":
            return await call_next(request)
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        METRICS.observe(request.method, request.url.path, response.status_code, duration)
        return response


def attach_metrics(app) -> None:
    """
    Register middleware + /metrics route.

    # PHASE-1 / PHASE-4: Prefer this hook over rewriting main.py routes.
    # Optional upgrade: `pip install prometheus-fastapi-instrumentator` and
    # Instrumentator().instrument(app).expose(app) instead of this middleware.
    """
    app.add_middleware(PrometheusMetricsMiddleware)

    @app.get("/metrics", include_in_schema=False)
    def metrics_endpoint():
        return PlainTextResponse(METRICS.render(), media_type="text/plain; version=0.0.4")
