"""Report generation endpoint for Agro Dala.IA."""

import base64
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, status  # type: ignore[import-not-found]
from pydantic import BaseModel, Field  # type: ignore[import-not-found]

from app.ml.report_generator import generate_pdf_report

router = APIRouter(prefix="/api/v1/report", tags=["reports"])


class ReportRequest(BaseModel):
    farm_id: UUID
    farm_name: str
    prediction_id: UUID | None = None
    crop: str
    confidence: float
    fertilizer_recs: list[dict] = Field(default_factory=list)
    soil_data: dict = Field(default_factory=dict)


class ReportResponse(BaseModel):
    report_id: UUID
    status: str
    download_url: str | None = None
    pdf_base64: str | None = None  # Direct PDF content for immediate download


@router.post("", response_model=ReportResponse, status_code=status.HTTP_200_OK)
async def generate_report(payload: ReportRequest) -> ReportResponse:
    """Generate PDF report immediately and return as base64-encoded string.
    
    In production, this could be async with Celery for heavy reports.
    Currently generates PDF synchronously using WeasyPrint.
    """
    try:
        pdf_bytes = generate_pdf_report(
            farm_name=payload.farm_name,
            crop=payload.crop,
            confidence=payload.confidence,
            fertilizer_recs=payload.fertilizer_recs,
            soil_data=payload.soil_data,
        )

        # Encode PDF as base64 for JSON response
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")

        report_id = uuid4()

        # In production: upload to S3 and store URL
        # s3_url = upload_to_s3(pdf_bytes, f"reports/{report_id}.pdf")

        return ReportResponse(
            report_id=report_id,
            status="completed",
            download_url=None,  # Would be S3 URL in production
            pdf_base64=pdf_base64,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}",
        )


@router.get("/{report_id}", response_model=ReportResponse, status_code=status.HTTP_200_OK)
async def get_report_status(report_id: UUID) -> ReportResponse:
    """Check report generation status and retrieve download URL if ready.
    
    Stub implementation: always returns completed with mock S3 URL.
    """
    # In production:
    # 1. Query DB for report by report_id
    # 2. Return status (pending/completed/failed) and download_url if completed

    # Stub response
    return ReportResponse(
        report_id=report_id,
        status="completed",
        download_url=f"https://s3.amazonaws.com/agrodala/reports/{report_id}.pdf",
    )
