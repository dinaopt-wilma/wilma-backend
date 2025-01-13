from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlmodel import Session, select

from app.answers.models.rating import Rating
from app.database import get_session
from app.iros.models.iros import IRO
from app.topics.models.topics import FullTopic

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("/topic")
def get_topic_progress(session: Session = Depends(get_session)):
    current_statement = (
        select(func.count(FullTopic.id))
        .where(FullTopic.status >= 0)
    )

    total_statement = (
        select(func.count(FullTopic.id))
    )

    current = session.execute(current_statement).first()
    total = session.execute(total_statement).first()
    return {"current": current[0], "total": total[0]}


@router.get("/iro")
def get_iro_progress(session: Session = Depends(get_session)):
    current_statement = (
        select(func.count(func.distinct(FullTopic.id))).
        join(IRO, IRO.fulltopic_id == FullTopic.id)
        .where(FullTopic.status == 1)
    )

    total_statement = (
        select(func.count(FullTopic.id)).
        where(FullTopic.status == 1)
    )

    current = session.execute(current_statement).first()
    total = session.execute(total_statement).first()
    return {"current": current[0], "total": total[0]}


@router.get("/rating")
def get_rating_progress(session: Session = Depends(get_session)):
    current_statement = (
        select(func.count(Rating.id))
    )
    total_statement = (
        select(func.count(FullTopic.id)).
        join(IRO, IRO.fulltopic_id == FullTopic.id)
        .where(FullTopic.status == 1)
    )

    current = session.execute(current_statement).first()
    total = session.execute(total_statement).first()

    return {"current": current[0], "total": total[0]}


@router.get("/total")
def get_total_progress(session: Session = Depends(get_session)):
    response_topic = get_topic_progress(session)
    current_step = 1

    if response_topic["current"] == response_topic["total"]:
        current_step = current_step + 1

        response_iro = get_iro_progress(session)
        if response_iro["current"] == response_iro["total"]:
            current_step = current_step + 1

            response_rating = get_rating_progress(session)
            if response_rating["current"] == response_rating["total"]:
                current_step = current_step + 1

    return {"current": current_step, "total": 6}


