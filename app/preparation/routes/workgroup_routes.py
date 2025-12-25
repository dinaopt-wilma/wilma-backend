from typing import List
from fastapi import APIRouter, Depends, HTTPException, Path
from sqlmodel import Session, select

from app.database import get_session
from app.preparation.models.preperation import WorkGroup

router = APIRouter(prefix='/workgroups', tags=['work-group'])


@router.post("/", response_model=WorkGroup)
def create_work_group(work_group: WorkGroup, session: Session = Depends(get_session)):
    session.add(work_group)
    session.commit()
    session.refresh(work_group)
    return work_group


@router.get("/", response_model=List[WorkGroup])
def get_all_work_groups(session: Session = Depends(get_session)):
    statement = select(WorkGroup).order_by(WorkGroup.id)
    results = session.exec(statement).all()
    return results


@router.put("/{id}", response_model=WorkGroup)
def update_work_group(id: int, updated_work_group: WorkGroup, session: Session = Depends(get_session)):
    db_work_group = session.get(WorkGroup, id)
    if not db_work_group:
        raise HTTPException(status_code=404, detail=f"Work group with ID {id} not found")

    work_group_data = updated_work_group.model_dump(exclude_unset=True)
    for key, value in work_group_data.items():
        setattr(db_work_group, key, value)

    session.commit()
    session.refresh(db_work_group)
    return db_work_group


@router.delete("/{id}")
def delete_work_group(id: int, session: Session = Depends(get_session)):
    work_group = session.get(WorkGroup, id)
    if not work_group:
        raise HTTPException(status_code=404, detail=f"Work group with ID {id} not found")

    session.delete(work_group)
    session.commit()
    return {"message": f"Work group with ID {id} has been deleted"}
