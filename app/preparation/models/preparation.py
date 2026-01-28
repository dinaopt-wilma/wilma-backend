from sqlmodel import SQLModel, Field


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


class CommunicationPlan(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    name: str = Field(default=None, nullable=True)
    target: str = Field(default=None, nullable=True)
    responsiblePerson: str = Field(default=None, nullable=True)
    recipient: str = Field(default=None, nullable=True)
    frequency: str = Field(default=None, nullable=True)
    medium: str = Field(default=None, nullable=True)
    comment: str = Field(default=None, nullable=True)


class CorporateAnalysis(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    internalStrength: str = Field()
    internalWeakness: str = Field()


class EnvironmentalAnalysis(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    externalChance: str = Field(default=None, nullable=True)
    externalRisk: str = Field(default=None, nullable=True)
