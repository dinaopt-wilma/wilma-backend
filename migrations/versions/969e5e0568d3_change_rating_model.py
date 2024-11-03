"""change rating model

Revision ID: 969e5e0568d3
Revises: 00984198e41d
Create Date: 2024-10-29 19:08:33.856435

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel # added
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '969e5e0568d3'
down_revision: Union[str, None] = '00984198e41d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('rating', sa.Column('iro_id', sa.Integer(), nullable=True))
    op.add_column('rating', sa.Column('is_risk', sa.Boolean(), nullable=True))
    op.add_column('rating', sa.Column('financial_impact', sa.Float(), nullable=True))
    op.add_column('rating', sa.Column('financial_probability', sa.Float(), nullable=True))
    op.add_column('rating', sa.Column('is_positive', sa.Boolean(), nullable=True))
    op.add_column('rating', sa.Column('is_reality', sa.Boolean(), nullable=True))
    op.add_column('rating', sa.Column('impact_probability', sa.Float(), nullable=True))
    op.add_column('rating', sa.Column('impact_extent', sa.Float(), nullable=True))
    op.add_column('rating', sa.Column('impact_scope', sa.Float(), nullable=True))
    op.add_column('rating', sa.Column('impact_severity', sa.Float(), nullable=True))
    op.add_column('rating', sa.Column('impact_immutability', sa.Float(), nullable=True))
    op.drop_constraint('rating_full_topic_fkey', 'rating', type_='foreignkey')
    op.create_foreign_key("rating_iro_fkey", 'rating', 'iro', ['iro_id'], ['id'])
    op.drop_column('rating', 'scale')
    op.drop_column('rating', 'impact')
    op.drop_column('rating', 'comment')
    op.drop_column('rating', 'place')
    op.drop_column('rating', 'fact')
    op.drop_column('rating', 'strategies')
    op.drop_column('rating', 'full_topic_id')
    op.drop_column('rating', 'changeability')
    op.drop_column('rating', 'probability')
    op.drop_column('rating', 'type')
    op.drop_column('rating', 'scope')
    # ### end Alembic commands ###


def downgrade() -> None:
    op.add_column('rating', sa.Column('scope', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('type', sa.VARCHAR(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('probability', sa.DOUBLE_PRECISION(precision=53), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('changeability', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('full_topic_id', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('strategies', sa.BOOLEAN(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('fact', sa.BOOLEAN(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('place', sa.VARCHAR(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('comment', sa.VARCHAR(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('impact', sa.Enum('POSITIVE', 'NEGATIVE', name='impact'), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('scale', sa.INTEGER(), autoincrement=False, nullable=True))
    op.drop_constraint("rating_iro_fkey", 'rating', type_='foreignkey')
    op.create_foreign_key('rating_full_topic_fkey', 'rating', 'fulltopic', ['full_topic_id'], ['id'])
    op.drop_column('rating', 'impact_immutability')
    op.drop_column('rating', 'impact_severity')
    op.drop_column('rating', 'impact_scope')
    op.drop_column('rating', 'impact_extent')
    op.drop_column('rating', 'impact_probability')
    op.drop_column('rating', 'is_reality')
    op.drop_column('rating', 'is_positive')
    op.drop_column('rating', 'financial_probability')
    op.drop_column('rating', 'financial_impact')
    op.drop_column('rating', 'is_risk')
    op.drop_column('rating', 'iro_id')
    # ### end Alembic commands ###
