from app.preparation.models.preparation import CommunicationPlan
from app.util.sortable_crud_factory import SortableCRUDRouter

crud = SortableCRUDRouter(model=CommunicationPlan, prefix="/communication-plan", tag="communication-plan")
router = crud.router
