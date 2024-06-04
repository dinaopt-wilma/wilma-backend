from enum import Enum

from sqlmodel import SQLModel, Field

from app.topics.models.topics import Topic, SubTopic, SubSubTopic


class DataType(str, Enum):
    semi_narrative = "semi-narrative"
    narrative = "narrative"
    table = "table"
    decimal = "decimal"
    percentage = "percent"
    integer = "integer"
    monetary = "monetary"


class KPI(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    topic: Topic
    sub_topic: SubTopic | None = None
    sub_sub_topic: SubSubTopic | None = None
    category_code: str
    category: str
    sub_category: str
    paragraph: str
    section: str
    description: str
    data_type: DataType
    unit: str
    reference: str
