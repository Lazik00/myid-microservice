"""API router"""
import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import (
    get_db,
    get_redis,
    get_job_repo,
    get_myid_client,
    get_request_log_repo,
)
from app.repositories.job_repo import JobRepository
from app.repositories.request_log_repo import RequestLogRepository
from app.clients.myid_client import MyIDClient, MyIDClientError
from app.core.security import generate_state, generate_code_verifier
from app.core.settings import settings
from app.api.schemas import (
    InitAuthRequest,
    InitAuthResponse,
    CallbackParams,
    JobStatusResponse,
    ErrorResponse,
    StatsResponse,
)
from app.logging_conf import logger
from app.metrics import (
    oauth_jobs_created,
    oauth_jobs_completed,
    oauth_callback_duration,
    active_oauth_jobs,
)

router = APIRouter()


@router.post("/auth/init", response_model=InitAuthResponse)
async def init_auth(
    request: InitAuthRequest,
    db: AsyncSession = Depends(get_db),
    job_repo: JobRepository = Depends(get_job_repo),
    myid_client: MyIDClient = Depends(get_myid_client),
):
    """
    Initialize OAuth2 authentication flow

    Creates a new OAuth job and returns the authorization URL
    """
    try:
        # Generate state and code verifier
        state = generate_state()
        code_verifier = generate_code_verifier()

        # Create job
        job = await job_repo.create(
            state=state,
            code_verifier=code_verifier,
            redirect_uri=request.redirect_uri,
        )

        # Build authorization URL
        auth_url = myid_client.build_authorization_url(
            state=state,
            code_verifier=code_verifier,
            redirect_uri=request.redirect_uri,
            scope=request.scope,
        )

        # Update metrics
        oauth_jobs_created.inc()
        active_oauth_jobs.inc()

        logger.info("Initialized auth flow", extra={
            "job_id": job.id,
            "state": state,
        })

        return InitAuthResponse(
            authorization_url=auth_url,
            state=state,
            job_id=job.id,
        )

    except Exception as e:
        logger.error(f"Failed to initialize auth: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to initialize authentication"
        )


@router.get("/auth/callback")
async def auth_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
    job_repo: JobRepository = Depends(get_job_repo),
    myid_client: MyIDClient = Depends(get_myid_client),
):
    """
    OAuth2 callback endpoint

    Handles the callback from MyID after user authorization
    """
    start_time = time.time()

    try:
        # Find job by state
        job = await job_repo.get_by_state(state)

        if not job:
            logger.warning(f"Job not found for state: {state}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid or expired authentication session"
            )

        # Check if job is expired
        if job.is_expired():
            logger.warning(f"Job expired: {job.id}")
            await job_repo.update_status(
                job,
                status="expired",
                error_message="Authentication session expired"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Authentication session expired"
            )

        # Check if job already processed
        if job.status != "pending":
            logger.warning(f"Job already processed: {job.id} ({job.status})")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Authentication session already processed"
            )

        try:
            # Exchange code for token
            token_data = await myid_client.exchange_code_for_token(
                code=code,
                code_verifier=job.code_verifier,
                redirect_uri=job.redirect_uri,
            )

            # Get user info
            user_info = await myid_client.get_user_info(
                token_data.get("access_token")
            )

            # Combine results
            result_data = {
                "token": token_data,
                "user": user_info,
            }

            # Update job
            await job_repo.update_status(
                job,
                status="completed",
                result_data=result_data,
            )

            # Update metrics
            oauth_jobs_completed.labels(status="completed").inc()
            active_oauth_jobs.dec()

            duration = (time.time() - start_time) * 1000
            oauth_callback_duration.observe(duration)

            logger.info(f"Callback processed successfully: {job.id}", extra={
                "job_id": job.id,
                "duration_ms": duration,
            })

            return {
                "status": "success",
                "message": "Authentication successful",
                "job_id": job.id,
                "state": state,
            }

        except MyIDClientError as e:
            # Update job with error
            await job_repo.update_status(
                job,
                status="failed",
                error_message=str(e),
            )

            # Update metrics
            oauth_jobs_completed.labels(status="failed").inc()
            active_oauth_jobs.dec()

            logger.error(f"MyID client error: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to authenticate with MyID"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Callback error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/auth/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    job_repo: JobRepository = Depends(get_job_repo),
):
    """
    Get OAuth job status

    Returns the current status and results of an OAuth job
    """
    job = await job_repo.get_by_id(job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )

    return JobStatusResponse(
        job_id=job.id,
        state=job.state,
        status=job.status,
        result_data=job.result_data,
        error_message=job.error_message,
        created_at=job.created_at,
        updated_at=job.updated_at,
        expires_at=job.expires_at,
        is_expired=job.is_expired(),
    )


@router.get("/stats", response_model=StatsResponse)
async def get_stats(
    hours: int = Query(24, ge=1, le=168),  # 1 hour to 7 days
    db: AsyncSession = Depends(get_db),
    log_repo: RequestLogRepository = Depends(get_request_log_repo),
):
    """
    Get service statistics

    Returns request statistics for the specified time period
    """
    stats = await log_repo.get_stats(hours=hours)
    return StatsResponse(**stats)


@router.post("/cleanup/jobs")
async def cleanup_expired_jobs(
    db: AsyncSession = Depends(get_db),
    job_repo: JobRepository = Depends(get_job_repo),
):
    """
    Clean up expired OAuth jobs

    Manually trigger cleanup of expired jobs
    """
    deleted_count = await job_repo.delete_expired()

    logger.info(f"Manual cleanup completed: {deleted_count} jobs deleted")

    return {
        "status": "success",
        "deleted_count": deleted_count,
    }


@router.post("/cleanup/logs")
async def cleanup_old_logs(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    log_repo: RequestLogRepository = Depends(get_request_log_repo),
):
    """
    Clean up old request logs

    Manually trigger cleanup of old request logs
    """
    deleted_count = await log_repo.cleanup_old_logs(days=days)

    logger.info(f"Manual log cleanup completed: {deleted_count} logs deleted")

    return {
        "status": "success",
        "deleted_count": deleted_count,
    }
