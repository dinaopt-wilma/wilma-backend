from sqlmodel import create_engine, Session
from dotenv import load_dotenv, find_dotenv
import pandas as pd
import os

from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic

load_dotenv(find_dotenv())

engine = create_engine(
    os.environ.get("DB_URL")
)


def add_topics():
    with (Session(engine) as session):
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
            session.refresh(sub_topic)

            if row['sub_sub_topics'] != '':
                sub_sub_topics = row['sub_sub_topics'].split(';')
                for topic in sub_sub_topics:
                    sub_sub_topic = SubSubTopic(sub_topic_id=index+1, name=topic.strip())
                    session.add(sub_sub_topic)
                    session.commit()
                    session.refresh(sub_sub_topic)

                    full_topic = FullTopic(
                        topic_id=mapping[row['topic_code']],
                        sub_topic_id=sub_topic.id,
                        sub_sub_topic_id=sub_sub_topic.id
                    )

                    session.add(full_topic)
                    session.commit()
            else:
                full_topic = FullTopic(
                    topic_id=mapping[row['topic_code']],
                    sub_topic_id=sub_topic.id
                )

                session.add(full_topic)
                session.commit()


def add_kpis():
    pass


if __name__ == '__main__':
    add_topics()
    add_kpis()
