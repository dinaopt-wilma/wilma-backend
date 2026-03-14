from app.preparation.models.preparation import CommunicationPlan
from app.util.sortable_crud_factory import SortableCRUDRouter

router_factory = SortableCRUDRouter(model=CommunicationPlan, prefix="/communication-plan", tag="communication-plan")
router = router_factory.router
