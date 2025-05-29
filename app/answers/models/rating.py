from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field


class Rating(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    iro_id: Optional[int] = Field(default=None, foreign_key="iro.id", ondelete="CASCADE")

    # financial materiality
    is_risk: Optional[bool] = Field(default=None)
    financial_impact: Optional[float] = Field(default=None)
    financial_probability: Optional[float] = Field(default=None)

    # impact materiality
    is_positive: Optional[bool] = Field(default=None)
    is_reality: Optional[bool] = Field(default=None)

    # shared values across impacts
    impact_probability: Optional[float] = Field(default=None)
    impact_extent: Optional[float] = Field(default=None)
    impact_scope: Optional[float] = Field(default=None)

    # negative impacts
    impact_severity: Optional[float] = Field(default=None)
    impact_immutability: Optional[float] = Field(default=None)

    last_modified: Optional[datetime] = Field(default=None, nullable=True)

    comment: Optional[str] = Field(default=None, nullable=True)
