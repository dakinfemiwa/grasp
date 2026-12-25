"""structure of each generated question (family, reasoning, fingerprint)

Additive. Describes questions, not people. Null for questions made by templates without a description.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-25

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0015'
down_revision: Union[str, Sequence[str], None] = '0014'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'question_instances',
        sa.Column('problem_metadata', sa.JSON().with_variant(postgresql.JSONB(), 'postgresql'), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('question_instances', 'problem_metadata')
