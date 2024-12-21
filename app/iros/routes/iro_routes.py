from datetime import datetime

from fastapi import APIRouter, Depends, Response, status
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO

router = APIRouter(prefix='/iros', tags=['iros'])


@router.get("/", tags=['iros'])
def get_all_iros(session: Session = Depends(get_session)):
    iros = session.exec(select(IRO)).all()
    return iros


@router.post("/", tags=['iros'])
def add_iro(iro: IRO, session: Session = Depends(get_session)):
    new_iro = iro

    new_iro.last_modified = datetime.now()

    session.add(new_iro)
    session.commit()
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

    return new_iro


@router.delete("/{iro_id}", tags=['iros'])
def delete_iro(iro_id: int, response: Response, session: Session = Depends(get_session)):
    old_iro = session.exec(select(IRO).where(IRO.id == iro_id)).first()

    if old_iro is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    session.delete(old_iro)
    session.commit()
    return {}


@router.delete("/", tags=['iros'])
def delete_all_iros(session: Session = Depends(get_session)):
    iros = session.exec(select(IRO)).all()

    for iro in iros:
        session.delete(iro)

    session.commit()
    return {}
