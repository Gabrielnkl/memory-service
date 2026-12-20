import asyncio

from app.application.memory import MemoryApplication


class MemoryFake:
    async def store_message(self, user_id, text):
        self.stored = (user_id, text)
        return 27

    async def recall_memory(self, user_id, limit):
        return {"user_id": user_id, "recent_messages": [], "limit": limit}

    async def search_memory(self, query, user_id, limit):
        self.search_args = (query, user_id, limit)
        return [{"text": "result"}]


class DreamFake:
    async def dream(self, user_id, limit):
        return {"user_id": user_id, "limit": limit, "mode": "proposal_only"}


def test_store_delegates_to_memory_service():
    memory = MemoryFake()
    app = MemoryApplication(memory, DreamFake())

    result = asyncio.run(app.store("alice", "hello"))

    assert memory.stored == ("alice", "hello")
    assert result == {"message_id": 27, "user_id": "alice"}


def test_search_preserves_user_scope_and_limit():
    memory = MemoryFake()
    app = MemoryApplication(memory, DreamFake())

    result = asyncio.run(app.search("alice", "project details", 4))

    assert memory.search_args == ("project details", "alice", 4)
    assert result["results"] == [{"text": "result"}]


def test_recall_passes_limit():
    app = MemoryApplication(MemoryFake(), DreamFake())

    result = asyncio.run(app.recall("alice", 8))

    assert result["limit"] == 8


def test_dream_delegates_to_consolidation_service():
    app = MemoryApplication(MemoryFake(), DreamFake())

    result = asyncio.run(app.dream("alice", 30))

    assert result == {"user_id": "alice", "limit": 30, "mode": "proposal_only"}
