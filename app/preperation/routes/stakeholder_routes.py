from typing import List
from fastapi import APIRouter, Depends, HTTPException, Path
from sqlmodel import Session, select

from app.database import get_session
from app.preperation.models.preperation import Stakeholder

router = APIRouter(prefix='/stakeholders', tags=['stakeholder'])


@router.post("/", response_model=Stakeholder)
def create_stakeholder(stakeholder: Stakeholder, session: Session = Depends(get_session)):
    session.add(stakeholder)
    session.commit()
    session.refresh(stakeholder)
    return stakeholder


@router.get("/", response_model=List[Stakeholder])
def get_all_stakeholders(session: Session = Depends(get_session)):
    statement = select(Stakeholder).order_by(Stakeholder.id)
    results = session.exec(statement).all()
    return results


@router.put("/{id}", response_model=Stakeholder)
def update_stakeholder(stakeholder: Stakeholder,
                       id: int = Path(..., description="The ID of the stakeholder to update"),
                       session: Session = Depends(get_session)):
    db_stakeholder = session.get(Stakeholder, id)
    if not db_stakeholder:
        raise HTTPException(status_code=404, detail=f"Stakeholder with ID {id} not found")

    # Update model attributes
    stakeholder_data = stakeholder.dict(exclude_unset=True)
    for key, value in stakeholder_data.items():
        setattr(db_stakeholder, key, value)

    session.add(db_stakeholder)
    session.commit()
    session.refresh(db_stakeholder)
    return db_stakeholder


@router.delete("/{id}", response_model=dict)
def delete_stakeholder(id: int = Path(..., description="The ID of the stakeholder to delete"),
                       session: Session = Depends(get_session)):
    stakeholder = session.get(Stakeholder, id)
    if not stakeholder:
        raise HTTPException(status_code=404, detail=f"Stakeholder with ID {id} not found")

    session.delete(stakeholder)
    session.commit()
    return {"message": f"Stakeholder with ID {id} has been deleted"}
