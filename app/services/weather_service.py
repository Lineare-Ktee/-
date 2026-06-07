from __future__ import annotations

import logging

from app.integrations.cache import get_cache
from app.integrations.weather_client import AmapWeatherClient

logger = logging.getLogger("gymai.weather")

WEATHER_CACHE_TTL = 1800  # 30 分钟


class WeatherService:
    """天气服务（带 Redis 缓存）。

    自动根据配置选择数据源，高德模式优先查缓存。
    - WEATHER_PROVIDER=amap → 调用高德 API（缓存 30 分钟）
    - 其他 → 返回 mock 数据
    """

    def __init__(self, amap_client: AmapWeatherClient | None = None):
        self.amap_client = amap_client

    async def get_weather(self, location) -> dict:
        from app.core.config import settings

        # 高德模式
        if settings.WEATHER_PROVIDER == "amap" and self.amap_client is not None:
            city = None
            if location and getattr(location, "city", None):
                city = location.city
            if city:
                # 查缓存
                cache = get_cache()
                cache_key = f"weather:amap:{city}"
                cached = await cache.get(cache_key)
                if cached is not None:
                    logger.info("天气缓存命中 city=%s", city)
                    return cached

                logger.info("使用高德天气查询 city=%s", city)
                result = await self.amap_client.get_weather(city=city)
                # 缓存结果（即使 API 失败了也缓存空结果，防止反复请求）
                await cache.set(cache_key, result, ttl=WEATHER_CACHE_TTL)
                return result

            logger.warning("高德天气模式但未提供城市名，降级到 mock")

        # Mock 模式
        city = location.city if location and getattr(location, "city", None) else None
        return self._mock_weather(city)

    @staticmethod
    def _mock_weather(city: str | None = None) -> dict:
        return {
            "temperature": 25,
            "condition": "normal",
            "air_quality": "good",
            "air_quality_level": "good",
            "extreme_weather": False,
            "city": city,
            "weather_tag": "balanced",
            "outdoor_friendly": True,
            "heat_risk": "low",
            "humidity_level": "normal",
            "rain_risk": "low",
        }
