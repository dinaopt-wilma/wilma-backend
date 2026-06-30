from fastapi import HTTPException, Depends
from sqlmodel import Session
from app.sustainability.models.pdca import PDCA
from app.util.crud_factory import CRUDRouter
from app.database import get_session


class PDCARouter(CRUDRouter[PDCA]):
    def __init__(self):
        super().__init__(model=PDCA, prefix="/pdca", tag="pdca")

    def create(self, item: PDCA, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405,
                            detail="Das Erstellen neuer PDCA-Einträge ist nicht erlaubt. Bitte aktualisieren Sie den bestehenden Eintrag.")

    def delete(self, item_id: int, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405, detail="Das Löschen von PDCA-Einträgen ist nicht erlaubt.")


crud = PDCARouter()
router = crud.router
