"""API schemas"""
from typing import Optional, Dict, Any
from pydantic import BaseModel, HttpUrl
from datetime import datetime


class InitAuthRequest(BaseModel):
    """Initialize authentication request"""
    redirect_uri: str
    scope: Optional[str] = "openid profile"


class InitAuthResponse(BaseModel):
    """Initialize authentication response"""
    authorization_url: str
    state: str
    job_id: int


class CallbackParams(BaseModel):
    """OAuth callback parameters"""
    code: str
    state: str


class JobStatusResponse(BaseModel):
    """Job status response"""
    job_id: int
    state: str
    status: str
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime
    is_expired: bool


class TokenResponse(BaseModel):
    """Token response"""
    access_token: str
    token_type: str
    expires_in: int
    refresh_token: Optional[str] = None
    scope: Optional[str] = None


class UserInfoResponse(BaseModel):
    """User info response"""
    sub: str
    name: Optional[str] = None
    given_name: Optional[str] = None
    family_name: Optional[str] = None
    middle_name: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None
    birth_date: Optional[str] = None
    address: Optional[Dict[str, Any]] = None
    tin: Optional[str] = None  # Tax Identification Number
    passport: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Error response"""
    detail: str
    error_type: Optional[str] = None
    timestamp: datetime = datetime.utcnow()


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    service: str
    version: str
    timestamp: datetime = datetime.utcnow()


class StatsResponse(BaseModel):
    """Statistics response"""
    total_requests: int
    successful_requests: int
    error_requests: int
    success_rate: float
    average_duration_ms: float
    period_hours: int
