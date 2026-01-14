from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO
from app.topics.models.topics import FullTopic
from app.util.data_helpers import refresh_risk_details, append_type_filter

router = APIRouter(prefix='/iros', tags=['iros'])


@router.get("/")
def get_all_iros(session: Session = Depends(get_session)):
    query = select(IRO).join(FullTopic, IRO.fulltopic_id == FullTopic.id)
    query = append_type_filter(query, session)
    return session.exec(query).all()


@router.post("/", status_code=status.HTTP_201_CREATED)
def add_iro(iro: IRO, session: Session = Depends(get_session)):
    iro.last_modified = datetime.now()

    session.add(iro)
    session.commit()
    session.refresh(iro)

    refresh_risk_details(session, iro, False)
    session.refresh(iro)
    return iro


@router.put("/{iro_id}")
def edit_iro(iro: IRO, iro_id: int, session: Session = Depends(get_session)):
    existing_iro = session.exec(select(IRO).where(IRO.id == iro_id)).first()

    if existing_iro is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IRO not found")

    existing_iro.type = iro.type
    existing_iro.text = iro.text
    existing_iro.last_modified = datetime.now()

    session.add(existing_iro)
    session.commit()
    session.refresh(existing_iro)

    refresh_risk_details(session, existing_iro)
    session.refresh(existing_iro)
    return existing_iro


@router.delete("/{iro_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_iro(iro_id: int, session: Session = Depends(get_session)):
    iro = session.exec(select(IRO).where(IRO.id == iro_id)).first()

    if iro is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IRO not found")

    refresh_risk_details(session, iro, True)

    session.delete(iro)
    session.commit()


@router.delete("/", status_code=status.HTTP_204_NO_CONTENT)
def delete_all_iros(session: Session = Depends(get_session)):
    iros = session.exec(select(IRO)).all()

    for iro in iros:
        refresh_risk_details(session, iro, True)
        session.delete(iro)

    session.commit()
