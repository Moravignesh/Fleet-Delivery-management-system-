import json
from typing import Optional, Any
import redis.asyncio as aioredis
from app.core.config import settings

_redis_client: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def cache_set(key: str, value: Any, expire: int = 300) -> None:
    r = await get_redis()
    await r.setex(key, expire, json.dumps(value))


async def cache_get(key: str) -> Optional[Any]:
    r = await get_redis()
    data = await r.get(key)
    return json.loads(data) if data else None


async def cache_delete(key: str) -> None:
    r = await get_redis()
    await r.delete(key)


async def cache_delete_pattern(pattern: str) -> None:
    r = await get_redis()
    keys = await r.keys(pattern)
    if keys:
        await r.delete(*keys)


# Driver live location keys
def driver_location_key(driver_id: int) -> str:
    return f"driver:location:{driver_id}"


def delivery_status_key(delivery_id: int) -> str:
    return f"delivery:status:{delivery_id}"


def analytics_key(metric: str) -> str:
    return f"analytics:{metric}"


async def set_driver_location(driver_id: int, lat: float, lng: float, speed: float = 0):
    r = await get_redis()
    data = {"lat": lat, "lng": lng, "speed": speed}
    await r.setex(driver_location_key(driver_id), 300, json.dumps(data))


async def get_driver_location(driver_id: int) -> Optional[dict]:
    r = await get_redis()
    data = await r.get(driver_location_key(driver_id))
    return json.loads(data) if data else None
