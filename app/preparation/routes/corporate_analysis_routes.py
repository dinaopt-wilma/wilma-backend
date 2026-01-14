from app.preparation.models.preparation import CorporateAnalysis
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(CorporateAnalysis, prefix="/corporate-analyses", tag="corporate-analysis")
router = crud.router
