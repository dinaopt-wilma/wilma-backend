import os.path
from itertools import zip_longest

import pypandoc
from sqlmodel import Session

from app.topics.routes.topic_routes import get_chosen_topics, get_topics

with open("files/reports/report_template.md", "r") as file:
    template = file.read()


class ReportCreator:
    @staticmethod
    def generate_report(session: Session):
        file_path = "files/reports/"
        md_path = os.path.join(file_path, "report.md")
        doc_path = os.path.join(file_path, "report.docx")

        (num_selected_topics,
         table_selected_topics,
         own_topics_text,
         table_rejected_topics,
         image_focus) = ReportCreator.generate_topic_choice(session)

        (iro_table_e,
         iro_table_s,
         iro_table_g) = ReportCreator.generate_iro_creation(session)

        (iro_ratings_e,
         iro_ratings_s,
         iro_ratings_g) = ReportCreator.generate_iro_rating(session)

        matrix = ReportCreator.render_matrix(session)

        report = template.format(
            num_selected_topics=num_selected_topics,
            table_selected_topics=table_selected_topics,
            own_topics_text=own_topics_text,
            table_rejected_topics=table_rejected_topics,
            image_focus=image_focus,
            iro_table_e=iro_table_e,
            iro_table_s=iro_table_s,
            iro_table_g=iro_table_g,
            iro_ratings_e=iro_ratings_e,
            iro_ratings_s=iro_ratings_s,
            iro_ratings_g=iro_ratings_g,
            render_matrix=matrix,
        )

        with open(md_path, 'w', encoding='utf-8') as md_file:
            md_file.write(report)

        pypandoc.convert_file(md_path, 'docx', outputfile=doc_path)

        with open(doc_path, 'rb') as docx_file:
            docx_content = docx_file.read()

        return docx_content

    @staticmethod
    def generate_topic_choice(session: Session):
        all_topics = get_topics(session)
        chosen = get_chosen_topics(session)
        rejected = [topic for topic in all_topics if topic not in chosen]
        custom = [topic for topic in all_topics if topic.SubTopic is None]

        chosen = [topic for topic in chosen if chosen not in custom]

        table_selected = [
            ["Environment (E)", "Social (S)", "Governance (G)"]
        ]

        chosen_e = [topic for topic in chosen if topic.Topic.code.startswith("E")]
        chosen_s = [topic for topic in chosen if topic.Topic.code.startswith("S")]
        chosen_g = [topic for topic in chosen if topic.Topic.code.startswith("G")]

        for topic_e, topic_s, topic_g in zip_longest(chosen_e, chosen_s, chosen_g, fillvalue=""):
            e = s = g = ""
            if topic_e != "":
                e = topic_e.Topic.name + ": " + topic_e.SubTopic.name

                if topic_e.SubSubTopic is not None:
                    e += f": {topic_e.SubSubTopic.name}"
            if topic_s != "":
                s = topic_s.Topic.name + ": " + topic_s.SubTopic.name

                if topic_s.SubSubTopic is not None:
                    s += f": {topic_s.SubSubTopic.name}"
            if topic_g != "":
                g = topic_g.Topic.name + ": " + topic_g.SubTopic.name

                if topic_g.SubSubTopic is not None:
                    g += f": {topic_g.SubSubTopic.name}"

            table_selected.append([e, s, g])

        text_custom = "Eigene Themen wurden "

        if len(custom) == 0:
            text_custom += "nicht hinzugefügt."
        else:
            text_custom += "hinzugefügt: <br />"

            table_custom = [
                ["Eigenes Thema", "Kommentar"]
            ]

            for topic in custom:
                table_custom.append([topic.Topic.name, topic.comment])

            text_custom += ReportCreator.create_markdown_table(table_custom)

        table_rejected = [
            ["Thema", "Begründung"]
        ]

        for topic in rejected:
            full_topic = topic.Topic.name + ": " + topic.SubTopic.name

            if topic.SubSubTopic is not None:
                full_topic += f": {topic.SubSubTopic.name}"

            table_rejected.append([full_topic, topic.FullTopic.comment if topic.FullTopic.comment is not None else ""])

        return (len(chosen),
                ReportCreator.create_markdown_table(table_selected),
                text_custom,
                ReportCreator.create_markdown_table(table_rejected),
                "Fokus Dingsie")

    @staticmethod
    def generate_iro_creation(session: Session):
        return "test", "1", "2"

    @staticmethod
    def generate_iro_rating(session: Session):
        return "test", "1", "2"

    @staticmethod
    def render_matrix(session: Session):
        return "matrix"

    @staticmethod
    def generate_kpi_section(session: Session):
        return ""

    @staticmethod
    def create_markdown_table(data):
        if not data:
            return ""

        md_table = "| " + " | ".join(data[0]) + " |\n"

        md_table += "| " + " | ".join(["---"] * len(data[0])) + " |\n"

        for row in data[1:]:
            md_table += "| " + " | ".join(row) + " |\n"

        return md_table
