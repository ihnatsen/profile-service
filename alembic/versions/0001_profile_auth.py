"""create users, auth_credentials and consents tables

Revision ID: 0001_profile_auth
Revises:
Create Date: 2025-12-31 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision = "0001_profile_auth"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- ENUMS ---
    # Create enums using raw SQL with IF NOT EXISTS
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_type WHERE typname = 'profile_type_enum'
            ) THEN
                CREATE TYPE profile_type_enum AS ENUM (
                    'temporary', 'permanent'
                );
            END IF;
        END
        $$;
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_type WHERE typname = 'consent_type_enum'
            ) THEN
                CREATE TYPE consent_type_enum AS ENUM (
                    'BANKING_AGREEMENT',
                    'PRIVACY_POLICY',
                    'TERMS_AND_CONDITIONS'
                );
            END IF;
        END
        $$;
        """
    )

    # Create reusable ENUM types that won't auto-create
    profile_type_enum = postgresql.ENUM(
        'temporary',
        'permanent',
        name='profile_type_enum',
        create_type=False
    )

    consent_type_enum = postgresql.ENUM(
        'BANKING_AGREEMENT',
        'PRIVACY_POLICY',
        'TERMS_AND_CONDITIONS',
        name='consent_type_enum',
        create_type=False
    )

    # --- USERS (PROFILE) ---
    conn = op.get_bind()
    insp = inspect(conn)
    if not insp.has_table("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "email",
                sa.String(length=320),
                nullable=False,
                unique=True,
            ),
            sa.Column("phone", sa.String(length=32), nullable=False),
            sa.Column(
                "profile_type",
                profile_type_enum,
                nullable=False,
                server_default=sa.text("'temporary'::profile_type_enum"),
            ),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
        )

    # --- AUTH CREDENTIALS ---
    if not insp.has_table("auth_credentials"):
        op.create_table(
            "auth_credentials",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
                unique=True,
            ),
            sa.Column(
                "temporary_password_hash",
                sa.String(length=512),
                nullable=True,
            ),
            sa.Column(
                "temporary_expires_at",
                sa.DateTime(timezone=True),
                nullable=True,
            ),
            sa.Column(
                "permanent_password_hash",
                sa.String(length=512),
                nullable=True,
            ),
        )

    # --- CONSENTS ---
    if not insp.has_table("consents"):
        op.create_table(
            "consents",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "consent_type",
                consent_type_enum,
                nullable=False,
            ),
            sa.Column(
                "accepted_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
            sa.UniqueConstraint(
                "user_id",
                "consent_type",
                name="uq_user_consent_type",
            ),
        )


def downgrade() -> None:
    op.drop_table("consents")
    op.drop_table("auth_credentials")
    op.drop_table("users")

    op.execute("DROP TYPE IF EXISTS consent_type_enum;")
    op.execute("DROP TYPE IF EXISTS profile_type_enum;")
