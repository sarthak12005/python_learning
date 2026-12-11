from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import PostAlreadyExistsError
from app.models.user import User
from app.schemas.post import PostCreate
from app.services.post_service import create_post, list_posts


@pytest.mark.asyncio
async def test_create_post_assigns_authenticated_author_and_commits():
    db = AsyncMock()
    db.add = Mock()
    db.scalar.return_value = None
    user = User(id=12)
    payload = PostCreate(title="A post title", content="Post body")

    post = await create_post(db, user, payload)

    assert post.author_id == user.id
    assert post.title == payload.title
    db.add.assert_called_once_with(post)
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once_with(post)


@pytest.mark.asyncio
async def test_create_post_rejects_existing_title_before_insert():
    db = AsyncMock()
    db.scalar.return_value = 4
    payload = PostCreate(title="A post title", content="Post body")

    with pytest.raises(PostAlreadyExistsError):
        await create_post(db, User(id=12), payload)

    db.add.assert_not_called()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_create_post_rolls_back_and_maps_concurrent_duplicate():
    db = AsyncMock()
    db.add = Mock()
    db.scalar.side_effect = [None, 4]
    db.commit.side_effect = IntegrityError("insert", {}, Exception("unique violation"))
    payload = PostCreate(title="A post title", content="Post body")

    with pytest.raises(PostAlreadyExistsError):
        await create_post(db, User(id=12), payload)

    db.rollback.assert_awaited_once()
    db.refresh.assert_not_awaited()


@pytest.mark.asyncio
async def test_list_posts_returns_users_page_in_newest_first_order():
    posts = [SimpleNamespace(id=8), SimpleNamespace(id=7)]
    scalars = Mock()
    scalars.all.return_value = posts
    result = Mock()
    result.scalars.return_value = scalars
    db = AsyncMock()
    db.execute.return_value = result

    returned = await list_posts(db, User(id=12), limit=20, offset=5)

    statement = db.execute.await_args.args[0]
    sql = str(statement.compile(compile_kwargs={"literal_binds": True}))
    assert returned == posts
    assert "LIMIT 20 OFFSET 5" in sql
    assert "ORDER BY posts.id DESC" in sql
