"""diagnosis: learning events, evidence, belief states and probe decisions

Additive: new tables, plus workings_attempts.purpose with a server default for existing rows.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0007'
down_revision: Union[str, Sequence[str], None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# In drop order (children first).
TABLES = ('skill_evidence', 'misconception_evidence', 'learning_events', 'student_skill_states', 'student_misconception_states', 'diagnostic_decisions')


def upgrade() -> None:
    with op.batch_alter_table('workings_attempts') as batch:
        batch.add_column(sa.Column('purpose', sa.String(length=20), server_default='practice', nullable=False))
        batch.create_check_constraint(op.f('ck_workings_attempts_purpose_valid'), "purpose IN ('practice', 'diagnostic')")
    op.create_table('diagnostic_decisions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('policy_version', sa.String(length=20), nullable=False),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.Column('probe_id', sa.String(length=80), nullable=False),
    sa.Column('family_id', sa.String(length=60), nullable=False),
    sa.Column('seed', sa.Integer(), nullable=False),
    sa.Column('rationale', sa.Text(), nullable=False),
    sa.Column('beliefs', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('candidates', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_diagnostic_decisions_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_diagnostic_decisions'))
    )
    op.create_index(op.f('ix_diagnostic_decisions_user_id'), 'diagnostic_decisions', ['user_id'], unique=False)
    op.create_table('student_misconception_states',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('misconception_id', sa.String(length=80), nullable=False),
    sa.Column('misconception_revision', sa.Integer(), nullable=False),
    sa.Column('model_version', sa.String(length=20), nullable=False),
    sa.Column('probability', sa.Float(), nullable=False),
    sa.Column('supporting_items', sa.Integer(), nullable=False),
    sa.Column('contradicting_items', sa.Integer(), nullable=False),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.CheckConstraint('probability >= 0 AND probability <= 1', name=op.f('ck_student_misconception_states_probability_range')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_student_misconception_states_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_student_misconception_states')),
    sa.UniqueConstraint('user_id', 'misconception_id', 'model_version', name='uq_student_misconception_states_key')
    )
    op.create_index(op.f('ix_student_misconception_states_user_id'), 'student_misconception_states', ['user_id'], unique=False)
    op.create_table('student_skill_states',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('skill_id', sa.String(length=80), nullable=False),
    sa.Column('skill_revision', sa.Integer(), nullable=False),
    sa.Column('model_version', sa.String(length=20), nullable=False),
    sa.Column('mastery', sa.Float(), nullable=False),
    sa.Column('evidence_count', sa.Integer(), nullable=False),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.CheckConstraint('mastery >= 0 AND mastery <= 1', name=op.f('ck_student_skill_states_mastery_range')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_student_skill_states_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_student_skill_states')),
    sa.UniqueConstraint('user_id', 'skill_id', 'model_version', name='uq_student_skill_states_key')
    )
    op.create_index(op.f('ix_student_skill_states_user_id'), 'student_skill_states', ['user_id'], unique=False)
    op.create_table('learning_events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('attempt_id', sa.Integer(), nullable=True),
    sa.Column('idempotency_key', sa.String(length=120), nullable=False),
    sa.Column('event_type', sa.String(length=30), nullable=False),
    sa.Column('schema_version', sa.Integer(), nullable=False),
    sa.Column('assisted', sa.Boolean(), nullable=False),
    sa.Column('payload', sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql'), nullable=False),
    sa.Column('content_release', sa.String(length=120), nullable=False),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['attempt_id'], ['workings_attempts.id'], name=op.f('fk_learning_events_attempt_id_workings_attempts'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_learning_events_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_learning_events')),
    sa.UniqueConstraint('user_id', 'idempotency_key', name='uq_learning_events_key')
    )
    op.create_index(op.f('ix_learning_events_attempt_id'), 'learning_events', ['attempt_id'], unique=False)
    op.create_index(op.f('ix_learning_events_user_id'), 'learning_events', ['user_id'], unique=False)
    op.create_table('misconception_evidence',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('event_id', sa.Integer(), nullable=False),
    sa.Column('misconception_id', sa.String(length=80), nullable=False),
    sa.Column('misconception_revision', sa.Integer(), nullable=False),
    sa.Column('response', sa.String(length=20), nullable=False),
    sa.Column('item_key', sa.String(length=80), nullable=False),
    sa.Column('probe_id', sa.String(length=80), nullable=True),
    sa.Column('assisted', sa.Boolean(), nullable=False),
    sa.Column('detector_version', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("response IN ('correct', 'matches', 'other_wrong')", name=op.f('ck_misconception_evidence_response_valid')),
    sa.ForeignKeyConstraint(['event_id'], ['learning_events.id'], name=op.f('fk_misconception_evidence_event_id_learning_events'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_misconception_evidence_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_misconception_evidence')),
    sa.UniqueConstraint('event_id', 'misconception_id', name='uq_misconception_evidence_event')
    )
    op.create_index(op.f('ix_misconception_evidence_event_id'), 'misconception_evidence', ['event_id'], unique=False)
    op.create_index('ix_misconception_evidence_user', 'misconception_evidence', ['user_id', 'misconception_id', 'id'], unique=False)
    op.create_table('skill_evidence',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('event_id', sa.Integer(), nullable=False),
    sa.Column('skill_id', sa.String(length=80), nullable=False),
    sa.Column('skill_revision', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('correct', sa.Boolean(), nullable=False),
    sa.Column('strength', sa.Float(), nullable=False),
    sa.Column('learning_opportunity', sa.Boolean(), nullable=False),
    sa.Column('assisted', sa.Boolean(), nullable=False),
    sa.Column('attribution_version', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("kind IN ('demonstrated', 'inferred', 'answer_only')", name=op.f('ck_skill_evidence_kind_valid')),
    sa.CheckConstraint('strength > 0 AND strength <= 1', name=op.f('ck_skill_evidence_strength_range')),
    sa.ForeignKeyConstraint(['event_id'], ['learning_events.id'], name=op.f('fk_skill_evidence_event_id_learning_events'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_skill_evidence_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_skill_evidence')),
    sa.UniqueConstraint('event_id', 'skill_id', name='uq_skill_evidence_event_skill')
    )
    op.create_index(op.f('ix_skill_evidence_event_id'), 'skill_evidence', ['event_id'], unique=False)
    op.create_index('ix_skill_evidence_user_skill', 'skill_evidence', ['user_id', 'skill_id', 'id'], unique=False)


def downgrade() -> None:
    # Observations and decisions are audit records: refuse to discard any.
    conn = op.get_bind()
    for table in TABLES:
        if conn.execute(sa.text(f'SELECT 1 FROM {table} LIMIT 1')).first() is not None:
            raise RuntimeError(f'{table} contains data; refusing to drop it.')
    for table in TABLES:
        op.drop_table(table)  # indexes go with the table
    with op.batch_alter_table('workings_attempts') as batch:
        batch.drop_constraint(op.f('ck_workings_attempts_purpose_valid'), type_='check')
        batch.drop_column('purpose')
