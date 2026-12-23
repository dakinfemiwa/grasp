"""strategy evaluations: qualitative observations about the route taken

Purely additive: one new table.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0008'
down_revision: Union[str, Sequence[str], None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# In drop order (children first).
TABLES = ('strategy_evaluations',)


def upgrade() -> None:
    op.create_table('strategy_evaluations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('attempt_id', sa.Integer(), nullable=False),
    sa.Column('methodology_version', sa.String(length=20), nullable=False),
    sa.Column('evidence_hash', sa.String(length=64), nullable=False),
    sa.Column('observations', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['attempt_id'], ['workings_attempts.id'], name=op.f('fk_strategy_evaluations_attempt_id_workings_attempts'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_strategy_evaluations')),
    sa.UniqueConstraint('attempt_id', 'methodology_version', 'evidence_hash', name='uq_strategy_evaluations_evidence')
    )
    op.create_index(op.f('ix_strategy_evaluations_attempt_id'), 'strategy_evaluations', ['attempt_id'], unique=False)


def downgrade() -> None:
    # Observations and decisions are audit records: refuse to discard any.
    conn = op.get_bind()
    for table in TABLES:
        if conn.execute(sa.text(f'SELECT 1 FROM {table} LIMIT 1')).first() is not None:
            raise RuntimeError(f'{table} contains data; refusing to drop it.')
    for table in TABLES:
        op.drop_table(table)  # indexes go with the table
