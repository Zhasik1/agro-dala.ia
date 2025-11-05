from fastapi.testclient import TestClient  # type: ignore[import-not-found]

from app.main import create_app


client = TestClient(create_app())


def test_weather_endpoint_returns_stub_when_no_api_key() -> None:
    """When OPENWEATHER_API_KEY is not set, return stub data."""
    response = client.get("/api/v1/weather?lat=54.88&lon=69.14")

    assert response.status_code == 200
    body = response.json()
    assert "temp_c" in body
    assert "humidity_pct" in body
    assert "rainfall_mm" in body
    assert "wind_speed_kmh" in body
    assert "conditions" in body
    assert "risk_flags" in body


def test_weather_endpoint_validates_latitude() -> None:
    """Latitude out of range should fail validation."""
    response = client.get("/api/v1/weather?lat=100&lon=69.14")
    assert response.status_code == 422


def test_weather_endpoint_validates_longitude() -> None:
    """Longitude out of range should fail validation."""
    response = client.get("/api/v1/weather?lat=54.88&lon=200")
    assert response.status_code == 422
