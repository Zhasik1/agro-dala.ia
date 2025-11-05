from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter  # type: ignore[import-not-found]
from pydantic import BaseModel  # type: ignore[import-not-found]

from app.config import settings

router = APIRouter(prefix="/api/v1/health", tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    detail: str
    environment: str
    version: str
    timestamp: datetime


@router.get("", response_model=HealthResponse)
@router.get("/", response_model=HealthResponse)
def read_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        detail="Service is healthy",
        environment=settings.environment,
        version=settings.version,
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/live", response_model=dict[str, Literal["ok"]])
def read_liveness() -> dict[str, Literal["ok"]]:
    return {"status": "ok"}


@router.get("/ready", response_model=dict[str, Literal["ok"]])
def read_readiness() -> dict[str, Literal["ok"]]:
    return {"status": "ok"}
