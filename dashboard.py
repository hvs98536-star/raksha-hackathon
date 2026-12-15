import datetime as dt
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.auth import require_role

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=schemas.DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db), current_user: models.User = Depends(require_role("police", "admin"))):
    incidents = db.query(models.Incident).all()
    scores = {rs.incident_id: rs for rs in db.query(models.RiskScore).all()}

    high = medium = low = 0
    hotspot_counts: dict[str, dict] = defaultdict(lambda: {"district": "", "count": 0, "lat": None, "lng": None})
    trend_counts: dict[str, int] = defaultdict(int)

    for incident in incidents:
        rs = scores.get(incident.incident_id)
        band = rs.risk_band if rs else "low"
        if band == "high":
            high += 1
        elif band == "medium":
            medium += 1
        else:
            low += 1

        if incident.district:
            key = incident.district
            hotspot_counts[key]["district"] = key
            hotspot_counts[key]["count"] += 1
            hotspot_counts[key]["lat"] = incident.latitude
            hotspot_counts[key]["lng"] = incident.longitude

        day_key = incident.created_at.strftime("%Y-%m-%d")
        trend_counts[day_key] += 1

    total_reports = db.query(models.Complaint).count()
    note_scans = db.query(models.NoteScan).all()
    fake_notes = sum(1 for n in note_scans if n.verdict == "suspected_fake")

    trend = [{"date": k, "count": v} for k, v in sorted(trend_counts.items())]

    return schemas.DashboardStats(
        total_incidents=len(incidents),
        high_risk_count=high,
        medium_risk_count=medium,
        low_risk_count=low,
        total_reports_filed=total_reports,
        total_note_scans=len(note_scans),
        suspected_fake_notes=fake_notes,
        hotspots=list(hotspot_counts.values()),
        trend=trend,
    )


@router.get("/cases")
def list_cases(db: Session = Depends(get_db), current_user: models.User = Depends(require_role("police", "admin"))):
    incidents = db.query(models.Incident).order_by(models.Incident.created_at.desc()).limit(200).all()
    scores = {rs.incident_id: rs for rs in db.query(models.RiskScore).all()}
    out = []
    for incident in incidents:
        rs = scores.get(incident.incident_id)
        out.append({
            "incident_id": incident.incident_id,
            "channel": incident.channel,
            "district": incident.district,
            "status": incident.status,
            "risk_band": rs.risk_band if rs else "low",
            "final_risk_score": rs.final_risk_score if rs else 0.0,
            "created_at": incident.created_at.isoformat(),
        })
    return out
