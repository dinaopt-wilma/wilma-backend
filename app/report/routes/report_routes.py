from fastapi import APIRouter, Depends, Response
from sqlmodel import Session

from app.database import get_session
from app.util.ReportCreator import ReportCreator

router = APIRouter(prefix='/report', tags=['report'])


@router.get('/')
async def generate_report(session: Session = Depends(get_session)):
    ReportCreator.generate_report(session)

    return None
