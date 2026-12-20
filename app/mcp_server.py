"""MCP stdio entry point for the memory service."""
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.fastmcp import FastMCP

from app.services.dream_service import DreamService
from app.services.memory_service import MemoryService
from app.application.memory import MemoryApplication


@asynccontextmanager
async def lifespan(_: FastMCP):
    service = MemoryService()
    await service.postgres.connect()
    try:
        yield {"application": MemoryApplication(service, DreamService(service.postgres))}
    finally:
        await service.postgres.close()


mcp = FastMCP("memory-service", lifespan=lifespan)


def _services(ctx: Any):
    return ctx.request_context.lifespan_context


@mcp.tool()
async def store_memory(user_id: str, text: str, ctx: Any) -> dict:
    """Persist a memory for the given user."""
    result = await _services(ctx)["application"].store(user_id, text)
    return {**result, "status": "stored"}


@mcp.tool()
async def search_memories(user_id: str, query: str, limit: int = 5, ctx: Any = None) -> dict:
    """Search semantic memories, scoped to one user."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    return await _services(ctx)["application"].search(user_id, query, limit)


@mcp.tool()
async def recall_recent(user_id: str, ctx: Any) -> dict:
    """Recall recent context for one user."""
    return await _services(ctx)["application"].recall(user_id)


@mcp.tool()
async def dream(user_id: str, limit: int = 100, ctx: Any = None) -> dict:
    """Build a non-destructive consolidation proposal from stored memories."""
    if not 1 <= limit <= 500:
        raise ValueError("limit must be between 1 and 500")
    return await _services(ctx)["application"].dream(user_id, limit)


if __name__ == "__main__":
    mcp.run(transport="stdio")
