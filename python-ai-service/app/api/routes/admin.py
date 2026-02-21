"""
Internal admin routes for orchestrator (Spring service).
"""
import logging

from fastapi import APIRouter, HTTPException

from app.api.routes.training import training_jobs
from app.core.constants import DOCUMENTS_COLLECTION, WEB_CONTENT_COLLECTION
from app.services.vector_store import VectorStoreService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/memory/clear")
async def clear_memory(
        clear_documents: bool = True,
        clear_web_content: bool = True,
        clear_jobs: bool = True
):
    """
    Clear vector memory and optional in-memory training jobs.
    """
    try:
        vector_store = VectorStoreService()
        cleared = {}

        if clear_documents:
            cleared[DOCUMENTS_COLLECTION] = await vector_store.clear_collection(DOCUMENTS_COLLECTION)
        if clear_web_content:
            cleared[WEB_CONTENT_COLLECTION] = await vector_store.clear_collection(WEB_CONTENT_COLLECTION)

        deleted_jobs = 0
        if clear_jobs:
            deleted_jobs = len(training_jobs)
            training_jobs.clear()

        return {
            "status": "cleared",
            "collections": cleared,
            "training_jobs_deleted": deleted_jobs
        }
    except Exception as e:
        logger.error(f"Failed to clear memory: {e}")
        raise HTTPException(status_code=500, detail=str(e))

