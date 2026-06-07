from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger("gymai.weather")

# 中文天气 → 英文 condition 映射
WEATHER_CONDITION_MAP: dict[str, str] = {
    "晴": "sunny",
    "多云": "cloudy",
    "阴": "overcast",
    "小雨": "light_rain",
    "阵雨": "light_rain",
    "中雨": "moderate_rain",
    "大雨": "heavy_rain",
    "暴雨": "heavy_rain",
    "大暴雨": "heavy_rain",
    "雷阵雨": "thunderstorm",
    "雷阵雨伴有冰雹": "thunderstorm",
    "小雪": "snow",
    "中雪": "snow",
    "大雪": "snow",
    "暴雪": "snow",
    "雾": "foggy",
    "霾": "foggy",
    "浮尘": "foggy",
    "扬沙": "foggy",
    "强沙尘暴": "foggy",
}

# 中文天气 → weather_tag 映射
WEATHER_TAG_MAP: dict[str, str] = {
    "晴": "balanced",
    "多云": "balanced",
    "阴": "balanced",
    "小雨": "rainy",
    "阵雨": "rainy",
    "中雨": "rainy",
    "大雨": "storm",
    "暴雨": "storm",
    "大暴雨": "storm",
    "雷阵雨": "storm",
    "雷阵雨伴有冰雹": "storm",
    "小雪": "rainy",
    "中雪": "rainy",
    "大雪": "storm",
    "暴雪": "storm",
    "雾": "foggy",
    "霾": "foggy",
    "浮尘": "foggy",
    "扬沙": "foggy",
    "强沙尘暴": "storm",
}

# 高德风力等级 → 是否影响户外
WIND_LEVELS_AFFECT_OUTDOOR = {"5", "6", "7", "8", "9", "10", "11", "12"}


def _parse_temperature(temp_str: str | None) -> int | None:
    if temp_str is None:
        return None
    try:
        return int(temp_str)
    except (ValueError, TypeError):
        return None


def _parse_humidity(humidity_str: str | None) -> int | None:
    if humidity_str is None:
        return None
    try:
        return int(humidity_str)
    except (ValueError, TypeError):
        return None


def _build_weather_dict(
    *,
    city: str | None,
    temperature: int | None,
    condition_cn: str,
    humidity: int | None,
    wind_power: str | None,
) -> dict[str, Any]:
    condition = WEATHER_CONDITION_MAP.get(condition_cn, "normal")
    weather_tag = WEATHER_TAG_MAP.get(condition_cn, "balanced")
    extreme_weather = weather_tag in {"storm"}
    heat_risk = "low"
    if temperature is not None:
        if temperature >= 35:
            heat_risk = "high"
        elif temperature >= 30:
            heat_risk = "medium"
    rain_risk = "low"
    if condition_cn in {"大雨", "暴雨", "大暴雨", "雷阵雨", "雷阵雨伴有冰雹", "暴雪"}:
        rain_risk = "high"
    elif condition_cn in {"小雨", "阵雨", "中雨", "小雪", "中雪", "大雪"}:
        rain_risk = "medium"
    outdoor_friendly = (
        not extreme_weather
        and heat_risk != "high"
        and (wind_power is None or wind_power not in WIND_LEVELS_AFFECT_OUTDOOR)
    )
    humidity_level = "normal"
    if humidity is not None:
        if humidity >= 80:
            humidity_level = "high"
        elif humidity <= 30:
            humidity_level = "low"
    return {
        "temperature": temperature,
        "condition": condition,
        "condition_cn": condition_cn,
        "air_quality": "good",
        "air_quality_level": "good",
        "extreme_weather": extreme_weather,
        "city": city,
        "weather_tag": weather_tag,
        "outdoor_friendly": outdoor_friendly,
        "heat_risk": heat_risk,
        "humidity_level": humidity_level,
        "rain_risk": rain_risk,
        "source": "amap",
    }


class AmapWeatherClient:
    """高德地图天气 API 客户端。

    文档：https://lbs.amap.com/api/webservice/guide/api/weatherinfo
    注意：高德天气通过城市名/城市编码查询，不支持直接传经纬度。
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout_seconds: int = 10,
    ):
        self.api_key = api_key or settings.AMAP_API_KEY
        self.base_url = base_url or settings.AMAP_API_BASE_URL
        self.timeout = timeout_seconds
        if not self.api_key:
            logger.warning("AMAP_API_KEY 未配置，高德天气客户端不可用。")

    async def get_weather(self, city: str | None = None) -> dict[str, Any]:
        """获取实时天气。

        高德需要城市名或 adcode，优先使用传入的 city。
        如果 city 为 None，不调用 API，返回空数据。
        """
        if not self.api_key:
            return self._empty_result("AMAP_API_KEY 未配置")
        if not city:
            return self._empty_result("未提供城市名称")
        url = f"{self.base_url}/weatherInfo"
        params = {"key": self.api_key, "city": city, "extensions": "base"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            logger.warning("高德天气 API 请求失败 city=%s error=%s", city, exc)
            return self._empty_result(f"API 请求失败: {exc}")
        if data.get("status") != "1" or not data.get("lives"):
            err_msg = data.get("info", "未知错误")
            logger.warning("高德天气返回异常 city=%s info=%s", city, err_msg)
            return self._empty_result(f"API 返回异常: {err_msg}")
        live = data["lives"][0]
        temp = _parse_temperature(live.get("temperature"))
        humidity = _parse_humidity(live.get("humidity"))
        condition_cn = live.get("weather", "晴")
        wind_power = live.get("windpower")
        logger.info(
            "高德天气查询成功 city=%s temp=%s weather=%s humidity=%s",
            city, temp, condition_cn, humidity,
        )
        return _build_weather_dict(
            city=city,
            temperature=temp,
            condition_cn=condition_cn,
            humidity=humidity,
            wind_power=wind_power,
        )

    @staticmethod
    def _empty_result(reason: str = "") -> dict[str, Any]:
        return {
            "temperature": None,
            "condition": "normal",
            "condition_cn": "未知",
            "air_quality": "good",
            "air_quality_level": "good",
            "extreme_weather": False,
            "city": None,
            "weather_tag": "balanced",
            "outdoor_friendly": True,
            "heat_risk": "low",
            "humidity_level": "normal",
            "rain_risk": "low",
            "source": "amap_empty",
            "_reason": reason,
        }
