from app.preparation.models.preparation import ExternalRisk
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(ExternalRisk, prefix="/external-risks", tag="external-risk")
router = crud.router
