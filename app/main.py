import uvicorn
import asyncio
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from contextlib import asynccontextmanager

from app.api.routes import router
from app.services.memory_service import MemoryService
from app.config import get_settings
from app.application.memory import MemoryApplication
from app.services.dream_service import DreamService



@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.memory_service = MemoryService()
    await app.state.memory_service.postgres.connect()
    app.state.memory_application = MemoryApplication(
        app.state.memory_service, DreamService(app.state.memory_service.postgres)
    )
    retry_task = asyncio.create_task(app.state.memory_service.run_index_retry_loop())
    try:
        yield
    finally:
        retry_task.cancel()
        await asyncio.gather(retry_task, return_exceptions=True)
        await app.state.memory_service.postgres.close()


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)

# routes
app.include_router(router)

# CORS
origins = [origin.strip() for origin in get_settings().cors_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Memory Service API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/ready")
async def readiness_check(request: Request):
    service = request.app.state.memory_service
    try:
        async with service.postgres.engine.connect() as connection:
            await connection.exec_driver_sql("SELECT 1")
    except Exception:
        return Response(content='{"status":"not_ready"}', status_code=503, media_type="application/json")
    return {"status": "ready"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
