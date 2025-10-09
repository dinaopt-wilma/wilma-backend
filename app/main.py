import os
from datetime import datetime

import jwt
from dotenv import load_dotenv, find_dotenv
from fastapi import FastAPI, Request
from starlette.responses import Response

from app.answers.routes import kpi_rating_routes
from app.answers.routes import rating_routes
from app.database import set_db_url, set_user
from app.iros.routes import iro_routes
from app.kpis.routes import kpi_routes
from app.mail.routes import mail_routes
from app.matrix.routes import matrix_routes
from app.preperation.routes import stakeholder_routes, companyprofile_routes, workgroup_routes, \
    communicationplan_routes, corporate_analysis_routes, environmental_analysis_routes, swot_analysis_routes, \
    strategy_routes
from app.progress.routes import progress_routes
from app.report.routes import report_routes
from app.topics.routes import topic_routes
from app.util.DockerHandler import DockerHandler

load_dotenv(find_dotenv())

app = FastAPI()
app.include_router(topic_routes.router)
app.include_router(rating_routes.router)
app.include_router(kpi_routes.router)
app.include_router(kpi_rating_routes.router)
app.include_router(iro_routes.router)
app.include_router(mail_routes.router)
app.include_router(progress_routes.router)
app.include_router(matrix_routes.router)
app.include_router(report_routes.router)

app.include_router(workgroup_routes.router)
app.include_router(companyprofile_routes.router)
app.include_router(stakeholder_routes.router)
app.include_router(communicationplan_routes.router)
app.include_router(corporate_analysis_routes.router)
app.include_router(environmental_analysis_routes.router)
app.include_router(swot_analysis_routes.router)
app.include_router(strategy_routes.router)

handler: DockerHandler | None = DockerHandler() if os.environ.get("MULTIUSER") == "true" else None


@app.middleware("http")
async def check_auth(request: Request, call_next):
    if not os.environ.get("AUTH_CHECK") == "true":
        set_db_url(db_url=os.environ.get('DB_URL'))
        set_user(user_id="0")
        return await call_next(request)

    auth_header = request.headers['authorization']

    if not auth_header.startswith('Bearer '):
        return Response(status_code=401, content="Invalid authentication scheme")

    token = auth_header.replace('Bearer ', '')

    try:
        payload = jwt.decode(token, options={"verify_signature": False})

        if 'exp' in payload:
            expiry = datetime.fromtimestamp(payload['exp'])
            if expiry < datetime.now():
                return Response(status_code=401, content="Token expired")

        if 'sub' not in payload:
            return Response(status_code=401, content="Invalid token payload")

        user_id = payload['sub']

        if handler:
            handler.create_instance(user_id)
            set_db_url(user_id=user_id)
        else:
            set_db_url(db_url=os.environ.get('DB_URL'))
            set_user(user_id=user_id)

        return await call_next(request)

    except jwt.DecodeError:
        return Response(status_code=401, content="Invalid token")


@app.get("/")
def read_root():
    return {"Hello World!"}
