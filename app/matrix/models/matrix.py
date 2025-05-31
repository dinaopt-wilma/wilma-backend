from sqlmodel import SQLModel, Field


class Threshold(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    inside_out_threshold: int | None = Field(default=None, nullable=True)
    outside_in_threshold: int | None = Field(default=None, nullable=True)
    inside_out_threshold_reason: str | None = Field(default=None, nullable=True)
    outside_in_threshold_reason: str | None = Field(default=None, nullable=True)
