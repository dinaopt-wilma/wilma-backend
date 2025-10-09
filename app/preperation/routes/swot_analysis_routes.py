from typing import List

from fastapi import APIRouter, Depends, Path, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.preperation.models.preperation import SwotAnalysisPoint

router = APIRouter(prefix="/swotanalysis", tags=["swotanalysis"])


@router.get("/points", response_model=List[SwotAnalysisPoint])
def get_swot_analysis_points(session: Session = Depends(get_session)):
    statement = select(SwotAnalysisPoint).order_by(SwotAnalysisPoint.id)
    swot_analysis_points = session.exec(statement).all()
    return swot_analysis_points


@router.post("/points", response_model=SwotAnalysisPoint)
def create_swot_analysis_point(new_swot_analysis_point: SwotAnalysisPoint, session: Session = Depends(get_session)):
    session.add(new_swot_analysis_point)
    session.commit()
    session.refresh(new_swot_analysis_point)
    return new_swot_analysis_point


@router.put("/points/{id}", response_model=SwotAnalysisPoint)
def update_swot_analysis_point(id: int, updated_swot_analysis_point: SwotAnalysisPoint,
                               session: Session = Depends(get_session)):
    db_swot_analysis_point = session.get(SwotAnalysisPoint, id)
    if not db_swot_analysis_point:
        raise HTTPException(status_code=404, detail=f"SWOT analysis with ID: {id} not found")

    swot_analysis_data = updated_swot_analysis_point.model_dump(exclude_unset=True)

    for key, value in swot_analysis_data.items():
        setattr(db_swot_analysis_point, key, value)

    session.commit()
    session.refresh(db_swot_analysis_point)
    return db_swot_analysis_point


@router.delete("/points/{id}")
def delete_swot_analysis_point(id: int, session: Session = Depends(get_session)):
    db_swot_analysis_point = session.get(SwotAnalysisPoint, id)

    if not db_swot_analysis_point:
        raise HTTPException(status_code=404, detail=f"SWOT analysis with ID: {id} not found")

    session.delete(db_swot_analysis_point)
    session.commit()
    return {"message": f"SWOT-Analysis with ID: {id} deleted successfully"}
