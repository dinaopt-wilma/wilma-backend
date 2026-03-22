from typing import Optional
from enum import Enum
from sqlmodel import SQLModel, Field


class Weight(int, Enum):
    very_low = 1
    low = 2
    medium = 3
    high = 4
    very_high = 5


class CompanyProfile(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    company_name: str = Field(default=None, nullable=True)
    voluntary_report: bool = Field(default=False, nullable=True)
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
    additional_info: str = Field(default=None, nullable=True)
    company_structure: str = Field(default=None, nullable=True)


class WorkGroup(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    last_name: str = Field(default=None, nullable=True)
    first_name: str = Field(default=None, nullable=True)
    function: str = Field(default=None, nullable=True)
    department: str = Field(default=None, nullable=True)
    comment: str = Field(default=None, nullable=True)
    is_primarily_responsible: bool = Field(default=None, nullable=True)
    sort_order: int = Field(default=None, nullable=True)


class CommunicationPlan(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(default=None, nullable=True)
    target: str = Field(default=None, nullable=True)
    responsiblePerson: str = Field(default=None, nullable=True)
    recipient: str = Field(default=None, nullable=True)
    frequency: str = Field(default=None, nullable=True)
    medium: str = Field(default=None, nullable=True)
    comment: str = Field(default=None, nullable=True)
    sort_order: int = Field(default=None, nullable=True)


class InternalStrength(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    internalStrength: Optional[str] = Field(default=None, nullable=True)
    weight: Optional[Weight] = Field(default=None, nullable=True)


class InternalWeakness(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    internalWeakness: Optional[str] = Field(default=None, nullable=True)
    weight: Optional[Weight] = Field(default=None, nullable=True)


class ExternalChance(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    externalChance: Optional[str] = Field(default=None, nullable=True)
    weight: Optional[Weight] = Field(default=None, nullable=True)


class ExternalRisk(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    externalRisk: Optional[str] = Field(default=None, nullable=True)
    weight: Optional[Weight] = Field(default=None, nullable=True)
