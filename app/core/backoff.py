"""Retry and backoff utilities"""
import asyncio
from typing import TypeVar, Callable, Optional
from functools import wraps

from app.core.settings import settings
from app.logging_conf import logger

T = TypeVar('T')


def exponential_backoff(
    max_retries: int = settings.HTTP_MAX_RETRIES,
    base_delay: float = settings.HTTP_RETRY_BACKOFF,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
):
    """Decorator for exponential backoff retry"""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            last_exception = None

            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e

                    if attempt == max_retries - 1:
                        # Last attempt, raise exception
                        logger.error(
                            f"Max retries ({max_retries}) reached for {func.__name__}",
                            extra={
                                "function": func.__name__,
                                "attempt": attempt + 1,
                                "error": str(e),
                            },
                            exc_info=True
                        )
                        raise

                    # Calculate delay
                    delay = min(
                        base_delay * (exponential_base ** attempt),
                        max_delay
                    )

                    logger.warning(
                        f"Retry {attempt + 1}/{max_retries} for {func.__name__} "
                        f"after {delay:.2f}s",
                        extra={
                            "function": func.__name__,
                            "attempt": attempt + 1,
                            "delay": delay,
                            "error": str(e),
                        }
                    )

                    await asyncio.sleep(delay)

            # Should not reach here, but just in case
            if last_exception:
                raise last_exception

        return wrapper

    return decorator


def linear_backoff(
    max_retries: int = settings.HTTP_MAX_RETRIES,
    delay: float = settings.HTTP_RETRY_BACKOFF,
):
    """Decorator for linear backoff retry"""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            last_exception = None

            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e

                    if attempt == max_retries - 1:
                        logger.error(
                            f"Max retries ({max_retries}) reached for {func.__name__}",
                            extra={
                                "function": func.__name__,
                                "attempt": attempt + 1,
                                "error": str(e),
                            },
                            exc_info=True
                        )
                        raise

                    logger.warning(
                        f"Retry {attempt + 1}/{max_retries} for {func.__name__} "
                        f"after {delay}s",
                        extra={
                            "function": func.__name__,
                            "attempt": attempt + 1,
                            "delay": delay,
                            "error": str(e),
                        }
                    )

                    await asyncio.sleep(delay)

            if last_exception:
                raise last_exception

        return wrapper

    return decorator
