import enum
from datetime import datetime
from typing import Optional, List

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY
from sqlmodel import SQLModel, Field, Column


class TimingHorizon(str, enum.Enum):
    SHORT_TERM = "short-term"
    MEDIUM_TERM = "medium-term"
    LONG_TERM = "long-term"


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

    # timing
    timing: Optional[List[str]] = Field(
        default=None,
        sa_column=Column(ARRAY(sa.String), nullable=True)
    )

    # supply chain
    chain: Optional[str] = Field(default=None, nullable=True)
    comment: Optional[str] = Field(default=None, nullable=True)

    last_modified: Optional[datetime] = Field(default=None, nullable=True)
