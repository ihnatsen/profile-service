"""Convert consents.id from integer to UUID

Revision ID: 0007_convert_consents_id_to_uuid
Revises: add_timestamps_to_consents
Create Date: 2026-02-11 17:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0007_convert_consents_id_to_uuid"
down_revision = "add_timestamps_to_consents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure uuid extension is present
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')

    # 1) add new uuid column
    op.add_column(
        "consents",
        sa.Column("id_uuid", sa.UUID(as_uuid=True), nullable=True),
    )

    # 2) populate with generated uuids
    op.execute(
        "UPDATE consents SET id_uuid = uuid_generate_v4() WHERE id_uuid IS NULL;"
    )

    # 3) drop primary key constraint
    op.drop_constraint("consents_pkey", "consents", type_="primary")

    # 4) drop old integer id column
    op.drop_column("consents", "id")

    # 5) rename id_uuid -> id
    op.alter_column("consents", "id_uuid", new_column_name="id")

    # 6) recreate primary key on new UUID id
    op.create_primary_key("consents_pkey", "consents", ["id"])


def downgrade() -> None:
    # Downgrade back to integer id is destructive; keep placeholder columns
    op.add_column("consents", sa.Column("id_old", sa.Integer(), nullable=True))
    op.drop_constraint("consents_pkey", "consents", type_="primary")
    op.alter_column("consents", "id", new_column_name="id_uuid")
    op.create_primary_key("consents_pkey", "consents", ["id_uuid"])
