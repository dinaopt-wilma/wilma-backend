from sqlmodel import Session
from sqlmodel import select

from app.iros.models.iros import IRO, IROType
from app.matrix.models.matrix import Threshold
from app.ratings.models.rating import Rating
from app.sustainability.models.essential_topic import EssentialTopic
from app.sustainability.models.risk_management import RiskDetail
from app.topics.models.chosen_type import ChosenType
from app.topics.models.topics import FullTopic, Topic, SubTopic, SubSubTopic, TopicType


def append_type_filter(statement, session: Session):
    return statement.where(FullTopic.type.in_(get_chosen_type_filter(session)))


def get_chosen_type_filter(session: Session):
    chosen_type = session.exec(select(ChosenType)).first().type

    if chosen_type == TopicType.VSME_EXTRA:
        return [TopicType.VSME_BASE, TopicType.VSME_CUSTOM, TopicType.VSME_EXTRA]
    elif chosen_type == TopicType.VSME_BASE:
        return [TopicType.VSME_BASE, TopicType.VSME_CUSTOM]
    else:
        return [chosen_type]


def get_chosen_type_topics(session: Session):
    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
    )

    statement = statement.where(
        FullTopic.type.in_(get_chosen_type_filter(session)))

    return session.exec(statement).all()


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
                "id": topic.id,
                "name": topic.name,
                "code": topic.code,
                "financial_impact": financial_impact,
                "external_impact": external_impact,
            })

    return final_results


def refresh_essential_topics(session: Session):
    relevant_topic_ids = set()

    chosen_type_row = session.exec(select(ChosenType)).first()
    chosen_type = chosen_type_row.type if chosen_type_row else TopicType.ESRS
    is_vsme = chosen_type != TopicType.ESRS

    if is_vsme:
        relevant_types = get_chosen_type_filter(session)

        stmt = (
            select(FullTopic.topic_id)
            .where(FullTopic.type.in_(relevant_types))
            .where(FullTopic.status == 1)
        )
        topics = session.exec(stmt).all()
        relevant_topic_ids = set(topics)

    else:
        all_topic_points_results = get_matrix(session)

        threshold = session.get(Threshold, 0)
        outside_in_threshold = 0.0
        inside_out_threshold = 0.0

        if threshold:
            if threshold.outside_in_threshold is not None:
                outside_in_threshold = threshold.outside_in_threshold
            if threshold.inside_out_threshold is not None:
                inside_out_threshold = threshold.inside_out_threshold

        for topic in all_topic_points_results:
            financial_impact = topic['financial_impact'] or 0.0
            external_impact = topic['external_impact'] or 0.0

            is_essential = (financial_impact > outside_in_threshold) or (external_impact > inside_out_threshold)

            if is_essential:
                relevant_topic_ids.add(topic['id'])

    topics_to_deactivate = session.exec(
        select(EssentialTopic)
        .where(EssentialTopic.topic_id.not_in(relevant_topic_ids))
        .where(EssentialTopic.is_active == True)
    ).all()

    for topic in topics_to_deactivate:
        topic.is_active = False
        session.add(topic)

    for topic_id in relevant_topic_ids:
        existing_topic = session.exec(
            select(EssentialTopic).where(EssentialTopic.topic_id == topic_id)
        ).first()

        if existing_topic:
            if not existing_topic.is_active:
                existing_topic.is_active = True
                session.add(existing_topic)
        else:
            new_topic = EssentialTopic(
                topic_id=topic_id,
                is_active=True,
                goal="",
                task="",
                responsibility="",
                deadline=""
            )
            session.add(new_topic)

    session.commit()


def refresh_risk_details(session: Session, iro: IRO, deleted: bool = False):
    is_risk = (iro.type == IROType.Risiko)
    existing_risk = session.exec(select(RiskDetail).where(RiskDetail.iro_id == iro.id)).first()

    relevant_types = get_chosen_type_filter(session)

    is_current_type = session.exec(
        select(FullTopic).where(FullTopic.id == iro.fulltopic_id).where(FullTopic.type.in_(relevant_types))).first()

    if deleted:
        if existing_risk:
            session.delete(existing_risk)
        session.commit()
        return

    if is_risk and is_current_type:
        if existing_risk:
            existing_risk.is_active = True
            session.add(existing_risk)
        else:
            new_risk = RiskDetail(
                iro_id=iro.id,
                measures="",
                notes="",
                is_active=True
            )
            session.add(new_risk)
    else:
        if existing_risk and existing_risk.is_active:
            existing_risk.is_active = False
            session.add(existing_risk)

    session.commit()
