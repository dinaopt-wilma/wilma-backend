from sqlmodel import create_engine, SQLModel, Session
from dotenv import load_dotenv, find_dotenv
import pandas as pd
import os

from app.topics.models.topics import Topic, SubTopic, SubSubTopic

load_dotenv(find_dotenv())

engine = create_engine(
    os.environ.get("DB_URL")
)


def get_session():
    with Session(engine) as session:
        yield session


def init_db() -> None:
    with Session(engine) as session:
        SQLModel.metadata.create_all(engine)
        topics = pd.read_excel('./files/topics.xlsx', 'topics', na_filter=False)
        sub_topics = pd.read_excel('./files/topics.xlsx', 'sub_topics', na_filter=False)
        mapping = {}

        for index, row in topics.iterrows():
            topic = Topic(code=row['code'], name=row['name'])
            session.add(topic)
            mapping[row['code']] = index+1
        session.commit()

        for index, row in sub_topics.iterrows():
            sub_topic = SubTopic(topic_id=mapping[row['topic_code']], name=row['name'])
            session.add(sub_topic)
            session.commit()

            if row['sub_sub_topics'] != '':
                sub_sub_topics = row['sub_sub_topics'].split(';')
                for topic in sub_sub_topics:
                    sub_sub_topic = SubSubTopic(sub_topic_id=index+1, name=topic.strip())
                    session.add(sub_sub_topic)

                session.commit()
