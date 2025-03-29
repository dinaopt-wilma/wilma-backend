import os

import pandas as pd
from dotenv import load_dotenv, find_dotenv
from sqlalchemy import delete
from sqlmodel import create_engine, Session, select, and_

from app.kpis.models.kpis import KPIAR, KPIMDR, TopicKPI
from app.topics.models.topics import SubSubTopic, FullTopic, SubTopic, Topic

load_dotenv(find_dotenv())

engine = create_engine(
    os.environ.get("DB_URL")
)

MAPPING = {
    "Direkte Nutzung": "Direkte Ausbeutung",
    "Weiterbildung und Kompetenzentwicklung": "Schulungen und Kompetenzentwicklung",
    "Landnutzungsänderungen, Süßwasser- und Meeresnutzungsänderungen": "Landnutzungsänderungen",
    "Vereinbarkeit von Berufs- und Privatleben": "Tarifverhandlungen, einschließlich der Quote der durch Tarifverträge abgedeckten Arbeitskräften Vereinbarkeit von Berufs- und Privatleben",
    "Tarifverhandlungen, einschließlich der Quote der durch Tarifverträge abgedeckten Arbeitskräften": "Tarifverhandlungen, einschließlich der Quote der durch Tarifverträge abgedeckten Arbeitskräften Vereinbarkeit von Berufs- und Privatleben"
}


def migrate():
    with (Session(engine) as session):
        # clear kpis and everything around them... they cause issues now
        session.exec(delete(KPIAR))
        session.exec(delete(KPIMDR))
        session.exec(delete(TopicKPI))

        sub_topics = pd.read_excel('../../files/topics.xlsx', 'sub_topics', na_filter=False)

        # iterate through all sub_topics
        for index, row in sub_topics.iterrows():
            # fetch current everything of given sub_topic
            query = (
                select(SubSubTopic, SubTopic, Topic)
                .join(SubTopic, SubSubTopic.sub_topic_id == SubTopic.id)
                .join(Topic, SubTopic.topic_id == Topic.id)
                .where(
                    and_(
                        Topic.code == row['topic_code'],
                        SubTopic.name == row['name'].replace(u'\xa0', ' ')
                    )
                )
            )

            # fetch current full_topics
            full_topic_query = (
                select(FullTopic, SubSubTopic)
                .join(SubSubTopic, FullTopic.sub_sub_topic_id == SubSubTopic.id)
                .join(SubTopic, SubSubTopic.sub_topic_id == SubTopic.id)
                .join(Topic, SubTopic.topic_id == Topic.id)
                .where(
                    and_(
                        Topic.code == row['topic_code'],
                        SubTopic.name == row['name'].replace(u'\xa0', ' ')
                    )
                )
            )

            sub_sub_topics = session.exec(query).all()
            full_topics = session.exec(full_topic_query).all()

            # get new sub_sub_topics
            new_sub_sub_topics = row['sub_sub_topics'].split(';')
            new_sub_sub_topics = [topic.strip() for topic in new_sub_sub_topics if topic.strip() != ""]
            if len(new_sub_sub_topics) == 0:
                continue

            old_sub_sub_topics = [topic[0].name.strip() for topic in sub_sub_topics]

            # check and delete topics that are no longer needed
            for topic in sub_sub_topics:
                if topic[0].name not in new_sub_sub_topics:
                    # those two can just be re-named
                    if topic[0].name == "Direkte Ausbeutung" or topic[0].name == "Schulungen und Kompetenzentwicklung":
                        new_name = "Direkte Nutzung" if topic[0].name == "Direkte Ausbeutung" else "Weiterbildung und Kompetenzentwicklung"
                        print(f"Renaming {topic[0].name} to {new_name}")
                        new_topic = topic[0]
                        new_topic.name = new_name

                        session.add(new_topic)
                        session.commit()
                        continue

                    # others have been merged or split, so we can reset them
                    print(f"Deleting old topic {topic[0].name} for sub_topic {topic[1].name}")
                    session.exec(delete(FullTopic).where(FullTopic.sub_sub_topic_id == topic[0].id))
                    session.exec(delete(SubSubTopic).where(SubSubTopic.id == topic[0].id))

            # add new sub_sub_topics and their full_topics entry
            for topic in new_sub_sub_topics:
                if topic not in old_sub_sub_topics:
                    # those were just renamed
                    if topic == "Direkte Nutzung" or topic == "Weiterbildung und Kompetenzentwicklung":
                        continue
                    print(f"Adding new topic: {topic} for sub_topic {row['name']} for area {row['topic_code']}")
                    # add SubSubTopic
                    new_topic = SubSubTopic(
                        sub_topic_id=sub_sub_topics[0][1].id,
                        name=topic
                    )

                    session.add(new_topic)
                    session.commit()
                    session.refresh(new_topic)

                    # find old FullTopic
                    for full_topic in full_topics:
                        if full_topic[1].name == MAPPING[topic]:
                            old_full_topic = full_topic[0]
                            print(f"Found old mappings: {full_topic[0]} that will be used for {topic}")

                    # add FullTopic
                    new_full_topic = FullTopic(
                        topic_id=sub_sub_topics[0][2].id,
                        sub_topic_id=sub_sub_topics[0][1].id,
                        sub_sub_topic_id=new_topic.id,
                        status=old_full_topic.status,
                        comment=old_full_topic.comment,
                        last_modified=old_full_topic.last_modified,
                        supply_chain=old_full_topic.supply_chain
                    )

                    session.add(new_full_topic)
                    session.commit()


if __name__ == '__main__':
    migrate()
