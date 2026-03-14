from app.preparation.models.stakeholder import Stakeholder
from app.util.sortable_crud_factory import SortableCRUDRouter

crud = SortableCRUDRouter(Stakeholder, prefix="/stakeholders", tag="stakeholder")
router = crud.router
