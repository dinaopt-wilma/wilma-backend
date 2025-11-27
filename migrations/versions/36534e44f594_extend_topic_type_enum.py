"""extend topic type enum

Revision ID: 36534e44f594
Revises: 8764bb1d9460
Create Date: 2025-11-27 09:36:40.543400

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel # added


# revision identifiers, used by Alembic.
revision: str = '36534e44f594'
down_revision: Union[str, None] = '8764bb1d9460'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE topictype ADD VALUE 'VSME_CUSTOM'")


def downgrade() -> None:
    pass
