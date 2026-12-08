from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.user import TokenResponse, UserCreate, UserLogin, UserResponse
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])
DbSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: UserCreate,
    db: DbSession,
):
    return await user_service.create_user(db=db, payload=payload)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login_user(
    payload: UserLogin,
    db: DbSession,
):
    return await user_service.authenticate_user(db=db, payload=payload)


@router.get("/", response_model=list[UserResponse])
async def get_users(db: DbSession):
    return await user_service.get_users(db=db)
