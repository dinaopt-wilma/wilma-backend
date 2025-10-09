from typing import List

from fastapi import APIRouter, Depends, Path, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.preperation.models.preperation import CorporateAnalysis

router = APIRouter(prefix="/corporateanalyses", tags=["corporateanalysis"])


@router.get("/", response_model=List[CorporateAnalysis])
def get_corporate_analyses(session: Session = Depends(get_session)):
    statement = select(CorporateAnalysis).order_by(CorporateAnalysis.id)

    corporate_analysis = session.exec(statement).all()
    return corporate_analysis


@router.post("/", response_model=CorporateAnalysis)
def create_corporate_analysis(new_corporate_analysis: CorporateAnalysis, session: Session = Depends(get_session)):
    session.add(new_corporate_analysis)
    session.commit()
    session.refresh(new_corporate_analysis)
    return new_corporate_analysis


@router.put("/{id}", response_model=CorporateAnalysis)
def update_corporate_analysis(id: int, updated_corporate_analysis: CorporateAnalysis,
                              session: Session = Depends(get_session)):
    db_corporate_analysis = session.get(CorporateAnalysis, id)
    if not db_corporate_analysis:
        raise HTTPException(status_code=404, detail=f"Corporate analysis with ID: {id} not found")

    corporate_analysis_data = updated_corporate_analysis.model_dump(exclude_unset=True)

    for key, value in corporate_analysis_data.items():
        setattr(db_corporate_analysis, key, value)

    session.commit()
    session.refresh(db_corporate_analysis)
    return db_corporate_analysis


@router.delete("/{id}")
def delete_corporate_analysis(id: int, session: Session = Depends(get_session)):
    db_corporate_analysis = session.get(CorporateAnalysis, id)
    if not db_corporate_analysis:
        raise HTTPException(status_code=404, detail=f"Corporate analysis with ID: {id} not found")

    session.delete(db_corporate_analysis)
    session.commit()
    return {"message": f"Corporate analysis with ID: {id} deleted successfully"}
