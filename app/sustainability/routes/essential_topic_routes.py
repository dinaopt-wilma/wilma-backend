from typing import List

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database import get_session
from app.sustainability.models.essential_topic import EssentialTopic, EssentialTopicView
from app.topics.models.topics import Topic
from app.util.crud_helpers import update_model
from app.util.data_helpers import sort_by_topic_code

router = APIRouter(prefix="/essential-topics", tags=["essential-topics"])


@router.get("/", response_model=List[EssentialTopicView])
def get_essential_topics(session: Session = Depends(get_session)):
    statement = select(EssentialTopic, Topic.name, Topic.code).join(Topic, Topic.id == EssentialTopic.topic_id).where(
        EssentialTopic.is_active == True)

    results = session.exec(statement).all()

    essential_topics_read = []
    for essential_topic, topic_name, topic_code in results:
        topic_read = EssentialTopicView.model_validate(essential_topic)
        topic_read.topic_name = "(" + topic_code + ") " + topic_name
        essential_topics_read.append(topic_read)

    def extract_code_from_topic_name(obj):
        if obj.topic_name and obj.topic_name.startswith("("):
            code = obj.topic_name.split(")")[0][1:]
            return code
        return ""

    essential_topics_read = sort_by_topic_code(essential_topics_read, key_func=extract_code_from_topic_name)

    return essential_topics_read


@router.put("/{topic_id}", response_model=EssentialTopic)
def update_essential_topic(topic_id: int, updated_topic: EssentialTopic, session: Session = Depends(get_session)):
    return update_model(EssentialTopic, topic_id, updated_topic, session)
