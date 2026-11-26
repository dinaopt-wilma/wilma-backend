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
from app.preparation.models.preparation import CompanyProfile, WorkGroup, CommunicationPlan, \
    InternalStrength, InternalWeakness, ExternalChance, ExternalRisk
from app.preparation.models.stakeholder import Stakeholder, StakeholderCategory
from app.preparation.models.strategy import StrategyCategory
from app.preparation.models.swot import SwotAnalysisPoint
from app.preparation.routes.communication_plan_routes import crud as com_plan_crud
from app.preparation.routes.company_profile_routes import get_company_profile
from app.preparation.routes.external_chance_routes import crud as external_chance_crud
from app.preparation.routes.external_risk_routes import crud as external_risk_crud
from app.preparation.routes.internal_strength_routes import crud as internal_strength_crud
from app.preparation.routes.internal_weakness_routes import crud as internal_weakness_crud
from app.preparation.routes.stakeholder_routes import crud as stakeholder_crud
from app.preparation.routes.swot_analysis_routes import crud as swot_analysis_crud
from app.preparation.routes.workgroup_routes import crud as workgroup_crud
from app.ratings.routes.rating_routes import get_ratings
from app.sustainability.models.balanced_scorecard import BSCPerspective
from app.sustainability.models.pdca import PDCAPhase
from app.sustainability.models.pre_check import PreCheckQuestion, PreCheckAnswerOption, PreCheckSection
from app.sustainability.models.pyramid import PyramidSection
from app.sustainability.routes.balanced_scorecard_routes import crud as sbsc_crud
from app.sustainability.routes.essential_topic_routes import get_essential_topics
from app.sustainability.routes.pdca_routes import crud as pdca_crud
from app.sustainability.routes.pyramid_routes import crud as pyramid_crud
from app.sustainability.routes.risk_management_routes import get_risk_details
from app.sustainability.routes.smart_goals_routes import crud as smart_goals_crud
from app.topics.models.topics import TopicType
from app.topics.routes.topic_routes import get_chosen_type
from app.util.data_helpers import get_chosen_type_topics, get_matrix, sort_by_topic_code

with open("files/reports/report_template.md", "r") as file:
    template = file.read()

WILMA_LIGHT_GREY = "#e9e9e9"
COLOR_ENVIRONMENT = "#B01E45"
COLOR_SOCIAL = "#71b127"
COLOR_GOVERNANCE = "#3892B0"
FOCUS_COLORS = [COLOR_ENVIRONMENT, COLOR_SOCIAL, COLOR_GOVERNANCE]

COLOR_PLOT_BACKGROUND = "white"

COLOR_LINE_DARK = "rgba(0, 0, 0, 1)"
COLOR_LINE_DASHED = "rgba(0, 0, 0, 0.7)"
COLOR_TEXT_LIGHT = "rgba(150, 150, 150, 0.7)"
COLOR_THRESHOLD_LINE = "gray"

SORT_ORDER = {"E": 0, "S": 1, "G": 2}

WEIGHT_TRANSLATION = {
    "very_low": "Sehr niedrig",
    "low": "Niedrig",
    "medium": "Mittel",
    "high": "Hoch",
    "very_high": "Sehr hoch"
}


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
    def generate_report(session: Session, file_path: str = "files/reports"):
        if not os.path.exists(file_path):
            os.makedirs(file_path)
        md_path = os.path.join(file_path, "report.md")
        doc_path = os.path.join(file_path, "report.docx")
        tex_path = os.path.join(file_path, "report.tex")

        (table_company_profile,
         table_work_group,
         table_stakeholder,
         table_timeplan,
         table_internal_strength,
         table_internal_weakness,
         table_external_chance,
         table_external_risk,
         table_company_analysis_swot,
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
         reporting_standard,
         reporting_standard_value) = ReportCreator.generate_topic_choice(session)

        (iro_table_e,
         iro_table_s,
         iro_table_g) = ReportCreator.generate_iro_creation(session)

        (iro_ratings_e,
         iro_ratings_s,
         iro_ratings_g) = ReportCreator.generate_iro_rating(session)

        img_schema = "![](files/reports/schema.png)"

        (matrix_fig,
         explanation_inside_out,
         explanation_outside_in,
         remark,
         threshold_enabled,
         matrix_table) = ReportCreator.get_matrix_values(session,
                                                         reporting_standard_value)

        matrix_image_path = os.path.join(file_path, "matrix.png")
        write_image(matrix_fig, matrix_image_path)
        render_matrix = f"![]({matrix_image_path})"

        if reporting_standard_value == TopicType.ESRS or threshold_enabled:
            matrix_section = (
                "Um den Schwellenwert festzulegen, wird ein einfaches Bewertungsschema der Skalen 1 bis 5 verwendet."
                "1 = sehr gering, 2 = gering, 3 = mittel, 4 = hoch, 5 = sehr hoch.\n\n"
                f"{render_matrix}\n\n"
                f"{matrix_table}"
                f"\n\n <br/> \n\n"
                f"Begründung Schwellenwert Inside-Out: {explanation_inside_out if explanation_inside_out else ''}\n\n"
                f"Begründung Schwellenwert Outside-In: {explanation_outside_in if explanation_outside_in else ''}"
            )
        else:
            matrix_section = f"{render_matrix}\n\n{matrix_table} \n\n <br/> \n\n Bemerkungen: {remark if remark else ''}"


        (essential_results,
         strategy_section,
         risk_management_table,
         risk_matrix_fig, iso_table_environment,
         iso_table_social, iso_table_governance,
         smart_goals_section, pdca_table, pyramid_table, sbsc_tables,
         pre_check_text, pre_check_plot) = ReportCreator.generate_sustainability_section(
            session, file_path)

        risk_matrix_image_path = os.path.join(file_path, "risk_matrix.png")
        write_image(risk_matrix_fig, risk_matrix_image_path)
        risk_matrix = f"![]({risk_matrix_image_path})"
        img_pdca = "![](files/reports/PDCA.svg)"
        img_pyramid = "![](files/reports/pyramid.png)"

        report = template.format(
            num_standard_topics=num_standard_topics,
            plot_stakeholder=plot_stakeholder,
            table_timeplan=table_timeplan,
            table_internal_strength=table_internal_strength,
            table_internal_weakness=table_internal_weakness,
            table_external_chance=table_external_chance,
            table_external_risk=table_external_risk,
            table_company_analysis_swot=table_company_analysis_swot,
            img_schema=img_schema,
            table_company_profile=table_company_profile,
            table_work_group=table_work_group,
            table_stakeholder=table_stakeholder,
            num_selected_topics=num_selected_topics,
            table_selected_topics=table_selected_topics,
            own_topics_text=own_topics_text,
            table_rejected_topics=table_rejected_topics,
            iro_table_e=iro_table_e,
            iro_table_s=iro_table_s,
            iro_table_g=iro_table_g,
            iro_ratings_e=iro_ratings_e,
            iro_ratings_s=iro_ratings_s,
            iro_ratings_g=iro_ratings_g,
            matrix_section=matrix_section,
            reporting_standard=reporting_standard,
            essential_results=essential_results,
            strategy_section=strategy_section,
            risk_management_table=risk_management_table,
            iso_table_environment=iso_table_environment,
            iso_table_social=iso_table_social,
            iso_table_governance=iso_table_governance,
            risk_matrix=risk_matrix,
            smart_goals_section=smart_goals_section,
            pdca_table=pdca_table,
            img_pdca=img_pdca,
            img_pyramid=img_pyramid,
            pyramid_table=pyramid_table,
            sbsc_tables=sbsc_tables,
            pre_check_text=pre_check_text,
            pre_check_plot=pre_check_plot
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
            ["Angabe Berichtspflicht", "Freiwillig" if profile.voluntary_report else "Pflicht"],
            ["Unternehmensname", profile.company_name if profile.company_name else ""],
            ["Rechtsform", profile.legal_form if profile.legal_form else ""],
            ["Mitarbeiterzahl", str(profile.employee_count) if profile.employee_count else ""],
            ["Umsatzsumme", str(profile.revenue) if profile.revenue else ""],
            ["Bilanzsumme", str(profile.balance_sum) if profile.balance_sum else ""],
            ["Branche / NACE-Code", profile.industry if profile.industry else ""],
            ["Sitz der Firma bzw. Standorte", profile.sites if profile.sites else ""],
            ["Unternehmensstruktur", profile.company_structure if profile.company_structure else ""],
            ["Kontaktinformationen",
             profile.contact_information.replace("\n", "   ") if profile.contact_information else ""],
            ["Produkte / Dienstleistungen", profile.products_services if profile.products_services else ''],
            ["Beschreibung der Wertschöpfungskette", profile.supply_chain if profile.supply_chain else ""],
            ["Zertifizierungen", profile.certifications if profile.certifications else ""],
            ["Auszeichnungen / Anerkennungen", profile.awards if profile.awards else ""],
            ["Bemerkungen", profile.additional_info if profile.additional_info else ""]

        ]

        profile_table = ReportCreator.create_markdown_table(profile_data)

        work_groups: list[WorkGroup] = workgroup_crud.get_all(session)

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

        stakeholders: list[Stakeholder] = stakeholder_crud.get_all(session)

        stakeholder_data = [
            ["**Nr.**", "**Bezeichnung**", "**Kategorie**", "**Einfluss (1-5)**", "**Interesse (1-5)**",
             "**Bemerkungen**"]
        ]

        stakeholder_index_map = {}
        for i, stakeholder in enumerate(stakeholders, 1):
            stakeholder_index_map[stakeholder.id] = i
            stakeholder_data.append([
                str(i),
                stakeholder.type,
                {"internal": "Intern", "external": "Extern", "quiet": "Still"}[stakeholder.category.value],
                str(stakeholder.impact),
                str(stakeholder.interest),
                stakeholder.reason
            ])

        stakeholder_table = ReportCreator.create_markdown_table(stakeholder_data)

        internal_stakeholders = [s for s in stakeholders if s.category == StakeholderCategory.internal]
        external_stakeholders = [s for s in stakeholders if s.category == StakeholderCategory.external]
        quiet_stakeholders = [s for s in stakeholders if s.category == StakeholderCategory.quiet]

        fig_stakeholder = go.Figure()

        fig_stakeholder.add_trace(go.Scatter(
            x=[2, 4, 2, 4],
            y=[2, 2, 4, 4],
            text=['Überwachen', 'Informieren', 'Zufriedenstellen', 'Schlüsselfiguren'],
            mode='text',
            textfont=dict(size=16, color=COLOR_TEXT_LIGHT),
            hoverinfo='skip',
            showlegend=False
        ))

        if internal_stakeholders:
            jittered_internal = ReportCreator.calculate_jittered_data(
                internal_stakeholders,
                lambda s: s.interest,
                lambda s: s.impact
            )
            fig_stakeholder.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in jittered_internal],
                y=[d['y_jittered'] for d in jittered_internal],
                text=[str(stakeholder_index_map[d['data'].id]) for d in jittered_internal],
                mode='markers+text',
                textposition='top center',
                name='Intern',
                marker=dict(size=12, color=COLOR_ENVIRONMENT, line=dict(width=1, color="black")),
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
                text=[str(stakeholder_index_map[d['data'].id]) for d in jittered_external],
                mode='markers+text',
                textposition='top center',
                name='Extern',
                marker=dict(size=12, color=COLOR_SOCIAL, line=dict(width=1, color="black")),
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
                text=[str(stakeholder_index_map[d['data'].id]) for d in jittered_quiet],
                mode='markers+text',
                textposition='top center',
                name='Still',
                marker=dict(size=12, color=COLOR_GOVERNANCE, line=dict(width=1, color="black")),
            ))

        fig_stakeholder.update_layout(
            title='Stakeholder-Matrix',
            showlegend=True,
            plot_bgcolor=COLOR_PLOT_BACKGROUND,
            paper_bgcolor=COLOR_PLOT_BACKGROUND,
            xaxis=dict(
                title='Interesse',
                range=[0.3, 5.7],
                tickvals=[1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5],
                showgrid=False,
                zeroline=False
            ),
            yaxis=dict(
                title='Einfluss',
                range=[0.3, 5.7],
                tickvals=[1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5],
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
            ]
        )

        communication_plan: list[CommunicationPlan] = com_plan_crud.get_all(session)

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

        internal_strengths: list[InternalStrength] = internal_strength_crud.get_all(session)
        internal_strength_data = [
            ["**Welche Stärken hat Ihr Unternehmen?**", "**Gewichtung**"]
        ]
        for strength in internal_strengths:
            weight_value = WEIGHT_TRANSLATION.get(strength.weight.name, "-") if strength.weight else "-"
            internal_strength_data.append([
                strength.internalStrength if strength.internalStrength else "",
                weight_value
            ])
        table_internal_strength = ReportCreator.create_markdown_table(internal_strength_data)

        internal_weaknesses: list[InternalWeakness] = internal_weakness_crud.get_all(session)
        internal_weakness_data = [
            ["**Welche Schwächen hat Ihr Unternehmen?**", "**Gewichtung**"]
        ]
        for weakness in internal_weaknesses:
            weight_value = WEIGHT_TRANSLATION.get(weakness.weight.name, "-") if weakness.weight else "-"
            internal_weakness_data.append([
                weakness.internalWeakness if weakness.internalWeakness else "",
                weight_value
            ])
        table_internal_weakness = ReportCreator.create_markdown_table(internal_weakness_data)

        external_chances: list[ExternalChance] = external_chance_crud.get_all(session)
        external_chance_data = [
            ["**Welche Chancen bietet das Umfeld?**", "**Gewichtung**"]
        ]
        for chance in external_chances:
            weight_value = WEIGHT_TRANSLATION.get(chance.weight.name, "-") if chance.weight else "-"
            external_chance_data.append([
                chance.externalChance if chance.externalChance else "",
                weight_value
            ])
        table_external_chance = ReportCreator.create_markdown_table(external_chance_data)

        external_risks: list[ExternalRisk] = external_risk_crud.get_all(session)
        external_risk_data = [
            ["**Welche Risiken birgt das Umfeld?**", "**Gewichtung**"]
        ]
        for risk in external_risks:
            weight_value = WEIGHT_TRANSLATION.get(risk.weight.name, "-") if risk.weight else "-"
            external_risk_data.append([
                risk.externalRisk if risk.externalRisk else "",
                weight_value
            ])
        table_external_risk = ReportCreator.create_markdown_table(external_risk_data)

        swot_points: list[SwotAnalysisPoint] = swot_analysis_crud.get_all(session)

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

        table_company_analysis_swot = ReportCreator.create_markdown_table(swot_data)

        return (profile_table, work_groups_table, stakeholder_table, communication_plan_table,
                table_internal_strength, table_internal_weakness, table_external_chance, table_external_risk,
                table_company_analysis_swot, fig_stakeholder)

    @staticmethod
    def _format_topic_label(topic, include_subtopics: bool = True) -> str:
        if not topic:
            return ""

        label = f"(**{topic.Topic.code}**) {topic.Topic.name}"

        if include_subtopics and topic.SubTopic is not None:
            label += f": {topic.SubTopic.name}"

        if include_subtopics and topic.SubSubTopic is not None:
            label += f": {topic.SubSubTopic.name}"

        return label

    @staticmethod
    def _format_topic_with_notes(topic) -> str:
        if not topic:
            return ""

        text = ReportCreator._format_topic_label(topic)
        notes = []

        if topic.FullTopic.comment:
            notes.append(f"**Kommentar:** {topic.FullTopic.comment}")

        if topic.FullTopic.supply_chain:
            notes.append(f"**Lieferkette:** {topic.FullTopic.supply_chain}")

        if notes:
            text += "<br>" + "<br>".join(notes)

        return text

    @staticmethod
    def generate_topic_choice(session: Session):
        reporting_standard_value = get_chosen_type(session).type
        if reporting_standard_value == TopicType.VSME_BASE:
            reporting_standard = "VS Basis"
        elif reporting_standard_value == TopicType.VSME_EXTRA:
            reporting_standard = "VS Umfassend"
        else:
            reporting_standard = "ESRS"

        all_topics = get_chosen_type_topics(session)
        all_topics = sort_by_topic_code(all_topics)

        if reporting_standard_value in [TopicType.VSME_BASE, TopicType.VSME_EXTRA]:
            custom = [topic for topic in all_topics if topic.FullTopic.type == TopicType.VSME_CUSTOM]
            standard_topics = [topic for topic in all_topics if topic.FullTopic.type != TopicType.VSME_CUSTOM]
        else:
            custom = [topic for topic in all_topics if topic.SubTopic is None]
            standard_topics = [topic for topic in all_topics if topic.SubTopic is not None]

        rejected = [topic for topic in standard_topics if topic.FullTopic.status != 1]

        chosen = [topic for topic in standard_topics if topic.FullTopic.status == 1]

        num_standard_topics = len(standard_topics)

        table_selected = [
            ["**Environment (E)**", "**Social (S)**", "**Governance (G)**"]
        ]

        chosen_e = [topic for topic in chosen if topic.Topic.code.startswith("E")]
        chosen_s = [topic for topic in chosen if topic.Topic.code.startswith("S")]
        chosen_g = [topic for topic in chosen if topic.Topic.code.startswith("G")]

        for topic_e, topic_s, topic_g in zip_longest(chosen_e, chosen_s, chosen_g, fillvalue=None):
            table_selected.append([
                ReportCreator._format_topic_with_notes(topic_e),
                ReportCreator._format_topic_with_notes(topic_s),
                ReportCreator._format_topic_with_notes(topic_g)
            ])

        text_custom = "\nEigene Themen wurden "

        if len(custom) == 0:
            text_custom += "nicht hinzugefügt."
        else:
            text_custom += "hinzugefügt: \n\n"

            table_custom = [
                ["**Eigenes Thema**", "**Kommentar**", "**Lieferkette**"]
            ]

            for topic in custom:
                table_custom.append([
                    f"(**{topic.Topic.code}**) {topic.Topic.name}",
                    topic.FullTopic.comment if topic.FullTopic.comment is not None else "",
                    topic.FullTopic.supply_chain if topic.FullTopic.supply_chain is not None else ""
                ])

            text_custom += ReportCreator.create_markdown_table(table_custom)

        if not rejected:
            table_rejected = "Keine Themen ausgeschlossen."
        else:
            table_rejected = "Begründung, warum die anderen Themen aussortiert wurden: \n\n"
            table_rejected_data = [
                ["Thema", "Begründung", "Lieferkette"]
            ]

            for topic in rejected:
                full_topic = ReportCreator._format_topic_label(topic)
                table_rejected_data.append(
                    [
                        full_topic,
                        topic.FullTopic.comment if topic.FullTopic.comment is not None else "",
                        topic.FullTopic.supply_chain if topic.FullTopic.supply_chain is not None else ""
                    ]
                )

            table_rejected += ReportCreator.create_markdown_table(table_rejected_data)

        return (num_standard_topics,
                len(chosen),
                ReportCreator.create_markdown_table(table_selected),
                text_custom,
                table_rejected,
                reporting_standard, reporting_standard_value)

    @staticmethod
    def generate_iro_creation(session: Session):
        table_e = [
            ["**Thema**", "**Auswirkung/Risiko/Chance**", "**Text**"]
        ]

        table_s = table_e.copy()
        table_g = table_s.copy()

        iros = get_all_iros(session)
        topics = get_chosen_type_topics(session)

        topic_iro_pairs = []
        for iro in iros:
            topic = [topic for topic in topics if topic.FullTopic.id == iro.fulltopic_id][0]
            topic_iro_pairs.append((topic, iro))

        topic_iro_pairs = sort_by_topic_code(topic_iro_pairs, key_func=lambda x: x[0].Topic.code)

        for topic, iro in topic_iro_pairs:
            topic_string = ReportCreator._format_topic_label(topic)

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
        topics = sort_by_topic_code(topics)

        iros = get_all_iros(session)
        ratings = get_ratings(session)

        e = []
        s = []
        g = []

        for topic in topics:
            cur_topic_name = ReportCreator._format_topic_label(topic)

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
                        header.append("Unabänderlichkeit")
                        values.append(str(rating.impact_immutability))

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
    def calculate_jittered_data(data, x_accessor, y_accessor, x_jitter_scale=1.0, y_jitter_scale=1.0):
        counts = {}
        jitter_factor = 0.15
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

                steps = (count + 1) // 2
                sign = 1 if count % 2 != 0 else -1
                offset = steps * jitter_factor / 2

                x_jittered = x_num + sign * offset * x_jitter_scale
                y_jittered = y_num + sign * offset * y_jitter_scale

            jittered_data.append({
                "data": d,
                "x_jittered": x_jittered,
                "y_jittered": y_jittered
            })

        return jittered_data

    @staticmethod
    def get_matrix_values(session: Session, reporting_standard_value: str = None):
        if reporting_standard_value is None:
            reporting_standard_value = get_chosen_type(session).type.value

        matrix_data = get_matrix(session)
        matrix_data = sort_by_topic_code(matrix_data, key_func=lambda x: x.get('code', ''))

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
                text=[d['data']['code'] for d in environment_data],
                mode='markers+text',
                textposition='top center',
                textfont=dict(color='black', size=10),
                name='Environment',
                marker=dict(size=18, color=COLOR_ENVIRONMENT, symbol='circle', line=dict(width=1, color="black")),
            ))

        if social_data:
            fig.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in social_data],
                y=[d['y_jittered'] for d in social_data],
                text=[d['data']['code'] for d in social_data],
                mode='markers+text',
                textposition='top center',
                textfont=dict(color='black', size=10),
                name='Social',
                marker=dict(size=18, color=COLOR_SOCIAL, symbol='circle', line=dict(width=1, color="black")),
            ))

        if governance_data:
            fig.add_trace(go.Scatter(
                x=[d['x_jittered'] for d in governance_data],
                y=[d['y_jittered'] for d in governance_data],
                text=[d['data']['code'] for d in governance_data],
                mode='markers+text',
                textposition='top center',
                textfont=dict(color='black', size=10),
                name='Governance',
                marker=dict(size=18, color=COLOR_GOVERNANCE, symbol='circle', line=dict(width=1, color="black")),
            ))

        fig.update_layout(
            title=dict(text='Wesentlichkeitsmatrix', font=dict(size=24)),
            autosize=True,
            width=900,
            height=600,
            plot_bgcolor=COLOR_PLOT_BACKGROUND,
            paper_bgcolor=COLOR_PLOT_BACKGROUND,
            xaxis=dict(
                title=dict(text='Inside-Out (Finanzielle Wesentlichkeit)', font=dict(size=18)),
                range=[-0.5, 5.5],
                showgrid=True,
                gridcolor='rgba(0, 0, 0, 0.18)',
                gridwidth=1.2,
                zeroline=True,
                tickvals=[0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5],
                fixedrange=True
            ),
            yaxis=dict(
                title=dict(text='Outside-In (Auswirkungswesentlichkeit)', font=dict(size=18)),
                range=[-0.5, 5.5],
                showgrid=True,
                gridcolor='rgba(0, 0, 0, 0.18)',
                gridwidth=1.2,
                zeroline=True,
                tickvals=[0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5],
                fixedrange=True
            ),
            shapes=(
                [] if reporting_standard_value in [TopicType.VSME_BASE, TopicType.VSME_EXTRA] else [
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
                ]
            ),
            margin=dict(l=50, r=50, t=80, b=50),
            showlegend=False
        )

        matrix_table_data = [["**Thema**", "**Inside-Out (Finanzielle Wesentlichkeit)**", "**Outside-In (Auswirkungswesentlichkeit)**"]]
        for item in matrix_data:
            code = item.get('code', '')
            name = item.get('name', '')
            inside_out = item.get('external_impact')
            outside_in = item.get('financial_impact')

            topic_str = f"(**{code}**) {name}"

            io_str = f"{inside_out:.2f}" if inside_out is not None else ""
            oi_str = f"{outside_in:.2f}" if outside_in is not None else ""

            matrix_table_data.append([topic_str, io_str, oi_str])

        matrix_table = ReportCreator.create_markdown_table(matrix_table_data)

        return fig, threshold.inside_out_threshold_reason, threshold.outside_in_threshold_reason, threshold.remark,threshold.is_enabled, matrix_table

    @staticmethod
    def generate_sustainability_section(session: Session, file_path: str = "files/reports"):
        essential_topics = get_essential_topics(session)

        essential_topics = sort_by_topic_code(
            essential_topics,
            key_func=lambda x: x.topic_name[1:].split(')')[0] if x.topic_name and x.topic_name.startswith('(') else ""
        )

        table_data = [
            ["**Wesentliches Thema**", "**Ziele**", "**Aufgaben/ Maßnahmen**", "**Verantwortlichkeiten**",
             "**Fristen/Zeitplan**"]
        ]

        for topic in essential_topics:
            table_data.append([
                topic.topic_name,
                topic.goal if topic.goal else "",
                topic.task if topic.task else "",
                topic.responsibility if topic.responsibility else "",
                topic.deadline if topic.deadline else ""
            ])

        essential_results = ReportCreator.create_markdown_table(table_data)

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

                strategy_text += f"- **{name}**: {description}{status_text}\n\n"

                if point.sub_points:
                    point.sub_points.sort(key=lambda x: x.id)
                    for sub in point.sub_points:
                        sub_name = sub.name if sub.name else ""
                        sub_description = sub.description if sub.description else ""
                        sub_status_text = " - erledigt" if sub.is_done else " - offen"
                        strategy_text += f"    - **{sub_name}**: {sub_description}{sub_status_text}\n\n"

        risk_details = get_risk_details(session)
        risk_details = sort_by_topic_code(
            risk_details,
            key_func=lambda x: x.topic_name[1:].split(')')[0] if x.topic_name and x.topic_name.startswith('(') else ""
        )

        risk_table_data = [
            ["**Bereich**", "**Risikobezeichnung**", "**Ausmaß**", "**Eintrittswahrscheinlichkeit**",
             "**Definierte Ziele**", "**Geplante Maßnahmen**", "**Notizen**"]
        ]

        active_risks = []
        for risk in risk_details:
            if not risk.is_active:
                continue
            active_risks.append(risk)
            risk_table_data.append([
                risk.topic_name,
                risk.iro_text if risk.iro_text else "",
                str(risk.risk_impact) if risk.risk_impact else "",
                str(risk.risk_probability) if risk.risk_probability else "",
                risk.goals if risk.goals else "",
                risk.measures if risk.measures else "",
                risk.notes if risk.notes else ""
            ])

        risk_management_table = ReportCreator.create_markdown_table(risk_table_data)

        risk_matrix_fig = ReportCreator.generate_risk_matrix_plot(active_risks)

        iso_table_environment, iso_table_social, iso_table_governance = ReportCreator.generate_iso_tables()

        smart_goals_list = smart_goals_crud.get_all(session)
        smart_goal = smart_goals_list[0] if smart_goals_list else None

        smart_data = [
            ["**S** - Spezifisch: Was genau ist das Ziel?",
             f"{smart_goal.specific if smart_goal and smart_goal.specific else ''}"],
            ["**M** - Messbar: Wie wird der Erfolg bewertet?",
             f"{smart_goal.measurable if smart_goal and smart_goal.measurable else ''}"],
            ["**A** - Attraktiv: Was ist die Motivation?",
             f"{smart_goal.attractive if smart_goal and smart_goal.attractive else ''}"],
            ["**R** - Realistisch: Ist das Ziel innerhalb der Rahmenbedingungen umsetzbar?",
             f"{smart_goal.realistic if smart_goal and smart_goal.realistic else ''}"],
            ["**T** - Terminiert: Bis wann genau muss das Ziel erreicht sein?",
             f"{smart_goal.time_bound if smart_goal and smart_goal.time_bound else ''}"]
        ]

        smart_goals_section = ReportCreator.create_markdown_table(smart_data)

        pdca_entries = list(pdca_crud.get_all(session))
        pdca_phases = list(PDCAPhase)
        pdca_entries.sort(key=lambda x: pdca_phases.index(x.sector)
        if x.sector in pdca_phases else len(pdca_phases))

        pdca_data = [["**Phase**", "**Bemerkung**"]]
        for pdca in pdca_entries:
            pdca_data.append([pdca.sector.value if pdca.sector else "",
                              pdca.text if pdca.text else ""])

        pdca_table = ReportCreator.create_markdown_table(pdca_data)

        pyramid_entries = list(pyramid_crud.get_all(session))
        pyramid_section = list(PyramidSection)
        pyramid_entries.sort(key=lambda x: pyramid_section.index(x.section)
        if x.section in pyramid_section else len(pyramid_section))

        pyramid_data = [["**Abschnitt**", "**Bemerkung**"]]
        for pyramid in pyramid_entries:
            pyramid_data.append(
                [ReportCreator._get_pyramid_section_display_name(pyramid.section) if pyramid.section else "",
                 pyramid.text if pyramid.text else ""])

        pyramid_table = ReportCreator.create_markdown_table(pyramid_data)

        sbsc_entries = list(sbsc_crud.get_all(session))
        sbsc_tables_str = ""

        for perspective in BSCPerspective:
            sbsc_tables_str += f"**{ReportCreator._get_bsc_perspective_display_name(perspective)}**\n\n"
            sbsc_table_data = [["**Ziel**", "**Kennzahl**", "**Vorgabe**", "**Maßnahme**"]]

            perspective_entries = [e for e in sbsc_entries if e.perspective == perspective]
            for e in perspective_entries:
                sbsc_table_data.append([
                    e.goal if e.goal else "",
                    e.indicator if e.indicator else "",
                    e.requirement if e.requirement else "",
                    e.action if e.action else ""
                ])

            sbsc_tables_str += ReportCreator.create_markdown_table(sbsc_table_data) + "\n\n"

        try:
            pre_check_text, pre_check_plot = ReportCreator.generate_pre_check_text(session, file_path)
        except Exception:
            pre_check_text, pre_check_plot = "", ""

        return (essential_results,
                strategy_text,
                risk_management_table,
                risk_matrix_fig,
                iso_table_environment,
                iso_table_social,
                iso_table_governance,
                smart_goals_section,
                pdca_table,
                pyramid_table,
                sbsc_tables_str,
                pre_check_text,
                pre_check_plot)

    @staticmethod
    def _get_pyramid_section_display_name(section: PyramidSection):
        match section:
            case PyramidSection.MISSION_STATEMENT:
                return "Leitbild"
            case PyramidSection.VISION:
                return "Struktur"
            case PyramidSection.MISSION:
                return "Mission"
            case PyramidSection.VALUES:
                return "Werte"
            case PyramidSection.STRATEGY:
                return "Strategie"
            case PyramidSection.OPERATIONAL_GOALS:
                return "Operative Ziele"
            case PyramidSection.ACTION_PLANS:
                return "Maßnahmenpläne"

    @staticmethod
    def _get_bsc_perspective_display_name(perspective: BSCPerspective):
        match perspective:
            case BSCPerspective.CUSTOMER:
                return "Kunde"
            case BSCPerspective.FINANCE:
                return "Finanzen"
            case BSCPerspective.PROCESS:
                return "Prozess"
            case BSCPerspective.EMPLOYEE:
                return "Mitarbeiter"

    @staticmethod
    def _create_rect_shape(x0: float, y0: float, x1: float, y1: float, color: str, opacity: float):
        return dict(
            type="rect",
            x0=x0, y0=y0, x1=x1, y1=y1,
            fillcolor=color,
            opacity=opacity,
            line=dict(width=1, color="black"),
            layer="below"
        )

    @staticmethod
    def generate_risk_matrix_plot(risks):
        shapes = []
        matrix_colors = [
            [COLOR_SOCIAL, COLOR_SOCIAL, COLOR_SOCIAL, COLOR_SOCIAL, COLOR_GOVERNANCE],
            [COLOR_SOCIAL, COLOR_SOCIAL, COLOR_SOCIAL, COLOR_GOVERNANCE, COLOR_GOVERNANCE],
            [COLOR_SOCIAL, COLOR_SOCIAL, COLOR_GOVERNANCE, COLOR_GOVERNANCE, COLOR_ENVIRONMENT],
            [COLOR_SOCIAL, COLOR_GOVERNANCE, COLOR_GOVERNANCE, COLOR_ENVIRONMENT, COLOR_ENVIRONMENT],
            [COLOR_GOVERNANCE, COLOR_GOVERNANCE, COLOR_ENVIRONMENT, COLOR_ENVIRONMENT, COLOR_ENVIRONMENT]
        ]

        for row in range(5):
            row_colors = matrix_colors[row]
            for col in range(5):
                color = row_colors[col]
                x0 = col * 20
                x1 = (col + 1) * 20
                y0 = row
                y1 = row + 1

                shapes.append(ReportCreator._create_rect_shape(x0, y0, x1, y1, color, 0.6))

        for row in range(5):
            shapes.append(ReportCreator._create_rect_shape(-30, row, 0, row + 1, WILMA_LIGHT_GREY, 0.2))

        for row in range(5):
            shapes.append(ReportCreator._create_rect_shape(100, row, 130, row + 1, WILMA_LIGHT_GREY, 0.2))

        for col in range(-2, 7):
            x = col * 20
            shapes.append(ReportCreator._create_rect_shape(x, 5, x + 20, 6.5, WILMA_LIGHT_GREY, 0.2))

        for col in range(-2, 7):
            x = col * 20
            shapes.append(ReportCreator._create_rect_shape(x, -1.5, x + 20, 0, WILMA_LIGHT_GREY, 0.2))

        jittered_risks = ReportCreator.calculate_jittered_data(
            risks,
            lambda r: r.risk_probability,
            lambda r: r.risk_impact,
            x_jitter_scale=20.0
        )

        marker_colors = []
        marker_texts = []
        x_values = []
        y_values = []

        for jittered_risk in jittered_risks:
            risk = jittered_risk['data']
            if risk.risk_probability is None or risk.risk_impact is None:
                continue

            col = min(int(risk.risk_probability / 20), 4)
            row = int(risk.risk_impact) - 1

            row = max(0, min(row, 4))

            marker_colors.append(matrix_colors[row][col])

            text = ""
            if risk.topic_name and "(" in risk.topic_name and ")" in risk.topic_name:
                start = risk.topic_name.find("(") + 1
                end = risk.topic_name.find(")")
                text = risk.topic_name[start:end]
            marker_texts.append(text)
            x_values.append(jittered_risk['x_jittered'])
            y_values.append(jittered_risk['y_jittered'])

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=x_values,
            y=y_values,
            mode='markers+text',
            text=marker_texts,
            textposition='top center',
            textfont=dict(color='black', size=10),
            marker=dict(
                size=12,
                color=marker_colors,
                symbol='circle',
                line=dict(width=1, color='black')
            )
        ))

        fig.update_layout(
            shapes=shapes,
            xaxis=dict(
                title=dict(
                    text='<b>Eintrittswahrscheinlichkeit</b>',
                    font=dict(size=22, color='black')
                ),
                range=[-5, 105],
                ticksuffix='%',
                showgrid=False,
                zeroline=False,
                color='black',
                tickfont=dict(color='black')
            ),
            yaxis=dict(
                title=dict(
                    text='<b>Auswirkung</b>',
                    font=dict(size=22, color='black')
                ),
                range=[-0.5, 5.5],
                tickvals=[0, 1, 2, 3, 4, 5],
                showgrid=False,
                zeroline=False,
                color='black',
                tickfont=dict(color='black')
            ),
            margin=dict(l=50, r=25, b=50, t=50),
            autosize=True,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            showlegend=False
        )

        return fig

    @staticmethod
    def generate_iso_tables():
        iso_data = [
            {
                "name": "Umwelt",
                "points": [
                    {"standard": "DIN EN ISO 14001:2015-11", "description": "Umweltmanagementsysteme"},
                    {
                        "standard": "DIN EN ISO 14064-1:2019-06",
                        "description": "Grundsätze und Anforderungen zur quantitativen Bestimmung und Berichterstattung von Treibhausgasemissionen und Entzug von Treibhausgasen auf Organisationsebene"
                    },
                    {"standard": "DIN EN ISO 50001:2018-12", "description": "Energiemanagementsysteme"},
                    {"standard": "DIN EN ISO 14046:2016-07", "description": "Wasser-Fußabdruck"},
                    {
                        "standard": "DIN EN ISO 14007:2021-03",
                        "description": "Leitlinien zur Ermittlung von Umweltkosten und -nutzen"
                    },
                    {
                        "standard": "DIN EN ISO 14008:2021-03",
                        "description": "Monetäre Bewertung von Umweltauswirkungen und damit verbundenen Umweltaspekten"
                    },
                    {"standard": "ISO 46001:2019-07",
                     "description": "Managementsysteme zur wirtschaftlichen Nutzung von Wasser"}
                ]
            },
            {
                "name": "Soziales",
                "points": [
                    {"standard": "DIN EN ISO 26000:2021-04",
                     "description": "Leitfaden zur gesellschaftlichen Verantwortung"},
                    {"standard": "DIN EN ISO 45001:2023-12",
                     "description": "Managementsysteme für Sicherheit und Gesundheit bei der Arbeit"},
                    {"standard": "DIN ISO 20400:2021-02", "description": "Nachhaltiges Beschaffungswesen"}
                ]
            },
            {
                "name": "Unternehmensführung",
                "points": [
                    {"standard": "DIN ISO 37301:2021-11", "description": "Compliance-Managementsysteme"},
                    {
                        "standard": "DIN EN ISO/IEC 27001:2024-01",
                        "description": "Informationssicherheit, Cybersicherheit und Datenschutz"
                    },
                    {"standard": "DIN ISO 37001:2025-09 - Entwurf",
                     "description": "Managementsysteme zur Korruptionsbekämpfung"},
                    {"standard": "DIN EN ISO 9001:2025-09 - Entwurf", "description": "Qualitätsmanagementsysteme"},
                    {
                        "standard": "ISO/UNDP DIS 53001:2025-09 - Entwurf",
                        "description": "Managementsystem für die nachhaltigen Entwicklungsziele der Vereinten Nationen (SDGs)"
                    }
                ]
            }
        ]

        tables = {}
        header = ["**Standard**", "**Beschreibung**"]

        for category in iso_data:
            table_data = [header]
            for point in category["points"]:
                table_data.append([point["standard"], point["description"]])

            tables[str(category["name"])] = ReportCreator.create_markdown_table(table_data)

        return tables.get("Umwelt", ""), tables.get("Soziales", ""), tables.get("Unternehmensführung", "")

    @staticmethod
    def generate_pre_check_plot(questions: list[PreCheckQuestion]):
        radar_scores = {
            PreCheckAnswerOption.EMPTY: 0,
            PreCheckAnswerOption.NOT_RECORDED: 33,
            PreCheckAnswerOption.PARTIALLY_RECORDED: 67,
            PreCheckAnswerOption.FULLY_RECORDED: 100,
        }

        axes = [
            {"section": PreCheckSection.GENERAL, "label": "Allgemein", "deg": 0},
            {"section": PreCheckSection.ENVIRONMENT, "label": "Environment", "deg": 90},
            {"section": PreCheckSection.SOCIAL, "label": "Social", "deg": 180},
            {"section": PreCheckSection.GOVERNANCE, "label": "Governance", "deg": 270},
        ]

        def calc_section_score(section: PreCheckSection) -> float:
            qs = [q for q in questions if q.section == section]
            if not qs:
                return 0
            total_score = sum(radar_scores.get(q.answer, 0) if q.answer else 0 for q in qs)
            return total_score / len(qs)

        scores = []
        for axis in axes:
            section = axis["section"]
            scores.append(calc_section_score(section))

        fig = go.Figure()

        fig.add_trace(go.Scatterpolar(
            r=scores + [scores[0]],
            theta=[axis["deg"] for axis in axes] + [axes[0]["deg"]],
            fill='toself',
            line=dict(color="#55851f"),
            fillcolor="rgba(85, 133, 31, 0.3)",
            marker=dict(size=7),
            hoverinfo='skip',
        ))

        fig.add_trace(go.Scatterpolar(
            mode='text',
            r=[33, 67, 100],
            theta=[45, 45, 45],
            text=['Neuling', 'Auftreibender', 'Vorreiter'],
            textposition='middle right',
            textfont=dict(size=11, color='#444'),
            hoverinfo='skip',
            showlegend=False,
            marker=dict(size=0),
        ))

        fig.update_layout(
            template="plotly_white",
            polar=dict(
                bgcolor="white",
                radialaxis=dict(
                    visible=True,
                    range=[0, 100],
                    showticklabels=False,
                    tickvals=[33, 67, 100],
                    showline=False,
                    ticks='',
                    gridcolor="lightgray",
                    linecolor="gray",
                ),
                angularaxis=dict(
                    type='linear',
                    tickvals=[axis["deg"] for axis in axes],
                    ticktext=[axis["label"] for axis in axes],
                    direction='clockwise',
                    rotation=90,
                    gridcolor="lightgray",
                    linecolor="gray",
                ),
            ),
            showlegend=False,
            dragmode=False,
            margin=dict(l=80, r=80, t=50, b=60),
            paper_bgcolor="white",
            plot_bgcolor="white",
        )

        return fig

    @staticmethod
    def generate_pre_check_text(session: Session, file_path: str = "files/reports") -> tuple[str, str]:
        statement = select(PreCheckQuestion).order_by(PreCheckQuestion.id)
        questions: list[PreCheckQuestion] = session.exec(statement).all()

        answer_order = [PreCheckAnswerOption.EMPTY, PreCheckAnswerOption.NOT_RECORDED, PreCheckAnswerOption.PARTIALLY_RECORDED,
                        PreCheckAnswerOption.FULLY_RECORDED]
        answer_titles = {
            PreCheckAnswerOption.EMPTY: "Nicht zugeordnet",
            PreCheckAnswerOption.NOT_RECORDED: "Noch nicht erfasst",
            PreCheckAnswerOption.PARTIALLY_RECORDED: "Teilweise erfasst",
            PreCheckAnswerOption.FULLY_RECORDED: "Vollständig erfasst"
        }

        section_order = [PreCheckSection.GENERAL, PreCheckSection.ENVIRONMENT, PreCheckSection.SOCIAL,
                         PreCheckSection.GOVERNANCE]
        section_titles = {
            PreCheckSection.GENERAL: "Allgemein",
            PreCheckSection.ENVIRONMENT: "Environment",
            PreCheckSection.SOCIAL: "Social",
            PreCheckSection.GOVERNANCE: "Governance"
        }

        grouped: dict = {}
        for q in questions:
            key = q.answer
            grouped.setdefault(key, {}).setdefault(q.section, []).append(q)

        parts: list[str] = []

        for ans in answer_order:
            entries_by_section = grouped.get(ans, {})
            total_in_ans = sum(len(v) for v in entries_by_section.values())
            if total_in_ans == 0:
                continue

            parts.append(f"**<u>{answer_titles.get(ans, str(ans))}</u>**\n\n")

            for sec in section_order:
                sec_entries = entries_by_section.get(sec, [])
                if not sec_entries:
                    continue

                parts.append(f"*{section_titles.get(sec, str(sec))}*\n\n")

                for q in sec_entries:
                    title_display = q.title if q.title else ""
                    question_display = q.question if q.question else ""
                    parts.append(f"- **{title_display}** - {question_display}\n")

                parts.append("\n")

        pre_check_text = "".join(parts)

        pre_check_plot_fig = ReportCreator.generate_pre_check_plot(questions)
        pre_check_plot = ""
        if pre_check_plot_fig:
            plot_image_path = os.path.join(file_path, "pre_check_maturity.png")
            write_image(pre_check_plot_fig, plot_image_path)
            pre_check_plot = f"![]({plot_image_path})"

        return pre_check_text, pre_check_plot

    @staticmethod
    def create_markdown_table(data):
        if not data or len(data) < 2:
            return ""

        def clean_cell(cell):
            return str(cell).replace("\n", "<br>").replace("\r", "")

        cleaned_data = [[clean_cell(cell) for cell in row] for row in data]

        md_table = "| " + " | ".join(cleaned_data[0]) + " |\n"

        md_table += "| " + " | ".join(["---"] * len(cleaned_data[0])) + " |\n"

        for row in cleaned_data[1:]:
            md_table += "| " + " | ".join(row) + " |\n"

        return md_table
