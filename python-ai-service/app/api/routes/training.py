"""
Training API endpoints
"""
import logging
from uuid import UUID, uuid4
from typing import Optional, List

from fastapi import APIRouter, Request, HTTPException, BackgroundTasks

from app.models.request_models import WebTrainingRequest
from app.models.response_models import TrainingResponse
from app.core.constants import TrainingStatus, JobType
from app.services.web_crawler import WebCrawler
from app.services.document_processor import DocumentProcessor
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStoreService

router = APIRouter()
logger = logging.getLogger(__name__)

training_jobs = {}


@router.post("/web", response_model=TrainingResponse)
async def start_web_training(
        request: Request,
        training_request: WebTrainingRequest,
        background_tasks: BackgroundTasks
):
    """
    Start training from web URL
    """
    try:
        job_id = uuid4()

        job = {
            "id": str(job_id),
            "job_type": JobType.WEB,
            "status": TrainingStatus.PENDING,
            "progress": 0,
            "documents_processed": 0,
            "chunks_created": 0,
            "source_url": str(training_request.url),
            "error_message": None
        }
        training_jobs[str(job_id)] = job

        model_loader = request.app.state.model_loader

        background_tasks.add_task(
            web_training_task,
            job_id=str(job_id),
            url=str(training_request.url),
            depth=training_request.depth,
            max_pages=training_request.max_pages,
            include_paths=training_request.include_paths,
            exclude_paths=training_request.exclude_paths,
            model_loader=model_loader
        )

        return TrainingResponse(
            id=job_id,
            job_type=JobType.WEB,
            status=TrainingStatus.PENDING,
            progress=0,
            documents_processed=0,
            chunks_created=0
        )

    except Exception as e:
        logger.error(f"Web training error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def web_training_task(
        job_id: str,
        url: str,
        depth: int,
        max_pages: int,
        include_paths: Optional[List[str]],
        exclude_paths: Optional[List[str]],
        model_loader
):
    """Background task for web training"""
    try:
        job = training_jobs.get(job_id)
        if not job:
            return

        job["status"] = TrainingStatus.PROCESSING
        logger.info(f"Starting web training job: {job_id} for URL: {url}")

        crawler = WebCrawler()
        doc_processor = DocumentProcessor()
        embedding_service = EmbeddingService(model_loader)
        vector_store = VectorStoreService()

        pages = await crawler.crawl(
            start_url=url,
            max_depth=depth,
            max_pages=max_pages,
            include_paths=include_paths,
            exclude_paths=exclude_paths
        )

        total_pages = len(pages)
        total_chunks = 0

        for idx, page in enumerate(pages):
            try:
                job["progress"] = int((idx / total_pages) * 100)
                job["documents_processed"] = idx + 1

                chunks = await doc_processor.chunk_text(page["content"])

                if chunks:
                    embeddings = await embedding_service.embed_texts(
                        [chunk['text'] for chunk in chunks]
                    )

                    # Replace older vectors for the same page URL to avoid duplicate retrieval noise.
                    await vector_store.delete_by_source(
                        source=page["url"],
                        collection_name="web_content"
                    )

                    doc_id = str(uuid4())
                    await vector_store.add_documents(
                        document_id=doc_id,
                        chunks=chunks,
                        embeddings=embeddings,
                        metadata={
                            "source": page["url"],
                            "title": page.get("title", ""),
                            "file_type": "html",
                            "training_job_id": job_id
                        },
                        collection_name="web_content"
                    )

                    total_chunks += len(chunks)
                    job["chunks_created"] = total_chunks

            except Exception as e:
                logger.warning(f"Failed to process page {page['url']}: {e}")
                continue

        job["status"] = TrainingStatus.COMPLETED
        job["progress"] = 100
        logger.info(f"Web training completed: {job_id}, {total_pages} pages, {total_chunks} chunks")

    except Exception as e:
        logger.error(f"Web training failed: {e}")
        if job_id in training_jobs:
            training_jobs[job_id]["status"] = TrainingStatus.FAILED
            training_jobs[job_id]["error_message"] = str(e)


@router.get("/jobs/{job_id}", response_model=TrainingResponse)
async def get_training_status(job_id: str):
    """
    Get training job status
    """
    job = training_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Training job not found")

    return TrainingResponse(
        id=UUID(job["id"]),
        job_type=job["job_type"],
        status=job["status"],
        progress=job["progress"],
        documents_processed=job["documents_processed"],
        chunks_created=job["chunks_created"],
        error_message=job.get("error_message")
    )


@router.get("/jobs")
async def list_training_jobs():
    """
    List all training jobs
    """
    return [
        TrainingResponse(
            id=UUID(job["id"]),
            job_type=job["job_type"],
            status=job["status"],
            progress=job["progress"],
            documents_processed=job["documents_processed"],
            chunks_created=job["chunks_created"],
            error_message=job.get("error_message")
        )
        for job in training_jobs.values()
    ]


@router.delete("/jobs/{job_id}")
async def delete_training_job(job_id: str):
    """
    Delete in-memory training job state
    """
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail="Training job not found")

    deleted = training_jobs.pop(job_id)
    return {
        "status": "deleted",
        "job_id": job_id,
        "previous_status": deleted.get("status")
    }


@router.delete("/web-source")
async def delete_web_source(url: str):
    """
    Delete vectors stored for a trained web source URL
    """
    try:
        vector_store = VectorStoreService()
        deleted_chunks = await vector_store.delete_by_source(
            source=url,
            collection_name="web_content"
        )
        return {
            "status": "deleted",
            "source_url": url,
            "deleted_chunks": deleted_chunks
        }
    except Exception as e:
        logger.error(f"Failed to delete web source {url}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
