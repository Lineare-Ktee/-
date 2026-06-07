from __future__ import annotations

import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger("gymai.cache")


class CacheClient:
    """Redis 缓存客户端。缓存不可用时静默降级。"""

    def __init__(self, url: str | None = None):
        self._url = url or settings.REDIS_URL
        self._client: aioredis.Redis | None = None

    async def _get_client(self) -> aioredis.Redis | None:
        if self._client is not None:
            return self._client
        if not self._url:
            return None
        try:
            self._client = aioredis.from_url(
                self._url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
                retry_on_timeout=False,
            )
            await self._client.ping()
            logger.info("redis 连接成功")
            return self._client
        except Exception as exc:
            logger.warning("redis 连接失败，缓存降级: %s", exc)
            self._client = None
            return None

    async def get(self, key: str) -> Any | None:
        client = await self._get_client()
        if client is None:
            return None
        try:
            value = await client.get(key)
            if value is not None:
                return json.loads(value)
            return None
        except Exception as exc:
            logger.warning("redis get 失败 key=%s error=%s", key, exc)
            return None

    async def set(self, key: str, value: Any, ttl: int = 1800) -> bool:
        client = await self._get_client()
        if client is None:
            return False
        try:
            await client.setex(key, ttl, json.dumps(value, ensure_ascii=False))
            return True
        except Exception as exc:
            logger.warning("redis set 失败 key=%s error=%s", key, exc)
            return False

    async def delete(self, key: str) -> bool:
        client = await self._get_client()
        if client is None:
            return False
        try:
            await client.delete(key)
            return True
        except Exception as exc:
            logger.warning("redis delete 失败 key=%s error=%s", key, exc)
            return False

    async def close(self) -> None:
        if self._client is not None:
            try:
                await self._client.aclose()
            except Exception:
                pass
            self._client = None


# 全局单例
_cache_client: CacheClient | None = None


def get_cache() -> CacheClient:
    global _cache_client
    if _cache_client is None:
        _cache_client = CacheClient()
    return _cache_client
