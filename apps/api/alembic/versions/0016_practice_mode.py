"""whether an answer was given in a chosen topic or in mixed practice, where choosing the method is part of the task

Additive. Every existing answer was given in a chosen topic.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-26

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0016'
down_revision: Union[str, Sequence[str], None] = '0015'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('student_evidence', sa.Column('practice_mode', sa.String(length=40), server_default='topic', nullable=False))
    op.create_check_constraint(op.f('ck_student_evidence_practice_mode'), 'student_evidence', "practice_mode IN ('topic', 'mixed')")


def downgrade() -> None:
    op.drop_constraint(op.f('ck_student_evidence_practice_mode'), 'student_evidence', type_='check')
    op.drop_column('student_evidence', 'practice_mode')
