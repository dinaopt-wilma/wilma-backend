from typing import List

from fastapi import APIRouter, Depends, Path, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.preparation.models.preperation import EnvironmentalAnalysis

router = APIRouter(prefix="/environmentalanalyses", tags=["environmentalanalyses"])


@router.get("/", response_model=List[EnvironmentalAnalysis])
def get_environmental_analyses(session: Session = Depends(get_session)):
    statement = select(EnvironmentalAnalysis).order_by(EnvironmentalAnalysis.id)

    environmental_analysis = session.exec(statement).all()
    return environmental_analysis


@router.post("/", response_model=EnvironmentalAnalysis)
def create_environmental_analysis(new_environmental_analysis: EnvironmentalAnalysis,
                                  session: Session = Depends(get_session)):
    session.add(new_environmental_analysis)
    session.commit()
    session.refresh(new_environmental_analysis)
    return new_environmental_analysis


@router.put("/{id}", response_model=EnvironmentalAnalysis)
def update_environmental_analysis(id: int, updated_environmental_analysis: EnvironmentalAnalysis,
                                  session: Session = Depends(get_session)):
    db_environmental_analysis = session.get(EnvironmentalAnalysis, id)
    if not db_environmental_analysis:
        raise HTTPException(status_code=404,
                            detail=f"Environmental analysis with ID: {id} not found")

    environmental_analysis_data = updated_environmental_analysis.model_dump(exclude_unset=True)

    for key, value in environmental_analysis_data.items():
        setattr(db_environmental_analysis, key, value)

    session.commit()
    session.refresh(db_environmental_analysis)
    return db_environmental_analysis


@router.delete("/{id}")
def delete_environmental_analysis(id: int, session: Session = Depends(get_session)):
    db_environmental_analysis = session.get(EnvironmentalAnalysis, id)
    if not db_environmental_analysis:
        raise HTTPException(status_code=404, detail=f"Environmental analysis with ID: {id} not found")

    session.delete(db_environmental_analysis)
    session.commit()
    return {"message": f"Environmental analysis with ID: {id} deleted successfully"}
