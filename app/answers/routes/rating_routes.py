from datetime import datetime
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
        session: Session = Depends(get_session)
):
    new_rating = session.exec(select(Rating).where(Rating.id == rating_id)).first()

    if new_rating is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    new_rating.is_risk = rating.is_risk
    new_rating.financial_impact = rating.financial_impact
    new_rating.financial_probability = rating.financial_probability

    new_rating.is_positive = rating.is_positive
    new_rating.is_reality = rating.is_reality

    new_rating.impact_probability = rating.impact_probability
    new_rating.impact_extent = rating.impact_extent
    new_rating.impact_scope = rating.impact_scope

    new_rating.impact_severity = rating.impact_severity
    new_rating.impact_immutability = rating.impact_immutability

    new_rating.comment = rating.comment

    new_rating.last_modified = datetime.now()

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

    existing_rating = session.exec(select(Rating).where(Rating.iro_id == rating.iro_id)).first()

    if existing_rating is not None:
        return edit_rating(existing_rating.id, rating, response, session)

    rating.last_modified = datetime.now()

    session.add(rating)
    session.commit()
    session.refresh(rating)

    return rating
