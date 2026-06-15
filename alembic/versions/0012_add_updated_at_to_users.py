"""add updated_at to users

Revision ID: 0012_add_updated_at_to_users
Revises: 0011_add_user_personal_fields
Create Date: 2026-03-03 12:30:00.000000
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "0012_add_updated_at_to_users"
down_revision = "0011_add_user_personal_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add updated_at column to users table if missing."""
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    try:
        cols = {c["name"] for c in inspector.get_columns("users")}
    except Exception:
        cols = set()

    if "updated_at" not in cols:
        op.add_column(
            "users",
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
        )


def downgrade() -> None:
    try:
        op.drop_column("users", "updated_at")
    except Exception:
        pass
