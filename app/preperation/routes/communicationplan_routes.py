from typing import List

from fastapi import APIRouter, Depends, Path, HTTPException
from sqlmodel import Session, select, desc
from app.database import get_session
from app.preperation.models.preperation import CommunicationPlan

router = APIRouter(prefix="/communicationplan", tags=["communicationplan"])


@router.get("/", response_model=List[CommunicationPlan])
def get_communication_plan(session: Session = Depends(get_session)):
    statement = select(CommunicationPlan).order_by(CommunicationPlan.id)

    communication_plans = session.exec(statement).all()
    return communication_plans


@router.post("/", response_model=CommunicationPlan)
def create_communication_plan(new_communication_plan: CommunicationPlan, session: Session = Depends(get_session)):
    session.add(new_communication_plan)
    session.commit()
    session.refresh(new_communication_plan)
    return new_communication_plan


@router.put("/{id}", response_model=CommunicationPlan)
def update_communication_plan(id: int, updated_plan: CommunicationPlan, session: Session = Depends(get_session)):
    db_plan = session.get(CommunicationPlan, id)
    if not db_plan:
        raise HTTPException(status_code=404, detail=f"Communication plan with ID: {id} not found")

    plan_data = updated_plan.model_dump(exclude_unset=True)

    for key, value in plan_data.items():
        setattr(db_plan, key, value)

    session.commit()
    session.refresh(db_plan)
    return db_plan


@router.delete("/{id}")
def delete_communication_plan(id: int, session: Session = Depends(get_session)):
    db_plan = session.get(CommunicationPlan, id)
    if not db_plan:
        raise HTTPException(status_code=404, detail=f"Communication plan with ID: {id} not found")

    session.delete(db_plan)
    session.commit()
    return {"message": f"Communication plan with ID: {id} deleted successfully"}
