"""Create addresses table

Revision ID: 0008_create_addresses_table
Revises: 0007_convert_consents_id_to_uuid
Create Date: 2026-02-23 12:00:00.000000
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "0008_create_addresses_table"
down_revision = "0007_convert_consents_id_to_uuid"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure uuid extension is present
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')

    op.create_table(
        "addresses",
        sa.Column(
            "id",
            sa.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "address_type",
            sa.Enum("registration", "billing", name="address_type_enum"),
            nullable=False,
        ),
        sa.Column("street", sa.String(length=255), nullable=False),
        sa.Column("house_number", sa.String(length=50), nullable=False),
        sa.Column("apartment", sa.String(length=50), nullable=True),
        sa.Column(
            "country",
            sa.String(length=64),
            nullable=False,
            server_default="Poland",
        ),
        sa.Column("postal_code", sa.String(length=20), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=False),
        sa.Column(
            "user_id",
            sa.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("addresses")
    # Optionally drop enum type; keep for safety in downgrade placeholder
    op.execute("DROP TYPE IF EXISTS address_type_enum;")
