from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from sqlalchemy import text
from app.api.v1.endpoints import users, posts
from app.core.config import get_settings
from app.db.session import engine
from fastapi.responses import JSONResponse
from app.core.exceptions import AppException

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: verify PostgreSQL connection is reachable
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    yield
    # Shutdown: cleanly close connection pool
    await engine.dispose()

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url=None,
        lifespan=lifespan,
    )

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

    @app.get("/health", tags=["System"])
    async def health_check():
        return {"status": "ok"}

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
