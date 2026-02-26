import os.path

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlmodel import Session
from starlette.responses import StreamingResponse

from app.database import get_session, user_id_context
from app.util.ReportCreator import ReportCreator
from app.util.dnk_helper import generate_dnk_file

router = APIRouter(prefix='/reports', tags=['reports'])

BASE_REPORT_PATH = "files/reports/"

FORMAT_INFO = {
    "docx": {"ext": "docx", "media_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "tex": {"ext": "tex", "media_type": "application/x-tex"},
    "md": {"ext": "md", "media_type": "text/markdown"}
}


@router.get('/dnk')
async def get_dnk_report(session: Session = Depends(get_session)):
    buffer = generate_dnk_file(session)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=dnk_export.xlsx"}
    )


@router.get('/generate')
async def generate_report(session: Session = Depends(get_session)):
    ReportCreator.generate_report(session, f"files/reports/{user_id_context.get()}")

    return None


@router.get('/')
async def get_report(file_format: str = Query(
    "docx",
    description="Report format",
    regex="^(docx|tex|md)$"
), session: Session = Depends(get_session)):
    report_path = os.path.join(BASE_REPORT_PATH, f'{user_id_context.get()}/report.{file_format}')

    if not os.path.isfile(report_path):
        ReportCreator.generate_report(session, f"files/reports/{user_id_context.get()}")

    return FileResponse(
        path=report_path,
        media_type=FORMAT_INFO[file_format]["media_type"],
        filename=f"report.{file_format}"
    )
