import enum
from typing import Optional

from sqlmodel import SQLModel, Field
from app.topics.models.topics import FullTopic


class DataPointType(enum.Enum):
    DEPENDENT = "DEPENDENT"
    OPTIONAL = "OPTIONAL"


class AR(SQLModel, table=True):
    id: int = Field(primary_key=True)
    code: str = Field(nullable=False)
    text: str = Field(nullable=False)
    link: str = Field(nullable=True)


class MDR(SQLModel, table=True):
    id: int = Field(primary_key=True)
    mdr_code: str = Field(nullable=False)
    code: str = Field(nullable=True)
    area: str = Field(nullable=True)
    category: str = Field(nullable=True)
    sub_category: str = Field(nullable=True)
    paragraph: Optional[str] = Field(nullable=True)
    section: Optional[str] = Field(nullable=True)
    description: str = Field(nullable=True)
    data_type: str = Field(nullable=True)
    type: Optional[DataPointType] = Field(nullable=True)
    optional: bool = Field(nullable=True, default=False)
    if_strategies: bool = Field(nullable=True, default=False)
    reference: str = Field(nullable=True)


class MDRAR(SQLModel, table=True):
    id: int = Field(primary_key=True)
    code: str = Field(nullable=False)
    text: str = Field(nullable=False)
    link: str = Field(nullable=True)


class KPI(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    kpi_code: str = Field(default=None, nullable=False)
    category_code: str = Field(nullable=False)
    category: str = Field(nullable=False)
    sub_category: str = Field(nullable=False)
    area: str = Field(nullable=False)
    paragraph: Optional[str] = Field(nullable=True)
    section: Optional[str] = Field(nullable=True)
    description: str = Field(nullable=False)
    data_type: str = Field(nullable=False)
    unit: Optional[str] = Field(nullable=True)
    type: Optional[DataPointType] = Field(nullable=True)
    optional: bool = Field(nullable=False, default=False)


class TopicKPI(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    topic_id: int = Field(nullable=False, foreign_key="fulltopic.id")
    kpi_id: int = Field(nullable=False, foreign_key="kpi.id")


class KPIAR(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    kpi_id: int = Field(foreign_key="kpi.id")
    ar_id: int = Field(foreign_key="ar.id")


class KPIMDR(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    kpi_id: int = Field(foreign_key="kpi.id")
    mdr_id: int = Field(foreign_key="mdr.id")
