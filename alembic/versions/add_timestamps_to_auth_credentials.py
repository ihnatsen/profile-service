"""add created_at and updated_at to auth_credentials

Revision ID: add_timestamps_to_auth_credentials
Revises: 0005_merge_heads
Create Date: 2026-02-11 16:20:00.000000
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "rev002"
down_revision = "0005_merge_heads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add created_at and updated_at columns to auth_credentials."""
    # Add columns with timezone and default now()
    op.add_column(
        "auth_credentials",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column(
        "auth_credentials",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    """Remove columns added in upgrade."""
    op.drop_column("auth_credentials", "updated_at")
    op.drop_column("auth_credentials", "created_at")
