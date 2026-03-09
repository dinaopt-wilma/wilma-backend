import os
from collections import defaultdict
from io import BytesIO

from dotenv import load_dotenv, find_dotenv
from openpyxl.reader.excel import load_workbook
from sqlalchemy import create_engine
from sqlmodel import Session

from app.iros.models.iros import IROType
from app.matrix.routes.matrix_routes import get_matrix, get_threshold

load_dotenv(find_dotenv())

TEMPLATE = "./files/dnk.xlsx"


def generate_dnk_file(session: Session):
    data = get_matrix(session)
    threshold = get_threshold(session)

    topics_map = defaultdict(
        lambda: {"full_topic": None, "topic": None, "sub_topic": None, "sub_sub_topic": None, "iro_ratings": []})

    for row in data:
        ft_id = row["full_topic"]["id"]
        topics_map[ft_id]["full_topic"] = row["full_topic"]
        topics_map[ft_id]["topic"] = row["topic"]
        topics_map[ft_id]["sub_topic"] = row["sub_topic"]
        topics_map[ft_id]["sub_sub_topic"] = row["sub_sub_topic"]
        topics_map[ft_id]["iro_ratings"].append((row["iro"], row["rating"]))

    relevant_topics = []

    for ft_id, entry in topics_map.items():
        for iro, rating in entry["iro_ratings"]:
            iro_type = iro["type"]

            if iro_type in (IROType.Chance, IROType.Risiko):
                impact = rating["financial_impact"] or 0
                probability = rating["financial_probability"] or 0
                value = (impact * probability) / 100
                if value >= threshold.inside_out_threshold:
                    relevant_topics.append(entry)
                    break

            elif iro_type == IROType.Auswirkung:
                if rating["is_reality"]:
                    prob_factor = 1
                else:
                    prob_factor = (rating["impact_probability"] or 100) / 100

                extent = rating["impact_extent"] or 0
                scope = rating["impact_scope"] or 0
                immutability = rating["impact_immutability"]

                if immutability is None:
                    impact_factor = (extent + scope) / 2
                else:
                    impact_factor = (extent + scope + immutability) / 3

                value = prob_factor * impact_factor
                if value >= threshold.outside_in_threshold:
                    relevant_topics.append(entry)
                    break

    wb = load_workbook(TEMPLATE)
    sheet = wb.active

    last_topic = ""
    last_sub_topic = ""

    for topic in relevant_topics:
        for row in sheet.iter_rows(min_row=6):
            cur_topic = row[0].value.replace("\n", "").replace("ESRS ", "") if row[0].value is not None else last_topic
            last_topic = cur_topic

            cur_sub_topic = row[1].value if row[1].value is not None else last_sub_topic
            last_sub_topic = cur_sub_topic

            topic_match = topic["topic"]["name"] in last_topic
            sub_topic_match = last_sub_topic == topic["sub_topic"]["name"]
            sub_sub_topic = topic["sub_sub_topic"]
            sub_sub_topic_match = (
                    sub_sub_topic is None or row[2].value == sub_sub_topic["name"]
            )

            if topic_match and sub_topic_match and sub_sub_topic_match:
                row[4].value = "ja"
                break

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    return buffer


if __name__ == "__main__":
    engine = create_engine(
        os.environ.get("DB_URL")
    )
    with Session(engine) as session:
        generate_dnk_file(session)
