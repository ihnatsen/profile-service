"""
Add consent_version to consents

Revision ID: 0015_add_consent_version
Revises: 0014_address_type_enum_to_upper
Create Date: 2026-03-12 00:00:00.000000
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "0015_add_consent_version"
down_revision = "0014_address_type_enum_to_upper"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("consents", sa.Column("consent_version", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("consents", "consent_version")
