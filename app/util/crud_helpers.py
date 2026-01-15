from typing import TypeVar, Type

from fastapi import HTTPException, status
from sqlmodel import Session, SQLModel

T = TypeVar("T", bound=SQLModel)


def update_model(model: Type[T], item_id: int, updated_data: SQLModel, session: Session) -> T:
    db_item = session.get(model, item_id)
    if not db_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{model.__name__} with ID: {item_id} not found"
        )

    item_data = updated_data.model_dump(exclude_unset=True)
    for key, value in item_data.items():
        setattr(db_item, key, value)

    session.commit()
    session.refresh(db_item)
    return db_item

def delete_entry(model: Type[T], item_id: int, session: Session) -> None:
    db_item = session.get(model, item_id)
    if not db_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{model.__name__} with ID: {item_id} not found"
        )

    session.delete(db_item)
    session.commit()


def create_entry(item: T, session: Session) -> T:
    session.add(item)
    session.commit()
    session.refresh(item)
    return item
