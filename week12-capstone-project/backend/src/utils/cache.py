"""Caching abstraction supporting Redis in production and TTL in-memory fallback locally."""

import json
import threading
import time
from typing import Any, Dict, Optional, Tuple

from utils.config import get_settings


class CacheManager:
    """Thread-safe cache with optional Redis backend and local TTL dictionary fallback."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._memory: Dict[str, Tuple[float, str]] = {}
        self._redis = None
        self._init_redis()

    def _init_redis(self) -> None:
        settings = get_settings()
        if not settings.REDIS_URL:
            return
        try:
            import redis

            client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_timeout=1.0)
            client.ping()
            self._redis = client
        except Exception:
            self._redis = None

    def get(self, key: str) -> Optional[Any]:
        """Fetch a JSON-deserialized value by key if present and not expired."""
        if self._redis is not None:
            try:
                raw = self._redis.get(key)
                return json.loads(raw) if raw is not None else None
            except Exception:
                pass

        with self._lock:
            entry = self._memory.get(key)
            if entry is None:
                return None
            expires_at, raw = entry
            if expires_at < time.monotonic():
                del self._memory[key]
                return None
            return json.loads(raw)

    def set(self, key: str, value: Any, ttl_seconds: int = 60) -> None:
        """Store a JSON-serializable value with TTL."""
        raw = json.dumps(value, default=str)
        if self._redis is not None:
            try:
                self._redis.setex(key, ttl_seconds, raw)
                return
            except Exception:
                pass

        with self._lock:
            self._memory[key] = (time.monotonic() + ttl_seconds, raw)

    def delete_prefix(self, prefix: str) -> None:
        """Invalidate all cached keys matching the given prefix."""
        if self._redis is not None:
            try:
                keys = list(self._redis.scan_iter(match=f"{prefix}*"))
                if keys:
                    self._redis.delete(*keys)
            except Exception:
                pass

        with self._lock:
            for k in [key for key in self._memory if key.startswith(prefix)]:
                del self._memory[k]

    def clear(self) -> None:
        """Clear in-memory cache (primarily used in tests)."""
        with self._lock:
            self._memory.clear()


cache_manager = CacheManager()

