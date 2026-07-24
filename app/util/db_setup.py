import os

import pandas as pd
from dotenv import load_dotenv, find_dotenv
from sqlmodel import create_engine, Session, select

from app.elearning.models.elearning import Question, Answer
from app.iros.models.iros import IRO
from app.matrix.models.matrix import Threshold
from app.preparation.models.preparation import CompanyProfile
from app.preparation.models.strategy import StrategyCategory, StrategyPoint
from app.ratings.models.rating import Rating
from app.sustainability.models.pdca import PDCA, PDCAPhase
from app.sustainability.models.pre_check import PreCheckQuestion, PreCheckSection, PreCheckAnswerOption
from app.sustainability.models.pyramid import Pyramid, PyramidSection
from app.sustainability.models.essential_topic import EssentialTopic
from app.topics.models.topics import Topic, SubTopic, SubSubTopic, FullTopic, TopicType
from app.util.data_helpers import refresh_essential_topics
from app.sustainability.models.smart_goals import SmartGoal

load_dotenv(find_dotenv())

G_SHEETS = ['G1']
S_SHEETS = ['S1', 'S2', 'S3', 'S4']
E_SHEETS = ['E1', 'E2', 'E3', 'E4', 'E5']


def topics_not_empty(engine) -> bool:
    with (Session(engine) as session):
        if len(session.exec(select(Topic)).all()) != 0:
            return True
        return False


def process_vsme_table(session: Session, data: pd.DataFrame, topic_type: TopicType):
    for index, row in data.iterrows():
        topic = Topic(code=row['ID'], name=row['Topic'])
        session.add(topic)
        session.commit()
        session.refresh(topic)

        full_topic = FullTopic(
            topic_id=topic.id,
            type=topic_type,
            status=1
        )

        session.add(full_topic)
        session.commit()


def add_vsme_topics(engine):
    with (Session(engine) as session):
        statement = select(FullTopic).where(
            FullTopic.type.in_([TopicType.VSME_BASE, TopicType.VSME_EXTRA])
        )
        existing_vsme = session.exec(statement).first()

        if existing_vsme:
            return

        base = pd.read_excel('./files/vsme_topics.xlsx', 'base')
        extra = pd.read_excel('./files/vsme_topics.xlsx', 'extra')

        process_vsme_table(session, base, TopicType.VSME_BASE)
        process_vsme_table(session, extra, TopicType.VSME_EXTRA)


def add_topics_if_necessary(engine):
    with (Session(engine) as session):
        esrs_full_topics = session.exec(
            select(FullTopic).where(FullTopic.type == TopicType.ESRS)
        ).all()
        
        esrs_with_sub_sub = [ft for ft in esrs_full_topics if ft.sub_sub_topic_id is not None]
        
        if esrs_full_topics and not esrs_with_sub_sub:
            print("ESRS topics already up to date. Skipping import.")
            return

        iros_to_delete = session.exec(
            select(IRO).join(FullTopic).where(FullTopic.type == TopicType.ESRS)
        ).all()
        for iro in iros_to_delete:
            session.delete(iro)
        session.commit()
        
        for full_topic in esrs_full_topics:
            session.delete(full_topic)
        session.commit()
        
        all_sub_sub_topic_ids = set(
            ft.sub_sub_topic_id for ft in session.exec(select(FullTopic)).all() 
            if ft.sub_sub_topic_id is not None
        )
        sub_sub_topics = session.exec(select(SubSubTopic)).all()
        for sst in sub_sub_topics:
            if sst.id not in all_sub_sub_topic_ids:
                session.delete(sst)
        session.commit()
        
        all_sub_topic_ids = set(
            ft.sub_topic_id for ft in session.exec(select(FullTopic)).all()
            if ft.sub_topic_id is not None
        )
        sub_topics = session.exec(select(SubTopic)).all()
        for st in sub_topics:
            if st.id not in all_sub_topic_ids:
                session.delete(st)
        session.commit()
        
        all_topic_ids = set(ft.topic_id for ft in session.exec(select(FullTopic)).all())
        topics = session.exec(select(Topic)).all()
        topic_ids_to_delete = [topic.id for topic in topics if topic.id not in all_topic_ids]

        if topic_ids_to_delete:
            essential_topics_to_delete = session.exec(
                select(EssentialTopic).where(EssentialTopic.topic_id.in_(topic_ids_to_delete))
            ).all()
            for essential_topic in essential_topics_to_delete:
                session.delete(essential_topic)
            session.commit()

        for topic in topics:
            if topic.id not in all_topic_ids:
                session.delete(topic)
        session.commit()
        
        esrs_data = pd.read_excel('./files/ESRSTopicsV2.xlsx', 'Tabelle2', na_filter=False)
        
        topic_cache = {}
        
        for index, row in esrs_data.iterrows():
            topic_id = row['ID']
            topic_name = row['Topic']
            sub_topics_str = row['Sub-topics']
            
            cache_key = (topic_id, topic_name)
            
            if cache_key not in topic_cache:
                existing_topic = session.exec(
                    select(Topic).where(
                        (Topic.code == topic_id) & 
                        (Topic.name == topic_name)
                    )
                ).first()
                
                if existing_topic:
                    topic_cache[cache_key] = existing_topic
                else:
                    new_topic = Topic(code=topic_id, name=topic_name)
                    session.add(new_topic)
                    session.commit()
                    session.refresh(new_topic)
                    topic_cache[cache_key] = new_topic
            
            topic = topic_cache[cache_key]
            
            sub_topic_names = [st.strip() for st in sub_topics_str.split(';')]
            
            for sub_topic_name in sub_topic_names:
                existing_sub_topic = session.exec(
                    select(SubTopic).where(
                        (SubTopic.topic_id == topic.id) & 
                        (SubTopic.name == sub_topic_name)
                    )
                ).first()
                
                if existing_sub_topic:
                    sub_topic = existing_sub_topic
                else:
                    sub_topic = SubTopic(topic_id=topic.id, name=sub_topic_name)
                    session.add(sub_topic)
                    session.commit()
                    session.refresh(sub_topic)
                
                full_topic = FullTopic(
                    topic_id=topic.id,
                    sub_topic_id=sub_topic.id,
                    type=TopicType.ESRS
                )
                session.add(full_topic)
                session.commit()

    print("Added ESRS topics")



def update_topic_names(engine):
    topic_name_updates = {
        "E-B3": "Energie und Treibhausgasemissionen",
        "E-C3": "Treibhausgasreduktionsziele und Klimatransition",
        "S-C7": "Menschenrechtsvorfälle",
        "G-C8": "Einnahmen aus bestimmten Aktivitäten",
    }

    with Session(engine) as session:
        topics = session.exec(select(Topic).where(Topic.code.in_(topic_name_updates.keys()))).all()
        updated = False

        for topic in topics:
            new_name = topic_name_updates.get(topic.code)
            if new_name and topic.name != new_name:
                topic.name = new_name
                session.add(topic)
                updated = True

        if updated:
            session.commit()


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


def move_ocean_water_discharge_topic(engine):
    with (Session(engine) as session):
        sub_sub_topic = session.exec(
            select(SubSubTopic).where(SubSubTopic.name == "Ableitung von Wasser in die Ozeane")
        ).first()

        if not sub_sub_topic:
            return

        target_sub_topic = session.exec(
            select(SubTopic).where(SubTopic.name == "Meeresressourcen")
        ).first()

        if not target_sub_topic:
            return

        if sub_sub_topic.sub_topic_id == target_sub_topic.id:
            return

        sub_sub_topic.sub_topic_id = target_sub_topic.id
        session.add(sub_sub_topic)

        full_topics = session.exec(
            select(FullTopic).where(FullTopic.sub_sub_topic_id == sub_sub_topic.id)
        ).all()

        for full_topic in full_topics:
            full_topic.sub_topic_id = target_sub_topic.id
            session.add(full_topic)

        session.commit()


def update_essential_topics(engine):
    with (Session(engine) as session):
        refresh_essential_topics(session)
        print("Refreshed essential topics")


def is_smart_goal_empty(engine) -> bool:
    with (Session(engine) as session):
        if len(session.exec(select(SmartGoal)).all()) == 0:
            return True
        return False


def prefill_smart_goal(engine) -> None:
    with (Session(engine) as session):
        new_goal = SmartGoal()
        session.add(new_goal)
        session.commit()


def fill_e_learn_quiz(engine):
    data = [
        {
            "question": "Welche drei Dimensionen werden typischerweise in einer doppelten Wesentlichkeitsanalyse berücksichtigt?",
            "answers": [
                {"text": "Umwelt, Soziales und Governance (ESG)", "is_correct": True},
                {"text": "Strategie, Struktur und Kultur", "is_correct": False},
                {"text": "Ökonomie, Ökologie und Effizienz", "is_correct": False},
                {"text": "Input, Output und Outcome", "is_correct": False},
            ],
        },
        {
            "question": "Was sind IROs im Kontext der doppelten Wesentlichkeitsanalyse?",
            "answers": [
                {"text": "Impacts, Risks and Opportunities (Auswirkungen, Risiken und Chancen)", "is_correct": True},
                {"text": "Ironman", "is_correct": False},
                {"text": "Impact Reporting Optimierung", "is_correct": False},
                {"text": "Ironie", "is_correct": False},
            ],
        },
        {
            "question": "Welche Kriterien zur Formulierung von IROs gibt es?",
            "answers": [
                {"text": "Alphabetische Reihenfolge, Zeilenanzahl und Schriftart", "is_correct": False},
                {"text": "Gewinnmaximierung, Kundenzufriedenheit und Marktanteil", "is_correct": False},
                {"text": "Wortanzahl, grammatikalische Korrektheit und Reimschema", "is_correct": False},
                {"text": "Eindeutigkeit, Differenzierung, Nachvollziehbarkeit und Bewertbarkeit", "is_correct": True},
            ],
        },
        {
            "question": "Aus welchen zwei Perspektiven setzt sich die doppelte Wesentlichkeitsanalyse zusammen?",
            "answers": [
                {"text": "Brutto- und Nettoperspektive", "is_correct": False},
                {"text": "Inside-Out und Outside-In", "is_correct": True},
                {"text": "Anbieter- und Nachfragesicht", "is_correct": False},
                {"text": "Oben und unten", "is_correct": False},
            ],
        },
        {
            "question": "Welche Perspektive betrachtet die Auswirkungswesentlichkeit?",
            "answers": [
                {"text": "Backstage-Perspektive", "is_correct": False},
                {"text": "Top-Down Perspektive", "is_correct": False},
                {"text": "360-Grad Perspektive", "is_correct": False},
                {"text": "Die Auswirkungen der Unternehmenstätigkeit auf Umwelt und Gesellschaft", "is_correct": True},
            ],
        },
    ]

    with (Session(engine) as session):
        questions = session.exec(select(Question)).all()
        if not questions:

            for entry in data:
                question = Question(text=entry["question"])
                session.add(question)
                session.flush()

                for a in entry["answers"]:
                    answer = Answer(question_id=question.id, text=a["text"], is_correct=a["is_correct"])
                    session.add(answer)

            session.commit()
            print("Filled e-learn quiz")


def fill_pdca(engine):
    with Session(engine) as session:
        existing_phases = {pdca.sector for pdca in session.exec(select(PDCA)).all()}
        missing_phases = [phase for phase in PDCAPhase if phase not in existing_phases]
        if missing_phases:
            for sector in missing_phases:
                session.add(PDCA(sector=sector, text=None))
            session.commit()
            print("Filled PDCA entries")


def fill_pyramid(engine):
    with Session(engine) as session:
        existing_sections = {pyramid.section for pyramid in session.exec(select(Pyramid)).all()}
        missing_sections = [section for section in PyramidSection if section not in existing_sections]
        if missing_sections:
            for section in missing_sections:
                session.add(Pyramid(section=section, text=None))
            session.commit()
            print("Filled Pyramid entries")


def fill_pre_check(engine):
    questions = [
        PreCheckQuestion(
            section=PreCheckSection.GENERAL,
            answer=PreCheckAnswerOption.EMPTY,
            title="B1: Grundlagen der Erstellung",
            question="Hat Ihr Unternehmen allgemeine Informationen zur Erstellung des VS-Berichts erfasst?",
            helpText="Offenlegung von Informationen zur Erstellung (Basismodul, Basismodul und umfassendes Modul, Angabe unterlassene Offenlegung, individuelle oder konsolidierte Basis (mit Tochterunternehmen und Anschrift), Rechtsform, NACE-Code, Umfang der Bilanz, Umsatz, Anzahl der Beschäftigten, Land der Haupttätigkeit und Standorte, Nachhaltigkeitszertifizierung, Nachhaltigkeitssiegel)."
        ),
        PreCheckQuestion(
            section=PreCheckSection.GENERAL,
            answer=PreCheckAnswerOption.EMPTY,
            title="B2: Praktiken, Politiken und zukünftige Initiativen für den Übergang zu einer nachhaltigeren Wirtschaft",
            question="Hat Ihr Unternehmen nachhaltigkeitsbezogene Aktivitäten erfasst?",
            helpText="Angabe, ob und welche spezifischen Praktiken, Strategien oder künftige Initiativen für den Übergang zu einer nachhaltigeren Wirtschaft es gibt."
        ),
        PreCheckQuestion(
            section=PreCheckSection.ENVIRONMENT,
            answer=PreCheckAnswerOption.EMPTY,
            title="B3: Energie- und Treibhausgasemissionen",
            question="Hat Ihr Unternehmen den Gesamtenergieverbrauch und direkte sowie indirekte Treibhausgasemissionen erfasst?",
            helpText="Angabe Gesamtenergieverbrauch (erneuerbare Energien, nicht erneuerbare, insgesamt, sowie Elektrizität, Kraftstoffe und insgesamt) in MWh, geschätzte direkte und indirekte Treibhausgasemissionen."
        ),
        PreCheckQuestion(
            section=PreCheckSection.ENVIRONMENT,
            answer=PreCheckAnswerOption.EMPTY,
            title="B4: Verschmutzung von Luft, Wasser und Boden",
            question="Hat Ihr Unternehmen Schadstoffmengen, die es bei seinen eigenen Tätigkeiten in Luft, Wasser und Boden emittiert erfasst?",
            helpText="Erfassung der Schadstoffmengen, die es bei seinen eigenen Tätigkeiten in Luft, Wasser und Boden emittiert."
        ),
        PreCheckQuestion(
            section=PreCheckSection.ENVIRONMENT,
            answer=PreCheckAnswerOption.EMPTY,
            title="B5: Biologische Vielfalt",
            question="Hat Ihr Unternehmen Kennzahlen zu Flächenverbrauch- und Nutzung erfasst?",
            helpText="Anzahl und Fläche von Grundstücken in biodiversitätsempfindlichen Gebieten, Metriken zur Flächennutzung (gesamte Flächennutzung in Hektar, gesamte versiegelte Fläche, gesamte naturnahe Fläche vor Ort sowie außerhalb des Geländes)."
        ),
        PreCheckQuestion(
            section=PreCheckSection.ENVIRONMENT,
            answer=PreCheckAnswerOption.EMPTY,
            title="B6: Wasser",
            question="Hat Ihr Unternehmen Kennzahlen zum Wasserverbrauch erfasst?",
            helpText="Angabe der gesamten Wasserentnahme zusätzlich an Standorten mit hohem Wasserstress, Differenz Wasserentnahme und Wasserabgabe aus Produktionsprozessen."
        ),
        PreCheckQuestion(
            section=PreCheckSection.ENVIRONMENT,
            answer=PreCheckAnswerOption.EMPTY,
            title="B7: Ressourcennutzung, Kreislaufwirtschaft und Abfallmanagement",
            question="Hat Ihr Unternehmen Kennzahlen zum gesamten jährlichen Abfallaufkommen und jährlichen Materialflüssen erfasst?",
            helpText="Angabe, ob und wie Grundsätze der Kreislaufwirtschaft berücksichtigt werden, dass gesamte jährliche Abfallaufkommen nach Abfallarten, die gesamte jährliche Abfallmenge bezogen auf Zuführung Recycling und Wiederverwendung und jährlicher Massenstrom der verwendeten Materialien."
        ),
        PreCheckQuestion(
            section=PreCheckSection.SOCIAL,
            answer=PreCheckAnswerOption.EMPTY,
            title="B8: Arbeitskräfte – Allgemeine Merkmale",
            question="Hat Ihr Unternehmen Kennzahlen zu allgemeinen Merkmalen seiner Arbeitskräfte erfasst?",
            helpText="Zahl der Beschäftigten in Kopfzahlen oder Vollzeitäquivalenten (Art des Arbeitsvertrags, Geschlecht, Land des Arbeitsvertrags, Fluktuationsrate bei mehr als 50 Beschäftigten)."
        ),
        PreCheckQuestion(
            section=PreCheckSection.SOCIAL,
            answer=PreCheckAnswerOption.EMPTY,
            title="B9: Arbeitskräfte – Gesundheit und Sicherheit",
            question="Hat Ihr Unternehmen Kennzahlen zu Gesundheitsschutz und Sicherheit erfasst?",
            helpText="Anzahl und Rate der meldepflichtigen Arbeitsunfälle und die Anzahl der Todesfälle infolge von arbeitsbedingten Verletzungen und arbeitsbedingten Erkrankungen."
        ),
        PreCheckQuestion(
            section=PreCheckSection.SOCIAL,
            answer=PreCheckAnswerOption.EMPTY,
            title="B10: Arbeitskräfte – Entlohnung, Tarifverhandlungen und Ausbildung",
            question="Hat Ihr Unternehmen Kennzahlen zu Arbeitsbedingungen und Gleichbehandlung sowie Chancengleichheit im eigenen Betrieb erfasst?",
            helpText="Angaben zu Beschäftigungsentgelt unter Berücksichtigung des Mindestlohns, prozentuales Lohngefälle zwischen weiblichen und männlichen Beschäftigten, Prozentsatz der Beschäftigten, die unter Tarifverträge fallen und die durchschnittliche Zahl der jährlichen Weiterbildungsstunden pro Arbeitnehmende – aufgeschlüsselt nach Geschlecht."
        ),
        PreCheckQuestion(
            section=PreCheckSection.GOVERNANCE,
            answer=PreCheckAnswerOption.EMPTY,
            title="B11: Verurteilungen und Geldstrafen wegen Korruption und Bestechung",
            question="Hat Ihr Unternehmen Kennzahlen zu Verurteilungen und Geldstrafen wegen Korruption und Bestechung erfasst?",
            helpText="Anzahl von Verurteilungen und Gesamtbetrag der Geldstrafen für Verstöße gegen die Gesetze zur Korruptions- und Bestechungsbekämpfung."
        ),
    ]

    with Session(engine) as session:
        existing = session.exec(select(PreCheckQuestion)).first()
        if not existing:
            session.add_all(questions)
            session.commit()
            print("Filled PreCheck entries")


def update_pre_check_questions(engine) -> None:
    with Session(engine) as session:
        question = session.exec(
            select(PreCheckQuestion).where(
                PreCheckQuestion.title == "B1: Grundlagen der Erstellung"
            )
        ).first()

        if not question:
            return

        new_question = "Hat Ihr Unternehmen allgemeine Informationen zur Erstellung des VS-Berichts erfasst?"
        if question.question != new_question:
            question.question = new_question
            session.add(question)
            session.commit()


if __name__ == '__main__':
    engine = create_engine(
        os.environ.get("DB_URL")
    )

    if not topics_not_empty(engine):
        print("Filling Topics table")
        add_vsme_topics(engine)
    add_topics_if_necessary(engine)
    update_topic_names(engine)
    if is_company_profile_empty(engine):
        print("Filling Company Profile table")
        prefill_company_profile(engine)
    if is_threshold_empty(engine):
        print("Filling Threshold table")
        prefill_threshold(engine)
    if is_strategy_category_empty(engine):
        print("Filling Strategy Category table")
        prefill_strategy_category(engine)
    if is_strategy_point_empty(engine):
        print("Filling Strategy Point table")
        prefill_strategy_point(engine)
    if is_smart_goal_empty(engine):
        print("Filling Smart Goals table")
        prefill_smart_goal(engine)
    move_ocean_water_discharge_topic(engine)
    fill_e_learn_quiz(engine)
    fill_pdca(engine)
    fill_pyramid(engine)
    fill_pre_check(engine)
    update_pre_check_questions(engine)
