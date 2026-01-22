import enum

from sqlmodel import SQLModel, Field


class StakeholderCategory(enum.Enum):
    internal = "internal"
    external = "external"
    quiet = "quiet"


class Stakeholder(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    type: str = Field(default=None, nullable=True)
    category: StakeholderCategory = Field(default=StakeholderCategory.internal, nullable=True)
    impact: int = Field(default=None, nullable=True)
    interest: int = Field(default=None, nullable=True)
    reason: str = Field(default=None, nullable=True)
