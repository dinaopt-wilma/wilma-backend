from typing import List
from fastapi import APIRouter, Depends, HTTPException, Path
from sqlmodel import Session, select

from app.database import get_session
from app.preperation.models.preperation import CompanyProfile

router = APIRouter(prefix='/companyprofile', tags=['company-profile'])


@router.post("/", response_model=CompanyProfile)
def create_company_profile(company_profile: CompanyProfile, session: Session = Depends(get_session)):
    session.add(company_profile)
    session.commit()
    session.refresh(company_profile)
    return company_profile


@router.get("/{id}", response_model=CompanyProfile)
def get_company_profile(id: int = Path(..., description="The ID of the company profile to get"),
                        session: Session = Depends(get_session)):
    statement = select(CompanyProfile).where(CompanyProfile.id == id)
    result = session.exec(statement).first()
    if not result:
        raise HTTPException(status_code=404, detail=f"Company profile with ID {id} not found")
    return result


@router.put("/{id}", response_model=CompanyProfile)
def update_company_profile(company_profile: CompanyProfile,
                           id: int = Path(..., description="The ID of the company profile to update"),
                           session: Session = Depends(get_session)):
    db_company_profile = session.get(CompanyProfile, id)
    if not db_company_profile:
        raise HTTPException(status_code=404, detail=f"Company profile with ID {id} not found")

    # Update model attributes
    company_profile_data = company_profile.dict(exclude_unset=True)
    for key, value in company_profile_data.items():
        setattr(db_company_profile, key, value)

    session.add(db_company_profile)
    session.commit()
    session.refresh(db_company_profile)
    return db_company_profile


@router.delete("/{id}", response_model=dict)
def delete_company_profile(id: int = Path(..., description="The ID of the company profile to delete"),
                           session: Session = Depends(get_session)):
    company_profile = session.get(CompanyProfile, id)
    if not company_profile:
        raise HTTPException(status_code=404, detail=f"Company profile with ID {id} not found")

    session.delete(company_profile)
    session.commit()
    return {"message": f"Company profile with ID {id} has been deleted"}