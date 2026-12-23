"""workings mark runs: stored, append-only marking results

Purely additive: one new table, nothing dropped or altered.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'workings_mark_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('attempt_id', sa.Integer(), nullable=False),
        sa.Column('rubric_id', sa.String(length=60), nullable=False),
        sa.Column('rubric_version', sa.Integer(), nullable=False),
        sa.Column('marks_awarded', sa.Integer(), nullable=False),
        sa.Column('marks_available', sa.Integer(), nullable=False),
        sa.Column('result_json', sa.Text(), nullable=False),
        sa.Column('evidence_hash', sa.String(length=64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['attempt_id'], ['workings_attempts.id'], name=op.f('fk_workings_mark_runs_attempt_id_workings_attempts'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workings_mark_runs')),
        sa.UniqueConstraint('attempt_id', 'rubric_id', 'rubric_version', 'evidence_hash', name='uq_workings_mark_runs_evidence'),
    )
    op.create_index(op.f('ix_workings_mark_runs_attempt_id'), 'workings_mark_runs', ['attempt_id'])


def downgrade() -> None:
    # Stored marks are audit records; refuse to discard any.
    conn = op.get_bind()
    if conn.execute(sa.text('SELECT 1 FROM workings_mark_runs LIMIT 1')).first() is not None:
        raise RuntimeError('workings_mark_runs contains data; refusing to drop it.')
    op.drop_index(op.f('ix_workings_mark_runs_attempt_id'), table_name='workings_mark_runs')
    op.drop_table('workings_mark_runs')
