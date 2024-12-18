from fastapi import APIRouter, Depends, Path
from sqlalchemy import func
from sqlmodel import Session, select

from app.answers.models.rating import Rating
from app.database import get_session
from app.iros.models.iros import IRO
from app.topics.models.topics import FullTopic

router = APIRouter(prefix="/progress", tags=["progress"])

@router.get("/topic")
def getProgressTopic(session: Session = Depends(get_session)):
    statementCurrent = (
        select(func.count(FullTopic.id))
        .where(FullTopic.status >= 0)
    )

    statementTotal = (
        select(func.count(FullTopic.id))
    )

    current = session.execute(statementCurrent).first()
    total = session.execute(statementTotal).first()
    return {"current": current[0],"total" : total[0]}


@router.get("/iro")
def getProgressIro(session: Session = Depends(get_session)):
    statementCurrent = (
        select(func.count(func.distinct(FullTopic.id))).
        join(IRO, IRO.fulltopic_id == FullTopic.id)
        .where(FullTopic.status == 1)
    )

    statementTotal = (
        select(func.count(FullTopic.id)).
        where(FullTopic.status == 1)
    )

    current = session.execute(statementCurrent).first()
    total = session.execute(statementTotal).first()
    return {"current": current[0],"total" : total[0]}

@router.get("/rating")
def getProgressRating(session: Session = Depends(get_session)):
    statementCurrent = (
        select(func.count(Rating.id))
    )
    statementTotal = (
        select(func.count(FullTopic.id)).
        join(IRO, IRO.fulltopic_id == FullTopic.id)
        .where(FullTopic.status == 1)
    )

    current = session.execute(statementCurrent).first()
    total = session.execute(statementTotal).first()

    return {"current": current[0],"total" : total[0]}

@router.get("/total")
def getProgressTotal(session: Session = Depends(get_session)):
    responseTopic = getProgressTopic(session)
    currentStep = 0

    if(responseTopic["current"] == responseTopic["total"]):
        currentStep = currentStep + 1

        responseIro = getProgressIro(session)
        if(responseIro["current"] == responseIro["total"]):
            currentStep = currentStep + 1

            responseRating = getProgressRating(session)
            if(responseRating["current"] == responseRating["total"]):
                currentStep = currentStep + 1

    return {"current": currentStep,"total" : 5}