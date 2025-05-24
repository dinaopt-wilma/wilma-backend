import logging
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlmodel import Session, select

from app.database import get_session
from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic
from app.iros.models.iros import IRO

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

    if full_topic.status != 1 and updated_topic.status == 1:
        statement = select(IRO).where(IRO.fulltopic_id == full_topic_id)
        iros = session.exec(statement).all()
        for iro in iros:
            session.delete(iro)

    updated_topic.status = full_topic.status
    updated_topic.comment = full_topic.comment
    updated_topic.supply_chain = full_topic.supply_chain
    updated_topic.last_modified = datetime.now()

    session.add(updated_topic)
    session.commit()
    session.refresh(updated_topic)

    return updated_topic


@router.delete("/{full_topic_id}", tags=['topics'])
def delete_topic(
        full_topic_id: Annotated[int, Path(title="The ID of the Full Topic to delete")],
        session: Session = Depends(get_session)
):
    full_topic: FullTopic = session.exec(select(FullTopic).where(FullTopic.id == full_topic_id)).first()
    topic: Topic = session.exec(select(Topic).where(Topic.id == full_topic.topic_id)).first()

    session.delete(full_topic)
    session.delete(topic)
    session.commit()

    return


@router.post("/", tags=['topics'])
def add_topic(topic: Topic, session: Session = Depends(get_session)):
    new_topic = topic
    session.add(new_topic)
    session.commit()
    session.refresh(new_topic)

    full_topic = FullTopic(topic_id=new_topic.id, status=1, last_modified=datetime.now())
    session.add(full_topic)
    session.commit()
    session.refresh(full_topic)

    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
        .where(FullTopic.id == full_topic.id)
    )

    return session.execute(statement).mappings().first()
