import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from app.application.memory import MemoryApplication
from app.models.schemas import (
    MessageStoreRequest, MemoryRecallResponse, SearchResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/memories", tags=["memories"])

def get_memory_service(request: Request):
    return request.app.state.memory_application


@router.post("", status_code=status.HTTP_201_CREATED)
async def store_message(
    request: MessageStoreRequest,
    memory_service: MemoryApplication = Depends(get_memory_service),
):
    try:
        return await memory_service.store(request.user_id, request.text)
    except Exception:
        logger.exception("Failed to store memory")
        raise HTTPException(status_code=503, detail="Memory storage is unavailable")


@router.get("/{user_id}/recall", response_model=MemoryRecallResponse)
async def recall_memory(
    user_id: str,
    limit: int = 10,
    memory_service: MemoryApplication = Depends(get_memory_service),
):
    if not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 100")
    try:
        return await memory_service.recall(user_id, limit)
    except Exception:
        logger.exception("Failed to recall memories")
        raise HTTPException(status_code=503, detail="Memory recall is unavailable")


@router.get("/search", response_model=SearchResponse)
async def search_memory(
    q: str,
    user_id: str,
    limit: int = 5,
    memory_service: MemoryApplication = Depends(get_memory_service),
):
    if not q.strip() or not 1 <= limit <= 50:
        raise HTTPException(status_code=422, detail="query must be non-empty and limit between 1 and 50")
    try:
        return await memory_service.search(user_id, q, limit)
    except Exception:
        logger.exception("Failed to search memories")
        raise HTTPException(status_code=503, detail="Memory search is unavailable")
