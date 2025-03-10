from fastapi import APIRouter, Depends, Response
from sqlmodel import Session

from app.database import get_session
from app.util.ReportCreator import ReportCreator

router = APIRouter(prefix='/report', tags=['report'])


@router.get('/')
async def get_report(session: Session = Depends(get_session)):
    content: str = ReportCreator.generate_report(session)

    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=report.docx"}
    )
