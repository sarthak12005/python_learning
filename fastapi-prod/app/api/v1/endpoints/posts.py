from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.post import PostCreate, PostResponse
from app.services import post_service
from app.api.deps import get_current_user, require_roles
from app.models.user import User

router = APIRouter(prefix="/posts", tags=["Posts"])


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    payload: PostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await post_service.create_post(db=db, current_user=current_user, payload=payload)


@router.get("/", response_model=list[PostResponse], status_code=status.HTTP_200_OK)
async def get_posts(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    return await post_service.list_posts(db=db, current_user=current_user)
