import enum
from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field


class stakeholder_category(enum.Enum):
    internal = "internal"
    external = "external"
    quiet = "quiet"


class CompanyProfile(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    company_name: str = Field(default=None, nullable=True)
    legal_form: str = Field(default=None, nullable=True)
    employee_count: int = Field(default=None, nullable=True)
    revenue: float = Field(default=None, nullable=True)
    balance_sum: float = Field(default=None, nullable=True)
    sites: str = Field(default=None, nullable=True)
    industry: str = Field(default=None, nullable=True)
    products_services: str = Field(default=None, nullable=True)
    supply_chain: str = Field(default=None, nullable=True)
    certifications: str = Field(default=None, nullable=True)
    awards: str = Field(default=None, nullable=True)
    contact_information: str = Field(default=None, nullable=True)

class WorkGroup(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    last_name: str = Field(default=None, nullable=True)
    first_name: str = Field(default=None, nullable=True)
    function : str = Field(default=None, nullable=True)
    department: str = Field(default=None, nullable=True)
    comment: str = Field(default=None, nullable=True)
    is_primarily_responsible: bool = Field(default=None, nullable=True)

class Stakeholder(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    type: str = Field(default=None, nullable=True)
    category: stakeholder_category = Field(default=stakeholder_category.internal, nullable=True)
    impact: int = Field(default=None, nullable=True)
    interest: int = Field(default=None, nullable=True)
    reason: str = Field(default=None, nullable=True)