import enum

from sqlmodel import SQLModel, Field


class SwotStrategyType(str, enum.Enum):
    SO = "SO"
    WO = "WO"
    ST = "ST"
    WT = "WT"


class SwotAnalysisPoint(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    description: str = Field(default=None, nullable=True)
    strategy_type: SwotStrategyType = Field(default=None, nullable=True)
