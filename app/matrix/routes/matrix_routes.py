from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, case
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
    # Hole das existierende Threshold-Objekt anhand der ID aus der Datenbank
    new_threshold = session.get(Threshold, id)
    if not new_threshold:
        new_threshold = Threshold(id=id)

    # Aktualisiere die Felder des vorhandenen Eintrags
    new_threshold.inside_out_threshold = threshold.inside_out_threshold
    new_threshold.outside_in_threshold = threshold.outside_in_threshold
    new_threshold.inside_out_threshold_reason = threshold.inside_out_threshold_reason
    new_threshold.outside_in_threshold_reason = threshold.outside_in_threshold_reason

    # Füge das aktualisierte Objekt der Session hinzu, committe und refresh es
    session.add(new_threshold)
    session.commit()
    session.refresh(new_threshold)

    return new_threshold


@router.get("/", tags=['matrix'])
def get_matrix(
        session: Session = Depends(get_session),
        category: str = Query(..., regex="^(topic|subtopic)$")
):
    # financial ist outside in(chance risiko) und external ist inside out (auswirkung)
    # Wenn die Kategorie "subtopic" ist, wird vorerst nichts verarbeitet
    if category == "subtopic":
        return []

    # Finanzielle Auswirkung: Für Typen "Chance" oder "Risiko" berechne:
    # (financial_impact * financial_probability) / 100
    financial_expr = case(
        (IRO.type.in_(["Chance", "Risiko"]),
         (Rating.financial_impact * Rating.financial_probability) / 100),
        else_=0
    )

    # Externe Auswirkung: Für Typ "Auswirkung" berechne:
    # (impact_probability / 100) * ((impact_extent + impact_scope + impact_severity) / 3)
    external_expr = case(
        (IRO.type == "Auswirkung",
         (Rating.impact_probability / 100) * (
                 (Rating.impact_extent + Rating.impact_scope + Rating.impact_severity) / 3)),
        else_=0
    )

    # Query für Topic Matrix
    if category == "subtopic":
        query = (
            session.query(
                SubTopic.name,
                Topic.code,
                func.max(financial_expr).label("financial_impact"),
                func.avg(external_expr).label("external_impact")
            )
            .join(FullTopic, FullTopic.sub_topic_id == SubTopic.id)
            .join(Topic, Topic.id == FullTopic.topic_id)
            .join(IRO, IRO.fulltopic_id == FullTopic.id)
            .join(Rating, Rating.iro_id == IRO.id)
            .group_by(SubTopic.id, Topic.code)
        )
    else:
        query = (
            session.query(
                Topic.name,
                Topic.code,
                func.max(case(
                    (IRO.type.in_(["Chance", "Risiko"]), financial_expr),
                    else_=None
                )).label("financial_impact"),
                func.avg(case(
                    (IRO.type == "Auswirkung", external_expr),
                    else_=None
                )).label("external_impact")
            )
            .join(FullTopic, FullTopic.topic_id == Topic.id)
            .join(IRO, IRO.fulltopic_id == FullTopic.id)
            .join(Rating, Rating.iro_id == IRO.id)
            .group_by(Topic.id)
        )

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


@router.get("/external-expressions", tags=['matrix'])
def get_external_expressions(session: Session = Depends(get_session)):
    # Externe Auswirkung berechnen: (impact_probability / 100) * ((impact_extent + impact_scope + impact_severity) / 3)
    external_expr = case(
        (IRO.type == "Auswirkung",
         (Rating.impact_probability / 100) * (
                 (Rating.impact_extent + Rating.impact_scope + Rating.impact_severity) / 3)),
        else_=0
    ).label("external_expression")

    query = (
        session.query(
            IRO.id,
            IRO.type,
            Rating.impact_probability,
            Rating.impact_extent,
            Rating.impact_scope,
            Rating.impact_severity,
            external_expr
        )
        .join(Rating, Rating.iro_id == IRO.id)
    )

    results = query.all()

    return [
        {
            "iro_id": row.id,
            "type": row.type,
            "impact_probability": row.impact_probability,
            "impact_extent": row.impact_extent,
            "impact_scope": row.impact_scope,
            "impact_severity": row.impact_severity,
            "external_expression": row.external_expression
        }
        for row in results
    ]
