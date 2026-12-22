import logging
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1.endpoints import jobs, patients, posts, users
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.db.session import engine
from app.workers.queue import close_arq_pool, init_arq_pool

logger = logging.getLogger(__name__)
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: verify PostgreSQL connection and initialize Redis task queue
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    app.state.arq_pool = await init_arq_pool()
    yield
    # Shutdown: cleanly close Redis pool and DB connection pool
    await close_arq_pool(getattr(app.state, "arq_pool", None))
    await engine.dispose()

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        start_time = perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "HTTP %s %s failed after %.2f ms",
                request.method,
                request.url.path,
                (perf_counter() - start_time) * 1000,
            )
            raise

        logger.info(
            "HTTP %s %s -> %s (%.2f ms)",
            request.method,
            request.url.path,
            response.status_code,
            (perf_counter() - start_time) * 1000,
        )
        return response

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
        },
    )

    # Register versioned routers
    app.include_router(users.router, prefix="/api/v1")
    app.include_router(posts.router, prefix="/api/v1")
    app.include_router(patients.router, prefix="/api/v1")
    app.include_router(jobs.router, prefix="/api/v1")

    @app.get("/health", tags=["System"])
    async def health_check(request: Request):
        queue_ok = getattr(request.app.state, "arq_pool", None) is not None
        return {
            "status": "ok",
            "queue": "ok" if queue_ok else "unavailable",
        }

    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=settings.PORT,
        reload=settings.DEBUG,
    )
