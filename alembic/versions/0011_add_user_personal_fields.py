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


def _get_existing_columns(table: str) -> set:
    try:
        inspector = sa.inspect(op.get_bind())
        return {c["name"] for c in inspector.get_columns(table)}
    except Exception:
        return set()


def _get_existing_indexes(table: str) -> set:
    try:
        inspector = sa.inspect(op.get_bind())
        return {idx["name"] for idx in inspector.get_indexes(table)}
    except Exception:
        return set()


def _add_personal_columns(existing_cols: set) -> None:
    str_fields = [
        ("first_name", sa.String(length=30)),
        ("last_name", sa.String(length=30)),
        ("middle_name", sa.String(length=30)),
        ("passport_id", sa.String(length=20)),
    ]
    for col_name, col_type in str_fields:
        if col_name not in existing_cols:
            op.add_column("users", sa.Column(col_name, col_type, nullable=True))

    if "birth_date" not in existing_cols:
        op.add_column("users", sa.Column("birth_date", sa.Date(), nullable=True))


def _add_updated_at(existing_cols: set) -> None:
    if "updated_at" not in existing_cols:
        op.add_column(
            "users",
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
        )


def _add_passport_index(existing_indexes: set) -> None:
    if (
        "uq_users_passport_id" not in existing_indexes
        and "ix_users_passport_id" not in existing_indexes
    ):
        op.create_index(
            "ix_users_passport_id",
            "users",
            ["passport_id"],
            unique=True,
        )


def upgrade() -> None:
    existing_cols = _get_existing_columns("users")
    _add_personal_columns(existing_cols)

    existing_cols = _get_existing_columns("users")
    _add_updated_at(existing_cols)

    existing_indexes = _get_existing_indexes("users")
    _add_passport_index(existing_indexes)


def downgrade() -> None:
    try:
        op.drop_index("ix_users_passport_id", table_name="users")
    except Exception:
        pass

    try:
        op.drop_column("users", "updated_at")
    except Exception:
        pass

    op.drop_column("users", "birth_date")
    op.drop_column("users", "passport_id")
    op.drop_column("users", "middle_name")
    op.drop_column("users", "last_name")
    op.drop_column("users", "first_name")
