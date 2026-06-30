import enum

from sqlmodel import SQLModel, Field, Column


class PDCAPhase(enum.Enum):
    PLAN = "PLAN"
    DO = "DO"
    CHECK = "CHECK"
    ACT = "ACT"


class PDCA(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    sector: PDCAPhase = Field(default=None, nullable=True)
    text: str = Field(default=None, nullable=True)
