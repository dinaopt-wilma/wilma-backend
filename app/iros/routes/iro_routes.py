from datetime import datetime

from fastapi import APIRouter, Depends, Response, status
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO
from app.topics.models.topics import FullTopic, TopicType
from app.topics.routes.topic_routes import get_chosen_type
from app.util.data_helpers import refresh_risk_details

router = APIRouter(prefix='/iros', tags=['iros'])


@router.get("/", tags=['iros'])
def get_all_iros(session: Session = Depends(get_session)):
    chosen_type = get_chosen_type(session).type

    query = select(IRO).join(FullTopic, IRO.fulltopic_id == FullTopic.id)

    if chosen_type == TopicType.VSME_EXTRA:
        query = query.where(FullTopic.type.in_([TopicType.VSME_EXTRA, TopicType.VSME_BASE]))
    else:
        query = query.where(FullTopic.type == chosen_type)

    iros = session.exec(query).all()
    return iros


@router.post("/", tags=['iros'])
def add_iro(iro: IRO, session: Session = Depends(get_session)):
    new_iro = iro

    new_iro.last_modified = datetime.now()

    session.add(new_iro)
    session.commit()
    session.refresh(new_iro)

    refresh_risk_details(session, new_iro, False)

    session.refresh(new_iro)
    return new_iro


@router.put("/{iro_id}", tags=['iros'])
def edit_iro(
        iro: IRO,
        iro_id: int,
        response: Response,
        session: Session = Depends(get_session)
):
    new_iro = session.exec(select(IRO).where(IRO.id == iro_id)).first()

    if new_iro is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    new_iro.type = iro.type
    new_iro.text = iro.text

    new_iro.last_modified = datetime.now()

    session.add(new_iro)
    session.commit()
    session.refresh(new_iro)

    refresh_risk_details(session, new_iro, False)

    session.refresh(new_iro)
    return new_iro


@router.delete("/{iro_id}", tags=['iros'])
def delete_iro(iro_id: int, response: Response, session: Session = Depends(get_session)):
    old_iro = session.exec(select(IRO).where(IRO.id == iro_id)).first()

    if old_iro is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    refresh_risk_details(session, old_iro, True)

    session.delete(old_iro)
    session.commit()
    return {}


@router.delete("/", tags=['iros'])
def delete_all_iros(session: Session = Depends(get_session)):
    iros = session.exec(select(IRO)).all()

    for iro in iros:
        refresh_risk_details(session, iro, True)
        session.delete(iro)

    session.commit()
    return {}
