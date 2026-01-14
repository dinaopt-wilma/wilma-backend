from typing import Optional

from sqlmodel import SQLModel, Field


class EssentialTopic(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    topic_id: Optional[int] = Field(default=None, nullable=False, foreign_key='topic.id')
    goal: Optional[str] = Field(default=None)
    task: Optional[str] = Field(default=None)
    responsibility: Optional[str] = Field(default=None)
    deadline: Optional[str] = Field(default=None)
    is_active: Optional[bool] = Field(default=None)


class EssentialTopicView(SQLModel):
    id: int
    topic_id: int
    goal: Optional[str]
    task: Optional[str]
    responsibility: Optional[str]
    deadline: Optional[str]
    is_active: bool
    topic_name: Optional[str] = None
