from typing import TypeVar, Generic, Type, List

from fastapi import APIRouter, Depends, status, HTTPException
from sqlmodel import Session, select, SQLModel, func

from app.database import get_session
from app.util.crud_helpers import update_model, create_entry, delete_entry
from app.preparation.models.reorder_request import ReorderRequest

T = TypeVar("T", bound=SQLModel)


class SortableCRUDRouter(Generic[T]):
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

        @self.router.put("/reorder")
        def reorder(body: ReorderRequest, session: Session = Depends(get_session)):
            return self.reorder(body.orderedIds, session)

        @self.router.put("/{item_id}", response_model=self.model)
        def update(item_id: int, updated_item: self.model, session: Session = Depends(get_session)):
            return self.update(item_id, updated_item, session)

        @self.router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
        def delete(item_id: int, session: Session = Depends(get_session)):
            return self.delete(item_id, session)

    def get_all(self, session: Session):
        statement = select(self.model).order_by(self.model.sort_order)
        return session.exec(statement).all()

    def create(self, item: T, session: Session = Depends(get_session)):
        max_order = session.exec(
            select(func.coalesce(func.max(self.model.sort_order), -1))
        ).one()
        item.sort_order = max_order + 1
        return create_entry(item, session)

    def reorder(self, ids: List[int], session: Session):
        if not ids:
            raise HTTPException(status_code=400, detail="orderedIds must not be empty")

        items = session.exec(
            select(self.model).where(self.model.id.in_(ids))
        ).all()

        if len(items) != len(ids):
            found_ids = {p.id for p in items}
            missing = [i for i in ids if i not in found_ids]
            raise HTTPException(status_code=400, detail=f"IDs not found: {missing}")

        item_map = {p.id: p for p in items}
        try:
            for index, item_id in enumerate(ids):
                item_map[item_id].sort_order = index
            session.commit()
        except Exception:
            session.rollback()
            raise HTTPException(status_code=500, detail="Reorder failed")

        return {"status": "ok"}

    def update(self, item_id: int, updated_item: T, session: Session) -> T:
        return update_model(self.model, item_id, updated_item, session)

    def delete(self, item_id: int, session: Session) -> None:
        delete_entry(self.model, item_id, session)
