import re
from sqlmodel import Session
from sqlmodel import select

from app.iros.models.iros import IRO, IROType
from app.matrix.models.matrix import Threshold
from app.ratings.models.rating import Rating
from app.sustainability.models.essential_topic import EssentialTopic
from app.sustainability.models.risk_management import RiskDetail
from app.topics.models.chosen_type import ChosenType
from app.topics.models.topics import FullTopic, Topic, SubTopic, SubSubTopic, TopicType


def generate_custom_topic_code(code_prefix: str, session: Session, topic_type: TopicType = TopicType.VSME_CUSTOM) -> str:
    query = select(Topic.code).join(FullTopic, Topic.id == FullTopic.topic_id)

    if topic_type == TopicType.ESRS:
        query = query.where(
            (FullTopic.type == TopicType.ESRS) & (FullTopic.sub_topic_id == None)
        )
    else:
        query = query.where(FullTopic.type == topic_type)

    topic_codes = session.exec(query).all()

    max_number = 0
    pattern = rf"^{code_prefix}-ET(\d+)$"

    for topic_code in topic_codes:
        if not topic_code:
            continue

        match = re.match(pattern, topic_code)
        if match:
            number = int(match.group(1))
            max_number = max(max_number, number)

    new_number = max_number + 1
    return f"{code_prefix}-ET{new_number}"


def upgrade_custom_topic_codes(session: Session) -> None:
    vsme_custom_topics = session.exec(
        select(Topic)
        .join(FullTopic, Topic.id == FullTopic.topic_id)
        .where(FullTopic.type == TopicType.VSME_CUSTOM)
    ).all()

    esrs_custom_topics = session.exec(
        select(Topic)
        .join(FullTopic, Topic.id == FullTopic.topic_id)
        .where((FullTopic.type == TopicType.ESRS) & (FullTopic.sub_topic_id == None))
    ).all()

    for topic in vsme_custom_topics:
        if len(topic.code) == 1 and topic.code.upper() in ['E', 'S', 'G']:
            new_code = generate_custom_topic_code(topic.code.upper(), session, TopicType.VSME_CUSTOM)
            topic.code = new_code
            session.add(topic)

    for topic in esrs_custom_topics:
        if len(topic.code) == 1 and topic.code.upper() in ['E', 'S', 'G']:
            new_code = generate_custom_topic_code(topic.code.upper(), session, TopicType.ESRS)
            topic.code = new_code
            session.add(topic)

    session.commit()


def append_type_filter(statement, session: Session):
    chosen_type = session.exec(select(ChosenType)).first().type

    if chosen_type == TopicType.VSME_EXTRA:
        topic_filter = [TopicType.VSME_BASE, TopicType.VSME_CUSTOM, TopicType.VSME_EXTRA]
    elif chosen_type == TopicType.VSME_BASE:
        topic_filter = [TopicType.VSME_BASE, TopicType.VSME_CUSTOM]
    else:
        topic_filter = [chosen_type]

    return statement.where(FullTopic.type.in_(topic_filter))


def get_chosen_type_topics(session: Session):
    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
    )

    statement = append_type_filter(statement, session)
    return session.exec(statement).all()


def get_matrix(session: Session):
    statement = (
        select(Topic)
        .join(FullTopic, Topic.id == FullTopic.topic_id)
        .where(FullTopic.status == 1)
        .distinct()
    )
    statement = append_type_filter(statement, session)

    topics = session.exec(statement).all()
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
                immutability = rating.impact_immutability


                if immutability is None:
                    impact_factor = (extent + scope) / 2
                else:
                    impact_factor = (extent + scope + immutability) / 3

                value = prob_factor * impact_factor
                external_values.append(value)

        financial_impact = max(financial_values) if financial_values else 0
        external_impact = max(external_values) if external_values else 0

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
        stmt = append_type_filter((
            select(FullTopic.topic_id)
            .where(FullTopic.status == 1)
        ), session)
        topics = session.exec(stmt).all()
        relevant_topic_ids = set(topics)

    else:
        all_topic_points_results = get_matrix(session)

        threshold = session.get(Threshold, 1)

        outside_in_threshold = getattr(threshold, 'outside_in_threshold', 0.0) if threshold else 0.0
        inside_out_threshold = getattr(threshold, 'inside_out_threshold', 0.0) if threshold else 0.0

        for topic in all_topic_points_results:
            financial_impact = topic['financial_impact'] or 0.0
            external_impact = topic['external_impact'] or 0.0

            if (financial_impact > outside_in_threshold) or (external_impact > inside_out_threshold):
                relevant_topic_ids.add(topic['id'])

    topics_to_deactivate = session.exec(
        select(EssentialTopic)
        .where(EssentialTopic.topic_id.not_in(relevant_topic_ids))
        .where(EssentialTopic.is_active == True)
    ).all()

    for topic in topics_to_deactivate:
        topic.is_active = False
        session.add(topic)

    existing_topics = session.exec(
        select(EssentialTopic).where(EssentialTopic.topic_id.in_(relevant_topic_ids))
    ).all()

    existing_topic_ids = set()
    for topic in existing_topics:
        existing_topic_ids.add(topic.topic_id)
        if not topic.is_active:
            topic.is_active = True
            session.add(topic)

    missing_topic_ids = relevant_topic_ids - existing_topic_ids

    for topic_id in missing_topic_ids:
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


def refresh_risk_details(session: Session, iro: IRO):
    is_risk = (iro.type == IROType.Risiko)
    current_risk = session.exec(select(RiskDetail).where(RiskDetail.iro_id == iro.id)).first()

    is_current_type = (session.exec(
        append_type_filter(
            select(FullTopic)
            .where(FullTopic.id == iro.fulltopic_id), session))
                       .first())

    if is_risk and is_current_type:
        if current_risk:
            current_risk.is_active = True
        else:
            current_risk = RiskDetail(
                iro_id=iro.id,
                goals="",
                measures="",
                notes="",
                is_active=True
            )
        session.add(current_risk)
    else:
        if current_risk and current_risk.is_active:
            current_risk.is_active = False
            session.add(current_risk)
    session.commit()


def refresh_all_risk_details(session: Session):
    active_iro_query = select(IRO.id).join(FullTopic, IRO.fulltopic_id == FullTopic.id).where(
        IRO.type == IROType.Risiko)
    active_iro_query = append_type_filter(active_iro_query, session)

    active_iro_ids = set(session.exec(active_iro_query).all())

    existing_risk_details = session.exec(select(RiskDetail)).all()
    existing_risk_detail_iro_ids = set()

    for risk_detail in existing_risk_details:
        existing_risk_detail_iro_ids.add(risk_detail.iro_id)

        should_be_active = risk_detail.iro_id in active_iro_ids
        if risk_detail.is_active != should_be_active:
            risk_detail.is_active = should_be_active
            session.add(risk_detail)

    missing_active_iro_ids = active_iro_ids - existing_risk_detail_iro_ids

    for iro_id in missing_active_iro_ids:
        new_risk_detail = RiskDetail(
            iro_id=iro_id,
            goals="",
            measures="",
            notes="",
            is_active=True
        )
        session.add(new_risk_detail)

    session.commit()


def sort_by_topic_code(objects, key_func=None):
    def get_sort_key(obj):
        if key_func:
            code = key_func(obj)
        else:
            code = obj.Topic.code

        if not code:
            return 4, "", 0, ""

        letter = code[0]
        letter_priority = {"E": 0, "S": 1, "G": 2}.get(letter, 3)

        suffix = code[1:]
        if suffix.startswith('-'):
            suffix = suffix[1:]

        match = re.match(r"^([A-Za-z]*)(\d*)(.*)$", suffix)
        if match:
            prefix = match.group(1)
            number_str = match.group(2)
            number = int(number_str) if number_str else 0
            remainder = match.group(3)

            return letter_priority, prefix, number, remainder

        return letter_priority, suffix, 0, ""

    return sorted(objects, key=get_sort_key)
