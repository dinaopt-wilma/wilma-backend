"""various changes

Revision ID: 0bd6bbf85746
Revises: c04904edd363
Create Date: 2024-08-04 12:10:51.547932

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # added
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0bd6bbf85746'
down_revision: Union[str, None] = 'c04904edd363'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('ar',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('code', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('text', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('link', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_table('mdr',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('code', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('category', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('sub_category', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('paragraph', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
                    sa.Column('section', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
                    sa.Column('description', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('data_type', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('type', sa.Enum('DEPENDENT', 'OPTIONAL', name='datapointtype'), nullable=True),
                    sa.Column('optional', sa.Boolean(), nullable=False),
                    sa.Column('if_strategies', sa.Boolean(), nullable=False),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_table('mdrar',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('code', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('text', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
                    sa.Column('link', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_table('fulltopic',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('topic_id', sa.Integer(), nullable=False),
                    sa.Column('sub_topic_id', sa.Integer(), nullable=False),
                    sa.Column('sub_sub_topic_id', sa.Integer(), nullable=True),
                    sa.Column('status', sa.Integer(), nullable=True),
                    sa.Column('comment', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
                    sa.ForeignKeyConstraint(['sub_sub_topic_id'], ['subsubtopic.id'], ),
                    sa.ForeignKeyConstraint(['sub_topic_id'], ['subtopic.id'], ),
                    sa.ForeignKeyConstraint(['topic_id'], ['topic.id'], ),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_table('kpiar',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('kpi_id', sa.Integer(), nullable=False),
                    sa.Column('ar_id', sa.Integer(), nullable=False),
                    sa.ForeignKeyConstraint(['ar_id'], ['ar.id'], ),
                    sa.ForeignKeyConstraint(['kpi_id'], ['kpi.id'], ),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.create_table('kpimdr',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('kpi_id', sa.Integer(), nullable=False),
                    sa.Column('mdr_id', sa.Integer(), nullable=False),
                    sa.ForeignKeyConstraint(['kpi_id'], ['kpi.id'], ),
                    sa.ForeignKeyConstraint(['mdr_id'], ['mdr.id'], ),
                    sa.PrimaryKeyConstraint('id')
                    )
    op.drop_table('reference')
    op.add_column('kpi', sa.Column('full_topic_id', sa.Integer(), nullable=True))
    op.add_column('kpi', sa.Column('type', sa.Enum('DEPENDENT', 'OPTIONAL', name='datapointtype'), nullable=True))
    op.add_column('kpi', sa.Column('optional', sa.Boolean(), nullable=False))
    op.alter_column('kpi', 'data_type',
                    existing_type=postgresql.ENUM('semi_narrative', 'narrative', 'table', 'decimal', 'percentage',
                                                  'integer', 'monetary', name='datatype'),
                    type_=sqlmodel.sql.sqltypes.AutoString(),
                    existing_nullable=False)
    op.drop_constraint('kpi_sub_topic_id_fkey', 'kpi', type_='foreignkey')
    op.drop_constraint('kpi_topic_id_fkey', 'kpi', type_='foreignkey')
    op.drop_constraint('kpi_sub_sub_topic_id_fkey', 'kpi', type_='foreignkey')
    op.create_foreign_key('kpi_full_topic_fkey', 'kpi', 'fulltopic', ['full_topic_id'], ['id'])
    op.drop_column('kpi', 'sub_topic_id')
    op.drop_column('kpi', 'sub_sub_topic_id')
    op.drop_column('kpi', 'topic_id')
    op.add_column('rating', sa.Column('full_topic_id', sa.Integer(), nullable=True))
    op.add_column('rating', sa.Column('comment', sqlmodel.sql.sqltypes.AutoString(), nullable=True))
    op.add_column('rating', sa.Column('strategies', sa.Boolean(), nullable=True))
    op.drop_constraint('rating_sub_topic_id_fkey', 'rating', type_='foreignkey')
    op.drop_constraint('rating_sub_sub_topic_id_fkey', 'rating', type_='foreignkey')
    op.create_foreign_key('rating_full_topic_fkey', 'rating', 'fulltopic', ['full_topic_id'], ['id'])
    op.drop_column('rating', 'sub_topic_id')
    op.drop_column('rating', 'sub_sub_topic_id')
    op.drop_column('subsubtopic', 'status')
    op.drop_column('subtopic', 'status')
    # ### end Alembic commands ###


def downgrade() -> None:
    op.add_column('subtopic', sa.Column('status', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('subsubtopic', sa.Column('status', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('sub_sub_topic_id', sa.INTEGER(), autoincrement=False, nullable=True))
    op.add_column('rating', sa.Column('sub_topic_id', sa.INTEGER(), autoincrement=False, nullable=True))
    op.drop_constraint('rating_full_topic_fkey', 'rating', type_='foreignkey')
    op.create_foreign_key('rating_sub_sub_topic_id_fkey', 'rating', 'subsubtopic', ['sub_sub_topic_id'], ['id'])
    op.create_foreign_key('rating_sub_topic_id_fkey', 'rating', 'subtopic', ['sub_topic_id'], ['id'])
    op.drop_column('rating', 'comment')
    op.drop_column('rating', 'full_topic_id')
    op.drop_column('rating', 'strategies')
    op.add_column('kpi', sa.Column('topic_id', sa.INTEGER(), autoincrement=False, nullable=False))
    op.add_column('kpi', sa.Column('sub_sub_topic_id', sa.INTEGER(), autoincrement=False, nullable=False))
    op.add_column('kpi', sa.Column('sub_topic_id', sa.INTEGER(), autoincrement=False, nullable=False))
    op.drop_constraint('kpi_full_topic_fkey', 'kpi', type_='foreignkey')
    op.create_foreign_key('kpi_sub_sub_topic_id_fkey', 'kpi', 'subsubtopic', ['sub_sub_topic_id'], ['id'])
    op.create_foreign_key('kpi_topic_id_fkey', 'kpi', 'topic', ['topic_id'], ['id'])
    op.create_foreign_key('kpi_sub_topic_id_fkey', 'kpi', 'subtopic', ['sub_topic_id'], ['id'])
    op.drop_column('kpi', 'data_type')
    op.add_column('kpi', sa.Column('data_type',
                                   sa.Enum('semi_narrative', 'narrative',
                                           'table', 'decimal', 'percentage', 'integer', 'monetary',
                                           name="datatype"
                                           ),
                                   nullable=False)
                  )
    op.drop_column('kpi', 'optional')
    op.drop_column('kpi', 'type')
    op.drop_column('kpi', 'full_topic_id')
    op.create_table('reference',
                    sa.Column('id', sa.INTEGER(), autoincrement=True, nullable=False),
                    sa.Column('code', sa.VARCHAR(), autoincrement=False, nullable=False),
                    sa.Column('text', sa.VARCHAR(), autoincrement=False, nullable=False),
                    sa.PrimaryKeyConstraint('id', name='reference_pkey')
                    )
    op.drop_table('kpimdr')
    op.drop_table('kpiar')
    op.drop_table('fulltopic')
    op.drop_table('mdrar')
    op.drop_table('mdr')
    op.drop_table('ar')

    op.execute("DROP TYPE datapointtype")
