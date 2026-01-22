from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.database import get_session
from app.preparation.models.strategy import (StrategyCategory, StrategyPoint, StrategyCategoryView,
                                             StrategyPointView, StrategyPointUpdate)
from app.util.crud_helpers import update_model

router = APIRouter(prefix="/strategy", tags=["strategy"])


def _point_to_view(p: StrategyPoint) -> StrategyPointView:
    return StrategyPointView(
        id=p.id,
        name=p.name,
        description=p.description,
        is_done=p.is_done,
        comment=p.comment,
        category_id=p.category_id,
        parent_id=p.parent_id,
        sub_points=[_point_to_view(c) for c in p.sub_points]
    )


@router.get("/categories", response_model=List[StrategyCategoryView])
def get_strategy_categories(session: Session = Depends(get_session)):
    statement = select(StrategyCategory).options(
        selectinload(StrategyCategory.strategy_points)
        .selectinload(StrategyPoint.sub_points)
    ).order_by(StrategyCategory.id)
    categories = session.exec(statement).all()

    result: List[StrategyCategoryView] = []
    for cat in categories:
        root_points = [sp for sp in cat.strategy_points if sp.parent_id is None]
        result.append(StrategyCategoryView(
            id=cat.id,
            name=cat.name,
            strategy_points=[_point_to_view(rp) for rp in root_points]
        ))
    return result


@router.put("/points/{point_id}", response_model=StrategyPointView)
def update_strategy_point(point_id: int, updated_strategy_point: StrategyPointUpdate,
                          session: Session = Depends(get_session)):
    return update_model(StrategyPoint, point_id, updated_strategy_point, session)
