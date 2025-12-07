from sqlalchemy import text
from sqlmodel import Session
from sqlmodel import select

from app.topics.models.topics import FullTopic, Topic, SubTopic, SubSubTopic, TopicType
from app.topics.routes.topic_routes import get_chosen_type
from app.iros.models.iros import IRO, IROType
from app.ratings.models.rating import Rating


def get_chosen_type_topics(session: Session):
    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
    )

    statement = statement.where(
        FullTopic.type.in_(get_chosen_type_filter(session)))

    return session.exec(statement).mappings().all()


def get_matrix(session: Session):
    type_filter = FullTopic.type.in_(get_chosen_type_filter(session))

    topics = session.exec(
        select(Topic)
        .where(
            Topic.id.in_(
                select(FullTopic.topic_id)
                .where(type_filter)
                .where(FullTopic.status == 1)
            )
        )
    ).all()
    final_results = []

    for topic in topics:
        iro_ratings = session.exec(
            select(IRO, Rating)
            .join(Rating, IRO.id == Rating.iro_id)
            .join(FullTopic, IRO.fulltopic_id == FullTopic.id)
            .where(FullTopic.topic_id == topic.id)
        ).all()

        financial_values = []
        external_values = []

        for iro, rating in iro_ratings:
            if iro.type in (IROType.Chance, IROType.Risiko):
                impact = rating.financial_impact or 0
                probability = rating.financial_probability or 0
                value = (impact * probability) / 100
                financial_values.append(value)
            elif iro.type == IROType.Auswirkung:
                if rating.is_reality:
                    prob_factor = 1
                else:
                    prob_factor = (rating.impact_probability or 100) / 100

                extent = rating.impact_extent or 0
                scope = rating.impact_scope or 0
                severity = rating.impact_severity

                if severity is None:
                    impact_factor = (extent + scope) / 2
                else:
                    impact_factor = (extent + scope + severity) / 3

                value = prob_factor * impact_factor
                external_values.append(value)

        financial_impact = max(financial_values) if financial_values else 0
        external_impact = sum(external_values) / len(external_values) if external_values else 0

        if financial_impact != 0 or external_impact != 0:
            final_results.append({
                "name": topic.name,
                "code": topic.code,
                "financial_impact": financial_impact,
                "external_impact": external_impact,
            })

    return final_results


def get_chosen_type_filter(session: Session):
    chosen_type = get_chosen_type(session).type

    if chosen_type == TopicType.VSME_EXTRA:
        return [TopicType.VSME_BASE, TopicType.VSME_CUSTOM, TopicType.VSME_EXTRA]
    elif chosen_type == TopicType.VSME_BASE:
        return [TopicType.VSME_BASE, TopicType.VSME_CUSTOM]
    else:
        return [chosen_type]
