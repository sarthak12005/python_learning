from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    InvalidCredentialsError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.user import TokenResponse, UserCreate, UserLogin, UserUpdate


async def create_user(db: AsyncSession, payload: UserCreate) -> User:
    """Register a new user with a hashed password."""
    stmt = select(User).where(User.email == payload.email)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise UserAlreadyExistsError()

    new_user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user


async def authenticate_user(db: AsyncSession, payload: UserLogin) -> TokenResponse:
    """Verify user credentials and issue a JWT access token."""
    stmt = select(User).where(User.email == payload.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise InvalidCredentialsError()

    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token)


async def get_users(db: AsyncSession) -> list[User]:
    result = await db.execute(select(User).order_by(User.id.desc()))
    return list(result.scalars().all())

async def update_users(db: AsyncSession, current_user: User, payload: UserUpdate) -> User:
    """Update the current user's profile fields."""
    result = await db.execute(select(User).where(User.id == current_user.id))
    user = result.scalar_one_or_none()
    if not user:
        raise UserNotFoundError()

    update_data = payload.model_dump(exclude_unset=True)

    if "email" in update_data and update_data["email"] != user.email:
        existing = await db.scalar(select(User).where(User.email == update_data["email"]))
        if existing:
            raise UserAlreadyExistsError()
        user.email = update_data["email"]

    if "full_name" in update_data:
        user.full_name = update_data["full_name"]

    if "password" in update_data:
        user.hashed_password = hash_password(update_data["password"])

    await db.commit()
    await db.refresh(user)
    return user


