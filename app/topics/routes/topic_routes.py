from fastapi import APIRouter, Depends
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


@router.put("/sub_topic/{sub_topic_id}", tags=['topics'])
def put_sub_topic(sub_topic: SubTopic, session: Session = Depends(get_session)):
    session.add(sub_topic)
    session.commit()
    return sub_topic


@router.put("/sub_sub_topic/{sub_sub_topic_id}", tags=['topics'])
def put_sub_topic(sub_sub_topic: SubSubTopic, session: Session = Depends(get_session)):
    session.add(sub_sub_topic)
    session.commit()
    return sub_sub_topic

