from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select, func

from app.database import get_session
from app.preparation.models.preparation import CommunicationPlan
from app.preparation.models.reorder_request import ReorderRequest
from app.util.crud_helpers import update_model, delete_entry

router = APIRouter(prefix="/communication-plan", tags=["communication-plan"])


@router.get("/", response_model=List[CommunicationPlan])
def get_all(session: Session = Depends(get_session)):
    return session.exec(
        select(CommunicationPlan).order_by(CommunicationPlan.sort_order)
    ).all()


@router.post("/", response_model=CommunicationPlan, status_code=status.HTTP_201_CREATED)
def create(item: CommunicationPlan, session: Session = Depends(get_session)):
    max_order = session.exec(
        select(func.coalesce(func.max(CommunicationPlan.sort_order), -1))
    ).one()
    item.sort_order = max_order + 1
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@router.put("/reorder")
def reorder(body: ReorderRequest, session: Session = Depends(get_session)):
    ids = body.orderedIds
    if not ids:
        raise HTTPException(status_code=400, detail="orderedIds must not be empty")

    plans = session.exec(
        select(CommunicationPlan).where(CommunicationPlan.id.in_(ids))
    ).all()

    if len(plans) != len(ids):
        found_ids = {p.id for p in plans}
        missing = [i for i in ids if i not in found_ids]
        raise HTTPException(status_code=400, detail=f"IDs not found: {missing}")

    plan_map = {p.id: p for p in plans}
    try:
        for index, plan_id in enumerate(ids):
            plan_map[plan_id].sort_order = index
        session.commit()
    except Exception:
        session.rollback()
        raise HTTPException(status_code=500, detail="Reorder failed")

    return {"status": "ok"}


@router.put("/{item_id}", response_model=CommunicationPlan)
def update(item_id: int, updated_item: CommunicationPlan, session: Session = Depends(get_session)):
    return update_model(CommunicationPlan, item_id, updated_item, session)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(item_id: int, session: Session = Depends(get_session)):
    delete_entry(CommunicationPlan, item_id, session)
