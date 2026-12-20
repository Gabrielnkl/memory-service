"""MCP stdio entry point for the memory service."""
from contextlib import asynccontextmanager
import asyncio
from mcp.server.fastmcp import Context, FastMCP

from app.services.dream_service import DreamService
from app.services.memory_service import MemoryService
from app.application.memory import MemoryApplication
from app.config import get_settings


@asynccontextmanager
async def lifespan(_: FastMCP):
    service = MemoryService()
    await service.postgres.connect()
    retry_task = asyncio.create_task(service.run_index_retry_loop())
    try:
        yield {"application": MemoryApplication(service, DreamService(service.postgres))}
    finally:
        retry_task.cancel()
        await asyncio.gather(retry_task, return_exceptions=True)
        await service.postgres.close()


mcp = FastMCP("memory-service", lifespan=lifespan)


def _services(ctx: Context):
    return ctx.request_context.lifespan_context


@mcp.tool()
async def store_memory(text: str, ctx: Context) -> dict:
    """Persist a memory for the given user."""
    result = await _services(ctx)["application"].store(get_settings().mcp_user_id, text)
    return {**result, "status": "stored"}


@mcp.tool()
async def search_memories(query: str, ctx: Context, limit: int = 5) -> dict:
    """Search semantic memories, scoped to one user."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    return await _services(ctx)["application"].search(get_settings().mcp_user_id, query, limit)


@mcp.tool()
async def recall_recent(ctx: Context) -> dict:
    """Recall recent context for one user."""
    return await _services(ctx)["application"].recall(get_settings().mcp_user_id)


@mcp.tool()
async def dream(ctx: Context, limit: int = 100) -> dict:
    """Build a non-destructive consolidation proposal from stored memories."""
    if not 1 <= limit <= 500:
        raise ValueError("limit must be between 1 and 500")
    return await _services(ctx)["application"].dream(get_settings().mcp_user_id, limit)


if __name__ == "__main__":
    mcp.run(transport="stdio")
