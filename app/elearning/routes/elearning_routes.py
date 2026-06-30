from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database import get_session
from app.elearning.models.elearning import Answer, GivenAnswer, GivenAnswerCreate, GivenAnswerRead, Question, \
    QuestionRead

router = APIRouter(prefix='/e-learn-quiz', tags=['e-learn-quiz'])


@router.get("/all-questions", response_model=list[QuestionRead])
def get_all_questions(session: Session = Depends(get_session)):
    questions = session.exec(select(Question)).all()
    result = []
    for question in questions:
        answers = session.exec(select(Answer).where(Answer.question_id == question.id)).all()
        given_answer = session.exec(select(GivenAnswer).where(GivenAnswer.question_id == question.id)).first()
        result.append(QuestionRead(id=question.id, text=question.text, answers=answers, given_answer=given_answer))
    return result


@router.delete("/given-answers")
def reset_quiz(session: Session = Depends(get_session)):
    given_answers = session.exec(select(GivenAnswer)).all()
    for ga in given_answers:
        session.delete(ga)
    session.commit()
    return {"message": "Quiz zurückgesetzt"}


@router.post("/given-answer", response_model=GivenAnswerRead)
def save_given_answer(given_answer: GivenAnswerCreate, session: Session = Depends(get_session)):
    db_given_answer = GivenAnswer.model_validate(given_answer)
    session.add(db_given_answer)
    session.commit()
    session.refresh(db_given_answer)
    return db_given_answer
