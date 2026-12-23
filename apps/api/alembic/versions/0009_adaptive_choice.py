"""adaptive tracking is an opt-in: the user's choice, and which lines it covers

Additive. Everyone starts off, and no existing line is eligible for profiling.

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0009'
down_revision: Union[str, Sequence[str], None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('adaptive_enabled', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('users', sa.Column('adaptive_changed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('adaptive_notice_version', sa.String(length=20), nullable=True))
    op.add_column('workings_steps', sa.Column('profiling_eligible', sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    # A recorded choice is evidence of what the user agreed to: refuse to discard any.
    conn = op.get_bind()
    if conn.execute(sa.text('SELECT 1 FROM users WHERE adaptive_changed_at IS NOT NULL LIMIT 1')).first() is not None:
        raise RuntimeError('users holds recorded choices; refusing to drop them.')
    op.drop_column('workings_steps', 'profiling_eligible')
    op.drop_column('users', 'adaptive_notice_version')
    op.drop_column('users', 'adaptive_changed_at')
    op.drop_column('users', 'adaptive_enabled')
