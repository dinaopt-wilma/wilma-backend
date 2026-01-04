from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, and_
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO, IROType
from app.matrix.routes.matrix_routes import get_threshold
from app.ratings.models.rating import Rating
from app.topics.models.topics import FullTopic, TopicType
from app.topics.routes.topic_routes import get_chosen_type
from app.util.data_helpers import get_chosen_type_filter

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("/topic")
def get_topic_progress(session: Session = Depends(get_session)):
    chosen_type = get_chosen_type(session).type

    # VSME_BASE and VSME_EXTRA don't require any counting
    if chosen_type in [TopicType.VSME_BASE, TopicType.VSME_EXTRA]:
        return {"current": 1, "total": 1}

    type_filter = get_chosen_type_filter(session)

    current_statement = (
        select(func.count(FullTopic.id))
        .where(and_(FullTopic.status >= 0, FullTopic.type.in_(type_filter)))
    )

    total_statement = (
        select(func.count(FullTopic.id))
        .where(FullTopic.type.in_(type_filter))
    )

    current = session.exec(current_statement).first()
    total = session.exec(total_statement).first()

    return {"current": current, "total": total}


@router.get("/iro")
def get_iro_progress(session: Session = Depends(get_session)):
    type_filter = get_chosen_type_filter(session)

    current_statement = (
        select(func.count(func.distinct(FullTopic.id)))
        .join(IRO, IRO.fulltopic_id == FullTopic.id)
        .where(and_(FullTopic.status == 1, FullTopic.type.in_(type_filter)))
    )

    total_statement = (
        select(func.count(FullTopic.id))
        .where(and_(FullTopic.status == 1, FullTopic.type.in_(type_filter)))
    )

    current = session.exec(current_statement).first()
    total = session.exec(total_statement).first()

    return {"current": current, "total": total}


@router.get("/rating")
def get_rating_progress(session: Session = Depends(get_session)):
    type_filter = get_chosen_type_filter(session)

    def field_is_valid_range(field_column):
        return and_(field_column.isnot(None), field_column >= 0, field_column <= 5)

    def field_is_valid_percentage(field_column):
        return and_(field_column.isnot(None), field_column >= 0, field_column <= 100)

    def build_case(is_positive, is_reality):
        base_fields = [Rating.impact_extent, Rating.impact_scope]
        conditions = [field_is_valid_range(f) for f in base_fields]

        if not is_positive:
            conditions.extend([
                field_is_valid_range(Rating.impact_severity),
                field_is_valid_range(Rating.impact_immutability)
            ])

        if not is_reality:
            conditions.append(field_is_valid_percentage(Rating.impact_probability))

        return and_(
            IRO.type == IROType.Auswirkung,
            Rating.is_positive == is_positive,
            Rating.is_reality == is_reality,
            *conditions
        )

    cases = [
        # chance/risk
        and_(
            or_(IRO.type == IROType.Chance, IRO.type == IROType.Risiko),
            field_is_valid_range(Rating.financial_impact),
            field_is_valid_percentage(Rating.financial_probability)
        ),
        # impact
        *[build_case(pos, real) for pos in [True, False] for real in [True, False]]
    ]

    total_statement = (
        select(func.count(FullTopic.id))
        .join(IRO, IRO.fulltopic_id == FullTopic.id)
        .where(and_(FullTopic.status == 1, FullTopic.type.in_(type_filter)))
    )

    current = session.exec(
        select(func.count(Rating.id))
        .join(IRO, Rating.iro_id == IRO.id)
        .join(FullTopic, IRO.fulltopic_id == FullTopic.id)
        .filter(and_(FullTopic.type.in_(type_filter), or_(*cases)))
    ).first()
    total = session.exec(total_statement).first()

    return {"current": current, "total": total}


def is_matrix_filled(session: Session):
    chosen_type = get_chosen_type(session).type
    if chosen_type in [TopicType.VSME_BASE, TopicType.VSME_EXTRA]:
        return True

    threshold = get_threshold(session)
    if threshold.outside_in_threshold_reason != "" and threshold.inside_out_threshold_reason != "":
        return True

    return False


@router.get("/total")
def get_total_progress(session: Session = Depends(get_session)):
    response_topic = get_topic_progress(session)
    current_step = 1

    if response_topic["current"] == response_topic["total"]:
        current_step += 1

        response_iro = get_iro_progress(session)
        if response_iro["current"] == response_iro["total"]:
            current_step += 1

            response_rating = get_rating_progress(session)
            if response_rating["current"] == response_rating["total"]:
                current_step += 1

                if is_matrix_filled(session):
                    current_step += 1

    return {"current": current_step, "total": 4}
