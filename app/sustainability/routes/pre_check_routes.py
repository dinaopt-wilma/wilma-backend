from fastapi import Depends, HTTPException
from sqlmodel import Session

from app.database import get_session
from app.sustainability.models.pre_check import PreCheckQuestion
from app.util.crud_factory import CRUDRouter, T


class PreCheckRoutes(CRUDRouter[PreCheckQuestion]):
    def __init__(self):
        super().__init__(model=PreCheckQuestion, prefix="/pre-check", tag="pre-check")

    def create(self, item: PreCheckQuestion, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405, detail="Das Erstellen neuer Pre-Check-Fragen ist nicht erlaubt.")

    def delete(self, item_id: int, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405, detail="Das Löschen von Pre-Check-Fragen ist nicht erlaubt.")


crud = PreCheckRoutes()
router = crud.router
