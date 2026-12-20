import asyncio

from app.services.dream_service import DreamService


class PostgresFake:
    def __init__(self, memories):
        self.memories = memories
        self.requested = None

    async def get_user_messages(self, user_id, limit):
        self.requested = (user_id, limit)
        return self.memories


def test_dream_deduplicates_without_mutating_sources():
    memories = [
        {"id": 1, "text": "I prefer concise answers."},
        {"id": 2, "text": "  i PREFER concise answers.  "},
        {"id": 3, "text": "Project uses Python."},
    ]
    postgres = PostgresFake(memories)

    result = asyncio.run(DreamService(postgres).dream("alice", 20))

    assert postgres.requested == ("alice", 20)
    assert result["source_count"] == 3
    assert result["unique_count"] == 2
    assert result["duplicate_count"] == 1
    assert result["source_ids"] == [1, 3]
    assert result["mode"] == "proposal_only"
    assert len(memories) == 3


def test_dream_handles_empty_memories():
    result = asyncio.run(DreamService(PostgresFake([])).dream("alice"))

    assert result["source_count"] == 0
    assert result["unique_count"] == 0
    assert result["duplicate_count"] == 0
    assert result["summary"] == ""
    assert result["themes"] == []
