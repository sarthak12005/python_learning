# Implementation Plan: Scalable Core Exceptions & Common HTTP Errors

This guide shows how to replace per-route `try / except` blocks and scattered error strings with a **centralized exception architecture**.

Right now:
- `app/core/exceptions.py` is empty.
- `app/services/user_service.py` defines `UserAlreadyExistsError` inline.
- `app/api/v1/endpoints/users.py` manually catches `UserAlreadyExistsError` and converts it to `HTTPException`.

With the structure below, **services** raise clean domain exceptions, **`app/common/`** holds reusable messages and HTTP exceptions, and **FastAPI's global exception handler** automatically returns consistent JSON responses.

---

## Target Folder Structure

```text
app/
├── common/
│   ├── __init__.py
│   ├── messages.py          # Single source of truth for all error messages
│   └── http_exceptions.py   # Reusable HTTPException helpers (message + status)
├── core/
│   └── exceptions.py        # Base AppException + domain exceptions
└── main.py                  # Registers global exception handlers
```

---

## Step 1: Create `app/common/messages.py`

Keep every user-facing error message in one place so you never duplicate strings across services or routes.

```python
class ErrorMessages:
    # Auth / Users
    USER_ALREADY_EXISTS = "Email is already registered"
    USER_NOT_FOUND = "User not found"
    INVALID_CREDENTIALS = "Invalid email or password"

    # Posts
    POST_NOT_FOUND = "Post not found"
    POST_FORBIDDEN = "You do not have permission to modify this post"

    # Generic
    INTERNAL_SERVER_ERROR = "An unexpected error occurred"
```

---

## Step 2: Create `app/common/http_exceptions.py`

Use this file when you want to raise a ready-made FastAPI `HTTPException` directly (for example, inside `app/api/deps.py` or a route) by passing only the message:

```python
from fastapi import HTTPException, status


def bad_request_exception(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def unauthorized_exception(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def forbidden_exception(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def not_found_exception(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def conflict_exception(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)
```

Also create an empty `app/common/__init__.py` so Python treats `app/common` as a package.

---

## Step 3: Define Domain Exceptions in `app/core/exceptions.py`

Create a base `AppException` that carries `status_code`, `message`, and `error_code`. Services raise these without importing anything from FastAPI (`HTTPException`), keeping business logic decoupled from HTTP.

```python
from fastapi import status
from app.common.messages import ErrorMessages


class AppException(Exception):
    """Base class for all application domain exceptions."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "APP_ERROR",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


# --- Reusable HTTP-mapped base exceptions ---


class NotFoundException(AppException):
    def __init__(self, message: str, error_code: str = "NOT_FOUND") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code=error_code,
        )


class ConflictException(AppException):
    def __init__(self, message: str, error_code: str = "CONFLICT") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code=error_code,
        )


class ForbiddenException(AppException):
    def __init__(self, message: str, error_code: str = "FORBIDDEN") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code=error_code,
        )


class UnauthorizedException(AppException):
    def __init__(self, message: str, error_code: str = "UNAUTHORIZED") -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code=error_code,
        )


# --- Feature-specific exceptions (add new ones here) ---


class UserAlreadyExistsError(ConflictException):
    def __init__(self, message: str = ErrorMessages.USER_ALREADY_EXISTS) -> None:
        super().__init__(message=message, error_code="USER_ALREADY_EXISTS")


class UserNotFoundError(NotFoundException):
    def __init__(self, message: str = ErrorMessages.USER_NOT_FOUND) -> None:
        super().__init__(message=message, error_code="USER_NOT_FOUND")


class PostNotFoundError(NotFoundException):
    def __init__(self, message: str = ErrorMessages.POST_NOT_FOUND) -> None:
        super().__init__(message=message, error_code="POST_NOT_FOUND")
```

---

## Step 4: Register a Global Exception Handler in `app/main.py`

Add an exception handler inside `create_app()` in `app/main.py` so every `AppException` automatically turns into a clean, consistent JSON response:

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import AppException
```

Inside `create_app()`:

```python
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
        },
    )
```

Example API response when `UserAlreadyExistsError` is raised (`409 Conflict`):

```json
{
  "error": "USER_ALREADY_EXISTS",
  "message": "Email is already registered"
}
```

---

## Step 5: Simplify Services and Endpoints

### `app/services/user_service.py`
Remove the local `class UserAlreadyExistsError(Exception)` and import it from `app.core.exceptions`:

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import UserAlreadyExistsError
from app.models.user import User
from app.schemas.user import UserCreate


async def create_user(db: AsyncSession, payload: UserCreate) -> User:
    stmt = select(User).where(User.email == payload.email)
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise UserAlreadyExistsError()

    new_user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=f"hashed_{payload.password}",
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user
```

### `app/api/v1/endpoints/users.py`
Remove the `try / except` block completely — the global handler in `app/main.py` handles `UserAlreadyExistsError` automatically:

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    return await user_service.create_user(db=db, payload=payload)
```

---

## Step 6: Checklist When Adding a New Error Later

1. Add the message string to `app/common/messages.py` (`ErrorMessages`).
2. Add a small subclass in `app/core/exceptions.py` inheriting from `NotFoundException`, `ConflictException`, `ForbiddenException`, etc.
3. `raise YourNewError()` in your service — no `try / except` needed in the endpoint.
4. *(Optional)* If raising directly in a dependency/route, use a helper from `app/common/http_exceptions.py` with `ErrorMessages`.
