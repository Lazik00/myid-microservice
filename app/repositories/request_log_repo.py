"""Request Log repository"""
from typing import Optional, List
from datetime import datetime, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RequestLog
from app.logging_conf import logger


class RequestLogRepository:
    """Repository for request log operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> RequestLog:
        """Create new request log"""
        log = RequestLog(
            method=method,
            path=path,
            status_code=status_code,
            duration_ms=duration_ms,
            user_agent=user_agent,
            ip_address=ip_address,
            error_message=error_message,
        )

        self.db.add(log)
        await self.db.commit()
        await self.db.refresh(log)

        return log

    async def get_by_id(self, log_id: int) -> Optional[RequestLog]:
        """Get log by ID"""
        result = await self.db.execute(
            select(RequestLog).where(RequestLog.id == log_id)
        )
        return result.scalar_one_or_none()

    async def get_recent(
        self,
        limit: int = 100,
        hours: int = 24,
    ) -> List[RequestLog]:
        """Get recent request logs"""
        since = datetime.utcnow() - timedelta(hours=hours)

        result = await self.db.execute(
            select(RequestLog)
            .where(RequestLog.created_at >= since)
            .order_by(RequestLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_errors(
        self,
        limit: int = 100,
        hours: int = 24,
    ) -> List[RequestLog]:
        """Get error logs"""
        since = datetime.utcnow() - timedelta(hours=hours)

        result = await self.db.execute(
            select(RequestLog)
            .where(RequestLog.created_at >= since)
            .where(RequestLog.status_code >= 400)
            .order_by(RequestLog.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_stats(self, hours: int = 24) -> dict:
        """Get request statistics"""
        since = datetime.utcnow() - timedelta(hours=hours)

        # Total requests
        total_result = await self.db.execute(
            select(func.count(RequestLog.id))
            .where(RequestLog.created_at >= since)
        )
        total = total_result.scalar()

        # Success rate
        success_result = await self.db.execute(
            select(func.count(RequestLog.id))
            .where(RequestLog.created_at >= since)
            .where(RequestLog.status_code < 400)
        )
        success = success_result.scalar()

        # Average duration
        avg_duration_result = await self.db.execute(
            select(func.avg(RequestLog.duration_ms))
            .where(RequestLog.created_at >= since)
        )
        avg_duration = avg_duration_result.scalar() or 0

        # Error count
        error_result = await self.db.execute(
            select(func.count(RequestLog.id))
            .where(RequestLog.created_at >= since)
            .where(RequestLog.status_code >= 400)
        )
        errors = error_result.scalar()

        return {
            "total_requests": total,
            "successful_requests": success,
            "error_requests": errors,
            "success_rate": (success / total * 100) if total > 0 else 0,
            "average_duration_ms": float(avg_duration),
            "period_hours": hours,
        }

    async def cleanup_old_logs(self, days: int = 30) -> int:
        """Clean up old logs"""
        cutoff = datetime.utcnow() - timedelta(days=days)

        result = await self.db.execute(
            select(RequestLog).where(RequestLog.created_at < cutoff)
        )
        logs_to_delete = result.scalars().all()

        for log in logs_to_delete:
            await self.db.delete(log)

        await self.db.commit()

        deleted_count = len(logs_to_delete)

        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old request logs")

        return deleted_count
