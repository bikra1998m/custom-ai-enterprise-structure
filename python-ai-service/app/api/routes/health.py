"""
Health check endpoints
"""
import logging
from fastapi import APIRouter, Request
from datetime import datetime

from app.core.config import settings
from app.services.vector_store import VectorStoreService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/health")
async def health_check(request: Request):
    """Basic health check"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "python-ai-service",
        "environment": settings.environment
    }

    if hasattr(request.app.state, 'model_loader'):
        model_loader = request.app.state.model_loader
        health_status["models"] = {
            "embedding_model": model_loader.embedding_model is not None,
            "model_name": settings.embedding_model
        }

    return health_status


@router.get("/health/ready")
async def readiness_check(request: Request):
    """Readiness check - verifies all dependencies"""
    checks = {
        "models": False,
        "vector_store": False
    }

    try:
        if hasattr(request.app.state, 'model_loader'):
            model_loader = request.app.state.model_loader
            checks["models"] = model_loader.embedding_model is not None

        vector_store = VectorStoreService()
        checks["vector_store"] = await vector_store.health_check()

    except Exception as e:
        logger.error(f"Readiness check failed: {e}")

    all_healthy = all(checks.values())

    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/health/live")
async def liveness_check():
    """Liveness check - basic service alive check"""
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }