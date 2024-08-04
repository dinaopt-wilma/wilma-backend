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
    code: str = Field(nullable=False)
    category: str = Field(nullable=False)
    sub_category: str = Field(nullable=False)
    paragraph: Optional[str] = Field(nullable=True)
    section: Optional[str] = Field(nullable=True)
    # references ?
    description: str = Field(nullable=False)
    data_type: str = Field(nullable=False)
    type: Optional[DataPointType] = Field(nullable=True)
    optional: bool = Field(nullable=False, default=False)
    if_strategies: bool = Field(nullable=False, default=False)


class MDRAR(SQLModel, table=True):
    id: int = Field(primary_key=True)
    code: str = Field(nullable=False)
    text: str = Field(nullable=False)
    link: str = Field(nullable=True)


class KPI(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    full_topic_id: Optional[int] = Field(nullable=True, foreign_key="fulltopic.id")
    category_code: str = Field(nullable=False)
    category: str = Field(nullable=False)
    sub_category: str = Field(nullable=False)
    paragraph: Optional[str] = Field(nullable=True)
    section: Optional[str] = Field(nullable=True)
    description: str = Field(nullable=False)
    data_type: str = Field(nullable=False)
    unit: Optional[str] = Field(nullable=True)
    type: Optional[DataPointType] = Field(nullable=True)
    optional: bool = Field(nullable=False, default=False)


class KPIAR(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    kpi_id: int = Field(foreign_key="kpi.id")
    ar_id: int = Field(foreign_key="ar.id")


class KPIMDR(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    kpi_id: int = Field(foreign_key="kpi.id")
    mdr_id: int = Field(foreign_key="mdr.id")
