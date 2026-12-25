"""how much a student's skill evidence counts once similar and repeated questions are discounted

Additive. Existing skill estimates are projections: `python -m app.diagnosis.rebuild` fills the new column.

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-25

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0014'
down_revision: Union[str, Sequence[str], None] = '0013'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('student_skill_states', sa.Column('effective_evidence', sa.Float(), server_default='0', nullable=False))


def downgrade() -> None:
    op.drop_column('student_skill_states', 'effective_evidence')
