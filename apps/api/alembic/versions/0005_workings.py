"""student workings: attempts, steps, interpretations, verification results

Purely additive: four new tables, nothing dropped or altered.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-22

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'workings_attempts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('family_id', sa.String(length=60), nullable=False),
        sa.Column('family_version', sa.Integer(), nullable=False),
        sa.Column('seed', sa.Integer(), nullable=False),
        sa.Column('start_equation', sa.String(length=120), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('in_progress', 'finished')", name=op.f('ck_workings_attempts_status_valid')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_workings_attempts_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workings_attempts')),
    )
    op.create_index('ix_workings_attempts_user_created', 'workings_attempts', ['user_id', 'created_at'])

    op.create_table(
        'workings_steps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('attempt_id', sa.Integer(), nullable=False),
        sa.Column('sequence', sa.Integer(), nullable=False),
        sa.Column('client_step_id', sa.String(length=64), nullable=False),
        sa.Column('surface_text', sa.String(length=120), nullable=False),
        sa.Column('canonical_text', sa.Text(), nullable=False),
        sa.Column('claimed_reason', sa.String(length=200), nullable=True),
        sa.Column('interpretation_status', sa.String(length=20), nullable=False),
        sa.Column('claim_status', sa.String(length=20), nullable=False),
        sa.Column('consistent_with_original', sa.String(length=10), nullable=False),
        sa.Column('goal_reached', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('sequence >= 1', name=op.f('ck_workings_steps_sequence_positive')),
        sa.CheckConstraint("interpretation_status IN ('matched', 'ambiguous', 'unknown')", name=op.f('ck_workings_steps_interpretation_valid')),
        sa.CheckConstraint("claim_status IN ('consistent', 'inconsistent', 'unrecognised', 'not_given')", name=op.f('ck_workings_steps_claim_status_valid')),
        sa.CheckConstraint("consistent_with_original IN ('yes', 'no', 'unknown')", name=op.f('ck_workings_steps_original_valid')),
        sa.ForeignKeyConstraint(['attempt_id'], ['workings_attempts.id'], name=op.f('fk_workings_steps_attempt_id_workings_attempts'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workings_steps')),
        sa.UniqueConstraint('attempt_id', 'sequence', name='uq_workings_steps_sequence'),
        sa.UniqueConstraint('attempt_id', 'client_step_id', name='uq_workings_steps_client_step'),
    )

    op.create_table(
        'workings_interpretations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('step_id', sa.Integer(), nullable=False),
        sa.Column('rule_id', sa.String(length=80), nullable=False),
        sa.Column('rule_revision', sa.Integer(), nullable=False),
        sa.Column('argument', sa.String(length=60), nullable=True),
        sa.Column('source', sa.String(length=30), nullable=False),
        sa.Column('matcher_version', sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(['step_id'], ['workings_steps.id'], name=op.f('fk_workings_interpretations_step_id_workings_steps'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workings_interpretations')),
    )
    op.create_index(op.f('ix_workings_interpretations_step_id'), 'workings_interpretations', ['step_id'])

    op.create_table(
        'workings_verifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('step_id', sa.Integer(), nullable=False),
        sa.Column('scope', sa.String(length=20), nullable=False),
        sa.Column('claim', sa.String(length=20), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('reason_code', sa.String(length=60), nullable=False),
        sa.Column('detail', sa.Text(), nullable=False),
        sa.Column('counterexample', sa.String(length=60), nullable=True),
        sa.Column('verifier', sa.String(length=40), nullable=False),
        sa.Column('verifier_version', sa.String(length=20), nullable=False),
        sa.Column('kernel_checked', sa.Boolean(), nullable=False),
        sa.Column('contract_version', sa.Integer(), nullable=False),
        sa.Column('latency_ms', sa.Float(), nullable=False),
        sa.Column('state_hash', sa.String(length=64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("scope IN ('transition', 'original')", name=op.f('ck_workings_verifications_scope_valid')),
        sa.CheckConstraint("status IN ('VERIFIED', 'DISPROVED', 'UNVERIFIED', 'EXECUTION_ERROR', 'TIMEOUT')", name=op.f('ck_workings_verifications_status_valid')),
        sa.ForeignKeyConstraint(['step_id'], ['workings_steps.id'], name=op.f('fk_workings_verifications_step_id_workings_steps'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_workings_verifications')),
    )
    op.create_index(op.f('ix_workings_verifications_step_id'), 'workings_verifications', ['step_id'])


def downgrade() -> None:
    # New tables hold only student workings; refuse to discard any.
    conn = op.get_bind()
    if conn.execute(sa.text('SELECT 1 FROM workings_attempts LIMIT 1')).first() is not None:
        raise RuntimeError('workings_attempts contains data; refusing to drop it.')
    op.drop_table('workings_verifications')
    op.drop_table('workings_interpretations')
    op.drop_table('workings_steps')
    op.drop_index('ix_workings_attempts_user_created', table_name='workings_attempts')
    op.drop_table('workings_attempts')
