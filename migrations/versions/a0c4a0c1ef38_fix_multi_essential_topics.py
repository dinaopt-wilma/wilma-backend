"""fix multi essential topics

Revision ID: a0c4a0c1ef38
Revises: 702ee612df25
Create Date: 2026-01-26 12:50:55.524385

"""
from typing import Sequence, Union

from alembic import op
from sqlmodel import Session, delete
from app.util.data_helpers import refresh_essential_topics
from app.sustainability.models.essential_topic import EssentialTopic

# revision identifiers, used by Alembic.
revision: str = 'a0c4a0c1ef38'
down_revision: Union[str, None] = '702ee612df25'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    session = Session(bind)
    session.exec(delete(EssentialTopic))
    session.commit()
    refresh_essential_topics(session)


def downgrade() -> None:
    pass
