"""Merge alembic heads

Revision ID: 0005_merge_heads
Revises: ca7429580021, 0004_convert_ids_to_uuid
Create Date: 2026-02-11 00:10:00.000000
"""

# Merge revision - no operations

# revision identifiers, used by Alembic.
revision = "0005_merge_heads"
down_revision = ("ca7429580021", "0004_convert_ids_to_uuid")
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Merge migration: no schema changes, used to join migration branches.
    pass


def downgrade() -> None:
    # No-op downgrade for merge revision
    pass
