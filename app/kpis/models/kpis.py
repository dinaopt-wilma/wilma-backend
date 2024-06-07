from enum import Enum
from typing import Optional

from sqlmodel import SQLModel, Field, Relationship


class Reference(SQLModel, table=True):
    id: int = Field(primary_key=True)
    code: str = Field(nullable=False)
    text: str = Field(nullable=False)


class DataType(str, Enum):
    semi_narrative = "semi-narrative"
    narrative = "narrative"
    table = "table"
    decimal = "decimal"
    percentage = "percent"
    integer = "integer"
    monetary = "monetary"


class KPI(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    topic_id: int = Field(default=None, foreign_key='topic.id', nullable=False)
    sub_topic_id: Optional[int] = Field(default=None, foreign_key='subtopic.id', nullable=False)
    sub_sub_topic_id: Optional[int] = Field(default=None, foreign_key='subsubtopic.id', nullable=False)
    category_code: str = Field(nullable=False)
    category: str = Field(nullable=False)
    sub_category: str = Field(nullable=False)
    paragraph: Optional[str] = Field(nullable=True)
    section: Optional[str] = Field(nullable=True)
    description: str = Field(nullable=False)
    data_type: DataType = Field(nullable=False)
    unit: Optional[str] = Field(nullable=True)
    reference: list[Reference] = Relationship()
