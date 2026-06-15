import enum

from sqlmodel import SQLModel, Field


class PreCheckAnswerOption(enum.Enum):
    EMPTY = "EMPTY"
    NOT_RECORDED = "NOT_RECORDED"
    PARTIALLY_RECORDED = "PARTIALLY_RECORDED"
    FULLY_RECORDED = "FULLY_RECORDED"


class PreCheckSection(enum.Enum):
    GENERAL = "GENERAL"
    ENVIRONMENT = "ENVIRONMENT"
    SOCIAL = "SOCIAL"
    GOVERNANCE = "GOVERNANCE"


class PreCheckQuestion(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    section: PreCheckSection = Field(default=None, nullable=True)
    title: str = Field(default=None, nullable=True)
    question: str = Field(default=None, nullable=True)
    answer: PreCheckAnswerOption = Field(default=None, nullable=False)
    helpText: str = Field(default=None, nullable=True)
