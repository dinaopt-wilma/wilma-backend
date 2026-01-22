from typing import Optional, List

from sqlmodel import SQLModel, Field, Relationship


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


class StrategyPointView(SQLModel):
    id: int
    name: str | None = None
    description: str | None = None
    is_done: bool | None = None
    comment: str | None = None
    category_id: Optional[int] = None
    parent_id: Optional[int] = None
    sub_points: List["StrategyPointView"] = Field(default_factory=list)


class StrategyCategoryView(SQLModel):
    id: int
    name: str | None = None
    strategy_points: List[StrategyPointView] = Field(default_factory=list)
