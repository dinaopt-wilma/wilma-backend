from fastapi import FastAPI

from app.answers.routes import kpi_rating_routes
from app.answers.routes import rating_routes
from app.iros.routes import iro_routes
from app.kpis.routes import kpi_routes
from app.mail.routes import mail_routes
from app.matrix.routes import matrix_routes
from app.preperation.routes import stakeholder_routes, companyprofile_routes, workgroup_routes
from app.progress.routes import progress_routes
from app.topics.routes import topic_routes
from app.report.routes import report_routes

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



@app.get("/")
def read_root():
    return {"Hello World!"}
