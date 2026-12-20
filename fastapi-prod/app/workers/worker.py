import logging
from typing import Any, ClassVar

from arq import cron
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import engine
from app.workers.queue import get_redis_settings
from app.workers.tasks import (
    cleanup_expired_jobs_cron,
    process_post_published_task,
    send_welcome_email_task,
)

logger = logging.getLogger(__name__)
settings = get_settings()


async def startup(ctx: dict[str, Any]) -> None:
    """Verify database connectivity when the ARQ worker starts."""
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    logger.info("ARQ worker started and database connection verified")


async def shutdown(ctx: dict[str, Any]) -> None:
    """Dispose the database engine when the ARQ worker stops."""
    await engine.dispose()
    logger.info("ARQ worker shut down cleanly")


class WorkerSettings:
    """ARQ worker entrypoint: `uv run arq app.workers.worker.WorkerSettings`."""

    functions: ClassVar[list[Any]] = [
        send_welcome_email_task,
        process_post_published_task,
    ]
    cron_jobs: ClassVar[list[Any]] = [
        cron(cleanup_expired_jobs_cron, hour=2, minute=0),
    ]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = get_redis_settings()
    max_jobs = settings.ARQ_MAX_JOBS
    job_timeout = settings.ARQ_JOB_TIMEOUT
    max_tries = settings.ARQ_MAX_TRIES
