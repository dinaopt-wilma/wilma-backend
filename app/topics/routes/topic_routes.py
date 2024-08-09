from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlmodel import Session, select

from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic
from app.database import get_session

router = APIRouter(prefix='/topics', tags=['topics'])


@router.get("/", tags=['topics'])
def get_topics(session: Session = Depends(get_session)):
    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
    )

    topics = session.execute(statement).mappings().all()
    return topics


@router.get("/chosen", tags=['topics'])
def get_chosen_topics(session: Session = Depends(get_session)):
    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
        .where(FullTopic.status == 1)
    )

    topics = session.execute(statement).mappings().all()
    return topics


@router.put("/{full_topic_id}", tags=['topics'])
def change_topic_status_and_comment(
        full_topic_id: Annotated[int, Path(title="The ID of the Topic to change")],
        full_topic: FullTopic,
        session: Session = Depends(get_session)
):
    updated_topic = session.exec(select(FullTopic).where(FullTopic.id == full_topic_id)).first()
    updated_topic.status = full_topic.status
    updated_topic.comment = full_topic.comment

    session.add(updated_topic)
    session.commit()
    session.refresh(updated_topic)

    return updated_topic
