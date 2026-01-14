from typing import TypeVar, Type

from fastapi import HTTPException, status
from sqlmodel import Session, SQLModel

T = TypeVar("T", bound=SQLModel)


def update_model(session: Session, model: Type[T], id: int, updated_data: SQLModel) -> T:
    db_item = session.get(model, id)
    if not db_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{model.__name__} with ID: {id} not found"
        )

    item_data = updated_data.model_dump(exclude_unset=True)
    for key, value in item_data.items():
        setattr(db_item, key, value)

    session.commit()
    session.refresh(db_item)
    return db_item
