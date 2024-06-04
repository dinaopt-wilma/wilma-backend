from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlmodel import Session, select

from app.topics.models.topics import Topic, SubTopic, SubSubTopic
from app.database import get_session

router = APIRouter(prefix='/topics', tags=['topics'])


@router.get("/", tags=['topics'])
def get_topics(session: Session = Depends(get_session)):
    statement = (
        select(Topic, SubTopic, SubSubTopic)
        .outerjoin(SubTopic, SubTopic.topic_id == Topic.id)
        .outerjoin(SubSubTopic, SubSubTopic.sub_topic_id == SubTopic.id)
    )

    topics = session.execute(statement).mappings().all()
    return topics


@router.put("/sub_topics/{sub_topic_id}", tags=['topics'])
def change_sub_topic_status(
        sub_topic_id: Annotated[int, Path(title="The ID of the SubTopic to change")],
        sub_topic: SubTopic,
        session: Session = Depends(get_session)
):
    updated_topic = session.exec(select(SubTopic).where(SubTopic.id == sub_topic_id)).first()
    updated_topic.status = sub_topic.status
    session.add(updated_topic)
    session.commit()
    session.refresh(updated_topic)
    return updated_topic


@router.put("/sub_sub_topics/{sub_sub_topic_id}", tags=['topics'])
def change_sub_sub_topic_status(
        sub_sub_topic_id: Annotated[int, Path(title="The ID of the SubSubTopic to change")],
        sub_sub_topic: SubSubTopic,
        session: Session = Depends(get_session)
):
    updated_topic = session.exec(select(SubSubTopic).where(SubSubTopic.id == sub_sub_topic_id)).first()
    updated_topic.status = sub_sub_topic.status
    session.add(updated_topic)
    session.commit()
    session.refresh(updated_topic)
    return updated_topic

