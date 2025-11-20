from sqlmodel import SQLModel, Field

from app.topics.models.topics import TopicType


class ChosenType(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    type: TopicType = Field(default=None, nullable=True)
