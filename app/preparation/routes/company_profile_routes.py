from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database import get_session
from app.preparation.models.preparation import CompanyProfile
from app.util.crud_factory import create_entry
from app.util.crud_helpers import update_model, delete_entry

router = APIRouter(prefix='/company-profile', tags=['company-profile'])


@router.post("/", response_model=CompanyProfile)
def create_company_profile(company_profile: CompanyProfile, session: Session = Depends(get_session)):
    create_entry(company_profile, session)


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
    return update_model(CompanyProfile, company_profile.id, company_profile, session)


@router.delete("/", response_model=dict)
def delete_company_profile(session: Session = Depends(get_session)):
    delete_entry(CompanyProfile, 0, session)
