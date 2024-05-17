from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.topics.models.topics import Topic, SubTopic, SubSubTopic
from app.database import get_session

router = APIRouter(prefix='/topics', tags=['topics'])


@router.get("/", tags=['topics'])
def get_topics(session: Session = Depends(get_session)):
    statement = (select(Topic, SubTopic, SubSubTopic)
                 .join(SubTopic, Topic.id == SubTopic.topic_id, isouter=True)
                 .join(SubSubTopic, SubTopic.id == SubSubTopic.sub_topic_id, isouter=True))

    topics = session.exec(statement).all()

    for topic, sub_topic, sub_sub_topic in topics:
        print(topic.id)
        print(sub_topic.id)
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

