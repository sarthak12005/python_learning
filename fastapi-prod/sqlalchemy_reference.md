# SQLAlchemy 2.0 (Async) Quick Reference

A practical reference for SQLAlchemy 2.0 `Result` scalar methods, `AsyncSession` operations, query builders, and SQL functions used in this project.

---

## 1. Scalar & Result Methods (after `result = await db.execute(stmt)`)

When you run `select(User)...`, `result` is a `Result` object containing `Row` tuples (e.g. `(User,)`). Calling scalar methods unwraps the first column from each row.

### Single-Item Scalar Methods

| Method | Return Value | When 0 Rows | When >1 Rows | Best For |
| :--- | :--- | :--- | :--- | :--- |
| `result.scalar()` | `Model \| value \| None` | Returns `None` | Returns **1st** row's value (does not raise) | Quick checks when duplicates don't matter |
| `result.scalar_one()` | `Model \| value` | Raises `NoResultFound` | Raises `MultipleResultsFound` | Queries where a row **must** exist (e.g. `count()`) |
| `result.scalar_one_or_none()` | `Model \| value \| None` | Returns `None` | Raises `MultipleResultsFound` | **Standard lookup by unique key / ID** |

### Multi-Item & `scalars()` Methods

`result.scalars()` returns a `ScalarResult` iterator that unwraps the first column of every row.

| Method | Return Value | When 0 Rows | When >1 Rows | Best For |
| :--- | :--- | :--- | :--- | :--- |
| `result.scalars().all()` | `Sequence[Model \| value]` | Returns `[]` | Returns all items | Listing records (`list(result.scalars().all())`) |
| `result.scalars().first()` | `Model \| value \| None` | Returns `None` | Returns **1st** item | Getting first match (e.g. with `.order_by()` + `.limit(1)`) |
| `result.scalars().one()` | `Model \| value` | Raises `NoResultFound` | Raises `MultipleResultsFound` | Same as `result.scalar_one()` |
| `result.scalars().one_or_none()` | `Model \| value \| None` | Returns `None` | Raises `MultipleResultsFound` | Same as `result.scalar_one_or_none()` |

### Row-Level Methods (when selecting multiple columns, e.g. `select(User.id, User.email)`)

| Method | Return Value | Notes |
| :--- | :--- | :--- |
| `result.all()` | `Sequence[Row]` | All rows as tuple-like `Row` objects |
| `result.first()` | `Row \| None` | First `Row` or `None` |
| `result.one()` | `Row` | Exactly one `Row` (raises on 0 or >1) |
| `result.one_or_none()` | `Row \| None` | One `Row` or `None` (raises on >1) |
| `result.mappings().all()` | `Sequence[RowMapping]` | Dict-like access (`row["email"]`) |
| `result.unique()` | `Result` | Deduplicates ORM objects (required with `joinedload` on collections) |

---

## 2. `AsyncSession` Methods (`db: AsyncSession`)

| Method | What It Does | Example |
| :--- | :--- | :--- |
| `await db.execute(stmt)` | Executes any SQLAlchemy statement and returns `Result` | `res = await db.execute(select(User))` |
| `await db.scalar(stmt)` | Shortcut for `execute(stmt)` + `scalar_one_or_none()` (returns first col of first row or `None`) | `user = await db.scalar(select(User).where(User.id == 1))` |
| `await db.scalars(stmt)` | Shortcut for `execute(stmt)` + `scalars()` | `users = list(await db.scalars(select(User)))` |
| `await db.get(Model, pk)` | Fetches by primary key (uses identity map cache first) | `user = await db.get(User, current_user.id)` |
| `db.add(obj)` | Stages a new ORM instance for `INSERT` (sync, no `await`) | `db.add(new_user)` |
| `db.add_all([...])` | Stages multiple ORM instances for `INSERT` (sync) | `db.add_all([u1, u2])` |
| `await db.delete(obj)` | Marks an ORM instance for `DELETE` | `await db.delete(user)` |
| `await db.flush()` | Sends pending SQL to DB inside current transaction without committing | `await db.flush()` |
| `await db.commit()` | Commits the current transaction to the database | `await db.commit()` |
| `await db.rollback()` | Rolls back uncommitted changes in the current transaction | `await db.rollback()` |
| `await db.refresh(obj)` | Reloads attributes (like DB-generated `id`, `created_at`) from DB | `await db.refresh(new_user)` |

---

## 3. Query Builders (`from sqlalchemy import select, update, delete, insert`)

### `select()`
```python
# Filter, sort, paginate
stmt = (
    select(User)
    .where(User.email.ilike("%@example.com"))
    .order_by(User.id.desc())
    .offset(0)
    .limit(20)
)
```

### `update()` (bulk update without loading objects)
```python
from sqlalchemy import update

stmt = (
    update(User)
    .where(User.id == current_user.id)
    .values(full_name="New Name")
)
await db.execute(stmt)
await db.commit()
```

### `delete()` (bulk delete without loading objects)
```python
from sqlalchemy import delete

stmt = delete(User).where(User.id == current_user.id)
await db.execute(stmt)
await db.commit()
```

### `exists()` (fast existence check)
```python
from sqlalchemy import exists, select

stmt = select(exists().where(User.email == payload.email))
already_exists: bool = await db.scalar(stmt)
```

---

## 4. Filtering & Logical Operators (`from sqlalchemy import and_, or_, not_`)

| Expression | SQL Equivalent | Example |
| :--- | :--- | :--- |
| `.where(cond1, cond2)` | `WHERE cond1 AND cond2` | `.where(Post.author_id == 1, Post.title == "Hi")` |
| `and_(cond1, cond2)` | `cond1 AND cond2` | `.where(and_(User.id > 1, User.email != ""))` |
| `or_(cond1, cond2)` | `cond1 OR cond2` | `.where(or_(User.id == 1, User.id == 2))` |
| `not_(cond)` | `NOT cond` | `.where(not_(User.email.endswith(".test")))` |
| `.in_([...])` | `IN (...)` | `.where(User.id.in_([1, 2, 3]))` |
| `.not_in([...])` | `NOT IN (...)` | `.where(User.id.not_in([1, 2]))` |
| `.is_(None)` / `.is_not(None)` | `IS NULL` / `IS NOT NULL` | `.where(User.full_name.is_not(None))` |
| `.like("%x%")` / `.ilike("%x%")` | `LIKE` / case-insensitive `ILIKE` | `.where(User.email.ilike("%gmail%"))` |
| `.between(a, b)` | `BETWEEN a AND b` | `.where(User.id.between(10, 20))` |

---

## 5. SQL Functions (`from sqlalchemy import func`)

`func` translates Python calls into native SQL functions:

| Function | Purpose | Example |
| :--- | :--- | :--- |
| `func.count()` | Count rows | `await db.scalar(select(func.count(User.id)))` |
| `func.sum(col)` | Sum numeric column | `await db.scalar(select(func.sum(Order.total)))` |
| `func.avg(col)` | Average value | `await db.scalar(select(func.avg(Order.total)))` |
| `func.min(col)` / `func.max(col)` | Minimum / Maximum value | `await db.scalar(select(func.max(User.created_at)))` |
| `func.now()` | Current DB timestamp | `server_default=func.now()` |
| `func.lower(col)` / `func.upper(col)` | Lowercase / Uppercase | `.where(func.lower(User.email) == email.lower())` |
| `func.coalesce(col, fallback)` | First non-NULL value | `select(func.coalesce(User.full_name, "Anonymous"))` |

---

## 6. Eager Loading Relationships (`from sqlalchemy.orm import selectinload, joinedload`)

Async SQLAlchemy **does not allow lazy loading** (accessing `user.posts` without eager loading raises `MissingGreenlet`). Always load relationships explicitly:

| Strategy | How It Works | Best For |
| :--- | :--- | :--- |
| `selectinload(User.posts)` | Runs a second `SELECT ... WHERE user_id IN (...)` | **One-to-many / many-to-many collections** |
| `joinedload(Post.author)` | Uses a SQL `LEFT OUTER JOIN` in the same query | **Many-to-one / one-to-one** (call `.unique()` if used on collections) |

```python
from sqlalchemy.orm import selectinload

stmt = select(User).options(selectinload(User.posts)).where(User.id == 1)
user = await db.scalar(stmt)
```
