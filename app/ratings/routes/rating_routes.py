from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlmodel import Session, select

from app.database import get_session
from app.ratings.models.rating import Rating
from app.util.data_helpers import refresh_essential_topics

router = APIRouter(prefix='/ratings', tags=['ratings'])


@router.get("/")
def get_ratings(session: Session = Depends(get_session)):
    return session.exec(select(Rating)).all()


@router.delete("/{rating_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rating(
        rating_id: Annotated[int, Path(title="The ID of the Rating to remove")],
        session: Session = Depends(get_session)
):
    rating = session.exec(select(Rating).where(Rating.id == rating_id)).first()

    if rating is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rating not found")

    session.delete(rating)
    session.commit()


@router.put("/{rating_id}")
def edit_rating(
        rating_id: Annotated[int, Path(title="The ID of the Rating to change")],
        rating: Rating,
        session: Session = Depends(get_session),
):
    db_rating = session.exec(select(Rating).where(Rating.id == rating_id)).first()

    if not db_rating:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rating not found")

    for field, value in rating.model_dump(exclude_unset=True).items():
        setattr(db_rating, field, value)

    db_rating.last_modified = datetime.now()
    session.add(db_rating)
    session.commit()
    session.refresh(db_rating)
    refresh_essential_topics(session)
    return db_rating


@router.post("/", status_code=status.HTTP_201_CREATED)
def add_rating(rating: Rating, session: Session = Depends(get_session)):
    if rating.id is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID should not be provided for new ratings")

    existing_rating = session.exec(select(Rating).where(Rating.iro_id == rating.iro_id)).first()

    if existing_rating is not None:
        return edit_rating(existing_rating.id, rating, session)

    rating.last_modified = datetime.now()

    session.add(rating)
    session.commit()
    session.refresh(rating)

    return rating
