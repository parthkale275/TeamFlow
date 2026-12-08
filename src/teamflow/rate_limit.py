import logging

import redis
from fastapi import HTTPException, Request

from teamflow.config.settings import settings

logger = logging.getLogger(__name__)
_client: redis.Redis | None = None


def get_redis() -> redis.Redis | None:
    global _client

    if settings.REDIS_URL is None:
        return None

    if _client is None:
        _client = redis.Redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=1,
            socket_timeout=1,
            decode_responses=True,
        )

    return _client


def rate_limit(scope: str, limit: int, window_seconds: int):
    def dependency(request: Request) -> None:
        client = get_redis()

        if client is None:
            return

        ip = request.client.host if request.client else "unknown"
        key = f"rl:{scope}:{ip}"

        try:
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.ttl(key)
            count, ttl = pipe.execute()

            if ttl == -1:
                client.expire(key, window_seconds)
                ttl = window_seconds

        except redis.RedisError:
            logger.warning(
                "Rate limiter unavailable; allowing request",
                exc_info=True,
            )
            return

        if count > limit:
            raise HTTPException(
                status_code=429,
                detail="Too many requests",
                headers={"Retry-After": str(max(ttl, 1))},
            )

    return dependency