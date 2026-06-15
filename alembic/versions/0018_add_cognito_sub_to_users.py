"""add cognito_sub to users

Revision ID: 0018_cognito_sub
Revises: 0017_password_reset_tokens
Create Date: 2026-05-24 00:00:00.000000
"""

import sqlalchemy as sa

from alembic import op

revision = "0018_cognito_sub"
down_revision = "0017_password_reset_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("cognito_sub", sa.String(length=36), nullable=True)
    )
    op.create_index("ix_users_cognito_sub", "users", ["cognito_sub"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_users_cognito_sub", table_name="users")
    op.drop_column("users", "cognito_sub")
