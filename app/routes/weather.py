"""Weather proxy endpoint for Agro Dala.IA."""

import logging

from fastapi import APIRouter, HTTPException, Query, status  # type: ignore[import-not-found]
from pydantic import BaseModel, Field  # type: ignore[import-not-found]

try:
    import httpx  # type: ignore[import-not-found]
except ImportError:
    httpx = None  # type: ignore

from app.config import settings

router = APIRouter(prefix="/api/v1/weather", tags=["weather"])

logger = logging.getLogger(__name__)


class WeatherResponse(BaseModel):
    temp_c: float
    humidity_pct: float
    rainfall_mm: float = Field(default=0.0)
    wind_speed_kmh: float
    conditions: str
    risk_flags: list[str] = Field(default_factory=list, description="Weather risk indicators")

def _stub_response() -> WeatherResponse:
    return WeatherResponse(
        temp_c=15.0,
        humidity_pct=65.0,
        rainfall_mm=0.0,
        wind_speed_kmh=12.0,
        conditions="Clear",
        risk_flags=[],
    )


@router.get("", response_model=WeatherResponse, status_code=status.HTTP_200_OK)
async def get_weather(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude"),
) -> WeatherResponse:
    """Fetch current weather data and return processed risk flags.
    
    Proxies OpenWeather API (or returns stub if API key not configured).
    """
    if not settings.openweather_api_key:
        return _stub_response()

    if httpx is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="httpx not installed; cannot fetch weather data",
        )

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"lat": lat, "lon": lon, "appid": settings.openweather_api_key, "units": "metric"}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in (401, 403):
            logger.warning("OpenWeather auth error (%s); returning stub", exc.response.status_code)
            return _stub_response()
        raise HTTPException(
            status_code=exc.response.status_code,
            detail=f"OpenWeather API error: {exc.response.text}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch weather: {str(exc)}",
        ) from exc

    # Parse OpenWeather response
    main = data.get("main", {})
    wind = data.get("wind", {})
    weather_list = data.get("weather", [])
    conditions = weather_list[0]["main"] if weather_list else "Unknown"

    temp_c = main.get("temp", 0.0)
    humidity_pct = main.get("humidity", 0.0)
    wind_speed_kmh = wind.get("speed", 0.0) * 3.6  # m/s to km/h

    # Rainfall (optional; may not be present)
    rain = data.get("rain", {})
    rainfall_mm = rain.get("1h", 0.0)

    # Simple risk flags based on conditions
    risk_flags = []
    if temp_c < 0:
        risk_flags.append("frost_risk")
    if temp_c > 35:
        risk_flags.append("heat_stress")
    if rainfall_mm > 20:
        risk_flags.append("heavy_rain")
    if wind_speed_kmh > 50:
        risk_flags.append("high_wind")
    if humidity_pct < 30:
        risk_flags.append("low_humidity")

    return WeatherResponse(
        temp_c=round(temp_c, 1),
        humidity_pct=round(humidity_pct, 1),
        rainfall_mm=round(rainfall_mm, 1),
        wind_speed_kmh=round(wind_speed_kmh, 1),
        conditions=conditions,
        risk_flags=risk_flags,
    )
