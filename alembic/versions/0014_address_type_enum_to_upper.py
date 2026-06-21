"""Convert address_type_enum labels to UPPERCASE and migrate existing values

Revision ID: 0011_address_type_enum_to_upper
Revises: 0010_add_address_type_enum
Create Date: 2026-03-11 00:00:00.000000
"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "0014_address_type_enum_to_upper"
down_revision = "0013_replace_profile_type_enum"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # We need to change the enum labels from lowercase ('registration',
    # 'billing') to uppercase ('REGISTRATION','BILLING'). Approach:
    # 1. Convert the column to text so we can manipulate values.
    # 2. Drop the old enum type.
    # 3. Create a new enum type with UPPERCASE labels.
    # 4. Convert the column back to the enum using upper(text) mapping.

    # Convert addresses.address_type to plain text
    op.execute(
        (
            "ALTER TABLE addresses ALTER COLUMN address_type TYPE VARCHAR "
            "USING address_type::text;"
        )
    )

    # Drop existing enum type if present
    op.execute("DROP TYPE IF EXISTS address_type_enum;")

    # Create new enum type with uppercase labels
    op.execute(
        (
            "CREATE TYPE address_type_enum AS ENUM ('REGISTRATION', "
            "'BILLING');"
        )
    )

    # Convert column back to the new enum, mapping lowercase values to UPPER
    op.execute(
        (
            "ALTER TABLE addresses ALTER COLUMN address_type TYPE "
            "address_type_enum USING upper(address_type)::address_type_enum;"
        )
    )


def downgrade() -> None:
    # Reverse: convert enum labels back to lowercase
    op.execute(
        (
            "ALTER TABLE addresses ALTER COLUMN address_type TYPE VARCHAR "
            "USING address_type::text;"
        )
    )
    op.execute("DROP TYPE IF EXISTS address_type_enum;")
    op.execute(
        (
            "CREATE TYPE address_type_enum AS ENUM ('registration', "
            "'billing');"
        )
    )
    op.execute(
        (
            "ALTER TABLE addresses ALTER COLUMN address_type TYPE "
            "address_type_enum USING lower(address_type)::address_type_enum;"
        )
    )
