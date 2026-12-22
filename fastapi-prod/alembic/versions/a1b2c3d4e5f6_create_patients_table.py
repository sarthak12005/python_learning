"""create patients table

Revision ID: a1b2c3d4e5f6
Revises: 9fd31a0c4e12
Create Date: 2026-12-22 20:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "9fd31a0c4e12"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the patients table with domain check constraints."""
    op.create_table(
        "patients",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("city", sa.String(length=250), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column(
            "gender",
            sa.Enum("male", "female", "other", name="gender_enum", native_enum=False),
            nullable=False,
        ),
        sa.Column("height", sa.Float(), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("age > 10", name="ck_patients_age_gt_10"),
        sa.CheckConstraint("height > 0", name="ck_patients_height_gt_0"),
        sa.CheckConstraint("weight > 0", name="ck_patients_weight_gt_0"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_patients_id"), "patients", ["id"], unique=False)


def downgrade() -> None:
    """Drop the patients table."""
    op.drop_index(op.f("ix_patients_id"), table_name="patients")
    op.drop_table("patients")
