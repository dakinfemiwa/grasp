"""last activity per account (for 12-month deletion) and short-lived deletion markers

Additive. Existing accounts start counting from the moment this runs.

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0013'
down_revision: Union[str, Sequence[str], None] = '0012'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('last_active_at', sa.DateTime(timezone=True), nullable=True))
    op.execute('UPDATE users SET last_active_at = CURRENT_TIMESTAMP')
    op.create_table(
        'deleted_identities',
        sa.Column('identity_hash', sa.String(length=64), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('identity_hash', name=op.f('pk_deleted_identities')),
    )


def downgrade() -> None:
    op.drop_table('deleted_identities')
    op.drop_column('users', 'last_active_at')
