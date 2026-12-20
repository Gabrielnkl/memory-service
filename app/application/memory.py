"""Transport-independent memory use cases."""
from typing import Any

from app.services.dream_service import DreamService


class MemoryApplication:
    def __init__(self, memory: Any, dream: DreamService):
        self.memory = memory
        self.dream_service = dream

    async def store(self, user_id: str, text: str) -> dict:
        message_id = await self.memory.store_message(user_id, text)
        return {"message_id": message_id, "user_id": user_id}

    async def recall(self, user_id: str, limit: int = 10) -> dict:
        return await self.memory.recall_memory(user_id, limit)

    async def search(self, user_id: str, query: str, limit: int = 5) -> dict:
        results = await self.memory.search_memory(query, user_id, limit)
        return {"query": query, "user_id": user_id, "results": results}

    async def dream(self, user_id: str, limit: int = 100) -> dict:
        return await self.dream_service.dream(user_id, limit)
