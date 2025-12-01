"""
YeLLMe Main Application
FastAPI application with all middleware and routes
"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import time

from app.config import settings
from app.database import Database, VectorDatabase
from app.utils.logger import setup_logger
from app.api import auth, monitoring
from app.api.documents import router as documents_router
from app.api.chat import router as chat_router
from app.api.models import router as models_router
from app.api.users import router as users_router
from app.api.spbe import router as spbe_router
from app.api.health_check import router as health_check_router
from app.core.handlers import register_exception_handlers
from app.core.rate_limit import rate_limit_middleware
from app.api.monitoring import increment_request_count

# Setup logger
logger = setup_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    
    try:
        # Connect to MongoDB
        await Database.connect_db()
        
        # Connect to ChromaDB
        await VectorDatabase.connect_chroma()
        
        logger.info("All database connections established")
        
        yield
        
    finally:
        # Shutdown
        logger.info("Shutting down application...")
        await Database.close_db()
        await VectorDatabase.close_chroma()
        logger.info("All connections closed")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
    openapi_url="/api/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan
)


# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.cors_allow_methods_list,
    allow_headers=settings.cors_allow_headers_list,
)


# GZip Middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Register exception handlers
register_exception_handlers(app)


# Include routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(models_router, prefix="/api/v1/models", tags=["models"])
app.include_router(users_router, prefix="/api/v1", tags=["users"])
app.include_router(spbe_router, prefix="/api/v1")  # SPBE features
app.include_router(monitoring.router, prefix="/api")
app.include_router(health_check_router, prefix="/api", tags=["health-check"])


# Rate limiting middleware (if enabled)
if settings.RATE_LIMIT_ENABLED:
    @app.middleware("http")
    async def rate_limiting(request: Request, call_next):
        """Apply rate limiting"""
        return await rate_limit_middleware(request, call_next)


# Request logging and metrics middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests and track metrics"""
    start_time = time.time()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url.path}")
    
    # Process request
    try:
        response = await call_next(request)
        success = response.status_code < 400
    except Exception as e:
        success = False
        raise e
    finally:
        # Track metrics
        increment_request_count(request.url.path, success)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(
        f"Response: {response.status_code} | "
        f"Time: {process_time:.3f}s | "
        f"Path: {request.url.path}"
    )
    
    # Add custom headers
    response.headers["X-Process-Time"] = str(process_time)
    response.headers["X-API-Version"] = settings.APP_VERSION
    
    return response


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/api/docs" if settings.DEBUG else "Documentation disabled in production",
        "health": "/api/health",
        "metrics": "/api/metrics"
    }


# API v1 router placeholder
@app.get("/api/v1", tags=["API"])
async def api_v1_root():
    """API v1 root endpoint"""
    return {
        "message": "YeLLMe API v1",
        "version": "1.0.0",
        "endpoints": {
            "auth": {
                "register": "POST /api/v1/auth/register",
                "login": "POST /api/v1/auth/login",
                "refresh": "POST /api/v1/auth/refresh",
                "me": "GET /api/v1/auth/me",
                "logout": "POST /api/v1/auth/logout",
                "change_password": "POST /api/v1/auth/change-password",
                "update_profile": "PUT /api/v1/auth/profile"
            },
            "documents": {
                "upload": "POST /api/v1/documents/upload",
                "search": "POST /api/v1/documents/search",
                "list": "GET /api/v1/documents",
                "details": "GET /api/v1/documents/{id}",
                "delete": "DELETE /api/v1/documents/{id}",
                "collections": "GET /api/v1/documents/collections/"
            },
            "chat": {
                "conversations": "POST /api/v1/chat/conversations",
                "list_conversations": "GET /api/v1/chat/conversations",
                "get_conversation": "GET /api/v1/chat/conversations/{id}",
                "update_conversation": "PATCH /api/v1/chat/conversations/{id}",
                "delete_conversation": "DELETE /api/v1/chat/conversations/{id}",
                "messages": "GET /api/v1/chat/conversations/{id}/messages",
                "send_message": "POST /api/v1/chat/conversations/{id}/messages",
                "quick_ask": "POST /api/v1/chat/ask"
            },
            "models": "/api/v1/models (coming soon)"
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD,
        log_level=settings.LOG_LEVEL.lower()
    )
