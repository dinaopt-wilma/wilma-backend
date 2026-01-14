from typing import TypeVar, Generic, Type, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select, SQLModel

from app.database import get_session

T = TypeVar("T", bound=SQLModel)


class CRUDRouter(Generic[T]):
    def __init__(self, model: Type[T], prefix: str, tag: str):
        self.model = model
        self.router = APIRouter(prefix=prefix, tags=[tag])
        self._register_routes()

    def _register_routes(self):
        @self.router.get("/", response_model=List[self.model])
        def get_all(session: Session = Depends(get_session)):
            return self.get_all(session)

        @self.router.post("/", response_model=self.model, status_code=status.HTTP_201_CREATED)
        def create(item: self.model, session: Session = Depends(get_session)):
            return self.create(item, session)

        @self.router.put("/{id}", response_model=self.model)
        def update(id: int, updated_item: self.model, session: Session = Depends(get_session)):
            return self.update(id, updated_item, session)

        @self.router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
        def delete(id: int, session: Session = Depends(get_session)):
            return self.delete(id, session)

    def get_all(self, session: Session):
        statement = select(self.model).order_by(self.model.id)
        return session.exec(statement).all()

    def create(self, item: T, session: Session) -> T:
        session.add(item)
        session.commit()
        session.refresh(item)
        return item

    def update(self, id: int, updated_item: T, session: Session) -> T:
        db_item = session.get(self.model, id)
        if not db_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.model.__name__} with ID: {id} not found"
            )

        item_data = updated_item.model_dump(exclude_unset=True)
        for key, value in item_data.items():
            setattr(db_item, key, value)

        session.commit()
        session.refresh(db_item)
        return db_item

    def delete(self, id: int, session: Session) -> None:
        db_item = session.get(self.model, id)
        if not db_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.model.__name__} with ID: {id} not found"
            )

        session.delete(db_item)
        session.commit()
