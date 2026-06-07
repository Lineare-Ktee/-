import pytest

from app.schemas.plan import LocationInput
from app.services.weather_service import WeatherService


@pytest.mark.asyncio
async def test_weather_service_returns_mock_weather_without_location() -> None:
    service = WeatherService()

    weather = await service.get_weather(None)

    assert weather["temperature"] == 25
    assert weather["city"] is None


@pytest.mark.asyncio
async def test_weather_service_includes_city_when_location_is_provided() -> None:
    service = WeatherService()

    weather = await service.get_weather(LocationInput(city="Shanghai", lat=31.2304, lon=121.4737))

    assert weather["city"] == "Shanghai"


@pytest.mark.asyncio
async def test_weather_service_returns_extreme_weather_flag_field() -> None:
    service = WeatherService()

    weather = await service.get_weather(None)

    assert "extreme_weather" in weather
    assert weather["extreme_weather"] is False


@pytest.mark.asyncio
async def test_weather_service_returns_rhythm_ready_fields() -> None:
    service = WeatherService()

    weather = await service.get_weather(LocationInput(city="Shanghai"))

    assert weather["weather_tag"] == "balanced"
    assert weather["outdoor_friendly"] is True
    assert weather["heat_risk"] == "low"
    assert weather["humidity_level"] == "normal"
    assert weather["rain_risk"] == "low"
    assert weather["air_quality_level"] == "good"
