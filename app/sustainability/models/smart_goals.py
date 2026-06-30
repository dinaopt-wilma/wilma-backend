from typing import Optional
from sqlmodel import SQLModel, Field, Column
from sqlalchemy.types import Text
class SmartGoal(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    specific: Optional[str] = Field(default=None, sa_column=Column(Text))
    measurable: Optional[str] = Field(default=None, sa_column=Column(Text))
    attractive: Optional[str] = Field(default=None, sa_column=Column(Text))
    realistic: Optional[str] = Field(default=None, sa_column=Column(Text))
    time_bound: Optional[str] = Field(default=None, sa_column=Column(Text))
