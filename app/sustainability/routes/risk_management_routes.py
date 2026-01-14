from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.database import get_session
from app.iros.models.iros import IRO, IROType
from app.ratings.models.rating import Rating
from app.sustainability.models.risk_management import RiskDetailView, RiskDetail
from app.topics.models.topics import Topic, FullTopic, SubTopic

router = APIRouter(prefix="/risk-details", tags=["risk-details"])


@router.get("/", response_model=List[RiskDetailView])
def get_risk_details(session: Session = Depends(get_session)):
    statement = (
        select(RiskDetail, Topic.name, Topic.code, IRO.text, Rating.financial_impact, Rating.financial_probability,
               SubTopic.name)
        .join(IRO, RiskDetail.iro_id == IRO.id)
        .join(FullTopic, IRO.fulltopic_id == FullTopic.id)
        .join(Topic, FullTopic.topic_id == Topic.id)
        .outerjoin(Rating, IRO.id == Rating.iro_id)
        .outerjoin(SubTopic, FullTopic.sub_topic_id == SubTopic.id)
        .where(IRO.type == IROType.Risiko)
        .where(RiskDetail.is_active == True)
        .order_by(RiskDetail.id))

    results = session.exec(statement).all()

    risk_details_view = []
    for essential_topic, topic_name, topic_code, iro_text, rating_impact, rating_probability, subtopic_name in results:
        risk_data = essential_topic.model_dump()
        risk_data['is_active'] = bool(essential_topic.is_active)
        risk_read = RiskDetailView.model_validate(risk_data)
        risk_read.topic_name = f"({topic_code}) {topic_name} - {subtopic_name}"
        risk_read.iro_text = iro_text
        risk_read.risk_impact = rating_impact
        risk_read.risk_probability = rating_probability
        risk_read.subtopic_name = subtopic_name
        risk_details_view.append(risk_read)

    return risk_details_view


@router.put("/{id}", response_model=RiskDetail)
def update_risk_detail(id: int, updated_risk: RiskDetail, session: Session = Depends(get_session)):
    db_risk = session.get(RiskDetail, id)
    if not db_risk:
        raise HTTPException(status_code=404, detail=f"Risk with ID: {id} not found")

    risk_data = updated_risk.model_dump(exclude_unset=True)

    for key, value in risk_data.items():
        setattr(db_risk, key, value)

    session.commit()
    session.refresh(db_risk)
    return db_risk
