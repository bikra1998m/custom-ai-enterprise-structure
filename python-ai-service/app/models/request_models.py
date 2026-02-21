"""
Request models (Pydantic)
"""
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl


class ChatRequest(BaseModel):
    """Chat request model"""
    message: str = Field(..., min_length=1, max_length=10000)
    session_id: Optional[UUID] = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2600, ge=1, le=4096)
    top_k: int = Field(default=14, ge=1, le=20)
    stream: bool = False


class WebTrainingRequest(BaseModel):
    """Web training request model"""
    url: HttpUrl
    depth: int = Field(default=2, ge=1, le=5)
    max_pages: int = Field(default=20, ge=1, le=100)
    include_paths: Optional[List[str]] = None
    exclude_paths: Optional[List[str]] = None


class DocumentProcessRequest(BaseModel):
    """Document processing request model"""
    document_id: str
    filename: str
    process_immediately: bool = True

