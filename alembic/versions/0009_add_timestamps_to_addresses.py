"""Add created_at and updated_at to addresses

Revision ID: 0009_add_timestamps_to_addresses
Revises: 0008_create_addresses_table
Create Date: 2026-02-23 12:30:00.000000
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "0009_add_timestamps_to_addresses"
down_revision = "0008_create_addresses_table"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "addresses",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column(
        "addresses",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_column("addresses", "updated_at")
    op.drop_column("addresses", "created_at")
