from fastapi import HTTPException, Depends
from sqlmodel import Session
from app.sustainability.models.pyramid import Pyramid
from app.util.crud_factory import CRUDRouter
from app.database import get_session


class PyramidRouter(CRUDRouter[Pyramid]):
    def __init__(self):
        super().__init__(model=Pyramid, prefix="/pyramid", tag="pyramid")

    def create(self, item: Pyramid, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405,
                            detail="Das Erstellen neuer Pyramiden-Einträge ist nicht erlaubt. Bitte aktualisieren Sie die bestehenden Eintrag.")

    def delete(self, item_id: int, session: Session = Depends(get_session)):
        raise HTTPException(status_code=405, detail="Das Löschen von Pyramiden-Einträgen ist nicht erlaubt.")


crud = PyramidRouter()
router = crud.router
