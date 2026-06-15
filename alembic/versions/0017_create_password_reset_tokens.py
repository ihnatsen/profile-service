"""create password_reset_tokens table

Revision ID: 0017_create_password_reset_tokens
Revises: 0016_add_contact_us_inquiries_and_marketing_subscriptions
Create Date: 2026-04-22 00:00:00.000000
"""

import sqlalchemy as sa

from alembic import op

revision = "0017_password_reset_tokens"
down_revision = "0016_contact_us_inquiries"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "password_reset_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("token", sa.String(length=64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_password_reset_tokens_token", "password_reset_tokens", ["token"]
    )
    op.create_index(
        "ix_password_reset_tokens_email", "password_reset_tokens", ["email"]
    )


def downgrade() -> None:
    op.drop_index("ix_password_reset_tokens_token", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_email", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")
