"""
Document processing API endpoints
"""
import logging
import os
from uuid import UUID, uuid4
from typing import Optional

from fastapi import APIRouter, Request, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.constants import DocumentStatus, SUPPORTED_FILE_TYPES
from app.services.document_processor import DocumentProcessor
from app.services.embedding_service import EmbeddingService
from app.services.vector_store import VectorStoreService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/process")
async def process_document(
        request: Request,
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        document_id: str = Form(...)
):
    """
    Process an uploaded document and store embeddings
    """
    try:
        file_ext = file.filename.split('.')[-1].lower() if file.filename else ""
        if file_ext not in SUPPORTED_FILE_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_ext}"
            )

        content = await file.read()

        model_loader = request.app.state.model_loader

        background_tasks.add_task(
            process_document_task,
            document_id=document_id,
            filename=file.filename,
            content=content,
            file_type=file_ext,
            model_loader=model_loader
        )

        return JSONResponse(
            status_code=202,
            content={
                "status": "processing",
                "document_id": document_id,
                "message": "Document processing started"
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Document processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def process_document_task(
        document_id: str,
        filename: str,
        content: bytes,
        file_type: str,
        model_loader
):
    """Background task to process document"""
    try:
        logger.info(f"Processing document: {document_id}")

        doc_processor = DocumentProcessor()
        embedding_service = EmbeddingService(model_loader)
        vector_store = VectorStoreService()

        text = await doc_processor.extract_text(content, file_type)

        if not text.strip():
            logger.warning(f"No text extracted from document: {document_id}")
            return {"status": "failed", "error": "No text content found"}

        chunks = await doc_processor.chunk_text(text)
        logger.info(f"Created {len(chunks)} chunks for document: {document_id}")

        embeddings = await embedding_service.embed_texts([chunk['text'] for chunk in chunks])

        await vector_store.add_documents(
            document_id=document_id,
            chunks=chunks,
            embeddings=embeddings,
            metadata={
                "source": filename,
                "file_type": file_type
            }
        )

        logger.info(f"Document processed successfully: {document_id}")
        return {
            "status": "completed",
            "chunk_count": len(chunks)
        }

    except Exception as e:
        logger.error(f"Document processing failed: {e}")
        return {"status": "failed", "error": str(e)}


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """
    Delete a document and its embeddings from vector store
    """
    try:
        vector_store = VectorStoreService()
        await vector_store.delete_document(document_id)

        return {"status": "deleted", "document_id": document_id}

    except Exception as e:
        logger.error(f"Document deletion error: {e}")
        raise HTTPException(status_code=500, detail=str(e))