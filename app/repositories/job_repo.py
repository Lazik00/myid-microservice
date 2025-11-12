"""OAuth Job repository"""
from typing import Optional, List
from datetime import datetime
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import OAuthJob
from app.logging_conf import logger


class JobRepository:
    """Repository for OAuth job operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        state: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> OAuthJob:
        """Create new OAuth job"""
        job = OAuthJob(
            state=state,
            code_verifier=code_verifier,
            redirect_uri=redirect_uri,
            status="pending",
        )

        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)

        logger.info(f"Created OAuth job: {job.id}", extra={
            "job_id": job.id,
            "state": state,
        })

        return job

    async def get_by_state(self, state: str) -> Optional[OAuthJob]:
        """Get job by state"""
        result = await self.db.execute(
            select(OAuthJob).where(OAuthJob.state == state)
        )
        job = result.scalar_one_or_none()

        if job:
            logger.debug(f"Found job by state: {job.id}", extra={
                "job_id": job.id,
                "state": state,
            })

        return job

    async def get_by_id(self, job_id: int) -> Optional[OAuthJob]:
        """Get job by ID"""
        result = await self.db.execute(
            select(OAuthJob).where(OAuthJob.id == job_id)
        )
        return result.scalar_one_or_none()

    async def update_status(
        self,
        job: OAuthJob,
        status: str,
        result_data: Optional[dict] = None,
        error_message: Optional[str] = None,
    ) -> OAuthJob:
        """Update job status"""
        job.status = status
        job.updated_at = datetime.utcnow()

        if result_data:
            job.result_data = result_data

        if error_message:
            job.error_message = error_message

        await self.db.commit()
        await self.db.refresh(job)

        logger.info(f"Updated job status: {job.id} -> {status}", extra={
            "job_id": job.id,
            "status": status,
            "has_result": result_data is not None,
            "has_error": error_message is not None,
        })

        return job

    async def delete_expired(self) -> int:
        """Delete expired jobs"""
        result = await self.db.execute(
            delete(OAuthJob).where(OAuthJob.expires_at < datetime.utcnow())
        )
        await self.db.commit()

        deleted_count = result.rowcount

        if deleted_count > 0:
            logger.info(f"Deleted {deleted_count} expired jobs")

        return deleted_count

    async def get_pending_jobs(self, limit: int = 100) -> List[OAuthJob]:
        """Get pending jobs"""
        result = await self.db.execute(
            select(OAuthJob)
            .where(OAuthJob.status == "pending")
            .where(OAuthJob.expires_at > datetime.utcnow())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def count_by_status(self, status: str) -> int:
        """Count jobs by status"""
        result = await self.db.execute(
            select(OAuthJob).where(OAuthJob.status == status)
        )
        return len(list(result.scalars().all()))
