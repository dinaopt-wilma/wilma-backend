import enum
from typing import Optional, List

from sqlmodel import SQLModel, Field, Relationship


class stakeholder_category(enum.Enum):
    internal = "internal"
    external = "external"
    quiet = "quiet"


class CompanyProfile(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    company_name: str = Field(default=None, nullable=True)
    legal_form: str = Field(default=None, nullable=True)
    employee_count: int = Field(default=None, nullable=True)
    revenue: float = Field(default=None, nullable=True)
    balance_sum: float = Field(default=None, nullable=True)
    sites: str = Field(default=None, nullable=True)
    industry: str = Field(default=None, nullable=True)
    products_services: str = Field(default=None, nullable=True)
    supply_chain: str = Field(default=None, nullable=True)
    certifications: str = Field(default=None, nullable=True)
    awards: str = Field(default=None, nullable=True)
    contact_information: str = Field(default=None, nullable=True)
    additional_info: str = Field(default=None, nullable=True)


class WorkGroup(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    last_name: str = Field(default=None, nullable=True)
    first_name: str = Field(default=None, nullable=True)
    function: str = Field(default=None, nullable=True)
    department: str = Field(default=None, nullable=True)
    comment: str = Field(default=None, nullable=True)
    is_primarily_responsible: bool = Field(default=None, nullable=True)


class Stakeholder(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    type: str = Field(default=None, nullable=True)
    category: stakeholder_category = Field(default=stakeholder_category.internal, nullable=True)
    impact: int = Field(default=None, nullable=True)
    interest: int = Field(default=None, nullable=True)
    reason: str = Field(default=None, nullable=True)


class CommunicationPlan(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(default=None, nullable=True)
    target: str = Field(default=None, nullable=True)
    responsiblePerson: str = Field(default=None, nullable=True)
    recipient: str = Field(default=None, nullable=True)
    frequency: str = Field(default=None, nullable=True)
    medium: str = Field(default=None, nullable=True)
    comment: str = Field(default=None, nullable=True)


class CorporateAnalysis(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    internalStrength: str = Field()
    internalWeakness: str = Field()


class EnvironmentalAnalysis(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    externalChance: str = Field(default=None, nullable=True)
    externalRisk: str = Field(default=None, nullable=True)


class SwotStrategyType(str, enum.Enum):
    SO = "SO"
    WO = "WO"
    ST = "ST"
    WT = "WT"


class SwotAnalysisPoint(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    description: str = Field(default=None, nullable=True)
    strategy_type: SwotStrategyType = Field(default=None, nullable=True)


class StrategyPoint(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(default=None, nullable=True)
    description: str = Field(default=None, nullable=True)
    is_done: bool = Field(default=None, nullable=True)
    comment: str = Field(default=None, nullable=True)
    category_id: Optional[int] = Field(default=None, foreign_key="strategycategory.id", nullable=True)
    category: Optional["StrategyCategory"] = Relationship(back_populates="strategy_points")
    parent_id: Optional[int] = Field(default=None, foreign_key="strategypoint.id")
    parent: Optional["StrategyPoint"] = Relationship(
        back_populates="sub_points",
        sa_relationship_kwargs={"remote_side": "StrategyPoint.id"}
    )
    sub_points: List["StrategyPoint"] = Relationship(
        back_populates="parent",
        sa_relationship_kwargs={"lazy": "selectin", "order_by": "StrategyPoint.id"}
    )


class StrategyCategory(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(default=None, nullable=True)
    strategy_points: List[StrategyPoint] = Relationship(
        back_populates="category",
        sa_relationship_kwargs={"lazy": "selectin", "order_by": "StrategyPoint.id"}
    )


class StrategyPointUpdate(SQLModel):
    id: int
    name: str | None = None
    description: str | None = None
    is_done: bool | None = None
    comment: str | None = None
    category_id: Optional[int] = None
    parent_id: Optional[int] = None


class StrategyPointRead(SQLModel):
    id: int
    name: str | None = None
    description: str | None = None
    is_done: bool | None = None
    comment: str | None = None
    category_id: Optional[int] = None
    parent_id: Optional[int] = None
    sub_points: List["StrategyPointRead"] = Field(default_factory=list)


class StrategyCategoryRead(SQLModel):
    id: int
    name: str | None = None
    strategy_points: List[StrategyPointRead] = Field(default_factory=list)
