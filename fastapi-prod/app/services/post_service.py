from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.post import Post
from app.schemas.post import PostCreate
from app.models.user import User

async def create_post(db: AsyncSession, current_user: User, payload: PostCreate) -> Post:
    post = Post(
        title=payload.title,
        content=payload.content,
        author_id=current_user.id,
    )

    db.add(post)
    await db.commit()
    await db.refersh(post)
    return post

async def list_posts(db: AsyncSession) -> list[Post]:
    result = await db.execute(select(Post).order_by(Post.id.desc()))
    return list(result.scalars().all())