"""
Response models (Pydantic)
"""
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class Source(BaseModel):
    """Source document reference"""
    document_id: UUID
    document_name: str
    chunk_index: int
    relevance_score: float
    content: str


class ChatResponse(BaseModel):
    """Chat response model"""
    response: str
    sources: List[Source]
    session_id: UUID
    tokens_used: int
    response_time_ms: int


class TrainingResponse(BaseModel):
    """Training job response model"""
    id: UUID
    job_type: str
    status: str
    progress: int
    documents_processed: int
    chunks_created: int
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class DocumentResponse(BaseModel):
    """Document response model"""
    id: UUID
    filename: str
    file_type: str
    status: str
    chunk_count: int
    created_at: datetime
    processed_at: Optional[datetime] = None


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: datetime
    services: dict