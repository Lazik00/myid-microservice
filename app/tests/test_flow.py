"""OAuth flow tests"""
import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock
from app.main import app


@pytest.mark.asyncio
async def test_init_auth():
    """Test authentication initialization"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        with patch("app.api.router.get_job_repo") as mock_repo:
            # Mock job repository
            mock_job = MagicMock()
            mock_job.id = 1
            mock_job.state = "test_state_123"
            mock_job.code_verifier = "test_verifier"
            mock_job.redirect_uri = "http://localhost/callback"

            mock_repo_instance = AsyncMock()
            mock_repo_instance.create.return_value = mock_job
            mock_repo.return_value = mock_repo_instance

            # Make request
            response = await client.post(
                "/api/v1/auth/init",
                json={
                    "redirect_uri": "http://localhost/callback",
                    "scope": "openid profile"
                }
            )

    assert response.status_code == 200
    data = response.json()
    assert "authorization_url" in data
    assert "state" in data
    assert "job_id" in data


@pytest.mark.asyncio
async def test_get_job_status_not_found():
    """Test getting status of non-existent job"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        with patch("app.api.router.get_job_repo") as mock_repo:
            # Mock job repository to return None
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_by_id.return_value = None
            mock_repo.return_value = mock_repo_instance

            response = await client.get("/api/v1/auth/status/999")

    assert response.status_code == 404
    data = response.json()
    assert "detail" in data


@pytest.mark.asyncio
async def test_get_job_status_success():
    """Test getting job status successfully"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        with patch("app.api.router.get_job_repo") as mock_repo:
            # Mock job
            mock_job = MagicMock()
            mock_job.id = 1
            mock_job.state = "test_state"
            mock_job.status = "pending"
            mock_job.result_data = None
            mock_job.error_message = None
            mock_job.created_at = "2025-11-12T00:00:00"
            mock_job.updated_at = "2025-11-12T00:00:00"
            mock_job.expires_at = "2025-11-12T01:00:00"
            mock_job.is_expired.return_value = False

            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_by_id.return_value = mock_job
            mock_repo.return_value = mock_repo_instance

            response = await client.get("/api/v1/auth/status/1")

    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == 1
    assert data["status"] == "pending"
    assert data["is_expired"] is False


@pytest.mark.asyncio
async def test_cleanup_expired_jobs():
    """Test cleaning up expired jobs"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        with patch("app.api.router.get_job_repo") as mock_repo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.delete_expired.return_value = 5
            mock_repo.return_value = mock_repo_instance

            response = await client.post("/api/v1/cleanup/jobs")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["deleted_count"] == 5


@pytest.mark.asyncio
async def test_get_stats():
    """Test getting service statistics"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        with patch("app.api.router.get_request_log_repo") as mock_repo:
            mock_repo_instance = AsyncMock()
            mock_repo_instance.get_stats.return_value = {
                "total_requests": 100,
                "successful_requests": 95,
                "error_requests": 5,
                "success_rate": 95.0,
                "average_duration_ms": 150.5,
                "period_hours": 24,
            }
            mock_repo.return_value = mock_repo_instance

            response = await client.get("/api/v1/stats")

    assert response.status_code == 200
    data = response.json()
    assert data["total_requests"] == 100
    assert data["success_rate"] == 95.0
    assert data["period_hours"] == 24
