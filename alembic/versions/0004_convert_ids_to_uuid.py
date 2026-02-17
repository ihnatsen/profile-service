"""Convert integer PK/FKs to UUIDs for users and related tables

Revision ID: 0004_convert_ids_to_uuid
Revises: 0003_create_profile_and_auth_tables
Create Date: 2026-02-11 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0004_convert_ids_to_uuid"
down_revision = "0003_create_profile_and_auth_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure uuid extension
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')

    # 1) Add new uuid columns
    op.add_column(
        "users",
        sa.Column("id_uuid", sa.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "auth_credentials",
        sa.Column(
            "user_id_uuid", sa.UUID(as_uuid=True), nullable=True
        ),
    )
    op.add_column(
        "consents",
        sa.Column("user_id_uuid", sa.UUID(as_uuid=True), nullable=True),
    )

    # 2) Populate users.id_uuid
    op.execute(
        "UPDATE users SET id_uuid = uuid_generate_v4() WHERE id_uuid IS NULL;"
    )

    # 3) Populate related tables user_id_uuid by joining on old integer id
    op.execute(
        (
            "UPDATE auth_credentials SET user_id_uuid = users.id_uuid "
            "FROM users WHERE auth_credentials.user_id = users.id;"
        )
    )
    op.execute(
        (
            "UPDATE consents SET user_id_uuid = users.id_uuid "
            "FROM users WHERE consents.user_id = users.id;"
        )
    )

    # 4) Drop FK constraints referencing users.id (use PL/pgSQL)
    op.execute(
        """
        DO $$
        DECLARE
            cname TEXT;
        BEGIN
            SELECT conname INTO cname FROM pg_constraint
            WHERE conrelid = 'auth_credentials'::regclass
            AND confrelid = 'users'::regclass LIMIT 1;
            IF cname IS NOT NULL THEN
                EXECUTE format(
                    'ALTER TABLE auth_credentials DROP CONSTRAINT %I', cname
                );
            END IF;

            SELECT conname INTO cname FROM pg_constraint
            WHERE conrelid = 'consents'::regclass
            AND confrelid = 'users'::regclass LIMIT 1;
            IF cname IS NOT NULL THEN
                EXECUTE format(
                    'ALTER TABLE consents DROP CONSTRAINT %I', cname
                );
            END IF;
        END $$;
        """
    )

    # 5) Drop primary key on users if exists
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_pkey;")

    # 6) Remove old integer FK columns and id column
    op.drop_column("auth_credentials", "user_id")
    op.drop_column("consents", "user_id")
    op.drop_column("users", "id")

    # 7) Rename uuid columns to replace old names
    op.alter_column("users", "id_uuid", new_column_name="id")
    op.alter_column(
        "auth_credentials", "user_id_uuid", new_column_name="user_id"
    )
    op.alter_column("consents", "user_id_uuid", new_column_name="user_id")

    # 8) Create primary key and foreign keys
    op.create_primary_key("users_pkey", "users", ["id"])
    op.create_foreign_key(
        "auth_credentials_user_id_fkey",
        "auth_credentials",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "consents_user_id_fkey",
        "consents",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    # Downgrade is destructive and must be handled with care.

    # 1) Add back integer id and user_id columns as nullable
    op.add_column(
        "users", sa.Column("id_old", sa.Integer(), nullable=True)
    )
    op.add_column(
        "auth_credentials",
        sa.Column("user_id_old", sa.Integer(), nullable=True),
    )
    op.add_column(
        "consents", sa.Column("user_id_old", sa.Integer(), nullable=True)
    )

    # Note: We cannot reliably convert UUID back to old integers automatically.
    # Keep placeholders to allow manual migration if needed.

    # 2) Drop new FKs and PK
    op.drop_constraint("consents_user_id_fkey", "consents", type_="foreignkey")
    op.drop_constraint(
        "auth_credentials_user_id_fkey", "auth_credentials", type_="foreignkey"
    )
    op.drop_constraint("users_pkey", "users", type_="primary")

    # 3) Rename columns back (keep UUIDs in place)
    op.alter_column("consents", "user_id", new_column_name="user_id_uuid")
    op.alter_column(
        "auth_credentials", "user_id", new_column_name="user_id_uuid"
    )
    op.alter_column("users", "id", new_column_name="id_uuid")

    # 4) Leave id_old and user_id_old as manual conversion targets
    # (Admin must convert and populate integer ids if necessary)
