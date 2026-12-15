import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, hash_identifier
from app.ai import scam_classifier, risk_engine

router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _to_incident_out(incident: models.Incident) -> schemas.IncidentOut:
    risk_out = None
    if incident.risk_score:
        rs = incident.risk_score
        risk_out = schemas.RiskScoreOut(
            nlp_scam_probability=rs.nlp_scam_probability,
            caller_reputation_score=rs.caller_reputation_score,
            final_risk_score=rs.final_risk_score,
            risk_band=rs.risk_band,
            matched_signals=json.loads(rs.matched_signals or "[]"),
            advisory_message=risk_engine.get_advisory(rs.risk_band, incident.user.preferred_language),
        )
    return schemas.IncidentOut(
        incident_id=incident.incident_id,
        channel=incident.channel,
        status=incident.status,
        district=incident.district,
        created_at=incident.created_at,
        risk=risk_out,
    )


@router.post("/score", response_model=schemas.IncidentOut)
def score_transcript_chunk(
    payload: schemas.TranscriptChunk,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Core live-call sequence from Section 7's sequence diagram:
    transcript chunk -> NLP scam-script probability -> risk engine ->
    (if high) push alert + notify Family Shield contact."""

    if payload.incident_id:
        incident = db.query(models.Incident).filter(
            models.Incident.incident_id == payload.incident_id,
            models.Incident.user_id == current_user.user_id,
        ).first()
        if not incident:
            raise HTTPException(status_code=404, detail="Incident not found")
        incident.transcript_ref = (incident.transcript_ref or "") + "\n" + payload.text
    else:
        incident = models.Incident(
            user_id=current_user.user_id,
            channel=payload.channel,
            transcript_ref=payload.text,
            district=payload.district,
            latitude=payload.latitude,
            longitude=payload.longitude,
        )
        db.add(incident)
        db.flush()

    # Caller reputation lookup / registration in the fraud graph
    caller_hash = hash_identifier(payload.caller_number) if payload.caller_number else None
    if caller_hash:
        entity = db.query(models.FraudEntity).filter(models.FraudEntity.value_hash == caller_hash).first()
        if not entity:
            entity = models.FraudEntity(entity_type="phone", value_hash=caller_hash, report_count=0)
            db.add(entity)
            db.flush()

    reputation = risk_engine.caller_reputation_score(db, caller_hash)
    nlp_result = scam_classifier.score_transcript(incident.transcript_ref)
    result = risk_engine.compute_final_score(nlp_result.probability, reputation)

    existing_score = db.query(models.RiskScore).filter(models.RiskScore.incident_id == incident.incident_id).first()
    if existing_score:
        existing_score.nlp_scam_probability = result.nlp_scam_probability
        existing_score.caller_reputation_score = result.caller_reputation_score
        existing_score.final_risk_score = result.final_risk_score
        existing_score.risk_band = result.risk_band
        existing_score.matched_signals = json.dumps(nlp_result.matched_signals)
    else:
        db.add(models.RiskScore(
            incident_id=incident.incident_id,
            nlp_scam_probability=result.nlp_scam_probability,
            caller_reputation_score=result.caller_reputation_score,
            final_risk_score=result.final_risk_score,
            risk_band=result.risk_band,
            matched_signals=json.dumps(nlp_result.matched_signals),
        ))

    # High risk -> bump this caller's report count in the fraud graph (Section 8)
    if result.risk_band == "high" and caller_hash:
        entity = db.query(models.FraudEntity).filter(models.FraudEntity.value_hash == caller_hash).first()
        entity.report_count += 1
        incident.status = "flagged"

    db.commit()
    db.refresh(incident)
    return _to_incident_out(incident)


@router.get("", response_model=List[schemas.IncidentOut])
def list_my_incidents(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    incidents = db.query(models.Incident).filter(models.Incident.user_id == current_user.user_id).all()
    return [_to_incident_out(i) for i in incidents]


@router.get("/{incident_id}", response_model=schemas.IncidentOut)
def get_incident(incident_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    incident = db.query(models.Incident).filter(models.Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.user_id != current_user.user_id and current_user.role not in ("police", "admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    return _to_incident_out(incident)


@router.put("/{incident_id}/status", response_model=schemas.IncidentOut)
def update_status(incident_id: str, payload: schemas.IncidentStatusUpdate, db: Session = Depends(get_db),
                   current_user: models.User = Depends(get_current_user)):
    incident = db.query(models.Incident).filter(models.Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.user_id != current_user.user_id and current_user.role not in ("police", "admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    incident.status = payload.status
    db.commit()
    db.refresh(incident)
    return _to_incident_out(incident)
