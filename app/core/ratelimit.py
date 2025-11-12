"""Rate limiting utilities"""
import time
from typing import Optional
from fastapi import HTTPException, Request, status
from redis.asyncio import Redis

from app.core.settings import settings
from app.logging_conf import logger


class RateLimiter:
    """Token bucket rate limiter using Redis"""

    def __init__(
        self,
        redis: Redis,
        rate: int = settings.RATE_LIMIT_PER_MINUTE,
        burst: int = settings.RATE_LIMIT_BURST,
    ):
        self.redis = redis
        self.rate = rate
        self.burst = burst
        self.interval = 60.0 / rate  # Time between tokens

    async def check_rate_limit(
        self,
        key: str,
        cost: int = 1,
    ) -> bool:
        """Check if request is within rate limit"""
        now = time.time()
        bucket_key = f"ratelimit:{key}"

        # Get current bucket state
        bucket_data = await self.redis.get(bucket_key)

        if bucket_data is None:
            # Initialize new bucket
            tokens = self.burst - cost
            last_update = now

            if tokens < 0:
                return False

            await self.redis.setex(
                bucket_key,
                60,  # TTL 1 minute
                f"{tokens}:{last_update}"
            )
            return True

        # Parse bucket state
        try:
            tokens_str, last_update_str = bucket_data.decode().split(":")
            tokens = float(tokens_str)
            last_update = float(last_update_str)
        except (ValueError, AttributeError):
            # Reset corrupted bucket
            logger.warning(f"Corrupted rate limit bucket: {bucket_key}")
            await self.redis.delete(bucket_key)
            return True

        # Add tokens based on elapsed time
        elapsed = now - last_update
        tokens = min(self.burst, tokens + elapsed / self.interval)

        # Check if enough tokens
        if tokens < cost:
            return False

        # Consume tokens
        tokens -= cost
        await self.redis.setex(
            bucket_key,
            60,
            f"{tokens}:{now}"
        )

        return True

    async def get_client_key(self, request: Request) -> str:
        """Get rate limit key for client"""
        # Use IP address as key
        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        return f"{client_ip}:{path}"


async def rate_limit_middleware(
    request: Request,
    redis: Redis,
) -> None:
    """Rate limiting middleware"""
    limiter = RateLimiter(redis)
    client_key = await limiter.get_client_key(request)

    if not await limiter.check_rate_limit(client_key):
        logger.warning(
            "Rate limit exceeded",
            extra={
                "client_key": client_key,
                "path": request.url.path,
            }
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        )
