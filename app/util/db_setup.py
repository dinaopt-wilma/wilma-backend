import os
import sys

import pandas as pd
from dotenv import load_dotenv, find_dotenv
from sqlalchemy import text
from sqlmodel import create_engine, Session, select

from app.kpis.models.kpis import AR, MDRAR, KPI, DataPointType, KPIMDR, KPIAR, MDR, TopicKPI
from app.matrix.models.matrix import Threshold
from app.preperation.models.preperation import CompanyProfile, StrategyCategory, StrategyPoint
from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic

load_dotenv(find_dotenv())

G_SHEETS = ['G1']
S_SHEETS = ['S1', 'S2', 'S3', 'S4']
E_SHEETS = ['E1', 'E2', 'E3', 'E4', 'E5']


def topics_not_empty(engine) -> bool:
    with (Session(engine) as session):
        if len(session.exec(select(Topic)).all()) != 0:
            return True
        return False


def add_topics(engine):
    with (Session(engine) as session):
        topics = pd.read_excel('./files/topics.xlsx', 'topics', na_filter=False)
        sub_topics = pd.read_excel('./files/topics.xlsx', 'sub_topics', na_filter=False)
        mapping = {}

        for index, row in topics.iterrows():
            topic = Topic(code=row['code'], name=row['name'])
            session.add(topic)
            mapping[row['code']] = index + 1
        session.commit()

        for index, row in sub_topics.iterrows():
            sub_topic = SubTopic(topic_id=mapping[row['topic_code']], name=row['name'])
            session.add(sub_topic)
            session.commit()
            session.refresh(sub_topic)

            if row['sub_sub_topics'] != '':
                sub_sub_topics = row['sub_sub_topics'].split(';')
                for topic in sub_sub_topics:
                    sub_sub_topic = SubSubTopic(sub_topic_id=index + 1, name=topic.strip())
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


def add_kpis(engine):
    with (Session(engine) as session):
        # MDRs
        mdrs = pd.read_excel(f'./files/kpis/mdrs_mdr-ars.xlsx', 'MDRs', na_filter=False, skiprows=2)

        for index, row in mdrs.iterrows():
            if row['Beschreibung'] == "":
                continue
            if row['Abhängiger oder alternativer Datenpunkt'] == "abhängig":
                point_type = DataPointType.DEPENDENT
            elif row['Abhängiger oder alternativer Datenpunkt'] == "alternativ":
                point_type = DataPointType.OPTIONAL
            else:
                point_type = None
            mdr = MDR(
                code=row['Zuordnung'],
                mdr_code=row['ID'],
                area=row['Oberbereich'],
                category=row['Kategorie'],
                sub_category=row['Unterkategorie'],
                paragraph=row['Paragraph'],
                section=row['Abschnitt'],
                description=row['Beschreibung'],
                data_type=row['Datentyp'],
                type=point_type,
                optional=True if row['Freiwillig (V)'] != "" else False,
                if_strategies=True if row['Wenn Strategien/Maßnahmen Ja/Nein?'] == "Ja" else False,
                reference=row['Verwandte ARs']
            )
            try:
                session.add(mdr)
                session.commit()
            except Exception:
                print(f"Error adding {row['Zuordnung']} MDR")

        # MDR-ARs
        mdrars = pd.read_excel(f'./files/kpis/mdrs_mdr-ars.xlsx', 'MDR_ARs', na_filter=False, skiprows=2)
        for index, row in mdrars.iterrows():
            mdrar = MDRAR(code=row['AR'], text=row['AR-Text'], link=row['Link'])
            session.add(mdrar)
        session.commit()

        for filename in os.listdir('./files/kpis'):
            if filename == 'mdrs_mdr-ars.xlsx':
                continue

            category_code = filename.split('.')[0][-1:]
            current_sheets = []

            match category_code:
                case 'g':
                    current_sheets = G_SHEETS
                case 'e':
                    current_sheets = E_SHEETS
                case 's':
                    current_sheets = S_SHEETS

            for sheet in current_sheets:
                # ARs
                ars = pd.read_excel(f'./files/kpis/{filename}', f'{sheet}_ARs', na_filter=False, skiprows=2)
                for index, row in ars.iterrows():
                    ar = AR(code=row['AR'], text=row['AR-Text'], link=row['Link'])
                    session.add(ar)
                session.commit()

                # KPIs
                kpis = pd.read_excel(f'./files/kpis/{filename}', f'{sheet}_KPIs', na_filter=False, skiprows=2)
                for index, row in kpis.iterrows():
                    if row['Abhängiger oder alternativer Datenpunkt'] == "abhängig":
                        point_type = DataPointType.DEPENDENT
                    elif row['Abhängiger oder alternativer Datenpunkt'] == "alternativ":
                        point_type = DataPointType.OPTIONAL
                    else:
                        point_type = None

                    kpi = KPI(
                        kpi_code=row['ID'],
                        category_code=sheet,
                        area=row['Oberbereich'],
                        category=row['Kategorie'],
                        sub_category=row['Unterkategorie'],
                        paragraph=row['Paragraph'],
                        section=row['Abschnitt'],
                        description=row['Beschreibung'],
                        data_type=row['Datentyp'],
                        unit=row['Einheit'],
                        type=point_type,
                        optional=True if row['Freiwillig (V)'] != "" else False
                    )

                    session.add(kpi)
                    session.commit()
                    session.refresh(kpi)

                    # map KPI to ARs and MDRs
                    references = row['Verwandte ARs'].split(';')
                    references = [reference.strip().replace('\n', '') for reference in references]

                    for reference in references:
                        if reference == '':
                            continue
                        if reference.startswith('MDR'):
                            mdr = session.exec(select(MDR).where(MDR.code == reference)).first()
                            try:
                                kpimdr = KPIMDR(kpi_id=kpi.id, mdr_id=mdr.id)
                                session.add(kpimdr)
                            except Exception:
                                print(f'Error adding MDR-reference {reference}')
                        else:
                            try:
                                ar = session.exec(select(AR).where(AR.code == reference)).first()
                                kpiar = KPIAR(kpi_id=kpi.id, ar_id=ar.id)
                                session.add(kpiar)
                            except Exception:
                                print(f"Error adding {reference} KPIAR")
                    session.commit()

                    # map KPI to topics
                    topics = row['Zuordnung Sub-Sub-Topics'].split(';')

                    for topic in topics:
                        topic = topic.strip().replace('\n', '')
                        if topic == "Mindestanforderung":
                            continue

                        full_topic = session.execute(text(
                            f"SELECT * "
                            f"FROM fulltopic "
                            f"FULL OUTER JOIN public.subtopic s on fulltopic.sub_topic_id = s.id "
                            f"FULL OUTER JOIN public.subsubtopic s2 on fulltopic.sub_sub_topic_id = s2.id "
                            f"WHERE s.name = '{topic}' or s2.name = '{topic}'"
                        )).first()
                        try:
                            session.add(TopicKPI(topic_id=full_topic[0], kpi_id=kpi.id))
                            session.commit()
                        except Exception:
                            print(f"Error adding {topic} KPI of {row['ID']}")


def is_threshold_empty(engine) -> bool:
    with (Session(engine) as session):
        if len(session.exec(select(Threshold)).all()) == 0:
            return True
        return False


def prefill_threshold(engine) -> None:
    with (Session(engine) as session):
        threshold = Threshold(
            id=0,
            inside_out_threshold=3,
            outside_in_threshold=3,
            inside_out_threshold_reason="",
            outside_in_threshold_reason=""
        )

        threshold1 = Threshold(
            id=1,
            inside_out_threshold=3,
            outside_in_threshold=3,
            inside_out_threshold_reason="",
            outside_in_threshold_reason=""
        )
        session.add_all([threshold, threshold1])
        session.commit()


def is_company_profile_empty(engine) -> bool:
    with (Session(engine) as session):
        if len(session.exec(select(CompanyProfile)).all()) == 0:
            return True
        return False


def prefill_company_profile(engine) -> None:
    with (Session(engine) as session):
        company_profile = CompanyProfile(
            id=1,
            revenue=0,
            balance_sum=0,
            employee_count=0,
        )
        session.add(company_profile)
        session.commit()


def is_strategy_category_empty(engine) -> bool:
    with (Session(engine) as session):
        if len(session.exec(select(StrategyCategory)).all()) == 0:
            return True
        return False


def prefill_strategy_category(engine) -> None:
    with (Session(engine) as session):
        strategy_category = StrategyCategory(
            id=1,
            name="Bestandsaufnahme und Analyse"
        )
        strategy_category1 = StrategyCategory(
            id=2,
            name="Strategische Ausrichtung"
        )
        strategy_category2 = StrategyCategory(
            id=3,
            name="Umsetzung und Reporting"
        )
        strategy_category3 = StrategyCategory(
            id=4,
            name="Monitoring und Weiterentwicklung"
        )

        session.add_all([strategy_category, strategy_category1, strategy_category2, strategy_category3])
        session.commit()


def is_strategy_point_empty(engine) -> bool:
    with (Session(engine) as session):
        if len(session.exec(select(StrategyPoint)).all()) == 0:
            return True
        return False


def prefill_strategy_point(engine) -> None:
    with (Session(engine) as session):
        strategy_point = StrategyPoint(
            id=1,
            name="Projektleitung definieren",
            description="Benennung verantwortliche Person für Koordinierung, Fortschrittsüberwachung etc.",
            is_done=False,
            category_id=1
        )

        strategy_point1 = StrategyPoint(
            id=2,
            name="Ist-Analyse",
            description="Erfassung aktuelle Situation beziehungsweise Status-Quo aller Nachhaltigkeitsaktivitäten im Unternehmen",
            is_done=False,
            category_id=1
        )

        strategy_point2 = StrategyPoint(
            id=3,
            name="Stakeholder",
            description="Frühzeitige Identifizierung und Analyse beziehungsweise Einbindung von diversen Stakeholder-Interessen und -Erwartungen",
            is_done=False,
            category_id=1
        )

        strategy_point3 = StrategyPoint(
            id=4,
            name="Themenanalyse",
            description="Berücksichtigung unternehmensrelevanter Themen, wie branchenspezifische, gesellschaftliche und politische Entwicklungen",
            is_done=False,
            category_id=1
        )

        strategy_point4 = StrategyPoint(
            id=5,
            name="Wesentlichkeitsanalyse",
            description="Bestimmung der wesentlichen Nachhaltigkeitsthemen für das Unternehmen und deren Stakeholder",
            is_done=False,
            category_id=1
        )

        strategy_point5 = StrategyPoint(
            id=6,
            name="Vision und Mission",
            description="Formulierung einer Vision und Mission für das Unternehmen in Bezug auf Nachhaltigkeit",
            is_done=False,
            category_id=2
        )

        strategy_point6 = StrategyPoint(
            id=7,
            name="Handlungsfelder",
            description="Festlegung konkreter Themenschwerpunkte auf Basis der drei Säulen der Nachhaltigkeit (ESG = Environment, Social und Governance)",
            is_done=False,
            category_id=2
        )

        strategy_point7 = StrategyPoint(
            id=8,
            name="Ziele und Kennzahlen",
            description="Entwicklung von Zielen (z.B.: SMART, kurz-, mittel und langfristig) und Kennzahlen für die zuvor festgelegten Handlungsfelder",
            is_done=False,
            category_id=2
        )

        strategy_point8 = StrategyPoint(
            id=9,
            name="Konkrete Maßnahmen",
            description="Planung und Konzeption von konkreten Maßnahmen zur Erreichung der oben definierten Nachhaltigkeitsziele",
            is_done=False,
            category_id=2
        )

        strategy_point9 = StrategyPoint(
            id=11,
            name="Nachhaltigkeitsstrategie ausformulieren",
            description="Erarbeitete Visionen, Ziele und Maßnahmen zu einer klaren, verständlichen Strategie zusammenfassen, die als Leitfaden intern und extern dient",
            is_done=False,
            category_id=3
        )

        strategy_point10 = StrategyPoint(
            id=12,
            name="Einleitung",
            description="Definition Zielsetzung, Motivation, Unternehmensinteresse",
            is_done=False,
            category_id=3,
            parent_id=11
        )

        strategy_point11 = StrategyPoint(
            id=13,
            name="Fazit",
            description="Kurze Zusammenfassung sowie Bedeutung Strategie für Unternehmenszukunft, eventuell Anhang einfügen",
            is_done=False,
            category_id=3,
            parent_id=11
        )

        strategy_point12 = StrategyPoint(
            id=14,
            name="Verantwortlichkeiten, Organisation, Kommunikation",
            description="Zuweisung von Verantwortlichkeiten und Ressourcen, Einbindung der Mitarbeitenden, Transparente Kommunikation",
            is_done=False,
            category_id=3
        )

        strategy_point13 = StrategyPoint(
            id=15,
            name="Überprüfung und Anpassung",
            description="Kontinuierliche Überprüfung der erreichten Fortschritte und bei Bedarf Anpassung an neue Entwicklungen oder auch Ergänzungen",
            is_done=False,
            category_id=4
        )

        strategy_point14 = StrategyPoint(
            id=16,
            name="Verankerung",
            description="Wichtig ist, eine dauerhafte Integration der Nachhaltigkeit in das Unternehmen beispielsweise Unternehmenskultur, Steuerungssysteme etc.",
            is_done=False,
            category_id=4
        )

        strategy_point15 = StrategyPoint(
            id=17,
            name="Sensibilisierungen und Schulungen",
            description="Stärkung Bewusstsein, Wissen und gemeinsames Verständnis zur Förderung von nachhaltigem Handeln",
            is_done=False,
            category_id=4
        )

        session.add_all(
            [strategy_point, strategy_point1, strategy_point2, strategy_point3, strategy_point4, strategy_point5,
             strategy_point6, strategy_point7, strategy_point8, strategy_point9, strategy_point10, strategy_point11,
             strategy_point12, strategy_point13, strategy_point14, strategy_point15])
        session.commit()


if __name__ == '__main__':
    engine = create_engine(
        os.environ.get("DB_URL")
    )

    if is_company_profile_empty(engine):
        print("Filling Company Profile table")
        prefill_company_profile(engine)
    if is_threshold_empty(engine):
        print("Filling Threshold table")
        prefill_threshold(engine)
    if topics_not_empty(engine):
        print("Database not empty")
    if is_strategy_category_empty(engine):
        print("Filling Strategy Category table")
        prefill_strategy_category(engine)
    if is_strategy_point_empty(engine):
        print("Filling Strategy Point table")
        prefill_strategy_point(engine)
        sys.exit()
    add_topics(engine)
    # add_kpis()
