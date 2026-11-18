from typing import Optional

from sqlmodel import SQLModel, Field


class RiskDetail(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    iro_id: Optional[int] = Field(default=None, nullable=False, foreign_key="iro.id", ondelete="CASCADE")
    goals: Optional[str] = Field(default=None)
    measures: Optional[str] = Field(default=None)
    notes: Optional[str] = Field(default=None)
    is_active: Optional[bool] = Field(default=None)


class RiskDetailView(SQLModel):
    id: int
    iro_id: int
    goals: Optional[str] = None
    measures: Optional[str]
    notes: Optional[str]
    is_active: bool
    topic_name: Optional[str] = None
    subtopic_name: Optional[str] = None
    iro_text: Optional[str] = None
    risk_impact: Optional[float] = None
    risk_probability: Optional[float] = None
