"""practice topics, and which practice answers may count towards confidence estimates

Additive. No existing answer is eligible for profiling.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '0010'
down_revision: Union[str, Sequence[str], None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'topics',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('slug', sa.String(length=60), nullable=False),
        sa.Column('title', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=300), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('sources', sa.JSON().with_variant(postgresql.JSONB(), 'postgresql'), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.CheckConstraint("kind IN ('workings', 'model')", name=op.f('ck_topics_kind_valid')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_topics')),
        sa.UniqueConstraint('slug', name=op.f('uq_topics_slug')),
    )
    op.add_column('student_evidence', sa.Column('profiling_eligible', sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    # topics mirrors the YAML, so dropping it loses nothing.
    op.drop_column('student_evidence', 'profiling_eligible')
    op.drop_table('topics')
