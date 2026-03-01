from app.preparation.models.preparation import ExternalChance
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(ExternalChance, prefix="/external-chances", tag="external-chance")
router = crud.router
