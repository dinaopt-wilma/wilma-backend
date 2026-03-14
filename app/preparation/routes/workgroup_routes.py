from app.preparation.models.preparation import WorkGroup
from app.util.sortable_crud_factory import SortableCRUDRouter

crud = SortableCRUDRouter(WorkGroup, prefix="/workgroups", tag="workgroups")
router = crud.router
