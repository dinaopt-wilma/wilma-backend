from enum import Enum
from typing import Optional

from sqlalchemy import CheckConstraint
from sqlmodel import SQLModel, Field


class Impact(Enum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"


class Rating(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    full_topic_id: Optional[int] = Field(default=None, foreign_key="fulltopic.id")
    type: Optional[str] = Field(default=None, nullable=True)
    impact: Optional[Impact] = Field(default=Impact.POSITIVE)
    fact: Optional[bool] = Field(default=False)
    scale: Optional[int] = Field(sa_column_args=(CheckConstraint("1<=scale<=5"),))
    scope: Optional[int] = Field(sa_column_args=(CheckConstraint("1<=scope<=5"),))
    changeability: Optional[int] = Field(sa_column_args=(CheckConstraint("1<=changeability<=5"),))
    probability: Optional[float] = Field(sa_column_args=(CheckConstraint("0<=probability<=100"),))
    strategies: Optional[bool] = Field(default=False, nullable=True)
    place: Optional[str] = Field(default=None, nullable=True)
    comment: Optional[str] = Field(default=None, nullable=True)
