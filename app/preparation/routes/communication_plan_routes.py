from app.preparation.models.preparation import CommunicationPlan
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(CommunicationPlan, prefix="/communication-plan", tag="communication-plan")
router = crud.router
