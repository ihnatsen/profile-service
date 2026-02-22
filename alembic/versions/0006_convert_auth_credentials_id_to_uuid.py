"""Convert auth_credentials.id from integer to UUID

Revision ID: 0006_convert_auth_credentials_id_to_uuid
Revises: add_timestamps_to_auth_credentials
Create Date: 2026-02-11 16:40:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0006_convert_auth_credentials_id_to_uuid"
down_revision = "add_timestamps_to_auth_credentials"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure uuid extension is present
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')

    # 1) add new uuid column
    op.add_column(
        "auth_credentials",
        sa.Column("id_uuid", sa.UUID(as_uuid=True), nullable=True),
    )

    # 2) populate with generated uuids
    op.execute(
        "UPDATE auth_credentials SET id_uuid = uuid_generate_v4() WHERE id_uuid IS NULL;"
    )

    # 3) drop primary key constraint
    op.drop_constraint("auth_credentials_pkey", "auth_credentials", type_="primary")

    # 4) drop old integer id column
    op.drop_column("auth_credentials", "id")

    # 5) rename id_uuid -> id
    op.alter_column("auth_credentials", "id_uuid", new_column_name="id")

    # 6) recreate primary key on new UUID id
    op.create_primary_key("auth_credentials_pkey", "auth_credentials", ["id"])


def downgrade() -> None:
    # Downgrade back to integer id is destructive; keep placeholder columns
    op.add_column(
        "auth_credentials", sa.Column("id_old", sa.Integer(), nullable=True)
    )
    # Note: we won't try to convert UUID back to integer automatically
    op.drop_constraint("auth_credentials_pkey", "auth_credentials", type_="primary")
    op.alter_column("auth_credentials", "id", new_column_name="id_uuid")
    op.create_primary_key("auth_credentials_pkey", "auth_credentials", ["id_uuid"])
