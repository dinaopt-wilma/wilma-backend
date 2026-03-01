from app.preparation.models.preparation import InternalStrength
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(InternalStrength, prefix="/internal-strengths", tag="internal-strength")
router = crud.router
