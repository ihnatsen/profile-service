"""Add address_type_enum and convert addresses.address_type to enum

Revision ID: 0010_add_address_type_enum
Revises: 0009_add_timestamps_to_addresses
Create Date: 2026-02-27 12:00:00.000000
"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "0010_add_address_type_enum"
down_revision = "0009_add_timestamps_to_addresses"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum type if it does not exist, then convert column
    # Use a safe PL/pgSQL block to avoid error if type already exists.
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'address_type_enum') THEN
                CREATE TYPE address_type_enum AS ENUM ('registration', 'billing');
            END IF;
        END$$;
        """
    )

    # Convert existing addresses.address_type to the new enum type.
    # This assumes existing values are compatible (e.g., 'registration'/'billing').
    op.execute(
        "ALTER TABLE addresses ALTER COLUMN address_type TYPE address_type_enum USING address_type::address_type_enum;"
    )


def downgrade() -> None:
    # Convert back to text and drop the enum type (if exists).
    op.execute(
        "ALTER TABLE addresses ALTER COLUMN address_type TYPE VARCHAR USING address_type::text;"
    )
    op.execute("DROP TYPE IF EXISTS address_type_enum;")
