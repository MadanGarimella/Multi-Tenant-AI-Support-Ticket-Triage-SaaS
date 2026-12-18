import time
from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.core.redis import get_redis


async def rate_limit_dependency(
    request: Request,
    key_prefix: str = "rl",
    limit: int | None = None,
    window_seconds: int = 60,
) -> None:
    """Sliding-window rate limiter backed by Redis sorted sets.

    Falls back gracefully (allows request) if Redis is unavailable.
    """
    redis = await get_redis()
    if redis is None:
        return

    max_requests = limit or settings.RATE_LIMIT_PER_MINUTE
    client_ip = request.client.host if request.client else "unknown"
    identifier = getattr(request.state, "user_id", None) or client_ip
    redis_key = f"{key_prefix}:{identifier}"

    now = time.time()
    window_start = now - window_seconds

    try:
        async with redis.pipeline(transaction=True) as pipe:
            pipe.zremrangebyscore(redis_key, 0, window_start)
            pipe.zadd(redis_key, {f"{now}": now})
            pipe.zcard(redis_key)
            pipe.expire(redis_key, window_seconds)
            results = await pipe.execute()

        request_count = results[2]
        if request_count > max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
            )
    except HTTPException:
        raise
    except Exception:
        # Fail open if Redis errors mid-request
        return
