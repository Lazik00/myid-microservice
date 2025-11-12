"""MyID OAuth2 client"""
import time
from typing import Dict, Any, Optional
from urllib.parse import urlencode
import httpx

from app.core.settings import settings
from app.core.http import http_client
from app.core.backoff import exponential_backoff
from app.core.security import generate_code_challenge
from app.logging_conf import logger
from app.metrics import (
    myid_api_calls,
    myid_api_duration,
    myid_api_errors,
)


class MyIDClientError(Exception):
    """MyID client error"""
    pass


class MyIDClient:
    """Client for MyID OAuth2 API"""

    def __init__(self):
        self.client_id = settings.MYID_CLIENT_ID
        self.client_secret = settings.MYID_CLIENT_SECRET
        self.authorization_url = settings.MYID_AUTHORIZATION_URL
        self.token_url = settings.MYID_TOKEN_URL
        self.api_url = settings.MYID_API_URL

    def build_authorization_url(
        self,
        state: str,
        code_verifier: str,
        redirect_uri: str,
        scope: str = "openid profile",
    ) -> str:
        """Build OAuth2 authorization URL with PKCE"""
        code_challenge = generate_code_challenge(code_verifier)

        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "state": state,
            "scope": scope,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }

        url = f"{self.authorization_url}?{urlencode(params)}"

        logger.info("Built authorization URL", extra={
            "state": state,
            "redirect_uri": redirect_uri,
        })

        return url

    @exponential_backoff(max_retries=3)
    async def exchange_code_for_token(
        self,
        code: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> Dict[str, Any]:
        """Exchange authorization code for access token"""
        start_time = time.time()

        try:
            data = {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "code_verifier": code_verifier,
            }

            logger.info("Exchanging code for token", extra={
                "code_length": len(code),
                "redirect_uri": redirect_uri,
            })

            response = await http_client.post(
                self.token_url,
                data=data,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                }
            )

            duration = (time.time() - start_time) * 1000

            # Update metrics
            myid_api_calls.labels(
                endpoint="token",
                status=response.status_code
            ).inc()

            myid_api_duration.labels(endpoint="token").observe(duration)

            if response.status_code != 200:
                error_msg = f"Token exchange failed: {response.status_code}"
                logger.error(error_msg, extra={
                    "status_code": response.status_code,
                    "response": response.text,
                })

                myid_api_errors.labels(
                    endpoint="token",
                    error_type="http_error"
                ).inc()

                raise MyIDClientError(error_msg)

            token_data = response.json()

            logger.info("Successfully exchanged code for token", extra={
                "has_access_token": "access_token" in token_data,
                "has_refresh_token": "refresh_token" in token_data,
            })

            return token_data

        except httpx.HTTPError as e:
            duration = (time.time() - start_time) * 1000
            myid_api_duration.labels(endpoint="token").observe(duration)

            myid_api_errors.labels(
                endpoint="token",
                error_type=type(e).__name__
            ).inc()

            logger.error(f"HTTP error during token exchange: {e}", exc_info=True)
            raise MyIDClientError(f"HTTP error: {e}")

        except Exception as e:
            duration = (time.time() - start_time) * 1000
            myid_api_duration.labels(endpoint="token").observe(duration)

            myid_api_errors.labels(
                endpoint="token",
                error_type=type(e).__name__
            ).inc()

            logger.error(f"Unexpected error during token exchange: {e}", exc_info=True)
            raise MyIDClientError(f"Unexpected error: {e}")

    @exponential_backoff(max_retries=3)
    async def get_user_info(self, access_token: str) -> Dict[str, Any]:
        """Get user info from MyID API"""
        start_time = time.time()

        try:
            logger.info("Fetching user info")

            response = await http_client.get(
                f"{self.api_url}/userinfo",
                headers={
                    "Authorization": f"Bearer {access_token}",
                }
            )

            duration = (time.time() - start_time) * 1000

            # Update metrics
            myid_api_calls.labels(
                endpoint="userinfo",
                status=response.status_code
            ).inc()

            myid_api_duration.labels(endpoint="userinfo").observe(duration)

            if response.status_code != 200:
                error_msg = f"User info fetch failed: {response.status_code}"
                logger.error(error_msg, extra={
                    "status_code": response.status_code,
                    "response": response.text,
                })

                myid_api_errors.labels(
                    endpoint="userinfo",
                    error_type="http_error"
                ).inc()

                raise MyIDClientError(error_msg)

            user_data = response.json()

            logger.info("Successfully fetched user info", extra={
                "has_user_data": bool(user_data),
            })

            return user_data

        except httpx.HTTPError as e:
            duration = (time.time() - start_time) * 1000
            myid_api_duration.labels(endpoint="userinfo").observe(duration)

            myid_api_errors.labels(
                endpoint="userinfo",
                error_type=type(e).__name__
            ).inc()

            logger.error(f"HTTP error during user info fetch: {e}", exc_info=True)
            raise MyIDClientError(f"HTTP error: {e}")

        except Exception as e:
            duration = (time.time() - start_time) * 1000
            myid_api_duration.labels(endpoint="userinfo").observe(duration)

            myid_api_errors.labels(
                endpoint="userinfo",
                error_type=type(e).__name__
            ).inc()

            logger.error(f"Unexpected error during user info fetch: {e}", exc_info=True)
            raise MyIDClientError(f"Unexpected error: {e}")

    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token"""
        start_time = time.time()

        try:
            data = {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }

            logger.info("Refreshing token")

            response = await http_client.post(
                self.token_url,
                data=data,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                }
            )

            duration = (time.time() - start_time) * 1000

            myid_api_calls.labels(
                endpoint="refresh",
                status=response.status_code
            ).inc()

            myid_api_duration.labels(endpoint="refresh").observe(duration)

            if response.status_code != 200:
                error_msg = f"Token refresh failed: {response.status_code}"
                logger.error(error_msg, extra={
                    "status_code": response.status_code,
                })

                myid_api_errors.labels(
                    endpoint="refresh",
                    error_type="http_error"
                ).inc()

                raise MyIDClientError(error_msg)

            return response.json()

        except Exception as e:
            duration = (time.time() - start_time) * 1000
            myid_api_duration.labels(endpoint="refresh").observe(duration)

            myid_api_errors.labels(
                endpoint="refresh",
                error_type=type(e).__name__
            ).inc()

            logger.error(f"Error during token refresh: {e}", exc_info=True)
            raise MyIDClientError(f"Token refresh error: {e}")
