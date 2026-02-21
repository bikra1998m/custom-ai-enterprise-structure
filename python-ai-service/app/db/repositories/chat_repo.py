"""
Chat history repository
"""
import logging
from typing import List
from datetime import datetime
import json

from sqlalchemy import text

from app.db.database import async_session_maker

logger = logging.getLogger(__name__)


class ChatRepository:
    """Repository for chat history operations"""

    async def save_message(
            self,
            user_id: str,
            session_id: str,
            message: str,
            response: str,
            sources: List[dict] = None,
            tokens_used: int = 0,
            response_time_ms: int = 0,
            model_used: str = None
    ) -> str:
        """Save a chat message and response"""
        from uuid import uuid4

        async with async_session_maker() as session:
            chat_id = str(uuid4())

            await session.execute(
                text("""
                     INSERT INTO chat_history
                     (id, user_id, session_id, message, response, sources,
                      tokens_used, response_time_ms, model_used, created_at)
                     VALUES
                         (:id, :user_id, :session_id, :message, :response, :sources::jsonb,
                          :tokens_used, :response_time_ms, :model_used, :created_at)
                     """),
                {
                    "id": chat_id,
                    "user_id": user_id,
                    "session_id": session_id,
                    "message": message,
                    "response": response,
                    "sources": json.dumps(sources or []),
                    "tokens_used": tokens_used,
                    "response_time_ms": response_time_ms,
                    "model_used": model_used,
                    "created_at": datetime.utcnow()
                }
            )
            await session.commit()
            return chat_id

    async def get_session_history(
            self,
            session_id: str,
            limit: int = 50
    ) -> List[dict]:
        """Get chat history for a session"""
        async with async_session_maker() as session:
            result = await session.execute(
                text("""
                     SELECT * FROM chat_history
                     WHERE session_id = :session_id
                     ORDER BY created_at ASC
                         LIMIT :limit
                     """),
                {"session_id": session_id, "limit": limit}
            )
            return [dict(row._mapping) for row in result.fetchall()]

    async def get_user_history(
            self,
            user_id: str,
            limit: int = 100,
            offset: int = 0
    ) -> List[dict]:
        """Get chat history for a user"""
        async with async_session_maker() as session:
            result = await session.execute(
                text("""
                     SELECT * FROM chat_history
                     WHERE user_id = :user_id
                     ORDER BY created_at DESC
                         LIMIT :limit OFFSET :offset
                     """),
                {"user_id": user_id, "limit": limit, "offset": offset}
            )
            return [dict(row._mapping) for row in result.fetchall()]

    async def delete_session(self, session_id: str) -> bool:
        """Delete all messages in a session"""
        async with async_session_maker() as session:
            await session.execute(
                text("DELETE FROM chat_history WHERE session_id = :session_id"),
                {"session_id": session_id}
            )
            await session.commit()
            return True


# Singleton instance
chat_repo = ChatRepository()