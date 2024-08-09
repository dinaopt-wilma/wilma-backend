from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.answers.models.kpi import KPIRating
from app.database import get_session
from app.kpis.models.kpis import KPI, TopicKPI, KPIMDR, MDR, KPIAR, AR
from app.topics.models.topics import FullTopic

router = APIRouter(prefix='/kpis', tags=['kpis'])


@router.get("/", tags=['kpis'])
def get_all_kpis(session: Session = Depends(get_session)):
    kpis = session.exec(select(KPI)).all()
    return kpis


@router.get("/base", tags=['kpis'])
def get_base_kpis(session: Session = Depends(get_session)):
    kpis = (session.execute(select(KPI, KPIRating)
                            .outerjoin(KPIRating, KPIRating.kpi_id == KPI.id)
                            .where(KPI.id.not_in(select(TopicKPI.kpi_id))))
            .mappings()
            .all())
    return kpis


@router.get("/chosen", tags=['kpis'])
def get_necessary_kpis(session: Session = Depends(get_session)):
    kpis = (session.execute(select(KPI, FullTopic, KPIRating)
                            .outerjoin(KPIRating, KPIRating.kpi_id == KPI.id)
                            .outerjoin(TopicKPI, TopicKPI.kpi_id == KPI.id)
                            .outerjoin(FullTopic, FullTopic.id == TopicKPI.topic_id)
                            .where(FullTopic.status == 1)
                            )
            .mappings()
            .all())

    return kpis


@router.get("/topic-kpi/{topic_id}", tags=['kpis'])
def get_topic_kpi(topic_id: int, session: Session = Depends(get_session)):
    kpis = (session.execute(select(KPI, FullTopic, KPIRating)
                            .outerjoin(KPIRating, KPIRating.kpi_id == KPI.id)
                            .outerjoin(TopicKPI, TopicKPI.kpi_id == KPI.id)
                            .outerjoin(FullTopic, FullTopic.id == TopicKPI.topic_id)
                            .where(TopicKPI.topic_id == topic_id)
                            )
            .mappings()
            .all())

    return kpis
