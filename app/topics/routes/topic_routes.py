from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlmodel import Session, select

from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic
from app.database import get_session

router = APIRouter(prefix='/topics', tags=['topics'])


@router.get("/", tags=['topics'])
def get_topics(session: Session = Depends(get_session)):
    query = session.query(
        FullTopic,
        Topic.code,
        Topic.name,
        SubTopic.name,
        SubSubTopic.name
    ).outerjoin(Topic, FullTopic.topic_id == Topic.id) \
        .outerjoin(SubTopic, FullTopic.sub_topic_id == SubTopic.id) \
        .outerjoin(SubSubTopic, FullTopic.sub_sub_topic_id == SubSubTopic.id)

    results = query.all()
    return results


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
