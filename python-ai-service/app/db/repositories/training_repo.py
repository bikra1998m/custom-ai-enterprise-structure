"""
Training job repository
"""
import logging
from typing import List, Optional
from datetime import datetime
import json

from sqlalchemy import text

from app.db.database import async_session_maker

logger = logging.getLogger(__name__)


class TrainingRepository:
    """Repository for training job operations"""

    async def create_job(
            self,
            user_id: str,
            job_type: str,
            source_url: str = None,
            metadata: dict = None
    ) -> str:
        """Create a new training job"""
        from uuid import uuid4

        async with async_session_maker() as session:
            job_id = str(uuid4())

            await session.execute(
                text("""
                     INSERT INTO training_jobs
                     (id, user_id, job_type, source_url, status, progress,
                      documents_processed, chunks_created, metadata, created_at)
                     VALUES
                         (:id, :user_id, :job_type, :source_url, 'PENDING', 0,
                          0, 0, :metadata::jsonb, :created_at)
                     """),
                {
                    "id": job_id,
                    "user_id": user_id,
                    "job_type": job_type,
                    "source_url": source_url,
                    "metadata": json.dumps(metadata or {}),
                    "created_at": datetime.utcnow()
                }
            )
            await session.commit()
            return job_id

    async def get_by_id(self, job_id: str) -> Optional[dict]:
        """Get job by ID"""
        async with async_session_maker() as session:
            result = await session.execute(
                text("SELECT * FROM training_jobs WHERE id = :id"),
                {"id": job_id}
            )
            row = result.fetchone()
            if row:
                return dict(row._mapping)
            return None

    async def update_status(
            self,
            job_id: str,
            status: str,
            progress: int = None,
            documents_processed: int = None,
            chunks_created: int = None,
            error_message: str = None
    ) -> bool:
        """Update job status"""
        async with async_session_maker() as session:
            params = {
                "id": job_id,
                "status": status,
                "updated_at": datetime.utcnow()
            }

            sql_parts = ["status = :status", "updated_at = :updated_at"]

            if progress is not None:
                params["progress"] = progress
                sql_parts.append("progress = :progress")

            if documents_processed is not None:
                params["documents_processed"] = documents_processed
                sql_parts.append("documents_processed = :documents_processed")

            if chunks_created is not None:
                params["chunks_created"] = chunks_created
                sql_parts.append("chunks_created = :chunks_created")

            if error_message:
                params["error_message"] = error_message
                sql_parts.append("error_message = :error_message")

            if status == "PROCESSING":
                params["started_at"] = datetime.utcnow()
                sql_parts.append("started_at = :started_at")

            if status in ["COMPLETED", "FAILED"]:
                params["completed_at"] = datetime.utcnow()
                sql_parts.append("completed_at = :completed_at")

            query = f"UPDATE training_jobs SET {', '.join(sql_parts)} WHERE id = :id"

            await session.execute(text(query), params)
            await session.commit()
            return True

    async def get_by_user_id(
            self,
            user_id: str,
            limit: int = 20,
            offset: int = 0
    ) -> List[dict]:
        """Get jobs by user ID"""
        async with async_session_maker() as session:
            result = await session.execute(
                text("""
                     SELECT * FROM training_jobs
                     WHERE user_id = :user_id
                     ORDER BY created_at DESC
                         LIMIT :limit OFFSET :offset
                     """),
                {"user_id": user_id, "limit": limit, "offset": offset}
            )
            return [dict(row._mapping) for row in result.fetchall()]

    async def get_running_jobs(self, user_id: str = None) -> List[dict]:
        """Get currently running jobs"""
        async with async_session_maker() as session:
            if user_id:
                result = await session.execute(
                    text("""
                         SELECT * FROM training_jobs
                         WHERE status = 'PROCESSING' AND user_id = :user_id
                         """),
                    {"user_id": user_id}
                )
            else:
                result = await session.execute(
                    text("SELECT * FROM training_jobs WHERE status = 'PROCESSING'")
                )
            return [dict(row._mapping) for row in result.fetchall()]


# Singleton instance
training_repo = TrainingRepository()