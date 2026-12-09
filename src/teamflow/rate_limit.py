import ipaddress
import logging

import redis
from fastapi import Depends, HTTPException, Request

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


def _client_ip(request: Request) -> str:
    # Render's public edge overwrites CF-Connecting-IP.
    # Do not use X-Forwarded-For: clients can spoof it.
    forwarded_ip = request.headers.get("cf-connecting-ip")

    if forwarded_ip:
        try:
            return str(ipaddress.ip_address(forwarded_ip.strip()))
        except ValueError:
            logger.warning("Ignoring invalid CF-Connecting-IP header")

    return request.client.host if request.client else "unknown"


def rate_limit(
    scope: str,
    limit: int,
    window_seconds: int,
    *,
    key_dependency=None,
    key_builder=None,
):
    def check_limit(request: Request, identity: str) -> None:
        client = get_redis()

        if client is None:
            return

        key = f"rl:{scope}:{identity}"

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

    if key_dependency is None:

        def dependency(request: Request) -> None:
            check_limit(request, _client_ip(request))

        return dependency

    if key_builder is None:
        raise ValueError("key_builder is required with key_dependency")

    def dependency(
        request: Request,
        identity=Depends(key_dependency),
    ) -> None:
        check_limit(request, str(key_builder(identity)))

    return dependency
