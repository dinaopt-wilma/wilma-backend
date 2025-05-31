from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, case, Select, text, Nullable
from sqlmodel import Session, select

from app.answers.models.rating import Rating
from app.database import get_session
from app.iros.models.iros import IRO
from app.matrix.models.matrix import Threshold
from app.topics.models.topics import FullTopic, Topic, SubTopic

router = APIRouter(prefix='/matrix', tags=['matrix'])


@router.get("/threshold/{id}", tags=['matrix'])
def get_threshold(id: int, session: Session = Depends(get_session)):
    threshold = session.exec(select(Threshold).where(Threshold.id == id)).first()
    if not threshold:
        threshold = Threshold(
            id=id,
            inside_out_threshold=3,
            outside_in_threshold=3,
            inside_out_threshold_reason="",
            outside_in_threshold_reason=""
        )
        session.add(threshold)
        session.commit()
        session.refresh(threshold)
    return threshold


@router.put("/threshold/{id}", tags=['matrix'])
def put_threshold(id: int, threshold: Threshold, session: Session = Depends(get_session)):
    new_threshold = session.get(Threshold, id)
    if not new_threshold:
        new_threshold = Threshold(id=id)

    new_threshold.inside_out_threshold = threshold.inside_out_threshold
    new_threshold.outside_in_threshold = threshold.outside_in_threshold
    new_threshold.inside_out_threshold_reason = threshold.inside_out_threshold_reason
    new_threshold.outside_in_threshold_reason = threshold.outside_in_threshold_reason

    session.add(new_threshold)
    session.commit()
    session.refresh(new_threshold)

    return new_threshold


@router.get("/", tags=['matrix'])
def get_matrix(session: Session = Depends(get_session)):
    query = (session.exec(text(
        """
        SELECT t.name, t.code, 
            CASE 
                WHEN MAX((COALESCE(r.financial_impact, 0) * COALESCE(r.financial_probability, 0)) / 100) 
                    FILTER (WHERE iro.type IN ('Chance', 'Risiko')) IS NULL 
                THEN 0
                ELSE MAX((COALESCE(r.financial_impact, 0) * COALESCE(r.financial_probability, 0)) / 100) 
                    FILTER (WHERE iro.type IN ('Chance', 'Risiko')) 
            END AS financial_impact, 
            CASE 
                WHEN AVG((COALESCE(r.impact_probability, 100) / 100.0) * 
                    (CASE 
                        WHEN r.impact_severity IS NULL THEN (COALESCE(r.impact_extent, 0) + COALESCE(r.impact_scope, 0)) / 2
                        ELSE (COALESCE(r.impact_extent, 0) + COALESCE(r.impact_scope, 0) + COALESCE(r.impact_severity, 0)) / 3
                    END)) 
                    FILTER (WHERE iro.type = 'Auswirkung') IS NULL 
                THEN 0
                ELSE AVG((COALESCE(r.impact_probability, 100) / 100.0) * 
                    (CASE 
                        WHEN r.impact_severity IS NULL THEN (COALESCE(r.impact_extent, 0) + COALESCE(r.impact_scope, 0)) / 2
                        ELSE (COALESCE(r.impact_extent, 0) + COALESCE(r.impact_scope, 0) + COALESCE(r.impact_severity, 0)) / 3
                    END)) 
                    FILTER (WHERE iro.type = 'Auswirkung') 
            END AS external_impact
        FROM topic t 
        JOIN fulltopic ft ON ft.topic_id = t.id 
        JOIN iro ON iro.fulltopic_id = ft.id 
        JOIN rating r ON r.iro_id = iro.id 
        GROUP BY t.id, t.name, t.code
        """)))
    results = query.all()

    return [
        {
            "name": row.name,
            "code": row.code,
            "financial_impact": row.financial_impact,
            "external_impact": row.external_impact,
        }
        for row in results
    ]
