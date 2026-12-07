import json
import time
from typing import Any, Dict, Optional, Tuple
import redis.asyncio as redis
from config.settings import settings


class HybridCache:
    def __init__(self) -> None:
        self._memory: Dict[str, Tuple[float, str]] = {}
        self._redis: Optional[redis.Redis] = None
        self._redis_checked = False

    async def _get_redis(self) -> Optional[redis.Redis]:
        if self._redis_checked:
            return self._redis
        self._redis_checked = True
        try:
            client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            await client.ping()
            self._redis = client
        except Exception:
            self._redis = None
        return self._redis

    async def get(self, key: str) -> Optional[Dict[str, Any]]:
        r = await self._get_redis()
        if r is not None:
            try:
                raw = await r.get(key)
                if raw:
                    return json.loads(raw)
            except Exception:
                pass

        entry = self._memory.get(key)
        if entry:
            expires_at, raw = entry
            if time.time() < expires_at:
                return json.loads(raw)
            self._memory.pop(key, None)
        return None

    async def set(self, key: str, value: Dict[str, Any], ttl: int = settings.CACHE_TTL_SECONDS) -> None:
        raw = json.dumps(value)
        r = await self._get_redis()
        if r is not None:
            try:
                await r.setex(key, ttl, raw)
                return
            except Exception:
                pass
        self._memory[key] = (time.time() + ttl, raw)


hybrid_cache = HybridCache()
