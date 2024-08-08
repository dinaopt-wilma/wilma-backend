from fastapi import APIRouter, Depends
from sqlmodel import Session, select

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
    kpis = (session.execute(select(KPI, MDR, AR)
                            .outerjoin(KPIMDR, KPIMDR.kpi_id == KPI.id)
                            .outerjoin(MDR, KPIMDR.mdr_id == MDR.id)
                            .outerjoin(KPIAR, KPI.id == KPIAR.kpi_id)
                            .outerjoin(AR, KPIAR.ar_id == AR.id)
                            .where(KPI.id.not_in(select(TopicKPI.kpi_id))))
            .mappings()
            .all())
    return kpis


@router.get("/chosen", tags=['kpis'])
def get_necessary_kpis(session: Session = Depends(get_session)):
    kpis = (session.execute(select(KPI, FullTopic, MDR, AR)
                            .outerjoin(KPIMDR, KPIMDR.kpi_id == KPI.id)
                            .outerjoin(MDR, KPIMDR.mdr_id == MDR.id)
                            .outerjoin(KPIAR, KPI.id == KPIAR.kpi_id)
                            .outerjoin(AR, KPIAR.ar_id == AR.id)
                            .outerjoin(TopicKPI, TopicKPI.kpi_id == KPI.id)
                            .outerjoin(FullTopic, FullTopic.id == TopicKPI.topic_id)
                            .where(FullTopic.status == 1)
                            )
            .mappings()
            .all())

    return kpis
