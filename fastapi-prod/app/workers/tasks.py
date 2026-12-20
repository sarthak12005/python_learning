import logging
from typing import Any

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.post import Post

logger = logging.getLogger(__name__)


async def send_welcome_email_task(
    ctx: dict[str, Any],
    user_id: int,
    email: str,
    full_name: str,
) -> dict[str, Any]:
    """Send a welcome email to a newly registered user."""
    logger.info(
        "Sending welcome email to user_id=%s email=%s (%s)",
        user_id,
        email,
        full_name,
    )
    # Integrate an async email provider (e.g. SES, SendGrid, Resend) here.
    return {
        "status": "sent",
        "user_id": user_id,
        "email": email,
    }


async def process_post_published_task(
    ctx: dict[str, Any],
    post_id: int,
    author_id: int,
) -> dict[str, Any]:
    """Run post-creation background work (e.g., indexing, notifications)."""
    async with AsyncSessionLocal() as db:
        post = await db.scalar(select(Post).where(Post.id == post_id))
        if post is None:
            logger.warning(
                "Post %s not found during background processing (author_id=%s)",
                post_id,
                author_id,
            )
            return {"status": "skipped", "post_id": post_id, "reason": "not_found"}

        logger.info(
            "Processed published post_id=%s title=%r author_id=%s",
            post.id,
            post.title,
            author_id,
        )
        return {"status": "processed", "post_id": post.id, "author_id": author_id}


async def cleanup_expired_jobs_cron(ctx: dict[str, Any]) -> dict[str, Any]:
    """Scheduled daily maintenance task."""
    logger.info("Running daily background maintenance cron")
    return {"status": "ok"}
