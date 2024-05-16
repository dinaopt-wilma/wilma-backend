from sqlmodel import SQLModel, Field


class SubTopic(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    topic_id: int = Field(default=None, foreign_key='topics.topic_id', nullable=False)
    name: str = Field(default=None, nullable=False)
    status: int | None = Field(default=None)
