from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO
from app.topics.models.chosen_type import ChosenType
from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic, TopicType
from app.util.data_helpers import append_type_filter

router = APIRouter(prefix='/topics', tags=['topics'])


def _build_topic_statement():
    return (
        select(FullTopic, Topic, SubTopic, SubSubTopic)
        .outerjoin(Topic, Topic.id == FullTopic.topic_id)
        .outerjoin(SubTopic, SubTopic.id == FullTopic.sub_topic_id)
        .outerjoin(SubSubTopic, SubSubTopic.id == FullTopic.sub_sub_topic_id)
    )


@router.get("/")
def get_topics(session: Session = Depends(get_session)):
    return session.exec(_build_topic_statement()).mappings().all()


@router.get("/type")
def get_chosen_type(session: Session = Depends(get_session)):
    return session.exec(select(ChosenType)).first()


@router.post("/type")
def post_chosen_type(chosen: ChosenType, session: Session = Depends(get_session)):
    existing = session.exec(select(ChosenType)).first()
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chosen type not found")

    existing.type = chosen.type
    session.commit()
    session.refresh(existing)
    return existing


@router.get("/chosen")
def get_chosen_topics(session: Session = Depends(get_session)):
    statement = _build_topic_statement().where(FullTopic.status == 1)
    statement = append_type_filter(statement, session)
    return session.exec(statement).mappings().all()


@router.put("/{full_topic_id}")
def change_topic_status_and_comment(
        full_topic_id: Annotated[int, Path(title="The ID of the Topic to change")],
        full_topic: FullTopic,
        session: Session = Depends(get_session)
):
    updated_topic = session.exec(select(FullTopic).where(FullTopic.id == full_topic_id)).first()
    if not updated_topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")

    if full_topic.status != 1 and updated_topic.status == 1:
        iros = session.exec(select(IRO).where(IRO.fulltopic_id == full_topic_id)).all()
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


@router.delete("/{full_topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(
        full_topic_id: Annotated[int, Path(title="The ID of the Full Topic to delete")],
        session: Session = Depends(get_session)
):
    full_topic = session.exec(select(FullTopic).where(FullTopic.id == full_topic_id)).first()
    if not full_topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")

    topic = session.exec(select(Topic).where(Topic.id == full_topic.topic_id)).first()

    session.delete(full_topic)
    if topic:
        session.delete(topic)
    session.commit()


@router.post("/", status_code=status.HTTP_201_CREATED)
def add_topic(topic: Topic, session: Session = Depends(get_session)):
    chosen_type = get_chosen_type(session).type
    if chosen_type in [TopicType.VSME_BASE, TopicType.VSME_EXTRA]:
        chosen_type = TopicType.VSME_CUSTOM

    session.add(topic)
    session.commit()
    session.refresh(topic)

    full_topic = FullTopic(
        topic_id=topic.id,
        status=1,
        last_modified=datetime.now(),
        type=chosen_type
    )
    session.add(full_topic)
    session.commit()
    session.refresh(full_topic)

    statement = _build_topic_statement().where(FullTopic.id == full_topic.id)
    return session.exec(statement).mappings().first()
