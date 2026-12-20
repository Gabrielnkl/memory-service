import asyncio
import logging

import app.services.memory_service as memory_module
from app.services.memory_service import MemoryService


class PostgresFake:
    def __init__(self):
        self.indexed = []
        self.pending = []

    async def store_message(self, user_id, text):
        self.pending.append({"id": 12, "user_id": user_id, "text": text})
        return 12

    async def mark_message_indexed(self, message_id):
        self.indexed.append(message_id)

    async def get_pending_index_messages(self, limit):
        return self.pending[:limit]


class VectorFake:
    def __init__(self, fail=False):
        self.fail = fail
        self.stored = []

    def store_embedding(self, user_id, text, message_id):
        if self.fail:
            raise RuntimeError("temporary vector outage")
        self.stored.append((user_id, text, message_id))

    def store_embeddings(self, memories):
        if self.fail:
            raise RuntimeError("temporary vector outage")
        self.stored.extend(memory["id"] for memory in memories)


def service_with(postgres, vectors):
    service = MemoryService.__new__(MemoryService)
    service.postgres = postgres
    service._vector_db = vectors
    service.logger = logging.getLogger("test")
    return service


def test_store_keeps_postgres_message_when_vector_indexing_fails(caplog):
    postgres = PostgresFake()
    service = service_with(postgres, VectorFake(fail=True))

    result = asyncio.run(service.store_message("alice", "remember this"))

    assert result == 12
    assert postgres.pending == [{"id": 12, "user_id": "alice", "text": "remember this"}]
    assert postgres.indexed == []
    assert "remains pending" in caplog.text


def test_retry_pending_indexes_marks_messages_after_success():
    postgres = PostgresFake()
    postgres.pending = [{"id": 12, "user_id": "alice", "text": "remember this"}]
    vectors = VectorFake()
    service = service_with(postgres, vectors)

    count = asyncio.run(service.retry_pending_indexes())

    assert count == 1
    assert vectors.stored == [12]
    assert postgres.indexed == [12]


def test_vector_database_is_initialized_lazily(monkeypatch):
    class PostgresStub:
        pass

    class VectorStub:
        pass

    monkeypatch.setattr(memory_module, "PostgresService", PostgresStub)
    monkeypatch.setattr(memory_module, "VectorDBService", VectorStub)
    service = MemoryService()

    assert service._vector_db is None
    assert isinstance(service.vector_db, VectorStub)
