from app.preparation.models.preparation import EnvironmentalAnalysis
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(EnvironmentalAnalysis, prefix="/environmental-analyses", tag="environmental analyses")
router = crud.router
