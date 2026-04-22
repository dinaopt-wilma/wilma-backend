from typing import Optional

from sqlmodel import SQLModel, Field, Relationship


class Question(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    text: Optional[str] = Field(default=None, nullable=True)
    answers: list["Answer"] = Relationship(back_populates="question")


class Answer(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    question_id: int = Field(foreign_key="question.id")
    text: Optional[str] = Field(default=None, nullable=True)
    is_correct: bool = False
    question: Optional[Question] = Relationship(back_populates="answers")

class GivenAnswer(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    question_id: int = Field(foreign_key="question.id")
    answer_id: int = Field(foreign_key="answer.id")


class AnswerRead(SQLModel):
    id: int
    text: Optional[str]
    is_correct: bool


class GivenAnswerCreate(SQLModel):
    question_id: int
    answer_id: int


class GivenAnswerRead(SQLModel):
    id: int
    question_id: int
    answer_id: int


class QuestionRead(SQLModel):
    id: int
    text: Optional[str]
    answers: list[AnswerRead] = []
    given_answer: Optional[GivenAnswerRead] = None
