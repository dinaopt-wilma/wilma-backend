from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.preperation.models.preperation import (StrategyCategory, StrategyPoint, StrategyCategoryRead,
                                                StrategyPointRead, StrategyPointUpdate)
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/strategy", tags=["strategy"])


def _point_to_read(p: StrategyPoint) -> StrategyPointRead:
    return StrategyPointRead(
        id=p.id,
        name=p.name,
        description=p.description,
        is_done=p.is_done,
        comment=p.comment,
        category_id=p.category_id,
        parent_id=p.parent_id,
        sub_points=[_point_to_read(c) for c in p.sub_points]
    )


@router.get("/categories", response_model=List[StrategyCategoryRead])
def get_strategy_categories(session: Session = Depends(get_session)):
    statement = select(StrategyCategory).options(
        selectinload(StrategyCategory.strategy_points).selectinload(StrategyPoint.sub_points)
    ).order_by(StrategyCategory.id)
    categories: List[StrategyCategory] = session.exec(statement).all()

    result: List[StrategyCategoryRead] = []
    for cat in categories:
        root_points = [sp for sp in cat.strategy_points if sp.parent_id is None]
        result.append(StrategyCategoryRead(
            id=cat.id,
            name=cat.name,
            strategy_points=[_point_to_read(rp) for rp in root_points]
        ))
    return result


@router.put("/categories/{categoryId}/points/{pointId}", response_model=StrategyPointRead)
def update_strategy_point(categoryId: int, pointId: int, updated_strategy_point: StrategyPointUpdate,
                          session: Session = Depends(get_session)):
    db_strategy_point = session.get(StrategyPoint, pointId)
    if not db_strategy_point:
        raise HTTPException(status_code=404, detail=f"Strategy point with ID: {pointId} not found")

    strategy_point_data = updated_strategy_point.model_dump(exclude_unset=True)

    for key, value in strategy_point_data.items():
        setattr(db_strategy_point, key, value)

    session.commit()
    session.refresh(db_strategy_point)
    return db_strategy_point
