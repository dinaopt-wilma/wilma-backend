from sqlmodel import SQLModel, Field


class SubSubTopic(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    sub_topic_id: int = Field(default=None, foreign_key='sub_topics.topic_id', nullable=False)
    name: str = Field(default=None, nullable=False)
    status: int | None = Field(default=None)
