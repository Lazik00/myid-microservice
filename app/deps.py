"""FastAPI dependencies"""
from typing import AsyncGenerator
from fastapi import Depends                     # 👈 KERAK
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import async_session_maker
from app.core.redis_cache import get_redis_client
from app.repositories.job_repo import JobRepository
from app.repositories.request_log_repo import RequestLogRepository
from app.clients.myid_client import MyIDClient
from app.core.settings import settings          # (agar MyIDClient paramlar bilan qurilsa kerak bo‘ladi)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session"""
    async with async_session_maker() as session:
        yield session  # async with chiqishda avtomatik yopiladi


async def get_redis():
    """Get Redis client"""
    return await get_redis_client()


def get_job_repo(db: AsyncSession = Depends(get_db)) -> JobRepository:                # 👈 FIX
    """Get job repository"""
    return JobRepository(db)


def get_request_log_repo(db: AsyncSession = Depends(get_db)) -> RequestLogRepository: # 👈 FIX
    """Get request log repository"""
    return RequestLogRepository(db)


def get_myid_client() -> MyIDClient:
    """Get MyID client"""
    # Agar MyIDClient sozlamalarsiz qurilsa, pastdagisi yetarli.
    # Parametrlar kerak bo‘lsa, quyidagicha yubor:
    # return MyIDClient(
    #     client_id=settings.MYID_CLIENT_ID,
    #     client_secret=settings.MYID_CLIENT_SECRET,
    #     authorization_url=settings.MYID_AUTHORIZATION_URL,
    #     token_url=settings.MYID_TOKEN_URL,
    #     api_url=settings.MYID_API_URL,
    #     redirect_uri=settings.MYID_REDIRECT_URI,
    # )
    return MyIDClient()
