# FastAPI + PostgreSQL Setup & Development Guide

A complete checklist for setting up this project, adding new database models/schemas/endpoints, running migrations, and avoiding common setup errors.

---

## 1. Initial Environment Setup

### 1.1 Install dependencies
Always use `uv` so the `.venv` matches `pyproject.toml` and `uv.lock`:

```powershell
uv sync
```

> **Important:** `pyproject.toml` must include `sqlalchemy[asyncio]` (not plain `sqlalchemy`) so `greenlet` is installed for SQLAlchemy's async engine and Alembic.

### 1.2 Configure `.env`
Create/update `.env` in the project root (`fastapi-prod/.env`):

```env
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_URL_ENCODED_PASSWORD@localhost:5432/python_learning
DEBUG=true
```

- **Driver:** Must start with `postgresql+asyncpg://` (used by `app/db/session.py`).
- **Special characters in password:** URL-encode reserved characters (for example, `@` → `%40`, `#` → `%23`).
- **`DEBUG=true`:** Enables Swagger UI at `/docs` (disabled when `DEBUG=false` in `app/main.py`).
- **`alembic/env.py`:** Escapes `%` as `%%` via `settings.DATABASE_URL.replace("%", "%%")` so Python's `configparser` does not fail on URL-encoded passwords.

### 1.3 Create the PostgreSQL database
Create the database once if it does not exist yet (PostgreSQL 18 default path):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\createdb.exe" -h 127.0.0.1 -p 5432 -U postgres python_learning
```

*(Alternatively, `scripts/setup-local-postgres.ps1` creates a dedicated `fastapi_prod_app` role and `fastapi_prod` database, updates `.env`, and runs migrations.)*

### 1.4 Apply existing migrations
Before running the app or creating new migrations, apply existing migrations:

```powershell
uv run alembic upgrade head
uv run alembic current
```

---

## 2. Project Structure

```text
fastapi-prod/
├── alembic/
│   ├── env.py                 # Injects DATABASE_URL and target_metadata
│   └── versions/              # Migration scripts (0001_initial_users.py, ...)
├── app/
│   ├── api/
│   │   └── v1/
│   │       └── endpoints/     # FastAPI routers (e.g., users.py)
│   ├── core/
│   │   └── config.py          # Pydantic Settings reading .env
│   ├── db/
│   │   ├── base.py            # Central place importing Base + all models for Alembic
│   │   └── session.py         # Async engine, AsyncSessionLocal, get_db()
│   ├── models/                # SQLAlchemy ORM models (database tables)
│   ├── schemas/               # Pydantic models (request/response validation)
│   ├── services/              # Business logic & DB queries
│   └── main.py                # FastAPI app factory, lifespan, router registration
├── .env                       # Local secrets & DATABASE_URL (git-ignored)
└── pyproject.toml             # Dependencies & uv configuration
```

---

## 3. How to Add a New Feature (Models → Migrations → Schemas → Services → Routes)

Follow these 6 steps in order whenever you add a new resource (for example, `Post`).

### Step 1: Define the SQLAlchemy Model (`app/models/`)
Create `app/models/post.py` using SQLAlchemy 2.0 `Mapped` / `mapped_column` style and `Base`:

```python
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from app.models.user import Base


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

### Step 2: Register the Model in `app/db/base.py`
**Do not skip this step.** `alembic/env.py` imports `Base` from `app/db/base.py`. If a model is not imported here, `--autogenerate` will not see its table.

```python
from app.models.user import Base, User  # noqa: F401
from app.models.post import Post  # noqa: F401
```

### Step 3: Generate and Apply the Alembic Migration
Make sure the DB is at `head` first, generate the migration, inspect the generated file in `alembic/versions/`, then apply it:

```powershell
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "create posts table"
uv run alembic upgrade head
```

### Step 4: Define Pydantic Schemas (`app/schemas/`)
Create `app/schemas/post.py` to validate incoming requests and shape outgoing responses:

```python
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class PostCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    author_id: int


class PostResponse(BaseModel):
    id: int
    title: str
    content: str
    author_id: int
    created_at: datetime

    # Required so Pydantic can read attributes from SQLAlchemy ORM instances
    model_config = ConfigDict(from_attributes=True)
```

### Step 5: Write the Service Layer (`app/services/`)
Keep database queries and business logic out of route handlers. Create `app/services/post_service.py`:

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.post import Post
from app.schemas.post import PostCreate


async def create_post(db: AsyncSession, payload: PostCreate) -> Post:
    post = Post(
        title=payload.title,
        content=payload.content,
        author_id=payload.author_id,
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)
    return post


async def list_posts(db: AsyncSession) -> list[Post]:
    result = await db.execute(select(Post).order_by(Post.id.desc()))
    return list(result.scalars().all())
```

### Step 6: Create the Endpoint & Register the Router
Create `app/api/v1/endpoints/posts.py`:

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.schemas.post import PostCreate, PostResponse
from app.services import post_service

router = APIRouter(prefix="/posts", tags=["Posts"])


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    payload: PostCreate,
    db: AsyncSession = Depends(get_db),
):
    return await post_service.create_post(db=db, payload=payload)


@router.get("/", response_model=list[PostResponse])
async def get_posts(db: AsyncSession = Depends(get_db)):
    return await post_service.list_posts(db=db)
```

Then register the router in `app/main.py` inside `create_app()`:

```python
from app.api.v1.endpoints import posts, users

app.include_router(users.router, prefix="/api/v1")
app.include_router(posts.router, prefix="/api/v1")
```

---

## 4. Running the Server, Tests & Linter

```powershell
# Start FastAPI dev server (auto-reload)
uv run fastapi dev app/main.py

# Run tests
uv run pytest

# Check formatting & lint rules
uv run ruff check .
```

When `DEBUG=true` in `.env`, open `http://127.0.0.1:8000/docs` for interactive API docs, or `http://127.0.0.1:8000/health` for the health check.

---

## 5. Common Errors & How to Fix Them

| Error | Cause | Fix |
| :--- | :--- | :--- |
| `FAILED: Target database is not up to date.` | Existing files in `alembic/versions/` haven't been applied to the database yet. | Run `uv run alembic upgrade head` before `alembic revision --autogenerate`. |
| `ModuleNotFoundError: No module named 'greenlet'` | `sqlalchemy` was installed without `[asyncio]`. | Keep `"sqlalchemy[asyncio]>=..."` in `pyproject.toml` and run `uv sync`. |
| `ValueError: invalid interpolation syntax` in `alembic/env.py` | URL-encoded `%` (like `%40`) in `DATABASE_URL` is parsed by `configparser`. | Use `settings.DATABASE_URL.replace("%", "%%")` in `alembic/env.py`. |
| `--autogenerate` creates an empty migration | New model is not imported in `app/db/base.py`. | Import the model in `app/db/base.py` and re-run `--autogenerate`. |
| `sqlalchemy.exc.OperationalError` / auth failure | PostgreSQL isn't running, database doesn't exist, or password has unencoded `@`. | Ensure PostgreSQL is running, DB exists, and `@` is `%40` in `.env`. |
