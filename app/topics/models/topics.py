import enum
from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field


class TopicType(enum.Enum):
    ESRS = "ESRS"
    VSME_BASE = "VSME_BASE"
    VSME_EXTRA = "VSME_EXTRA"
    VSME_CUSTOM = "VSME_CUSTOM"


class Topic(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(default=None, nullable=False)
    name: str = Field(default=None, nullable=False)


class SubTopic(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    topic_id: int = Field(default=None, foreign_key='topic.id', nullable=False)
    name: str = Field(default=None, nullable=False)


class SubSubTopic(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    sub_topic_id: int = Field(default=None, foreign_key='subtopic.id', nullable=False)
    name: str = Field(default=None, nullable=False)


class FullTopic(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    topic_id: int = Field(default=None, foreign_key='topic.id', nullable=False)
    sub_topic_id: Optional[int] = Field(default=None, foreign_key='subtopic.id', nullable=True)
    sub_sub_topic_id: Optional[int] = Field(default=None, foreign_key='subsubtopic.id', nullable=True)
    status: Optional[int] = Field(default=None, nullable=True)
    comment: Optional[str] = Field(default=None, nullable=True)
    last_modified: Optional[datetime] = Field(default=None, nullable=True)
    supply_chain: Optional[str] = Field(default=None, nullable=True)
    type: Optional[TopicType] = Field(default=None, nullable=True)
