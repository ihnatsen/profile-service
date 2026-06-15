"""add user_id to accounts

Revision ID: 98dcccf4a615
Revises: 37460802d4f4
Create Date: 2026-05-18 10:16:27.652810
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "98dcccf4a615"
down_revision: Union[str, Sequence[str], None] = "37460802d4f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "accounts",
        sa.Column(
            "user_id",
            sa.UUID(),
            nullable=True,
        ),
    )

    op.create_foreign_key(
        "fk_accounts_user_id_users",
        "accounts",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        "fk_accounts_user_id_users",
        "accounts",
        type_="foreignkey",
    )

    op.drop_column("accounts", "user_id")
