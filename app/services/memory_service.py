import logging
from typing import List, Optional, Dict, Any

from app.db.postgres import PostgresService
from app.db.vector_db import VectorDBService


class MemoryService:
    def __init__(self):
        self.postgres = PostgresService()
        self._vector_db = None
        self.logger = logging.getLogger("MemoryService")

    @property
    def vector_db(self) -> VectorDBService:
        if self._vector_db is None:
            self._vector_db = VectorDBService()
        return self._vector_db

    # ------------------------------------------------------------------
    # Store message
    # ------------------------------------------------------------------
    async def store_message(self, user_id: str, text: str) -> str:
        message_id = await self.postgres.store_message(user_id, text)
        try:
            self.vector_db.store_embedding(user_id, text, message_id)
            await self.postgres.mark_message_indexed(message_id)
        except Exception:
            self.logger.exception("Memory saved but vector indexing failed; message remains pending")
        return message_id

    async def retry_pending_indexes(self, limit: int = 100) -> int:
        pending = await self.postgres.get_pending_index_messages(limit)
        if not pending:
            return 0
        self.vector_db.store_embeddings(pending)
        for message in pending:
            await self.postgres.mark_message_indexed(message["id"])
        return len(pending)

    async def run_index_retry_loop(self, interval_seconds: float = 30) -> None:
        """Retry durable messages that have not made it into the vector index."""
        import asyncio

        while True:
            try:
                count = await self.retry_pending_indexes()
                if count:
                    self.logger.info("Indexed %s pending memories", count)
            except asyncio.CancelledError:
                raise
            except Exception:
                self.logger.exception("Pending vector indexing retry failed")
            await asyncio.sleep(interval_seconds)

    # ------------------------------------------------------------------
    # Recall memory (recent + semantic)
    # ------------------------------------------------------------------
    async def recall_memory(self, user_id: str, limit: int = 5) -> Dict[str, Any]:
        try:
            # 1. Get recent messages
            recent_messages = await self.postgres.get_user_messages(user_id, limit=limit)

            # 2. Use last message as query (if exists)
            similar_memories = []
            if recent_messages:
                last_text = recent_messages[-1].get("text", "")

                if last_text:
                    similar_memories = self.vector_db.search_similar(
                        user_id=user_id,
                        query=last_text,
                        limit=3
                    )

            return {
                "user_id": user_id,
                "recent_messages": recent_messages,
                "similar_memories": similar_memories,
                "context": self._build_context(recent_messages, similar_memories)
            }

        except Exception as e:
            self.logger.error(f"Error recalling memory: {e}")
            raise

    # ------------------------------------------------------------------
    # Search memory
    # ------------------------------------------------------------------
    async def search_memory(
        self,
        query: str,
        user_id: Optional[str] = None,
        limit: int = 5
    ):
        try:
            results = self.vector_db.search_similar(
                user_id=user_id or "",
                query=query,
                limit=limit
            )

            return results

        except Exception as e:
            self.logger.error(f"Error searching memory: {e}")
            raise

    # ------------------------------------------------------------------
    # Build context
    # ------------------------------------------------------------------
    def _build_context(
        self,
        recent_messages: List[Dict],
        similar_memories: List[Dict]
    ) -> str:
        context_parts = []

        if recent_messages:
            context_parts.append("Recent messages:")
            for msg in recent_messages[-3:]:
                context_parts.append(f"- {msg.get('text', '')}")

        if similar_memories:
            context_parts.append("\nRelevant memories:")
            for memory in similar_memories[:2]:
                context_parts.append(f"- {memory.get('text', '')}")

        return "\n".join(context_parts)
