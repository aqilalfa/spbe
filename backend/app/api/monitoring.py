"""
System Monitoring and Metrics
Health checks and performance metrics
"""

from fastapi import APIRouter, status
from pydantic import BaseModel
from typing import Dict, Optional
from datetime import datetime
import psutil
import time
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["System"])

# Application start time
app_start_time = time.time()

# Request counter
request_metrics = {
    "total_requests": 0,
    "successful_requests": 0,
    "failed_requests": 0,
    "by_endpoint": {}
}


class HealthResponse(BaseModel):
    """Health check response - Compatible with frontend dashboard"""
    success: bool
    status: str
    timestamp: datetime
    uptime_seconds: float
    version: str
    environment: str
    
    # Frontend-compatible fields for dashboard
    rag_ready: bool
    database: str  # "connected" or "disconnected"
    vector_db: str  # "connected" or "disconnected"
    
    # Detailed services info (optional, for debugging)
    services: Optional[Dict[str, str]] = None


class MetricsResponse(BaseModel):
    """Metrics response"""
    uptime_seconds: float
    total_requests: int
    successful_requests: int
    failed_requests: int
    success_rate: float
    cpu_percent: float
    memory_percent: float
    disk_percent: float


@router.get("/health", response_model=HealthResponse, status_code=status.HTTP_200_OK)
async def health_check():
    """
    Health check endpoint
    Returns system health status
    Compatible with frontend dashboard requirements
    """
    from app.config import settings
    from app.database import Database, VectorDatabase
    
    # Check database connections
    db_connected = Database.db is not None
    vector_db_connected = VectorDatabase.client is not None
    
    # RAG system is ready if both database and vector DB are available
    rag_ready = db_connected and vector_db_connected
    
    db_status = "connected" if db_connected else "disconnected"
    vector_status = "connected" if vector_db_connected else "disconnected"
    
    uptime = time.time() - app_start_time
    
    return HealthResponse(
        success=True,
        status="healthy",
        timestamp=datetime.utcnow(),
        uptime_seconds=uptime,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        rag_ready=rag_ready,
        database=db_status,
        vector_db=vector_status,
        services={
            "api": "healthy",
            "database": "healthy" if db_connected else "unavailable",
            "vector_db": "healthy" if vector_db_connected else "unavailable"
        }
    )


@router.get("/metrics", response_model=MetricsResponse, status_code=status.HTTP_200_OK)
async def get_metrics():
    """
    System metrics endpoint
    Returns performance and usage metrics
    """
    uptime = time.time() - app_start_time
    
    total = request_metrics["total_requests"]
    successful = request_metrics["successful_requests"]
    success_rate = (successful / total * 100) if total > 0 else 0
    
    # System metrics
    cpu_percent = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    return MetricsResponse(
        uptime_seconds=uptime,
        total_requests=total,
        successful_requests=successful,
        failed_requests=request_metrics["failed_requests"],
        success_rate=round(success_rate, 2),
        cpu_percent=cpu_percent,
        memory_percent=memory.percent,
        disk_percent=disk.percent
    )


@router.get("/agentic/status")
async def get_agentic_status():
    """
    Get agentic pipeline configuration and status
    Shows which agents are enabled/disabled based on configuration
    """
    from app.config import settings
    
    try:
        # Agentic pipeline removed - now using simple 4-agent modular pipeline
        return {
            "agentic_pipeline_enabled": False,  # Always False - agentic system removed
            "pipeline_type": "simple_4_agent",
            "active_agents": ["RetrieverAgent", "ReasoningAgent", "JudgeAgent", "EvaluatorAgent"],
            "configuration": {
                "use_agentic_pipeline": False,
                "pipeline": "Direct 4-agent modular pipeline",
            },
            "note": "Agent stats require agentic pipeline to be running with active requests"
        }
    except Exception as e:
        logger.error(f"Error getting agentic status: {e}", exc_info=True)
        return {
            "agentic_pipeline_enabled": False,
            "error": str(e)
        }


def increment_request_count(endpoint: str, success: bool = True):
    """Increment request counters"""
    request_metrics["total_requests"] += 1
    
    if success:
        request_metrics["successful_requests"] += 1
    else:
        request_metrics["failed_requests"] += 1
    
    # Track by endpoint
    if endpoint not in request_metrics["by_endpoint"]:
        request_metrics["by_endpoint"][endpoint] = {"total": 0, "success": 0, "failed": 0}
    
    request_metrics["by_endpoint"][endpoint]["total"] += 1
    if success:
        request_metrics["by_endpoint"][endpoint]["success"] += 1
    else:
        request_metrics["by_endpoint"][endpoint]["failed"] += 1
