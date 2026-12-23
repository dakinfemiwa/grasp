"""topic levels (GCSE, A Level) and each user's chosen focus

Additive.

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0012'
down_revision: Union[str, Sequence[str], None] = '0011'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    json_type = sa.JSON().with_variant(postgresql.JSONB(), 'postgresql')
    op.add_column('topics', sa.Column('levels', json_type, server_default='[]', nullable=False))
    op.add_column('users', sa.Column('level_focus', sa.String(length=10), server_default='all', nullable=False))


def downgrade() -> None:
    op.drop_column('users', 'level_focus')
    op.drop_column('topics', 'levels')
