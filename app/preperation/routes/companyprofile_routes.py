from fastapi import APIRouter, Depends, HTTPException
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


@router.get("/", response_model=CompanyProfile)
def get_company_profile(session: Session = Depends(get_session)):
    result = session.exec(select(CompanyProfile)).first()
    if not result:
        result = CompanyProfile()
        session.add(result)
        session.commit()
        session.refresh(result)
    return result


@router.put("/", response_model=CompanyProfile)
def update_company_profile(company_profile: CompanyProfile, session: Session = Depends(get_session)):
    db_company_profile = session.exec(select(CompanyProfile)).first()
    if not db_company_profile:
        raise HTTPException(status_code=404, detail=f"Company profile not found")

    company_profile_data = company_profile.dict(exclude_unset=True)
    for key, value in company_profile_data.items():
        setattr(db_company_profile, key, value)

    session.add(db_company_profile)
    session.commit()
    session.refresh(db_company_profile)
    return db_company_profile


@router.delete("/", response_model=dict)
def delete_company_profile(session: Session = Depends(get_session)):
    company_profile = session.exec(select(CompanyProfile)).first()
    if not company_profile:
        raise HTTPException(status_code=404, detail=f"Company profile not found")

    session.delete(company_profile)
    session.commit()
    return {"message": f"Company profile with ID {id} has been deleted"}
