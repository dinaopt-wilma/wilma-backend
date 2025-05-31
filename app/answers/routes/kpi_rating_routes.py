from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response, status
from sqlmodel import Session, select

from app.answers.models.kpi import KPIRating
from app.database import get_session

router = APIRouter(prefix='/kpi-ratings', tags=['kpi-ratings'])


@router.get("/", tags=['kpi-ratings'])
def get_ratings(session: Session = Depends(get_session)):
    ratings = session.exec(select(KPIRating)).all()
    return ratings


@router.delete("/", tags=['kpi-ratings'])
def delete_all_ratings(session: Session = Depends(get_session)):
    ratings = session.exec(select(KPIRating)).all()

    for rating in ratings:
        session.delete(rating)

    session.commit()
    return {}


@router.post("/", tags=['kpi-ratings'])
def add_rating(
        rating: KPIRating,
        response: Response,
        session: Session = Depends(get_session)
):
    if rating.id is not None:
        response.status_code = status.HTTP_403_FORBIDDEN
        return {"error": "object already exists"}

    rating.last_modified = datetime.now()

    session.add(rating)
    session.commit()
    session.refresh(rating)

    return rating


@router.put("/{rating_id}", tags=['kpi-ratings'])
def edit_rating(
        rating: KPIRating,
        rating_id: Annotated[int, Path(title="The ID of the KPI-Rating to change")],
        response: Response,
        session: Session = Depends(get_session)
):
    new_rating = session.exec(select(KPIRating).where(KPIRating.id == rating_id)).first()

    if new_rating is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    new_rating.answer = rating.answer

    new_rating.last_modified = datetime.now()

    session.add(new_rating)
    session.commit()
    session.refresh(new_rating)

    return new_rating


@router.delete("/{rating_id}", tags=['kpi-ratings'])
def delete_rating(
        rating_id: Annotated[int, Path(title="The ID of the KPI Rating to remove")],
        response: Response,
        session: Session = Depends(get_session)
):
    old_rating = session.exec(select(KPIRating).where(KPIRating.id == rating_id)).first()

    if old_rating is None:
        response.status_code = status.HTTP_404_NOT_FOUND
        return None

    session.delete(old_rating)
    session.commit()
    return {}
