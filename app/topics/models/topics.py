from sqlmodel import SQLModel, Field


class Topic(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(default=None, nullable=False)
    name: str = Field(default=None, nullable=False)


class SubTopic(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    topic_id: int = Field(default=None, foreign_key='topic.id', nullable=False)
    name: str = Field(default=None, nullable=False)
    status: int | None = Field(default=None)


class SubSubTopic(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    sub_topic_id: int = Field(default=None, foreign_key='subtopic.id', nullable=False)
    name: str = Field(default=None, nullable=False)
    status: int | None = Field(default=None)
