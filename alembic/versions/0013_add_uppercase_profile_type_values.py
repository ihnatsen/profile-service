"""replace lowercase profile_type_enum with uppercase values"""

from alembic import op


revision = "0013_replace_profile_type_enum"
down_revision = "0012_add_updated_at_to_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Rename old enum
    op.execute(
        "ALTER TYPE profile_type_enum RENAME TO profile_type_enum_old;"
    )

    # 2. Create new enum with correct values
    op.execute(
        "CREATE TYPE profile_type_enum AS ENUM ('TEMPORARY', 'PERMANENT');"
    )

    # 3. Remove existing default to avoid casting issues
    op.execute(
        "ALTER TABLE users ALTER COLUMN profile_type DROP DEFAULT;"
    )

    # 4. Alter column to use new enum (convert existing values to UPPER)
    op.execute(
        "ALTER TABLE users ALTER COLUMN profile_type "
        "TYPE profile_type_enum "
        "USING UPPER(profile_type::text)::profile_type_enum;"
    )

    # 5. Set new default (uppercase)
    op.execute(
        "ALTER TABLE users ALTER COLUMN profile_type SET DEFAULT "
        "'TEMPORARY'::profile_type_enum;"
    )

    # 6. Drop old enum
    op.execute("DROP TYPE profile_type_enum_old;")


def downgrade() -> None:
    op.execute(
        "ALTER TYPE profile_type_enum RENAME TO profile_type_enum_old;"
    )
    op.execute(
        "CREATE TYPE profile_type_enum AS ENUM ('temporary', 'permanent');"
    )
    op.execute(
        "ALTER TABLE users ALTER COLUMN profile_type DROP DEFAULT;"
    )
    op.execute(
        "ALTER TABLE users ALTER COLUMN profile_type "
        "TYPE profile_type_enum "
        "USING LOWER(profile_type::text)::profile_type_enum;"
    )
    op.execute(
        "ALTER TABLE users ALTER COLUMN profile_type SET DEFAULT "
        "'temporary'::profile_type_enum;"
    )
    op.execute("DROP TYPE profile_type_enum_old;")
