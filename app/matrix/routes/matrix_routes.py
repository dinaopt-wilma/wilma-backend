from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO
from app.matrix.models.matrix import Threshold, ThresholdDTO
from app.ratings.models.rating import Rating
from app.topics.models.topics import FullTopic, Topic, SubTopic, SubSubTopic, TopicType
from app.topics.routes.topic_routes import get_chosen_type
from app.util.data_helpers import refresh_essential_topics

router = APIRouter(prefix='/matrix', tags=['matrix'])


@router.get("/threshold", tags=['matrix'])
def get_threshold(session: Session = Depends(get_session)):
    id = 0
    threshold = session.exec(select(Threshold).where(Threshold.id == id)).first()
    if not threshold:
        threshold = Threshold(
            id=id,
            inside_out_threshold=3,
            outside_in_threshold=3,
            inside_out_threshold_reason="",
            outside_in_threshold_reason="",
            remark="",
        )
        session.add(threshold)
        session.commit()
        session.refresh(threshold)
    return threshold


@router.put("/threshold", tags=['matrix'])
def put_threshold(threshold: ThresholdDTO, session: Session = Depends(get_session)):
    id = 0
    new_threshold = session.get(Threshold, id)
    if not new_threshold:
        new_threshold = Threshold(id=id)

    new_threshold.inside_out_threshold = threshold.inside_out_threshold
    new_threshold.outside_in_threshold = threshold.outside_in_threshold
    new_threshold.inside_out_threshold_reason = threshold.inside_out_threshold_reason
    new_threshold.outside_in_threshold_reason = threshold.outside_in_threshold_reason
    new_threshold.remark = threshold.remark

    session.add(new_threshold)
    session.commit()
    session.refresh(new_threshold)

    refresh_essential_topics(session)
    return new_threshold


@router.get("/", tags=['matrix'])
def get_matrix(session: Session = Depends(get_session)):
    chosen_type = get_chosen_type(session).type

    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic, IRO, Rating)
        .join(Topic, FullTopic.topic_id == Topic.id)
        .outerjoin(SubTopic, FullTopic.sub_topic_id == SubTopic.id)
        .outerjoin(SubSubTopic, FullTopic.sub_sub_topic_id == SubSubTopic.id)
        .join(IRO, IRO.fulltopic_id == FullTopic.id)
        .join(Rating, Rating.iro_id == IRO.id)
        .where(FullTopic.status == 1)
    )

    if chosen_type == TopicType.VSME_EXTRA:
        statement = statement.where(
            FullTopic.type.in_([TopicType.VSME_EXTRA, TopicType.VSME_BASE, TopicType.VSME_CUSTOM]))
    elif chosen_type == TopicType.VSME_BASE:
        statement = statement.where(FullTopic.type.in_([TopicType.VSME_BASE, TopicType.VSME_CUSTOM]))
    else:
        statement = statement.where(FullTopic.type == chosen_type)

    rows = session.exec(statement).all()

    serialized = []
    for ft, topic, sub, subsub, iro, rating in rows:
        serialized.append({
            "full_topic": ft.dict(),
            "topic": topic.dict(),
            "sub_topic": sub.dict() if sub else None,
            "sub_sub_topic": subsub.dict() if subsub else None,
            "iro": iro.dict(),
            "rating": rating.dict(),
        })

    return serialized
