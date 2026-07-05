from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO
from app.matrix.models.matrix import Threshold, ThresholdDTO
from app.ratings.models.rating import Rating
from app.topics.models.chosen_type import ChosenType
from app.topics.models.topics import FullTopic, Topic, SubTopic, SubSubTopic, TopicType
from app.topics.routes.topic_routes import get_chosen_type
from app.util.data_helpers import refresh_essential_topics, append_type_filter

router = APIRouter(prefix='/matrix', tags=['matrix'])

def get_active_threshold_id(session: Session) -> int:
    chosen = get_chosen_type(session)
    if chosen and chosen.type == TopicType.ESRS:
        return 1
    return 2


@router.get("/threshold")
def get_threshold(session: Session = Depends(get_session)):
    threshold_id = get_active_threshold_id(session)
    threshold = session.exec(select(Threshold).where(Threshold.id == threshold_id)).first()
    if not threshold:
        threshold = Threshold(
            id=threshold_id,
            inside_out_threshold=3,
            outside_in_threshold=3,
            inside_out_threshold_reason="",
            outside_in_threshold_reason="",
            remark="",
            is_enabled=(threshold_id == 1)
        )
        session.add(threshold)
        session.commit()
        session.refresh(threshold)
    return threshold


@router.put("/threshold")
def put_threshold(threshold: ThresholdDTO, session: Session = Depends(get_session)):
    threshold_id = get_active_threshold_id(session)
    existing_threshold = session.get(Threshold, threshold_id)
    if not existing_threshold:
        existing_threshold = Threshold(id=threshold_id)

    item_data = threshold.model_dump(exclude_unset=True)
    for key, value in item_data.items():
        setattr(existing_threshold, key, value)

    session.add(existing_threshold)
    session.commit()
    session.refresh(existing_threshold)

    refresh_essential_topics(session)
    return existing_threshold


@router.get("/")
def get_matrix(session: Session = Depends(get_session)):
    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic, IRO, Rating)
        .join(Topic, FullTopic.topic_id == Topic.id)
        .outerjoin(SubTopic, FullTopic.sub_topic_id == SubTopic.id)
        .outerjoin(SubSubTopic, FullTopic.sub_sub_topic_id == SubSubTopic.id)
        .join(IRO, IRO.fulltopic_id == FullTopic.id)
        .join(Rating, Rating.iro_id == IRO.id)
        .where(FullTopic.status == 1)
    )

    statement = append_type_filter(statement, session)
    rows = session.exec(statement).all()

    return [
        {
            "full_topic": ft.dict(),
            "topic": topic.dict(),
            "sub_topic": sub.dict() if sub else None,
            "sub_sub_topic": subsub.dict() if subsub else None,
            "iro": iro.dict(),
            "rating": rating.dict(),
        }
        for ft, topic, sub, subsub, iro, rating in rows
    ]
