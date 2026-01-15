from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlmodel import Session, select

from app.database import get_session
from app.ratings.models.rating import Rating
from app.util.crud_helpers import delete_entry, update_model
from app.util.data_helpers import refresh_essential_topics

router = APIRouter(prefix='/ratings', tags=['ratings'])


@router.get("/")
def get_ratings(session: Session = Depends(get_session)):
    return session.exec(select(Rating)).all()


@router.delete("/{rating_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rating(rating_id: Annotated[int, Path(title="The ID of the Rating to remove")],
                  session: Session = Depends(get_session)):
    delete_entry(Rating, rating_id, session)


@router.put("/{rating_id}")
def edit_rating(
        rating_id: Annotated[int, Path(title="The ID of the Rating to change")],
        rating: Rating,
        session: Session = Depends(get_session),
):
    rating.last_modified = datetime.now()
    rating = update_model(Rating, rating_id, rating, session)
    refresh_essential_topics(session)
    return rating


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
