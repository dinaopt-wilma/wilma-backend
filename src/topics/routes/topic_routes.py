from fastapi import APIRouter

from src.topics.models.sub_sub_topics import SubSubTopic
from src.topics.models.sub_topics import SubTopic

router = APIRouter(prefix='/topics')


@router.get("/", tags=['topics'])
def get_topics():
    return {}


@router.put("/sub_topic/{sub_topic_id}")
def put_sub_topic(sub_topic: SubTopic):

    return {}


@router.put("/sub_sub_topic/{sub_sub_topic_id}")
def put_sub_topic(sub_sub_topic: SubSubTopic):
    return {}

