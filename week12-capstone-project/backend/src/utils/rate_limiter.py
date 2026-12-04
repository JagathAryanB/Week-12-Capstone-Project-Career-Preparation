"""Sliding-window rate limiting middleware and security headers middleware."""

from collections import defaultdict, deque
import threading
import time
from typing import Callable, Deque, Dict

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from utils.config import get_settings


class SlidingWindowRateLimiter:
    """In-memory sliding-window rate limiter keyed by client IP."""

    def __init__(self, limit_per_minute: int = 120) -> None:
        self.limit_per_minute = limit_per_minute
        self._lock = threading.Lock()
        self._requests: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, client_key: str) -> tuple[bool, int, int]:
        """Return (allowed, remaining, reset_epoch_seconds)."""
        now = time.time()
        window_start = now - 60.0
        with self._lock:
            bucket = self._requests[client_key]
            while bucket and bucket[0] < window_start:
                bucket.popleft()
            if len(bucket) >= self.limit_per_minute:
                reset_at = int(bucket[0] + 60)
                return False, 0, reset_at
            bucket.append(now)
            remaining = max(0, self.limit_per_minute - len(bucket))
            return True, remaining, int(now + 60)

    def reset(self) -> None:
        """Reset all tracked buckets (useful for tests)."""
        with self._lock:
            self._requests.clear()


rate_limiter = SlidingWindowRateLimiter(limit_per_minute=get_settings().RATE_LIMIT_PER_MINUTE)


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Attach OWASP-recommended security headers and enforce per-IP rate limiting."""

    EXEMPT_PATHS = {"/health", "/ready", "/metrics"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path not in self.EXEMPT_PATHS:
            client_ip = request.client.host if request.client else "unknown"
            allowed, remaining, reset_at = rate_limiter.check(client_ip)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Please retry shortly."},
                    headers={
                        "X-RateLimit-Limit": str(rate_limiter.limit_per_minute),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(reset_at),
                    },
                )
        else:
            remaining = rate_limiter.limit_per_minute
            reset_at = int(time.time() + 60)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["X-RateLimit-Limit"] = str(rate_limiter.limit_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_at)
        return response

