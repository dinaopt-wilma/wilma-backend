import os.path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlmodel import Session

from app.database import get_session
from app.util.ReportCreator import ReportCreator

router = APIRouter(prefix='/reports', tags=['reports'])

BASE_REPORT_PATH = "files/reports/"

FORMAT_INFO = {
    "docx": {"ext": "docx", "media_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "tex": {"ext": "tex", "media_type": "application/x-tex"},
    "md": {"ext": "md", "media_type": "text/markdown"}
}


@router.get('/generate')
async def generate_report(session: Session = Depends(get_session)):
    ReportCreator.generate_report(session)

    return None


@router.get('/')
async def get_report(file_format: str = Query(
    "docx",
    description="Report format",
    regex="^(docx|tex|md)$"
), session: Session = Depends(get_session)):
    report_path = os.path.join(BASE_REPORT_PATH, f'report.{file_format}')

    if not os.path.isfile(report_path):
        ReportCreator.generate_report(session)

    return FileResponse(
        path=report_path,
        media_type=FORMAT_INFO[file_format]["media_type"],
        filename=f"report.{file_format}"
    )
