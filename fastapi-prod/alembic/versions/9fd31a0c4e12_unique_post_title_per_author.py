"""Enforce unique post titles per author.

Revision ID: 9fd31a0c4e12
Revises: 672f56bb1ac6
Create Date: 2026-12-11 20:50:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "9fd31a0c4e12"
down_revision: str | Sequence[str] | None = "672f56bb1ac6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Enforcing this in the database also protects against concurrent requests.
    op.create_unique_constraint(
        "uq_posts_author_title",
        "posts",
        ["author_id", "title"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_posts_author_title", "posts", type_="unique")
