"""projects

Revision ID: b7f0263dce91
Revises: 3e9d51c7ab20
Create Date: 2026-12-25 17:20:03.618204

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7f0263dce91"
down_revision: Union[str, None] = "3e9d51c7ab20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("slug", sa.String(length=40), primary_key=True),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "project_keys",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("project", sa.String(length=40), nullable=False),
        sa.Column("key_sha256", sa.String(length=64), nullable=False, unique=True),
        sa.Column("created_by", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_by", sa.String(length=255), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_project_keys_project", "project_keys", ["project"])


def downgrade() -> None:
    op.drop_table("project_keys")
    op.drop_table("projects")
