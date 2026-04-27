from fastapi import HTTPException, Depends
from sqlmodel import Session, select
from app.util.crud_factory import CRUDRouter
from app.sustainability.models.smart_goals import SmartGoal
from app.database import get_session
class SmartGoalRouter(CRUDRouter[SmartGoal]):
    def __init__(self):
        super().__init__(model=SmartGoal, prefix="/smart-goals", tag="smart-goals")

    def create(self, item: SmartGoal, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405,
                            detail="Das Erstellen neuer Smart Goals ist nicht erlaubt. Bitte aktualisieren Sie den bestehenden Eintrag.")

    def delete(self, item_id: int, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405, detail="Das Löschen von Smart Goals ist nicht erlaubt.")


crud = SmartGoalRouter()
router = crud.router
