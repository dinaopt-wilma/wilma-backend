from app.preparation.models.stakeholder import Stakeholder
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(Stakeholder, prefix="/stakeholders", tag="stakeholder")
router = crud.router
