import enum

from sqlmodel import SQLModel, Field, Column


class BSCPerspective(enum.Enum):
    CUSTOMER = "CUSTOMER"
    FINANCE = "FINANCE"
    PROCESS = "PROCESS"
    EMPLOYEE = "EMPLOYEE"


class BalancedScorecard(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    perspective: BSCPerspective = Field(default=None, nullable=True)
    goal: str = Field(default=None, nullable=True)
    indicator: str = Field(default=None, nullable=True)
    requirement: str = Field(default=None, nullable=True)
    action: str = Field(default=None, nullable=True)
