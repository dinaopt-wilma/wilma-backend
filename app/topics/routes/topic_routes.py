from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO
from app.topics.models.chosen_type import ChosenType
from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic, TopicType
from app.util.data_helpers import refresh_essential_topics, refresh_risk_details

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


@router.get("/type", tags=['topics'])
def get_chosen_type(session: Session = Depends(get_session)):
    return session.exec(select(ChosenType)).first()


@router.post("/type", tags=['topics'])
def post_chosen_type(chosen: ChosenType, session: Session = Depends(get_session)):
    existing = session.exec(select(ChosenType)).first()
    existing.type = chosen.type

    session.commit()
    session.refresh(existing)
    refresh_essential_topics(session)
    iros = session.exec(select(IRO)).all()

    for iro in iros:
        refresh_risk_details(session, iro, False)
    return existing


@router.get("/chosen", tags=['topics'])
def get_chosen_topics(session: Session = Depends(get_session)):
    chosen_type = get_chosen_type(session).type

    statement = (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
        .where(FullTopic.status == 1)
    )

    if chosen_type == TopicType.VSME_EXTRA:
        statement = statement.where(
            FullTopic.type.in_([TopicType.VSME_EXTRA, TopicType.VSME_BASE, TopicType.VSME_CUSTOM]))
    elif chosen_type == TopicType.VSME_BASE:
        statement = statement.where(FullTopic.type.in_([TopicType.VSME_BASE, TopicType.VSME_CUSTOM]))
    else:
        statement = statement.where(FullTopic.type == chosen_type)

    return session.execute(statement).mappings().all()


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
    chosen_type = get_chosen_type(session).type
    if chosen_type == TopicType.VSME_BASE or chosen_type == TopicType.VSME_EXTRA:
        chosen_type = TopicType.VSME_CUSTOM

    new_topic = topic
    session.add(new_topic)
    session.commit()
    session.refresh(new_topic)

    full_topic = FullTopic(topic_id=new_topic.id, status=1, last_modified=datetime.now(), type=chosen_type)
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
