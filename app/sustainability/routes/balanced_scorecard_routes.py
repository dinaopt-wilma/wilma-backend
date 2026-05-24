from app.sustainability.models.balanced_scorecard import BalancedScorecard
from app.util.crud_factory import CRUDRouter

crud = CRUDRouter(BalancedScorecard, prefix="/balanced-scorecard", tag="balanced-scorecard")
router = crud.router
