from sqlmodel import SQLModel, Field


class Topic(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(default=None, nullable=False)
    name: str = Field(default=None, nullable=False)
