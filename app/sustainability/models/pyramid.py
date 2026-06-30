import enum

from sqlmodel import SQLModel, Field


class PyramidSection(enum.Enum):
    MISSION_STATEMENT = "MISSION_STATEMENT"
    VISION = "VISION"
    MISSION = "MISSION"
    VALUES = "VALUES"
    STRATEGY = "STRATEGY"
    OPERATIONAL_GOALS = "OPERATIONAL_GOALS"
    ACTION_PLANS = "ACTION_PLANS"


class Pyramid(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    section: PyramidSection = Field(default=None, nullable=True)
    text: str = Field(default=None, nullable=True)
