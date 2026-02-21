"""
Document repository for database operations
"""
import logging
from typing import Optional, List
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import async_session_maker

logger = logging.getLogger(__name__)


class DocumentRepository:
    """Repository for document database operations"""

    async def get_by_id(self, document_id: str) -> Optional[dict]:
        """Get document by ID"""
        async with async_session_maker() as session:
            result = await session.execute(
                text("SELECT * FROM documents WHERE id = :id"),
                {"id": document_id}
            )
            row = result.fetchone()
            if row:
                return dict(row._mapping)
            return None

    async def get_by_user_id(
            self,
            user_id: str,
            limit: int = 20,
            offset: int = 0
    ) -> List[dict]:
        """Get documents by user ID"""
        async with async_session_maker() as session:
            result = await session.execute(
                text("""
                     SELECT * FROM documents
                     WHERE user_id = :user_id
                     ORDER BY created_at DESC
                         LIMIT :limit OFFSET :offset
                     """),
                {"user_id": user_id, "limit": limit, "offset": offset}
            )
            return [dict(row._mapping) for row in result.fetchall()]

    async def update_status(
            self,
            document_id: str,
            status: str,
            chunk_count: int = None,
            error_message: str = None
    ) -> bool:
        """Update document status"""
        async with async_session_maker() as session:
            params = {
                "id": document_id,
                "status": status,
                "updated_at": datetime.utcnow()
            }

            sql_parts = ["status = :status", "updated_at = :updated_at"]

            if status == "COMPLETED":
                params["processed_at"] = datetime.utcnow()
                sql_parts.append("processed_at = :processed_at")

            if chunk_count is not None:
                params["chunk_count"] = chunk_count
                sql_parts.append("chunk_count = :chunk_count")

            if error_message:
                params["error_message"] = error_message
                sql_parts.append("error_message = :error_message")

            query = f"UPDATE documents SET {', '.join(sql_parts)} WHERE id = :id"

            await session.execute(text(query), params)
            await session.commit()
            return True

    async def delete(self, document_id: str) -> bool:
        """Delete document"""
        async with async_session_maker() as session:
            await session.execute(
                text("DELETE FROM documents WHERE id = :id"),
                {"id": document_id}
            )
            await session.commit()
            return True

    async def get_pending_documents(self, limit: int = 10) -> List[dict]:
        """Get pending documents for processing"""
        async with async_session_maker() as session:
            result = await session.execute(
                text("""
                     SELECT * FROM documents
                     WHERE status = 'PENDING'
                     ORDER BY created_at ASC
                         LIMIT :limit
                     """),
                {"limit": limit}
            )
            return [dict(row._mapping) for row in result.fetchall()]


# Singleton instance
document_repo = DocumentRepository()