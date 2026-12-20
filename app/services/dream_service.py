"""Reviewable, deterministic memory consolidation."""
from collections import Counter
from typing import Any


class DreamService:
    """Create a proposed digest without changing or deleting source memories."""

    def __init__(self, postgres: Any):
        self.postgres = postgres

    async def dream(self, user_id: str, limit: int = 100) -> dict:
        memories = await self.postgres.get_user_messages(user_id, limit=limit)
        normalized: dict[str, dict] = {}
        for memory in memories:
            text = memory.get("text", "").strip()
            key = " ".join(text.lower().split())
            if key:
                normalized.setdefault(key, memory)

        terms = Counter(
            word.strip(".,!?;:\"'()[]{}").lower()
            for item in normalized.values()
            for word in item.get("text", "").split()
            if len(word.strip(".,!?;:\"'()[]{}").lower()) > 3
        )
        themes = [word for word, _ in terms.most_common(8)]
        return {
            "user_id": user_id,
            "source_count": len(memories),
            "unique_count": len(normalized),
            "duplicate_count": len(memories) - len(normalized),
            "themes": themes,
            "summary": "\n".join(f"- {m['text']}" for m in normalized.values()),
            "source_ids": [m["id"] for m in normalized.values()],
            "mode": "proposal_only",
        }
