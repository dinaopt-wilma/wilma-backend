import enum

import sqlalchemy as sa
from sqlmodel import SQLModel, Field, Column


class StakeholderCategory(enum.Enum):
    internal = "internal"
    external = "external"
    quiet = "quiet"


class Stakeholder(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    type: str = Field(default=None, nullable=True)
    category: StakeholderCategory = Field(
        sa_column=Column(
            sa.Enum(StakeholderCategory, name="stakeholder_category"),
            nullable=True,
            default=StakeholderCategory.internal
        )
    )
    impact: int = Field(default=None, nullable=True)
    interest: int = Field(default=None, nullable=True)
    reason: str = Field(default=None, nullable=True)
    sort_order: int = Field(default=None, nullable=True)
