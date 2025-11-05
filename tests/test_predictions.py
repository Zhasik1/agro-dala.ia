from fastapi.testclient import TestClient  # type: ignore[import-not-found]

from app.main import create_app


client = TestClient(create_app())


def test_crop_prediction_returns_expected_shape() -> None:
    response = client.post(
        "/api/v1/predict-crop",
        json={
            "farm_id": "123e4567-e89b-12d3-a456-426614174000",
            "coordinates": {"lat": 54.88, "lon": 69.14},
            "area_ha": 2.5,
            "season": "spring",
            "soil": {"N": 12, "P": 20, "K": 110, "pH": 5.6, "moisture_pct": 18},
            "past_crop": "wheat",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert "crop" in body
    assert "confidence_pct" in body
    assert "alternative" in body
    assert "feature_importances" in body
    assert body["crop"] == "wheat"


def test_fertilizer_prediction_returns_recommendations() -> None:
    response = client.post(
        "/api/v1/predict-fertilizer",
        json={
            "farm_id": "123e4567-e89b-12d3-a456-426614174000",
            "soil": {"N": 12, "P": 20, "K": 110, "pH": 5.6, "moisture_pct": 18},
            "predicted_crop": "wheat",
            "area_ha": 2.5,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert "recommendations" in body
    assert "notes" in body
    assert isinstance(body["recommendations"], list)
    if body["recommendations"]:
        first_rec = body["recommendations"][0]
        assert "total_kg" in first_rec

