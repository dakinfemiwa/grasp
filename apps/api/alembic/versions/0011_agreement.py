"""what each user agreed to, and that their age was checked

Additive. Everyone, including existing accounts, is asked on their next visit.

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0011'
down_revision: Union[str, Sequence[str], None] = '0010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('agreement_version', sa.String(length=20), nullable=True))
    op.add_column('users', sa.Column('agreed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('age_confirmed_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    if conn.execute(sa.text('SELECT 1 FROM users WHERE agreed_at IS NOT NULL LIMIT 1')).first() is not None:
        raise RuntimeError('users holds recorded agreements; refusing to drop them.')
    op.drop_column('users', 'age_confirmed_at')
    op.drop_column('users', 'agreed_at')
    op.drop_column('users', 'agreement_version')
