from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response, status
from sqlmodel import Session, select

from app.answers.models.rating import Rating
from app.database import get_session

router = APIRouter(prefix='/ratings', tags=['ratings'])


@router.get("/", tags=['ratings'])
def get_ratings(session: Session = Depends(get_session)):
    ratings = session.exec(select(Rating)).all()
    return ratings


@router.delete("/{rating_id}", tags=['ratings'])
def delete_rating(rating_id: Annotated[int, Path(title="The ID of the Rating to remove")], response: Response, session: Session = Depends(get_session)):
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
        session: Session = Depends(get_session)
):
    new_rating = session.exec(select(Rating).where(Rating.id == rating_id)).first()

    if new_rating is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    new_rating.type = rating.type
    new_rating.impact = rating.impact
    new_rating.fact = rating.fact
    new_rating.scale = rating.scale
    new_rating.scope = rating.scope
    new_rating.changeability = rating.changeability
    new_rating.probability = rating.probability
    new_rating.strategies = rating.strategies
    new_rating.place = rating.place
    new_rating.comment = rating.comment

    session.add(new_rating)
    session.commit()
    session.refresh(new_rating)
    return new_rating


@router.post("/", tags=['ratings'])
def add_rating(
        rating: Rating,
        response: Response,
        session: Session = Depends(get_session)
):
    if rating.id is not None:
        response.status_code = status.HTTP_403_FORBIDDEN
        return {"error": "object already exists"}

    session.add(rating)
    session.commit()
    session.refresh(rating)

    return rating

