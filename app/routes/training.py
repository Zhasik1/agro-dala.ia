"""Model training endpoint for Agro Dala.IA (admin-only)."""

from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, status  # type: ignore[import-not-found]
from pydantic import BaseModel  # type: ignore[import-not-found]

router = APIRouter(prefix="/api/v1/train", tags=["admin"])


class TrainRequest(BaseModel):
    model_type: str  # "crop_classifier" | "fertilizer_recommender"
    dataset_path: str | None = None  # Optional S3 path or local path


class TrainResponse(BaseModel):
    job_id: UUID
    status: str
    model_type: str


@router.post("", response_model=TrainResponse, status_code=status.HTTP_202_ACCEPTED)
async def trigger_training(payload: TrainRequest) -> TrainResponse:
    """Trigger async model training pipeline.
    
    Requires admin authentication (not implemented in stub).
    
    Returns job_id immediately; training happens in background (Celery/Airflow).
    Progress can be tracked via GET /api/v1/train/{job_id}.
    
    Stub implementation: returns mock job_id and pending status.
    """
    # In production:
    # 1. Verify admin role (JWT claims / OAuth scope)
    # 2. Validate dataset_path exists (S3 or local)
    # 3. Enqueue training task: train_model.delay(model_type, dataset_path)
    # 4. Store job record in DB with status='pending'
    # 5. Return job_id

    if payload.model_type not in ("crop_classifier", "fertilizer_recommender"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid model_type: {payload.model_type}. Must be 'crop_classifier' or 'fertilizer_recommender'.",
        )

    job_id = uuid4()

    # Stub: simulate queueing
    # task = train_model.delay(payload.model_type, payload.dataset_path)
    # job_id = UUID(task.id)

    return TrainResponse(
        job_id=job_id,
        status="pending",
        model_type=payload.model_type,
    )


@router.get("/{job_id}", response_model=TrainResponse, status_code=status.HTTP_200_OK)
async def get_training_status(job_id: UUID) -> TrainResponse:
    """Check training job status.
    
    Stub implementation: always returns completed.
    """
    # In production:
    # 1. Query DB or Celery backend for job status
    # 2. Return status (pending/running/completed/failed) + metadata

    # Stub response
    return TrainResponse(
        job_id=job_id,
        status="completed",
        model_type="crop_classifier",
    )
