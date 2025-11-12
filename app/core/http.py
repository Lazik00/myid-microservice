"""HTTP client utilities"""
import httpx
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

from app.core.settings import settings
from app.logging_conf import logger


class HTTPClient:
    """Async HTTP client with retry and timeout"""

    def __init__(
        self,
        timeout: int = settings.HTTP_TIMEOUT,
        max_retries: int = settings.HTTP_MAX_RETRIES,
    ):
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

    @asynccontextmanager
    async def get_client(self):
        """Get or create HTTP client"""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout),
                follow_redirects=True,
            )
        try:
            yield self._client
        finally:
            pass  # Keep client alive for reuse

    async def close(self):
        """Close HTTP client"""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
    ) -> httpx.Response:
        """Make GET request"""
        async with self.get_client() as client:
            logger.debug(f"GET request to {url}", extra={
                "url": url,
                "params": params,
            })

            response = await client.get(
                url,
                headers=headers,
                params=params,
            )

            logger.debug(f"GET response from {url}", extra={
                "url": url,
                "status_code": response.status_code,
            })

            return response

    async def post(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
    ) -> httpx.Response:
        """Make POST request"""
        async with self.get_client() as client:
            logger.debug(f"POST request to {url}", extra={
                "url": url,
                "has_data": data is not None,
                "has_json": json is not None,
            })

            response = await client.post(
                url,
                headers=headers,
                data=data,
                json=json,
            )

            logger.debug(f"POST response from {url}", extra={
                "url": url,
                "status_code": response.status_code,
            })

            return response


# Global HTTP client instance
http_client = HTTPClient()
