from typing import List
from pydantic import BaseModel


class ReorderRequest(BaseModel):
    orderedIds: List[int]
