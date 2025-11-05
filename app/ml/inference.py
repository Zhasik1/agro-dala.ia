"""ML model inference for crop prediction and fertilizer recommendations."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

# Optional ONNX runtime import
try:
    import onnxruntime as ort  # type: ignore[import-not-found]

    ONNX_AVAILABLE = True
except ImportError:
    ONNX_AVAILABLE = False
    logger.warning("onnxruntime not installed; using stub inference")


class CropPredictor:
    """Crop recommendation model using ONNX Runtime."""

    def __init__(self, model_path: str | Path) -> None:
        """Initialize crop predictor with ONNX model.

        Args:
            model_path: Path to ONNX model file
        """
        self.model_path = Path(model_path)
        self.session: ort.InferenceSession | None = None
        self.classes: list[str] = [
            "wheat",
            "barley",
            "canola",
            "oats",
            "corn",
            "sunflower",
            "soybean",
        ]

        if ONNX_AVAILABLE and self.model_path.exists():
            try:
                self.session = ort.InferenceSession(
                    str(self.model_path),
                    providers=["CPUExecutionProvider"],
                )
                logger.info(f"Loaded ONNX model from {self.model_path}")
            except Exception as e:
                logger.error("Failed to load ONNX model: %s", e)
                self.session = None
        else:
            logger.warning("Model file not found: %s, using stub inference", self.model_path)

    def predict(
        self,
        N: float,
        P: float,
        K: float,
        pH: float,
        moisture_pct: float,
        temperature: float = 15.0,
        humidity: float = 65.0,
        rainfall: float = 100.0,
    ) -> dict[str, Any]:
        """Predict optimal crop based on soil and environmental features.

        Args:
            N: Nitrogen content
            P: Phosphorus content
            K: Potassium content
            pH: Soil pH level
            moisture_pct: Soil moisture percentage
            temperature: Average temperature (Celsius)
            humidity: Relative humidity percentage
            rainfall: Rainfall in mm

        Returns:
            Dictionary with crop, confidence, alternatives, and feature importances
        """
        # Prepare input features
        features = np.array(
            [[N, P, K, pH, moisture_pct, temperature, humidity, rainfall]],
            dtype=np.float32,
        )

        if self.session is not None:
            try:
                # ONNX inference
                input_name = self.session.get_inputs()[0].name
                output = self.session.run(None, {input_name: features})

                # Assuming output is probabilities for each class
                probabilities = output[0][0]
                top_indices = np.argsort(probabilities)[::-1]

                predicted_class = self.classes[top_indices[0]]
                confidence = float(probabilities[top_indices[0]] * 100)

                alternatives = [
                    {"crop": self.classes[idx], "confidence": float(probabilities[idx] * 100)}
                    for idx in top_indices[1:4]
                ]

                # Simplified feature importances (would come from SHAP/model in production)
                feature_importances = {
                    "N": 0.32,
                    "P": 0.11,
                    "K": 0.09,
                    "pH": 0.28,
                    "moisture": 0.20,
                }

                return {
                    "crop": predicted_class,
                    "confidence_pct": round(confidence, 1),
                    "alternative": alternatives,
                    "feature_importances": feature_importances,
                }
            except Exception as e:
                logger.error("ONNX inference failed: %s, falling back to stub", e)

        # Stub fallback logic
        return self._stub_predict(N, P, K, pH, moisture_pct)

    def _stub_predict(
        self, N: float, P: float, K: float, pH: float, moisture_pct: float
    ) -> dict[str, Any]:
        """Stub prediction logic when ONNX model is not available."""
        avg_nutrients = (N + P + K) / 3
        confidence = min(70 + (avg_nutrients * 0.1), 95)

        return {
            "crop": "wheat",
            "confidence_pct": round(confidence, 1),
            "alternative": [
                {"crop": "barley", "confidence": 9.1},
                {"crop": "canola", "confidence": 3.5},
            ],
            "feature_importances": {"N": 0.32, "P": 0.11, "K": 0.09, "pH": 0.28, "moisture": 0.20},
        }


class FertilizerRecommender:
    """Fertilizer recommendation engine."""

    # Target nutrient levels for common crops (simplified)
    CROP_TARGETS = {
        "wheat": {"N": 45, "P": 40, "K": 35},
        "barley": {"N": 40, "P": 35, "K": 30},
        "canola": {"N": 50, "P": 45, "K": 40},
        "corn": {"N": 60, "P": 50, "K": 45},
        "sunflower": {"N": 35, "P": 40, "K": 50},
    }

    # Fertilizer types and nutrient content percentages
    FERTILIZERS = {
        "N": {"name": "Ammonium Nitrate", "N_pct": 34.5},
        "P": {"name": "Superphosphate", "N_pct": 0, "P_pct": 20},
        "K": {"name": "Potassium Chloride", "K_pct": 60},
    }

    def recommend(
        self,
        crop: str,
        N_current: float,
        P_current: float,
        K_current: float,
        area_ha: float = 1.0,
    ) -> dict[str, Any]:
        """Calculate fertilizer recommendations for target crop.

        Args:
            crop: Target crop name
            N_current: Current nitrogen level (kg/ha)
            P_current: Current phosphorus level (kg/ha)
            K_current: Current potassium level (kg/ha)
            area_ha: Field area in hectares

        Returns:
            Dictionary containing fertilizer recommendations and agronomic notes.
        """
        if area_ha <= 0:
            raise ValueError("area_ha must be greater than zero")

        crop_key = crop.lower()
        targets = self.CROP_TARGETS.get(crop_key, self.CROP_TARGETS["wheat"])

        nutrient_specs = {
            "N": {
                "current": N_current,
                "target": targets["N"],
                "fertilizer": self.FERTILIZERS["N"],
                "pct_key": "N_pct",
            },
            "P": {
                "current": P_current,
                "target": targets["P"],
                "fertilizer": self.FERTILIZERS["P"],
                "pct_key": "P_pct",
            },
            "K": {
                "current": K_current,
                "target": targets["K"],
                "fertilizer": self.FERTILIZERS["K"],
                "pct_key": "K_pct",
            },
        }

        recommendations: list[dict[str, Any]] = []
        note_fragments: list[str] = []

        for element, spec in nutrient_specs.items():
            current = spec["current"]
            target = spec["target"]
            deficit = target - current

            if deficit <= 0:
                note_fragments.append(f"{element} деңгейі жеткілікті")
                continue

            fertilizer = spec["fertilizer"]
            nutrient_pct = fertilizer.get(spec["pct_key"], 0)

            if nutrient_pct <= 0:
                logger.warning(
                    "Missing nutrient percentage for fertilizer %s (%s)",
                    fertilizer["name"],
                    spec["pct_key"],
                )
                note_fragments.append(
                    f"{element} үшін тыңайтқыштың құрамдық пайызы конфигурацияда көрсетілмеген"
                )
                continue

            kg_per_ha = deficit / (nutrient_pct / 100.0)
            total_kg = kg_per_ha * area_ha

            recommendations.append(
                {
                    "element": element,
                    "current": round(current, 1),
                    "target": round(target, 1),
                    "fertilizer": fertilizer["name"],
                    "kg_per_ha": round(kg_per_ha, 1),
                    "total_kg": round(total_kg, 1),
                }
            )

        if not recommendations:
            note_fragments.append("Қоректік деңгейлер жеткілікті")

        notes = "; ".join(note_fragments)

        return {"recommendations": recommendations, "notes": notes}


# Global instances (singleton pattern)
_crop_predictor: CropPredictor | None = None
_fertilizer_recommender: FertilizerRecommender | None = None


def get_crop_predictor(model_path: str = "models/crop_classifier.onnx") -> CropPredictor:
    """Get or create crop predictor singleton."""
    global _crop_predictor
    if _crop_predictor is None:
        _crop_predictor = CropPredictor(model_path)
    return _crop_predictor


def get_fertilizer_recommender() -> FertilizerRecommender:
    """Get or create fertilizer recommender singleton."""
    global _fertilizer_recommender
    if _fertilizer_recommender is None:
        _fertilizer_recommender = FertilizerRecommender()
    return _fertilizer_recommender
