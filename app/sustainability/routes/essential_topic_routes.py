from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.database import get_session
from app.sustainability.models.essential_topic import EssentialTopic, EssentialTopicView
from app.topics.models.topics import Topic

router = APIRouter(prefix="/essential-topics", tags=["essential-topics"])


@router.get("/", response_model=List[EssentialTopicView])
def get_essential_topics(session: Session = Depends(get_session)):
    statement = select(EssentialTopic, Topic.name, Topic.code).join(Topic, Topic.id == EssentialTopic.topic_id).where(
        EssentialTopic.is_active == True).order_by(EssentialTopic.id)

    results = session.exec(statement).all()

    essential_topics_read = []
    for essential_topic, topic_name, topic_code in results:
        topic_read = EssentialTopicView.model_validate(essential_topic)
        topic_read.topic_name = "(" + topic_code + ") " + topic_name
        essential_topics_read.append(topic_read)

    return essential_topics_read


@router.put("/{id}", response_model=EssentialTopic)
def update_essential_topic(id: int, updated_topic: EssentialTopic, session: Session = Depends(get_session)):
    db_topic = session.get(EssentialTopic, id)
    if not db_topic:
        raise HTTPException(status_code=404, detail=f"Essential topic with ID: {id} not found")

    topic_data = updated_topic.model_dump(exclude_unset=True)

    for key, value in topic_data.items():
        setattr(db_topic, key, value)

    session.commit()
    session.refresh(db_topic)
    return db_topic
