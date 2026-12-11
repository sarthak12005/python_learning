from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PostAlreadyExistsError
from app.models.post import Post
from app.models.user import User
from app.schemas.post import PostCreate


async def create_post(
    db: AsyncSession, current_user: User, payload: PostCreate
) -> Post:
    stmt = select(Post.id).where(
        Post.title == payload.title,
        Post.author_id == current_user.id,
    )

    if await db.scalar(stmt) is not None:
        raise PostAlreadyExistsError()

    post = Post(
        title=payload.title,
        content=payload.content,
        author_id=current_user.id,
    )
    db.add(post)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if await db.scalar(stmt) is not None:
            raise PostAlreadyExistsError() from exc
        raise

    await db.refresh(post)
    return post


async def list_posts(
    db: AsyncSession,
    current_user: User,
    limit: int = 50,
    offset: int = 0,
) -> list[Post]:
    """Return one bounded, newest-first page of the user's posts."""
    stmt = (
        select(Post)
        .where(Post.author_id == current_user.id)
        .order_by(Post.id.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())
