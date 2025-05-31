from pydantic import BaseModel


class Mail(BaseModel):
    name: str
    sender: str
    body: str
    subject: str
