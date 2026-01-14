from app.preparation.models.swot import SwotAnalysisPoint
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(SwotAnalysisPoint, prefix="/swot-analysis", tag="swot-analysis")
router = crud.router
