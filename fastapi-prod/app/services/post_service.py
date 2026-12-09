from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.post import Post
from app.models.user import User
from app.schemas.post import PostCreate
from app.core.exceptions import InvalidCredentialsError, UserAlreadyExistsError, PostAlreadyExistsError

async def create_post(db: AsyncSession, current_user: User, payload: PostCreate) -> Post:

    smt = select(Post).where(Post.title == payload.title, Post.author_id == current_user.id)
    result = await db.execute(smt)

    if result.scalars().first():
        raise PostAlreadyExistsError()
    

    post = Post(
        title=payload.title,
        content=payload.content,
        author_id=current_user.id,
    )

    db.add(post)
    await db.commit()
    await db.refresh(post)
    return post

async def list_posts(db: AsyncSession, current_user: User) -> list[Post]:
    result = await db.execute(select(Post).where(Post.author_id == current_user.id).order_by(Post.id.desc()))
    return list(result.scalars().all())