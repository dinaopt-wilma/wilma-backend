from app.preparation.models.preparation import WorkGroup
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(WorkGroup, prefix="/workgroups", tag="workgroups")
router = crud.router
