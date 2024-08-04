from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database import get_session
from app.kpis.models.kpis import KPI
from app.topics.models.topics import FullTopic

router = APIRouter(prefix='/kpis', tags=['kpis'])


@router.get("/", tags=['kpis'])
def get_all_kpis(session: Session = Depends(get_session)):
    kpis = session.exec(select(KPI)).all()
    return kpis


@router.get("/necessary", tags=['kpis'])
def get_necessary_kpis(session: Session = Depends(get_session)):
    ids = (session.exec(select(KPI.id)
                        .outerjoin(FullTopic, FullTopic.id == KPI.full_topic_id)
                        .where(FullTopic.status == 1)
                        )
           .all())

    kpis = session.exec(select(KPI).where(KPI.id in ids or KPI.full_topic_id is None)).all()
    return kpis
