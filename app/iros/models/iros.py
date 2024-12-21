import enum
from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field


class IROType(enum.Enum):
    Chance = "Chance"
    Risiko = "Risiko"
    Auswirkung = "Auswirkung"


class IRO(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    fulltopic_id: Optional[int] = Field(default=None, nullable=False, foreign_key="fulltopic.id", ondelete="CASCADE")
    type: IROType = Field(default=IROType.Chance, nullable=False)
    text: str = Field(nullable=False)
    last_modified: Optional[datetime] = Field(default=None, nullable=True)
