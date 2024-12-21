from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field


class KPIRating(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    kpi_id: int = Field(default=None, nullable=False, foreign_key="kpi.id", ondelete="CASCADE")
    answer: str = Field(nullable=False)
    last_modified: Optional[datetime] = Field(default=None, nullable=True)
