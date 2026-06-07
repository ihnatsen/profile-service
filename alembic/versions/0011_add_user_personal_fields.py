"""add personal fields to users

Revision ID: 0011_add_user_personal_fields
Revises: 0010_add_address_type_enum, 0ebc0071df89
Create Date: 2026-03-03 12:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0011_add_user_personal_fields"
down_revision = (
    "0010_add_address_type_enum",
    "0ebc0071df89",
)
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add personal info columns to users if they don't already exist
    try:
        inspector = sa.inspect(op.get_bind())
        existing_cols = {c["name"] for c in inspector.get_columns("users")}
    except Exception:
        existing_cols = set()

    if "first_name" not in existing_cols:
        op.add_column(
            "users",
            sa.Column("first_name", sa.String(length=30), nullable=True),
        )
    if "last_name" not in existing_cols:
        op.add_column(
            "users",
            sa.Column("last_name", sa.String(length=30), nullable=True),
        )
    if "middle_name" not in existing_cols:
        op.add_column(
            "users",
            sa.Column("middle_name", sa.String(length=30), nullable=True),
        )
    if "passport_id" not in existing_cols:
        op.add_column(
            "users",
            sa.Column("passport_id", sa.String(length=20), nullable=True),
        )
    if "birth_date" not in existing_cols:
        op.add_column(
            "users",
            sa.Column("birth_date", sa.Date(), nullable=True),
        )

    # Add updated_at timestamp to users (if missing).
    try:
        inspector = sa.inspect(op.get_bind())
        existing_cols = {c["name"] for c in inspector.get_columns(
            "users"
        )}
    except Exception:
        existing_cols = set()

    if 'updated_at' not in existing_cols:
        op.add_column(
            'users',
            sa.Column(
                'updated_at',
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
        )

    # Create index/unique constraint for passport_id if not exists
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    # create index only if column exists and index not present
    try:
        existing = inspector.get_indexes("users")
        names = {idx["name"] for idx in existing}
    except Exception:
        names = set()

    if (
        "uq_users_passport_id" not in names
        and "ix_users_passport_id" not in names
    ):
        op.create_index(
            "ix_users_passport_id",
            "users",
            ["passport_id"],
            unique=True,
        )


def downgrade() -> None:
    try:
        op.drop_index("ix_users_passport_id", table_name="users")
    except Exception:
        pass

    # Drop timestamp column if present, then personal fields
    try:
        op.drop_column('users', 'updated_at')
    except Exception:
        pass

    op.drop_column("users", "birth_date")
    op.drop_column("users", "passport_id")
    op.drop_column("users", "middle_name")
    op.drop_column("users", "last_name")
    op.drop_column("users", "first_name")
