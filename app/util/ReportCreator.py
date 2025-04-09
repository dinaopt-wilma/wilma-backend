import os.path
from itertools import zip_longest

import plotly.graph_objects as go
import pypandoc
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from plotly.io import write_image
from sqlmodel import Session

from app.answers.routes.rating_routes import get_ratings
from app.iros.models.iros import IROType
from app.iros.routes.iro_routes import get_all_iros
from app.matrix.models.matrix import Threshold
from app.matrix.routes.matrix_routes import get_threshold
from app.preperation.models.preperation import CompanyProfile, WorkGroup, Stakeholder
from app.preperation.routes.companyprofile_routes import get_company_profile
from app.preperation.routes.stakeholder_routes import get_all_stakeholders
from app.preperation.routes.workgroup_routes import get_all_work_groups
from app.topics.routes.topic_routes import get_chosen_topics, get_topics

with open("files/reports/report_template.md", "r") as file:
    template = file.read()

FOCUS_COLORS = ["#B01E45", "#71b127", "#3892B0"]

# for sorting topics
SORT_ORDER = {"E": 0, "S": 1, "G": 2}


class ReportCreator:
    @staticmethod
    def apply_table_borders(doc_path):
        doc = Document(doc_path)

        for table in doc.tables:
            table.style = 'Table Grid'
            table.alignment = WD_TABLE_ALIGNMENT.CENTER

        doc.save(doc_path)

    @staticmethod
    def generate_report(session: Session, file_path: os.path = "files/reports"):
        if not os.path.exists(file_path):
            os.makedirs(file_path)
        md_path = os.path.join(file_path, "report.md")
        doc_path = os.path.join(file_path, "report.docx")
        tex_path = os.path.join(file_path, "report.tex")
        focus_image_path = os.path.join(file_path, "report.png")

        table_company_profile, table_work_group, table_stakeholder = ReportCreator.generate_prep_section(session)

        (num_selected_topics,
         table_selected_topics,
         own_topics_text,
         table_rejected_topics,
         image_focus) = ReportCreator.generate_topic_choice(session)

        write_image(image_focus, focus_image_path)

        image_focus = f"![]({focus_image_path})"

        (iro_table_e,
         iro_table_s,
         iro_table_g) = ReportCreator.generate_iro_creation(session)

        (iro_ratings_e,
         iro_ratings_s,
         iro_ratings_g) = ReportCreator.generate_iro_rating(session)

        matrix, explanation_inside_out, explanation_outside_in = ReportCreator.render_matrix(session)

        report = template.format(
            table_company_profile=table_company_profile,
            table_work_group=table_work_group,
            table_stakeholder=table_stakeholder,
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
            explanation_inside_out=explanation_inside_out,
            explanation_outside_in=explanation_outside_in
        )

        with open(md_path, 'w', encoding='utf-8') as md_file:
            md_file.write(report)

        pypandoc.convert_file(md_path, 'docx', outputfile=doc_path,
                              extra_args=["--reference-doc=files/reports/reference.docx"])

        pypandoc.convert_file(doc_path, 'latex', outputfile=tex_path)

        ReportCreator.apply_table_borders(doc_path)

    @staticmethod
    def generate_prep_section(session: Session):
        profile: CompanyProfile = get_company_profile(session)

        profile_data: list = [
            ["**Angaben**", "**Vom Unternehmen auszufüllen**"],
            ["Unternehmensname", profile.company_name if profile.company_name else ""],
            ["Rechtsform", profile.legal_form if profile.legal_form else ""],
            ["Mitarbeiterzahl", str(profile.employee_count) if profile.employee_count else ""],
            ["Umsatzusumme", str(profile.revenue) if profile.revenue else ""],
            ["Bilanzsumme", str(profile.balance_sum) if profile.balance_sum else ""],
            ["Sitz der Firma bzw. Standorte", profile.sites if profile.sites else ""],
            ["Branche", profile.industry if profile.industry else ""],
            ["Produkte / Dienstleistungen", profile.products_services if profile.products_services else ''],
            ["Lieferkette", profile.supply_chain if profile.supply_chain else ""],
            ["Zertifizierungen", profile.certifications if profile.certifications else ""],
            ["Auszeichnungen / Anerkennungen", profile.awards if profile.awards else ""],
            ["Kontaktinformationen",
             profile.contact_information.replace("\n", "   ") if profile.contact_information else ""]
        ]

        profile_table = ReportCreator.create_markdown_table(profile_data)

        work_groups: list[WorkGroup] = get_all_work_groups(session)

        work_group_data = [
            ["**ID**", "**Name**", "**Funktion**", "**Abteilung**", "**Bemerkungen**"]
        ]

        for group in work_groups:
            work_group_data.append([
                str(group.id),
                group.first_name + " " + group.last_name,
                group.function,
                group.department,
                group.comment
            ])

        work_groups_table = ReportCreator.create_markdown_table(work_group_data)

        stakeholders: list[Stakeholder] = get_all_stakeholders(session)

        stakeholder_data = [
            ["**ID**", "**Kategorie der Stakeholder**", "**Art der Stakeholder**", "**Einfluss**", "**Interesse**",
             "**Begründung**"]
        ]

        for stakeholder in stakeholders:
            stakeholder_data.append([
                str(stakeholder.id),
                stakeholder.category.value,
                stakeholder.type,
                str(stakeholder.impact),
                str(stakeholder.interest),
                stakeholder.reason
            ])

        stakeholder_table = ReportCreator.create_markdown_table(stakeholder_data)

        return profile_table, work_groups_table, stakeholder_table

    @staticmethod
    def generate_topic_choice(session: Session):
        all_topics = get_topics(session)
        chosen = get_chosen_topics(session)

        all_topics = ReportCreator.sort_by_topic_code(all_topics)

        rejected = [topic for topic in all_topics if topic not in chosen]
        custom = [topic for topic in all_topics if topic.SubTopic is None]

        chosen = [topic for topic in chosen if topic not in custom]

        table_selected = [
            ["**Environment (E)**", "**Social (S)**", "**Governance (G)**"]
        ]

        chosen_e = [topic for topic in chosen if topic.Topic.code.startswith("E")]
        chosen_s = [topic for topic in chosen if topic.Topic.code.startswith("S")]
        chosen_g = [topic for topic in chosen if topic.Topic.code.startswith("G")]

        for topic_e, topic_s, topic_g in zip_longest(chosen_e, chosen_s, chosen_g, fillvalue=""):
            e = s = g = ""
            if topic_e != "":
                e = f"(**{topic_e.Topic.code}**) " + topic_e.Topic.name + ": " + topic_e.SubTopic.name

                if topic_e.SubSubTopic is not None:
                    e += f": {topic_e.SubSubTopic.name}"
            if topic_s != "":
                s = f"(**{topic_s.Topic.code}**) " + topic_s.Topic.name + ": " + topic_s.SubTopic.name

                if topic_s.SubSubTopic is not None:
                    s += f": {topic_s.SubSubTopic.name}"
            if topic_g != "":
                g = f"(**{topic_g.Topic.code}**) " + topic_g.Topic.name + ": " + topic_g.SubTopic.name

                if topic_g.SubSubTopic is not None:
                    g += f": {topic_g.SubSubTopic.name}"

            table_selected.append([e, s, g])

        text_custom = "\nEigene Themen wurden "

        if len(custom) == 0:
            text_custom += "nicht hinzugefügt."
        else:
            text_custom += "hinzugefügt: \n\n"

            table_custom = [
                ["**Eigenes Thema**"]
            ]

            for topic in custom:
                table_custom.append([f"(**{topic.Topic.code}**) {topic.Topic.name}"])

            text_custom += ReportCreator.create_markdown_table(table_custom)

        table_rejected = [
            ["Thema", "Begründung"]
        ]

        for topic in rejected:
            full_topic = f"(**{topic.Topic.code}**) " + topic.Topic.name

            if topic.SubTopic is not None:
                full_topic += f": {topic.SubTopic.name}"

            if topic.SubSubTopic is not None:
                full_topic += f": {topic.SubSubTopic.name}"

            table_rejected.append([full_topic, topic.FullTopic.comment if topic.FullTopic.comment is not None else ""])

        # create focus bar chart
        fig = go.Figure()

        values = [
            (len(chosen_e) + len([topic for topic in custom if topic.Topic.code.startswith("E")])) / (
                    len([topic for topic in all_topics if topic.Topic.code.startswith("E")]) + len(
                [topic for topic in custom if topic.Topic.code.startswith("E")])),
            (len(chosen_s) + len([topic for topic in custom if topic.Topic.code.startswith("S")])) / (
                    len([topic for topic in all_topics if topic.Topic.code.startswith("S")]) + len(
                [topic for topic in custom if topic.Topic.code.startswith("S")])),
            (len(chosen_g) + len([topic for topic in custom if topic.Topic.code.startswith("G")])) / (
                    len([topic for topic in all_topics if topic.Topic.code.startswith("G")]) + len(
                [topic for topic in custom if topic.Topic.code.startswith("G")])),
        ]

        fig.add_trace(go.Bar(
            x=["E", "S", "G"],
            y=values,
            marker=dict(
                color=FOCUS_COLORS
            ),
            textposition='auto'
        ))

        fig.update_layout(
            title={
                'text': 'Themenfokus',
            },
            xaxis=dict(
                title='Bereich'
            ),
            yaxis=dict(
                title='Anteil gewählter Themen',
                range=[0, 1],
                tickformat='.1f',
            ),
        )

        return (len(chosen),
                ReportCreator.create_markdown_table(table_selected),
                text_custom,
                ReportCreator.create_markdown_table(table_rejected),
                fig)

    @staticmethod
    def generate_iro_creation(session: Session):
        table_e = [
            ["**Thema**", "**Auwirkung/Risiko/Chance**", "**Text**"]
        ]

        table_s = table_e.copy()
        table_g = table_s.copy()

        iros = get_all_iros(session)
        topics = get_topics(session)

        for iro in iros:
            topic = [topic for topic in topics if topic.FullTopic.id == iro.fulltopic_id][0]
            topic_string = f"(**{topic.Topic.code}**) " + topic.Topic.name

            if topic.SubTopic is not None:
                topic_string += f": {topic.SubTopic.name}"

            if topic.SubSubTopic is not None:
                topic_string += f": {topic.SubSubTopic.name}"

            if topic.Topic.code.startswith("E"):
                table_e.append([topic_string, iro.type.value, iro.text])
            if topic.Topic.code.startswith("S"):
                table_s.append([topic_string, iro.type.value, iro.text])
            if topic.Topic.code.startswith("G"):
                table_g.append([topic_string, iro.type.value, iro.text])

        return (ReportCreator.create_markdown_table(table_e),
                ReportCreator.create_markdown_table(table_s),
                ReportCreator.create_markdown_table(table_g))

    @staticmethod
    def generate_iro_rating(session: Session):
        topics = get_topics(session)
        topics = sorted(topics, key=lambda x: SORT_ORDER[x.Topic.code[0]])

        iros = get_all_iros(session)
        ratings = get_ratings(session)

        e = []
        s = []
        g = []

        for topic in topics:
            cur_topic_name = f"(**{topic.Topic.code}**) " + topic.Topic.name

            if topic.SubTopic is not None:
                cur_topic_name += f": {topic.SubTopic.name}"
            if topic.SubSubTopic is not None:
                cur_topic_name += f": {topic.SubSubTopic.name}"

            cur_iros = [iro for iro in iros if iro.fulltopic_id == topic.FullTopic.id]

            for iro in cur_iros:
                rating = [rating for rating in ratings if iro.id == rating.iro_id]

                if len(rating) == 0:
                    continue

                rating = rating[0]

                cur_rating = []

                if iro.type == IROType.Chance or iro.type == IROType.Risiko:
                    cur_rating.append(["Potenzielles Ausmaß", "Eintrittswahrscheinlichkeit"])
                    cur_rating.append([str(rating.financial_impact), str(rating.financial_probability)])
                elif iro.type == IROType.Auswirkung:
                    header = ["Positiv/Negativ", "Tatsächlich/Potenziell", "Ausmaß", "Umfang"]
                    values = ["Positiv" if rating.is_positive else "Negativ",
                              "Tatsächlich" if rating.is_reality else "Potenziell", str(rating.impact_extent),
                              str(rating.impact_scope)]

                    if not rating.is_positive:
                        header.extend(["Schweregrad", "Unabänderlichkeit"])

                        values.extend([str(rating.impact_severity), str(rating.impact_immutability)])

                    if not rating.is_reality:
                        header.append("Eintrittswahrscheinlichkeit")

                        values.append(str(rating.impact_probability))

                    cur_rating.append(header)
                    cur_rating.append(values)

                final_string: str = (
                    f"#### {cur_topic_name}\n\n"
                    f"{iro.type.value}: {iro.text}\n\n"
                    f"{ReportCreator.create_markdown_table(cur_rating)}\n\n\n"
                )

                if topic.Topic.code.startswith("E"):
                    e.append(final_string)
                elif topic.Topic.code.startswith("S"):
                    s.append(final_string)
                elif topic.Topic.code.startswith("G"):
                    g.append(final_string)

        return "".join(e), "".join(s), "".join(g)

    @staticmethod
    def render_matrix(session: Session):
        # TODO: render actual matrix
        threshold: Threshold = get_threshold(0, session)

        return "matrix", threshold.inside_out_threshold_reason, threshold.outside_in_threshold_reason

    @staticmethod
    def generate_kpi_section(session: Session):
        return ""

    @staticmethod
    def sort_by_topic_code(objects):
        def get_sort_key(obj):
            code = obj.Topic.code

            letter = code[0] if code else ""
            number = int(code[1:]) if len(code) > 1 and code[1:].isdigit() else 0

            letter_priority = {"E": 0, "S": 1, "G": 2}.get(letter, 3)

            return letter_priority, number

        return sorted(objects, key=get_sort_key)

    @staticmethod
    def create_markdown_table(data):
        if not data or len(data) < 2:
            return ""

        md_table = "| " + " | ".join(data[0]) + " |\n"

        md_table += "| " + " | ".join(["---"] * len(data[0])) + " |\n"

        for row in data[1:]:
            md_table += "| " + " | ".join(row) + " |\n"

        return md_table
