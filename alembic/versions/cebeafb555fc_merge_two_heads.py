"""merge_two_heads

Revision ID: cebeafb555fc
Revises: 0018_cognito_sub, 98dcccf4a615
Create Date: 2026-06-05 14:05:48.786139

"""
from typing import Sequence, Union



# revision identifiers, used by Alembic.
revision: str = 'cebeafb555fc'
down_revision: Union[str, Sequence[str], None] = ('0018_cognito_sub', '98dcccf4a615')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass

