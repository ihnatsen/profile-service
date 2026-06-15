"""add contact us inquiries and marketing subscriptions

Revision ID: 0016_contact_us_inquiries
Revises: 0015_add_consent_version
Create Date: 2026-04-08
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# Revision identifiers, used by Alembic.
revision = "0016_contact_us_inquiries"
down_revision = "0015_add_consent_version"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')
    op.create_table(
        "customer_inquiries",
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("user_name", sa.String(length=120), nullable=False),
        sa.Column("user_email", sa.String(length=255), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column(
            "marketing_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.create_index(
        "ix_customer_inquiries_user_email", "customer_inquiries", ["user_email"]
    )

    op.create_table(
        "marketing_subscriptions",
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True),
    )
    op.create_index(
        "ix_marketing_subscriptions_email",
        "marketing_subscriptions",
        ["email"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_marketing_subscriptions_email", table_name="marketing_subscriptions"
    )
    op.drop_table("marketing_subscriptions")

    op.drop_index("ix_customer_inquiries_user_email", table_name="customer_inquiries")
    op.drop_table("customer_inquiries")
