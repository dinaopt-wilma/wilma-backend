import os.path
from itertools import zip_longest

import plotly.graph_objects as go
import pypandoc
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from plotly.io import write_image
from sqlmodel import Session, select

from app.iros.models.iros import IROType
from app.iros.routes.iro_routes import get_all_iros
from app.matrix.models.matrix import Threshold
from app.matrix.routes.matrix_routes import get_threshold
from app.preperation.models.preperation import CompanyProfile, WorkGroup, Stakeholder, CommunicationPlan, \
    CorporateAnalysis, EnvironmentalAnalysis, SwotAnalysisPoint, stakeholder_category, StrategyCategory
from app.preperation.routes.communicationplan_routes import get_communication_plan
from app.preperation.routes.companyprofile_routes import get_company_profile
from app.preperation.routes.corporate_analysis_routes import get_corporate_analyses
from app.preperation.routes.environmental_analysis_routes import get_environmental_analyses
from app.preperation.routes.stakeholder_routes import get_all_stakeholders
from app.preperation.routes.swot_analysis_routes import get_swot_analysis_points
from app.preperation.routes.workgroup_routes import get_all_work_groups
from app.ratings.routes.rating_routes import get_ratings
from app.topics.models.topics import TopicType
from app.topics.routes.topic_routes import get_chosen_topics, get_chosen_type
from app.util.DataHelper import get_chosen_type_topics, get_matrix

with open("files/reports/report_template.md", "r") as file:
    template = file.read()

COLOR_ENVIRONMENT = "#B01E45"
COLOR_SOCIAL = "#71b127"
COLOR_GOVERNANCE = "#3892B0"
FOCUS_COLORS = [COLOR_ENVIRONMENT, COLOR_SOCIAL, COLOR_GOVERNANCE]

COLOR_STAKEHOLDER_INTERNAL = "rgb(75, 192, 192)"
COLOR_STAKEHOLDER_EXTERNAL = "rgb(255, 159, 64)"
COLOR_STAKEHOLDER_QUIET = "rgb(153, 102, 255)"

COLOR_PLOT_BACKGROUND = "white"

COLOR_LINE_DARK = "rgba(0, 0, 0, 1)"
COLOR_LINE_DASHED = "rgba(0, 0, 0, 0.7)"
COLOR_TEXT_LIGHT = "rgba(150, 150, 150, 0.7)"
COLOR_THRESHOLD_LINE = "gray"

SORT_ORDER = {"E": 0, "S": 1, "G": 2}


class ReportCreator:
    @staticmethod
    def apply_table_borders(doc_path):
        doc = Document(doc_path)

        for table in doc.tables:
            table.style = 'Table Grid'
            table.alignment = WD_TABLE_ALIGNMENT.CENTER

            tbl_properties = table._tbl.tblPr
            tbl_width = tbl_properties.xpath("w:tblW")
            if tbl_width:
                tbl_width = tbl_width[0]
            else:
                tbl_width = OxmlElement("w:tblW")
                tbl_properties.append(tbl_width)

            tbl_width.set(qn("w:type"), "pct")
            tbl_width.set(qn("w:w"), "5000")

            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        if "[[BREAK]]" in paragraph.text:
                            text = paragraph.text
                            parts = text.split("[[BREAK]]")
                            paragraph.text = ""
                            for i, part in enumerate(parts):
                                run = paragraph.add_run(part)
                                if i < len(parts) - 1:
                                    run.add_break()

        doc.save(doc_path)

    @staticmethod
    def generate_report(session: Session, file_path: os.path = "files/reports"):
        if not os.path.exists(file_path):
            os.makedirs(file_path)
        md_path = os.path.join(file_path, "report.md")
        doc_path = os.path.join(file_path, "report.docx")
        tex_path = os.path.join(file_path, "report.tex")
        focus_image_path = os.path.join(file_path, "report.png")

        (table_company_profile,
         table_work_group,
         table_stakeholder,
         table_timeplan,
         table_company_analysis_1,
         table_company_analysis_2,
         table_company_analysis_3,
         plot_stakeholder) = ReportCreator.generate_prep_section(
            session)

        stakeholder_image_path = os.path.join(file_path, "stakeholder.png")
        write_image(plot_stakeholder, stakeholder_image_path)
        plot_stakeholder = f"![]({stakeholder_image_path})"

        (num_standard_topics,
         num_selected_topics,
         table_selected_topics,
         own_topics_text,
         table_rejected_topics,
         fig_focus,
         reporting_standard,
         reporting_standard_value) = ReportCreator.generate_topic_choice(session)

        if reporting_standard_value in ["VSME_BASE", "VSME_EXTRA"]:
            image_focus = ""
        else:
            write_image(fig_focus, focus_image_path)
            image_focus = f"Nachfolgend erfolgt die Einblendung des Fokusergebnis: <br/>\n\n![]({focus_image_path})"

        (iro_table_e,
         iro_table_s,
         iro_table_g) = ReportCreator.generate_iro_creation(session)

        (iro_ratings_e,
         iro_ratings_s,
         iro_ratings_g) = ReportCreator.generate_iro_rating(session)

        img_schema = "![](files/reports/schema.png)"

        matrix_fig, explanation_inside_out, explanation_outside_in, remark = ReportCreator.render_matrix(session,
                                                                                                         reporting_standard_value)

        matrix_image_path = os.path.join(file_path, "matrix.png")
        write_image(matrix_fig, matrix_image_path)
        render_matrix = f"![]({matrix_image_path})"

        if reporting_standard_value in ["VSME_BASE", "VSME_EXTRA"]:
            matrix_section = f"{render_matrix}\n\nBemerkungen: {remark if remark else ''}"
        else:
            matrix_section = (
                "Um den Schwellenwert festzulegen, wird ein einfaches Bewertungsschema der Skalen 1 bis 5 verwendet. <br/>\n"
                "1 = sehr gering, 2 = gering, 3 = mittel, 4 = hoch, 5 = sehr hoch.\n\n"
                f"{render_matrix}\n\n"
                f"Begründung Schwellenwert Inside-Out: {explanation_inside_out if explanation_inside_out else ''}\n\n"
                f"Begründung Schwellenwert Outside-In: {explanation_outside_in if explanation_outside_in else ''}"
            )

        strategy_section = ReportCreator.generate_strategy_section(session)

        report = template.format(
            num_standard_topics=num_standard_topics,
            plot_stakeholder=plot_stakeholder,
            table_timeplan=table_timeplan,
            table_company_analysis_1=table_company_analysis_1,
            table_company_analysis_2=table_company_analysis_2,
            table_company_analysis_3=table_company_analysis_3,
            img_schema=img_schema,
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
            matrix_section=matrix_section,
            reporting_standard=reporting_standard,
            strategy_section=strategy_section
        )

        with open(md_path, 'w', encoding='utf-8') as md_file:
            md_file.write(report)

        temp_md_path = os.path.join(file_path, "report_temp.md")
        report_docx = report.replace("<br>", "[[BREAK]]")
        with open(temp_md_path, 'w', encoding='utf-8') as f:
            f.write(report_docx)

        pypandoc.convert_file(temp_md_path, 'docx', outputfile=doc_path,
                              extra_args=["--reference-doc=files/reports/reference.docx"])

        if os.path.exists(temp_md_path):
            os.remove(temp_md_path)

        ReportCreator.apply_table_borders(doc_path)

        pypandoc.convert_file(md_path, 'latex', outputfile=tex_path,
                              extra_args=["--template=files/reports/custom_template.tex"])

        with open(tex_path, 'r', encoding='utf-8') as f:
            tex_content = f.read()

        # Fix image paths
        normalized_file_path = file_path.replace("\\", "/")
        if not normalized_file_path.endswith("/"):
            normalized_file_path += "/"

        tex_content = tex_content.replace(normalized_file_path, "")

        with open(tex_path, 'w', encoding='utf-8') as f:
            f.write(tex_content)

    @staticmethod
    def generate_prep_section(session: Session):
        profile: CompanyProfile = get_company_profile(session)

        profile_data: list = [
            ["**Angaben**", "**Vom Unternehmen auszufüllen**"],
            ["Unternehmensname", profile.company_name if profile.company_name else ""],
            ["Rechtsform", profile.legal_form if profile.legal_form else ""],
            ["Mitarbeiterzahl", str(profile.employee_count) if profile.employee_count else ""],
            ["Umsatzsumme", str(profile.revenue) if profile.revenue else ""],
            ["Bilanzsumme", str(profile.balance_sum) if profile.balance_sum else ""],
            ["Branche / NACE-Code", profile.industry if profile.industry else ""],
            ["Sitz der Firma bzw. Standorte", profile.sites if profile.sites else ""],
            ["Kontaktinformationen",
             profile.contact_information.replace("\n", "   ") if profile.contact_information else ""],
            ["Produkte / Dienstleistungen", profile.products_services if profile.products_services else ''],
            ["Beschreibung der Wertschöpfungskette", profile.supply_chain if profile.supply_chain else ""],
            ["Zertifizierungen", profile.certifications if profile.certifications else ""],
            ["Auszeichnungen / Anerkennungen", profile.awards if profile.awards else ""],
            ["Bemerkungen", profile.additional_info if profile.additional_info else ""]

        ]

        profile_table = ReportCreator.create_markdown_table(profile_data)

        work_groups: list[WorkGroup] = get_all_work_groups(session)

        work_group_data = [
            ["**Nachname**", "**Vorname**", "**Funktion**", "**Abteilung**", "**Hauptverantwortlich**",
             "**Bemerkungen**"]
        ]

        for group in work_groups:
            work_group_data.append([
                group.last_name,
                group.first_name,
                group.function,
                group.department,
                "Ja" if group.is_primarily_responsible else "Nein",
                group.comment
            ])

        work_groups_table = ReportCreator.create_markdown_table(work_group_data)

        stakeholders: list[Stakeholder] = get_all_stakeholders(session)

        stakeholder_data = [
            ["**Bezeichnung**", "**Kategorie**", "**Einfluss (1-5)**", "**Interesse (1-5)**", "**Bemerkungen**"]
        ]

        for stakeholder in stakeholders:
            stakeholder_data.append([
                stakeholder.type,
                {"internal": "Intern", "external": "Extern", "quiet": "Still"}[stakeholder.category.value],
                str(stakeholder.impact),
                str(stakeholder.interest),
                stakeholder.reason
            ])

        stakeholder_table = ReportCreator.create_markdown_table(stakeholder_data)

        internal_stakeholders = [s for s in stakeholders if s.category == stakeholder_category.internal]
        external_stakeholders = [s for s in stakeholders if s.category == stakeholder_category.external]
        quiet_stakeholders = [s for s in stakeholders if s.category == stakeholder_category.quiet]

        fig_stakeholder = go.Figure()

        if internal_stakeholders:
            jittered_internal = ReportCreator.calculate_jittered_data(
                internal_stakeholders,
                lambda s: s.interest,
                lambda s: s.impact
            )
            fig_stakeholder.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in jittered_internal],
                y=[d['y_jittered'] for d in jittered_internal],
                text=[d['data'].type for d in jittered_internal],
                mode='markers+text',
                textposition='top center',
                name='Intern',
                marker=dict(size=12, color=COLOR_STAKEHOLDER_INTERNAL),
            ))

        if external_stakeholders:
            jittered_external = ReportCreator.calculate_jittered_data(
                external_stakeholders,
                lambda s: s.interest,
                lambda s: s.impact
            )
            fig_stakeholder.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in jittered_external],
                y=[d['y_jittered'] for d in jittered_external],
                text=[d['data'].type for d in jittered_external],
                mode='markers+text',
                textposition='top center',
                name='Extern',
                marker=dict(size=12, color=COLOR_STAKEHOLDER_EXTERNAL),
            ))

        if quiet_stakeholders:
            jittered_quiet = ReportCreator.calculate_jittered_data(
                quiet_stakeholders,
                lambda s: s.interest,
                lambda s: s.impact
            )
            fig_stakeholder.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in jittered_quiet],
                y=[d['y_jittered'] for d in jittered_quiet],
                text=[d['data'].type for d in jittered_quiet],
                mode='markers+text',
                textposition='top center',
                name='Still',
                marker=dict(size=12, color=COLOR_STAKEHOLDER_QUIET),
            ))

        fig_stakeholder.update_layout(
            title='Stakeholder-Matrix',
            showlegend=True,
            plot_bgcolor=COLOR_PLOT_BACKGROUND,
            paper_bgcolor=COLOR_PLOT_BACKGROUND,
            xaxis=dict(
                title='Interesse',
                range=[0.5, 5.5],
                tickvals=[1, 2, 3, 4, 5],
                showgrid=False,
                zeroline=False
            ),
            yaxis=dict(
                title='Einfluss',
                range=[0.5, 5.5],
                tickvals=[1, 2, 3, 4, 5],
                showgrid=False,
                zeroline=False
            ),
            shapes=[
                dict(type='line', x0=0.5, y0=3, x1=5.5, y1=3,
                     line=dict(color=COLOR_LINE_DASHED, width=2, dash='dash')),
                dict(type='line', x0=3, y0=0.5, x1=3, y1=5.5,
                     line=dict(color=COLOR_LINE_DASHED, width=2, dash='dash')),
                dict(type='line', x0=0.5, y0=0.5, x1=5.5, y1=0.5,
                     line=dict(color=COLOR_LINE_DARK, width=2)),
                dict(type='line', x0=0.5, y0=0.5, x1=0.5, y1=5.5,
                     line=dict(color=COLOR_LINE_DARK, width=2))
            ],
            annotations=[
                dict(x=2, y=2, text='Überwachen', showarrow=False,
                     font=dict(size=16, color=COLOR_TEXT_LIGHT)),
                dict(x=4, y=2, text='Informieren', showarrow=False,
                     font=dict(size=16, color=COLOR_TEXT_LIGHT)),
                dict(x=2, y=4, text='Zufriedenstellen', showarrow=False,
                     font=dict(size=16, color=COLOR_TEXT_LIGHT)),
                dict(x=4, y=4, text='Schlüsselfiguren', showarrow=False,
                     font=dict(size=16, color=COLOR_TEXT_LIGHT))
            ]
        )

        communication_plan: list[CommunicationPlan] = get_communication_plan(session)

        communication_plan_data = [
            ["**Bezeichnung**", "**Ziele und Zweck**", "**Verantworliche/r**", "**Empfänger/in**",
             "**Zeitpunkt und Häufigkeit**", "**Kommunikationsmedium**", "**Bemerkungen**"]
        ]

        for plan in communication_plan:
            communication_plan_data.append([
                plan.name,
                plan.target,
                plan.responsiblePerson,
                plan.recipient,
                plan.frequency,
                plan.medium,
                plan.comment
            ])

        communication_plan_table = ReportCreator.create_markdown_table(communication_plan_data)

        corporate_analyses: list[CorporateAnalysis] = get_corporate_analyses(session)

        corporate_analysis_data = [
            ["**Welche Stärken hat Ihr Unternehmen?**", "**Welche Schwächen hat Ihr Unternehmen?**"]
        ]

        for analysis in corporate_analyses:
            corporate_analysis_data.append([
                analysis.internalStrength,
                analysis.internalWeakness
            ])

        table_company_analysis_1 = ReportCreator.create_markdown_table(corporate_analysis_data)

        environmental_analyses: list[EnvironmentalAnalysis] = get_environmental_analyses(session)

        environmental_analysis_data = [
            ["**Welche Chancen bietet das Umfeld?**", "**Welche Risiken birgt das Umfeld?**"]
        ]

        for analysis in environmental_analyses:
            environmental_analysis_data.append([
                analysis.externalChance if analysis.externalChance else "",
                analysis.externalRisk if analysis.externalRisk else ""
            ])

        table_company_analysis_2 = ReportCreator.create_markdown_table(environmental_analysis_data)

        swot_points: list[SwotAnalysisPoint] = get_swot_analysis_points(session)

        so_points = [point.description for point in swot_points if point.strategy_type.value == "SO"]
        wo_points = [point.description for point in swot_points if point.strategy_type.value == "WO"]
        st_points = [point.description for point in swot_points if point.strategy_type.value == "ST"]
        wt_points = [point.description for point in swot_points if point.strategy_type.value == "WT"]

        swot_data = [
            ["", "**Stärken**", "**Schwächen**"],
            ["**Chancen**",
             "• " + "<br>• ".join(so_points) if so_points else "",
             "• " + "<br>• ".join(wo_points) if wo_points else ""],
            ["**Risiken**",
             "• " + "<br>• ".join(st_points) if st_points else "",
             "• " + "<br>• ".join(wt_points) if wt_points else ""]
        ]

        table_company_analysis_3 = ReportCreator.create_markdown_table(swot_data)

        return (profile_table, work_groups_table, stakeholder_table, communication_plan_table,
                table_company_analysis_1, table_company_analysis_2, table_company_analysis_3, fig_stakeholder)

    @staticmethod
    def generate_topic_choice(session: Session):
        reporting_standard_value = get_chosen_type(session).type.value
        if reporting_standard_value == "VSME_BASE":
            reporting_standard = "VSME Basis"
        elif reporting_standard_value == "VSME_EXTRA":
            reporting_standard = "VSME Umfassend"
        else:
            reporting_standard = "ESRS"

        all_topics = get_chosen_type_topics(session)
        chosen = get_chosen_topics(session)

        all_topics = ReportCreator.sort_by_topic_code(all_topics)

        rejected = [topic for topic in all_topics if topic not in chosen]

        if reporting_standard_value in ["VSME_BASE", "VSME_EXTRA"]:
            custom = [topic for topic in all_topics if topic.FullTopic.type == TopicType.VSME_CUSTOM]
            num_standard_topics = len([topic for topic in all_topics if topic.FullTopic.type != TopicType.VSME_CUSTOM])
        else:
            custom = [topic for topic in all_topics if topic.SubTopic is None]
            num_standard_topics = len([topic for topic in all_topics if topic.SubTopic is not None])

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
                e = f"(**{topic_e.Topic.code}**) " + topic_e.Topic.name
                if topic_e.SubTopic is not None:
                    e += ": " + topic_e.SubTopic.name

                if topic_e.SubSubTopic is not None:
                    e += f": {topic_e.SubSubTopic.name}"
            if topic_s != "":
                s = f"(**{topic_s.Topic.code}**) " + topic_s.Topic.name
                if topic_s.SubTopic is not None:
                    s += ": " + topic_s.SubTopic.name

                if topic_s.SubSubTopic is not None:
                    s += f": {topic_s.SubSubTopic.name}"
            if topic_g != "":
                g = f"(**{topic_g.Topic.code}**) " + topic_g.Topic.name
                if topic_g.SubTopic is not None:
                    g += ": " + topic_g.SubTopic.name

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

        return (num_standard_topics,
                len(chosen),
                ReportCreator.create_markdown_table(table_selected),
                text_custom,
                ReportCreator.create_markdown_table(table_rejected),
                fig, reporting_standard, reporting_standard_value)

    @staticmethod
    def generate_iro_creation(session: Session):
        table_e = [
            ["**Thema**", "**Auwirkung/Risiko/Chance**", "**Text**"]
        ]

        table_s = table_e.copy()
        table_g = table_s.copy()

        iros = get_all_iros(session)
        topics = get_chosen_type_topics(session)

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
        topics = get_chosen_type_topics(session)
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
                table_content = ""

                if iro.type == IROType.Chance or iro.type == IROType.Risiko:
                    cur_rating.append(["Potenzielles Ausmaß", "Eintrittswahrscheinlichkeit"])
                    cur_rating.append([str(rating.financial_impact), str(rating.financial_probability)])

                    table_content = ReportCreator.create_markdown_table(cur_rating)
                    additional_info = ReportCreator.get_additional_info(rating)
                    if additional_info:
                        table_content += "\n\n" + additional_info

                elif iro.type == IROType.Auswirkung:
                    header = ["Positiv/Negativ", "Tatsächlich/Potenziell", "Ausmaß", "Umfang"]
                    values = ["Positiv" if rating.is_positive else "Negativ",
                              "Tatsächlich" if rating.is_reality else "Potenziell",
                              str(rating.impact_extent), str(rating.impact_scope)]

                    if not rating.is_positive:
                        header.extend(["Schweregrad", "Unabänderlichkeit"])
                        values.extend([str(rating.impact_severity), str(rating.impact_immutability)])

                    if not rating.is_reality:
                        header.append("Eintrittswahrscheinlichkeit")
                        values.append(str(rating.impact_probability))

                    cur_rating.append(header)
                    cur_rating.append(values)

                    table_content = ReportCreator.create_markdown_table(cur_rating)
                    additional_info = ReportCreator.get_additional_info(rating)
                    if additional_info:
                        table_content += "\n\n" + additional_info

                final_string: str = (
                    f"#### {cur_topic_name}\n\n"
                    f"{iro.type.value}: {iro.text}\n\n"
                    f"{table_content}\n\n\n"
                )

                if topic.Topic.code.startswith("E"):
                    e.append(final_string)
                elif topic.Topic.code.startswith("S"):
                    s.append(final_string)
                elif topic.Topic.code.startswith("G"):
                    g.append(final_string)

        return "".join(e), "".join(s), "".join(g)

    @staticmethod
    def get_additional_info(rating):
        additional_info = []

        if rating.timing:
            timing_translation = {
                "short-term": "Kurzfristig",
                "medium-term": "Mittelfristig",
                "long-term": "Langfristig"
            }

            timing_order = {"Kurzfristig": 1, "Mittelfristig": 2, "Langfristig": 3}

            translated_timings = [timing_translation.get(t, t) for t in rating.timing]
            sorted_timings = sorted(translated_timings, key=lambda x: timing_order.get(x, 4))

            additional_info.append(f"**Zeithorizont:** {', '.join(sorted_timings)}")

        if rating.chain:
            additional_info.append(f"**Wertschöpfungskette:** {rating.chain}")

        if rating.comment:
            additional_info.append(f"**Bemerkungen:** {rating.comment}")

        return "\n\n".join(additional_info) if additional_info else ""

    @staticmethod
    def calculate_jittered_data(data, x_accessor, y_accessor):
        counts = {}
        JITTER_FACTOR = 0.05
        jittered_data = []

        for d in data:
            x = x_accessor(d)
            y = y_accessor(d)

            if x is None or y is None:
                continue

            try:
                x_val = float(x)
                y_val = float(y)
            except (ValueError, TypeError):
                continue

            x_num = float(f"{x_val:.2f}")
            y_num = float(f"{y_val:.2f}")

            key = f"{x_num:.2f},{y_num:.2f}"

            x_jittered = x_num
            y_jittered = y_num

            if key not in counts:
                counts[key] = 1
            else:
                count = counts[key]
                counts[key] = count + 1

                offset = (count * JITTER_FACTOR) - (JITTER_FACTOR * (counts[key] - 1) / 2)
                sign = -1 if count % 2 == 0 else 1

                x_jittered = x_num + sign * offset
                y_jittered = y_num + sign * offset

            jittered_data.append({
                "data": d,
                "x_jittered": x_jittered,
                "y_jittered": y_jittered
            })

        return jittered_data

    @staticmethod
    def render_matrix(session: Session, reporting_standard_value: str = None):
        if reporting_standard_value is None:
            reporting_standard_value = get_chosen_type(session).type.value

        matrix_data = get_matrix(session)
        jittered_matrix_data = ReportCreator.calculate_jittered_data(
            matrix_data,
            lambda d: d['external_impact'],
            lambda d: d['financial_impact']
        )
        threshold: Threshold = get_threshold(session)

        environment_data = [d for d in jittered_matrix_data if d['data']['code'].startswith("E")]
        social_data = [d for d in jittered_matrix_data if d['data']['code'].startswith("S")]
        governance_data = [d for d in jittered_matrix_data if d['data']['code'].startswith("G")]

        fig = go.Figure()

        if environment_data:
            fig.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in environment_data],
                y=[d['y_jittered'] for d in environment_data],
                text=[d['data']['name'] for d in environment_data],
                mode='markers',
                textposition='top center',
                name='Environment',
                marker=dict(size=18, color=COLOR_ENVIRONMENT, symbol='circle'),
            ))

        if social_data:
            fig.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in social_data],
                y=[d['y_jittered'] for d in social_data],
                text=[d['data']['name'] for d in social_data],
                mode='markers',
                textposition='top center',
                name='Social',
                marker=dict(size=18, color=COLOR_SOCIAL, symbol='circle'),
            ))

        if governance_data:
            fig.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in governance_data],
                y=[d['y_jittered'] for d in governance_data],
                text=[d['data']['name'] for d in governance_data],
                mode='markers',
                textposition='top center',
                name='Governance',
                marker=dict(size=18, color=COLOR_GOVERNANCE, symbol='circle'),
            ))

        fig.update_layout(
            title=dict(text='Wesentlichkeitsmatrix', font=dict(size=24)),
            autosize=True,
            width=900,
            height=600,
            plot_bgcolor=COLOR_PLOT_BACKGROUND,
            paper_bgcolor=COLOR_PLOT_BACKGROUND,
            xaxis=dict(
                title=dict(text='Inside-Out', font=dict(size=18)),
                range=[-0.3, 5.3],
                showgrid=True,
                zeroline=True,
                dtick=0.5,
                fixedrange=True
            ),
            yaxis=dict(
                title=dict(text='Outside-In', font=dict(size=18)),
                range=[-0.3, 5.3],
                showgrid=True,
                zeroline=True,
                dtick=0.5,
                fixedrange=True
            ),
            shapes=[
                dict(
                    type='line',
                    x0=threshold.inside_out_threshold,
                    x1=threshold.inside_out_threshold,
                    y0=0,
                    y1=threshold.outside_in_threshold,
                    line=dict(color=COLOR_THRESHOLD_LINE, dash='dot', width=2)
                ),
                dict(
                    type='line',
                    y0=threshold.outside_in_threshold,
                    y1=threshold.outside_in_threshold,
                    x0=0,
                    x1=threshold.inside_out_threshold,
                    line=dict(color=COLOR_THRESHOLD_LINE, dash='dot', width=2)
                )
            ] if reporting_standard_value not in ["VSME_BASE", "VSME_EXTRA"] else [],
            margin=dict(l=50, r=50, t=80, b=50),
            showlegend=False
        )

        return fig, threshold.inside_out_threshold_reason, threshold.outside_in_threshold_reason, threshold.remark

    @staticmethod
    def generate_strategy_section(session: Session):
        statement = select(StrategyCategory).order_by(StrategyCategory.id)
        categories = session.exec(statement).all()

        strategy_text = ""

        for category in categories:
            strategy_text += f"#### {category.name}\n\n"

            root_points = [p for p in category.strategy_points if p.parent_id is None]
            root_points.sort(key=lambda x: x.id)

            if not root_points:
                strategy_text += "Keine Maßnahmen definiert.\n\n"
                continue

            for point in root_points:
                name = point.name if point.name else ""
                description = point.description if point.description else ""
                status_text = " - erledigt" if point.is_done else " - offen"

                strategy_text += f"**{name}**: {description}{status_text}\n\n"

                if point.sub_points:
                    point.sub_points.sort(key=lambda x: x.id)
                    for sub in point.sub_points:
                        sub_name = sub.name if sub.name else ""
                        sub_description = sub.description if sub.description else ""
                        sub_status_text = " - erledigt" if sub.is_done else " - offen"
                        strategy_text += f"&nbsp;&nbsp;&nbsp;&nbsp;**{sub_name}**: {sub_description}{sub_status_text}\n\n"

        return strategy_text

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
