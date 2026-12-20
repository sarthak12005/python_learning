from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from arq.jobs import JobStatus
from fastapi import HTTPException

from app.api.v1.endpoints.jobs import get_job_status
from app.models.user import User
from app.workers.queue import enqueue_task, get_redis_settings
from app.workers.tasks import process_post_published_task, send_welcome_email_task
from app.workers.worker import WorkerSettings


def test_get_redis_settings_uses_configured_dsn():
    settings = get_redis_settings()
    assert settings.host == "localhost"
    assert settings.port == 6379
    assert settings.database == 0


def test_worker_settings_registers_tasks_and_cron():
    assert send_welcome_email_task in WorkerSettings.functions
    assert process_post_published_task in WorkerSettings.functions
    assert len(WorkerSettings.cron_jobs) == 1


@pytest.mark.asyncio
async def test_enqueue_task_skips_gracefully_when_pool_is_none():
    job = await enqueue_task(None, "send_welcome_email_task", 1, "a@b.com", "Alice")
    assert job is None


@pytest.mark.asyncio
async def test_enqueue_task_dispatches_to_arq_pool():
    fake_job = SimpleNamespace(job_id="job-123")
    pool = AsyncMock()
    pool.enqueue_job.return_value = fake_job

    job = await enqueue_task(pool, "send_welcome_email_task", 1, "a@b.com", "Alice")

    assert job is fake_job
    pool.enqueue_job.assert_awaited_once_with(
        "send_welcome_email_task", 1, "a@b.com", "Alice"
    )


@pytest.mark.asyncio
async def test_send_welcome_email_task_returns_sent_status():
    result = await send_welcome_email_task({}, 42, "user@example.com", "Test User")
    assert result == {
        "status": "sent",
        "user_id": 42,
        "email": "user@example.com",
    }


@pytest.mark.asyncio
async def test_process_post_published_task_handles_found_and_missing_post():
    mock_session = AsyncMock()
    mock_session.scalar.return_value = SimpleNamespace(id=10, title="Hello")
    ctx_mgr = MagicMock()
    ctx_mgr.__aenter__ = AsyncMock(return_value=mock_session)
    ctx_mgr.__aexit__ = AsyncMock(return_value=False)

    with patch("app.workers.tasks.AsyncSessionLocal", return_value=ctx_mgr):
        found = await process_post_published_task({}, post_id=10, author_id=1)

    assert found == {"status": "processed", "post_id": 10, "author_id": 1}

    mock_session.scalar.return_value = None
    with patch("app.workers.tasks.AsyncSessionLocal", return_value=ctx_mgr):
        missing = await process_post_published_task({}, post_id=99, author_id=1)

    assert missing == {"status": "skipped", "post_id": 99, "reason": "not_found"}


@pytest.mark.asyncio
async def test_get_job_status_returns_503_when_queue_unavailable():
    with pytest.raises(HTTPException) as exc_info:
        await get_job_status("abc", User(id=1), queue=None)
    assert exc_info.value.status_code == 503


@pytest.mark.asyncio
async def test_get_job_status_returns_complete_result():
    fake_job = AsyncMock()
    fake_job.status.return_value = JobStatus.complete
    fake_job.result_info.return_value = SimpleNamespace(result={"status": "sent"})

    with patch("app.api.v1.endpoints.jobs.Job", return_value=fake_job):
        response = await get_job_status("job-123", User(id=1), queue=AsyncMock())

    assert response.job_id == "job-123"
    assert response.status == "complete"
    assert response.result == {"status": "sent"}
