"""Main FastAPI application"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app
import time

from app.core.settings import settings
from app.logging_conf import setup_logging, logger
from app.metrics import request_count, request_duration, error_count
from app.api.router import router as api_router
from app.db.session import engine
from app.db.base import Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting MyID Microservice")

    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    # Shutdown
    logger.info("Shutting down MyID Microservice")
    await engine.dispose()


# Initialize app
app = FastAPI(
    title="MyID OAuth2 Microservice",
    description="Microservice for MyID OAuth2 authentication",
    version="1.0.0",
    lifespan=lifespan,
    debug=settings.APP_DEBUG,
)

# Setup logging
setup_logging()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and track metrics"""
    start_time = time.time()

    # Process request
    try:
        response = await call_next(request)
        duration = (time.time() - start_time) * 1000

        # Update metrics
        request_count.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()

        request_duration.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)

        # Log request
        logger.info(
            "Request completed",
            extra={
                "method": request.method,
                "path": str(request.url.path),
                "status_code": response.status_code,
                "duration_ms": duration,
                "client_ip": request.client.host if request.client else None,
            }
        )

        return response

    except Exception as e:
        duration = (time.time() - start_time) * 1000

        # Update error metrics
        error_count.labels(
            method=request.method,
            endpoint=request.url.path,
            error_type=type(e).__name__
        ).inc()

        logger.error(
            f"Request failed: {str(e)}",
            extra={
                "method": request.method,
                "path": str(request.url.path),
                "duration_ms": duration,
                "error": str(e),
            },
            exc_info=True
        )

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"}
        )


# Health check
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "myid-microservice",
        "version": "1.0.0"
    }


# Metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Include API router
app.include_router(api_router, prefix="/api/v1", tags=["OAuth2"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.APP_DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
