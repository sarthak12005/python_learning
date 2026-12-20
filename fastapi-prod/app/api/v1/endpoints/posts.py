from typing import Annotated

from arq.connections import ArqRedis
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.post import PostCreate, PostResponse, PostUpdate
from app.services import post_service
from app.workers.queue import enqueue_task, get_task_queue

router = APIRouter(prefix="/posts", tags=["Posts"])


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    payload: PostCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    queue: Annotated[ArqRedis | None, Depends(get_task_queue)],
):
    post = await post_service.create_post(
        db=db, current_user=current_user, payload=payload
    )
    await enqueue_task(
        queue,
        "process_post_published_task",
        post.id,
        current_user.id,
    )
    return post


@router.get("/", response_model=list[PostResponse], status_code=status.HTTP_200_OK)
async def get_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return await post_service.list_posts(
        db=db,
        current_user=current_user,
        limit=limit,
        offset=offset,
    )


@router.patch("/", response_model=PostResponse, status_code=status.HTTP_200_OK)
async def update_posts(
    payload: PostUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    return await post_service.update_posts(
        db=db,
        current_user=current_user,
        update_payload=payload,
    )
