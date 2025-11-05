from __future__ import annotations

import time
from typing import Callable

from fastapi import FastAPI, Request  # type: ignore[import-not-found]
from prometheus_client import (  # type: ignore[import-not-found]
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)
from starlette.responses import Response  # type: ignore[import-not-found]

from app.config import settings
from app.logging_setup import configure_logging
from app.routes import health, predictions, reports, training, weather

REQUEST_COUNT = Counter(
    "backend_requests_total",
    "Total HTTP requests",
    ("method", "endpoint", "http_status"),
)
REQUEST_LATENCY = Histogram(
    "backend_request_duration_seconds",
    "HTTP request latency",
    ("endpoint",),
)


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version=settings.version)

    _configure_logging()
    _register_middlewares(app)
    _register_routes(app)
    _register_metrics_endpoint(app)

    return app


def _configure_logging() -> None:
    configure_logging(settings)


def _register_middlewares(app: FastAPI) -> None:
    @app.middleware("http")
    async def record_metrics(request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - start
        endpoint = request.scope.get("path", request.url.path)

        REQUEST_COUNT.labels(request.method, endpoint, str(response.status_code)).inc()
        REQUEST_LATENCY.labels(endpoint).observe(elapsed)
        return response


def _register_routes(app: FastAPI) -> None:
    app.include_router(health.router)
    app.include_router(predictions.router)
    app.include_router(weather.router)
    app.include_router(reports.router)
    app.include_router(training.router)


def _register_metrics_endpoint(app: FastAPI) -> None:
    @app.get("/metrics")
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


app = create_app()
