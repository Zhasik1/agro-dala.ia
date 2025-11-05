"""Prediction endpoints for Agro Dala.IA."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, status  # type: ignore[import-not-found]
from pydantic import BaseModel, Field  # type: ignore[import-not-found]

from app.ml.inference import get_crop_predictor, get_fertilizer_recommender

router = APIRouter(prefix="/api/v1", tags=["predictions"])


# ============= Crop Prediction Models =============


class SoilData(BaseModel):
    N: float = Field(..., description="Nitrogen content")
    P: float = Field(..., description="Phosphorus content")
    K: float = Field(..., description="Potassium content")
    pH: float = Field(..., ge=0, le=14, description="Soil pH level")
    moisture_pct: float = Field(..., ge=0, le=100, description="Soil moisture percentage")


class Coordinates(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)


class CropPredictionRequest(BaseModel):
    farm_id: UUID
    coordinates: Coordinates
    area_ha: float = Field(..., gt=0, description="Area in hectares")
    season: Literal["spring", "summer", "autumn", "winter"]
    soil: SoilData
    past_crop: str | None = None


class AlternativeCrop(BaseModel):
    crop: str
    confidence: float = Field(..., ge=0, le=100)


class CropPredictionResponse(BaseModel):
    crop: str
    confidence_pct: float = Field(..., ge=0, le=100)
    alternative: list[AlternativeCrop]
    feature_importances: dict[str, float]


# ============= Fertilizer Recommendation Models =============


class FertilizerRecommendation(BaseModel):
    element: Literal["N", "P", "K"]
    current: float
    target: float
    fertilizer: str
    kg_per_ha: float
    total_kg: float


class FertilizerPredictionRequest(BaseModel):
    farm_id: UUID
    soil: SoilData
    predicted_crop: str
    area_ha: float = Field(1.0, gt=0, description="Area in hectares")


class FertilizerPredictionResponse(BaseModel):
    recommendations: list[FertilizerRecommendation]
    notes: str


# ============= Endpoints =============


@router.post("/predict-crop", response_model=CropPredictionResponse, status_code=status.HTTP_200_OK)
async def predict_crop(payload: CropPredictionRequest) -> CropPredictionResponse:
    """Predict optimal crop based on soil and environmental data.
    
    Uses ONNX model inference with fallback to stub implementation.
    """
    predictor = get_crop_predictor()
    
    result = predictor.predict(
        N=payload.soil.N,
        P=payload.soil.P,
        K=payload.soil.K,
        pH=payload.soil.pH,
        moisture_pct=payload.soil.moisture_pct,
    )

    return CropPredictionResponse(
        crop=result["crop"],
        confidence_pct=result["confidence_pct"],
        alternative=[AlternativeCrop(**alt) for alt in result["alternative"]],
        feature_importances=result["feature_importances"],
    )


@router.post("/predict-fertilizer", response_model=FertilizerPredictionResponse, status_code=status.HTTP_200_OK)
async def predict_fertilizer(payload: FertilizerPredictionRequest) -> FertilizerPredictionResponse:
    """Recommend fertilizer adjustments for target crop.
    
    Uses rule-based recommendation engine with crop-specific targets.
    """
    recommender = get_fertilizer_recommender()

    try:
        result = recommender.recommend(
            crop=payload.predicted_crop,
            N_current=payload.soil.N,
            P_current=payload.soil.P,
            K_current=payload.soil.K,
            area_ha=payload.area_ha,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return FertilizerPredictionResponse(
        recommendations=[FertilizerRecommendation(**rec) for rec in result["recommendations"]],
        notes=result["notes"],
    )

