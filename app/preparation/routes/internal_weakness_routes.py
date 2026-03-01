from app.preparation.models.preparation import InternalWeakness
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(InternalWeakness, prefix="/internal-weaknesses", tag="internal-weakness")
router = crud.router
