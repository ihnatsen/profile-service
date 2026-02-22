"""add created_at and updated_at to consents

Revision ID: add_timestamps_to_consents
Revises: 0006_convert_auth_credentials_id_to_uuid
Create Date: 2026-02-11 16:50:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "add_timestamps_to_consents"
down_revision = "0006_convert_auth_credentials_id_to_uuid"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add created_at and updated_at columns to consents."""
    op.add_column(
        "consents",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column(
        "consents",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )


def downgrade() -> None:
    op.drop_column("consents", "updated_at")
    op.drop_column("consents", "created_at")
