from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response, status
from sqlmodel import Session, select

from app.database import get_session
from app.ratings.models.rating import Rating
from app.util.data_helpers import refresh_essential_topics

router = APIRouter(prefix='/ratings', tags=['ratings'])


@router.get("/", tags=['ratings'])
def get_ratings(session: Session = Depends(get_session)):
    ratings = session.exec(select(Rating)).all()
    return ratings


@router.delete("/{rating_id}", tags=['ratings'])
def delete_rating(rating_id: Annotated[int, Path(title="The ID of the Rating to remove")], response: Response,
                  session: Session = Depends(get_session)):
    old_rating = session.exec(select(Rating).where(Rating.id == rating_id)).first()

    if old_rating is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    session.delete(old_rating)
    session.commit()
    return {}


@router.put("/{rating_id}", tags=['ratings'])
def edit_rating(
        rating_id: Annotated[int, Path(title="The ID of the Rating to change")],
        rating: Rating,
        response: Response,
        session: Session = Depends(get_session),
):
    db_rating = session.exec(select(Rating).where(Rating.id == rating_id)).first()

    if not db_rating:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    for field, value in rating.model_dump(exclude_unset=True).items():
        setattr(db_rating, field, value)

    db_rating.last_modified = datetime.now()
    session.add(db_rating)
    session.commit()
    session.refresh(db_rating)
    refresh_essential_topics(session)
    return db_rating


@router.post("/", tags=['ratings'])
def add_rating(
        rating: Rating,
        response: Response,
        session: Session = Depends(get_session)
):
    if rating.id is not None:
        response.status_code = status.HTTP_403_FORBIDDEN
        return {"error": "object already exists"}

    existing_rating = session.exec(select(Rating).where(Rating.iro_id == rating.iro_id)).first()

    if existing_rating is not None:
        return edit_rating(existing_rating.id, rating, response, session)

    rating.last_modified = datetime.now()

    session.add(rating)
    session.commit()
    session.refresh(rating)

    return rating
