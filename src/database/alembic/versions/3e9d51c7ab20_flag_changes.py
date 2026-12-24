"""flag changes

Revision ID: 3e9d51c7ab20
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = "3e9d51c7ab20"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "flag_changes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project", sa.String(40), nullable=False),
        sa.Column("key", sa.String(60), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("rollout", sa.String(20), nullable=False),
        sa.Column("percentage", sa.Integer(), nullable=False),
        sa.Column("users", ARRAY(sa.String(255)), nullable=False),
        sa.Column("excluded_users", ARRAY(sa.String(255)), nullable=False),
        sa.Column("changed_by", sa.String(255), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("percentage BETWEEN 0 AND 100", name="percentage_range"),
    )
    op.create_index("ix_flag_changes_flag", "flag_changes", ["project", "key", "id"])


def downgrade() -> None:
    op.drop_table("flag_changes")
