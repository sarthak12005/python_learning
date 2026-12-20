import logging
from typing import Any

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings
from arq.jobs import Job
from fastapi import Request

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def get_redis_settings() -> RedisSettings:
    """Build ARQ RedisSettings from the configured REDIS_URL."""
    settings = get_settings()
    redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)
    if settings.DEBUG:
        redis_settings.conn_retries = 0
        redis_settings.conn_timeout = 1
    return redis_settings


async def init_arq_pool() -> ArqRedis | None:
    """Create and verify the Redis connection pool for ARQ."""
    settings = get_settings()
    try:
        pool = await create_pool(get_redis_settings())
        await pool.ping()
        logger.info("Connected to Redis task queue at %s", settings.REDIS_URL)
        return pool
    except Exception:
        if not settings.DEBUG:
            logger.exception("Failed to connect to Redis task queue")
            raise
        logger.warning(
            "Redis is unreachable at %s; background queue disabled in DEBUG mode",
            settings.REDIS_URL,
        )
        return None


async def close_arq_pool(pool: ArqRedis | None) -> None:
    """Gracefully close the ARQ Redis connection pool."""
    if pool is not None:
        await pool.aclose()


def get_task_queue(request: Request) -> ArqRedis | None:
    """FastAPI dependency returning the app-scoped ARQ Redis pool."""
    return getattr(request.app.state, "arq_pool", None)


async def enqueue_task(
    pool: ArqRedis | None,
    function_name: str,
    *args: Any,
    **kwargs: Any,
) -> Job | None:
    """Enqueue a background job if the queue pool is available."""
    if pool is None:
        logger.warning("Skipping task %s because task queue is unavailable", function_name)
        return None

    job = await pool.enqueue_job(function_name, *args, **kwargs)
    if job is not None:
        logger.info("Enqueued background task %s (job_id=%s)", function_name, job.job_id)
    return job
