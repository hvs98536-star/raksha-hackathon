import os
import random
import json
import datetime as dt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user
from app.config import settings

router = APIRouter(prefix="/api/complaints", tags=["complaints"])

COMPLAINTS_DIR = os.path.join(settings.EVIDENCE_DIR, "complaints")
os.makedirs(COMPLAINTS_DIR, exist_ok=True)


def _generate_reference_number() -> str:
    return f"NCRP-PILOT-{dt.datetime.utcnow().strftime('%Y%m%d')}-{random.randint(10000, 99999)}"


def _render_pdf(incident: models.Incident, reference_number: str) -> str:
    """One-tap, evidence-attached complaint PDF (Section 12: Report Generator Screen)."""
    path = os.path.join(COMPLAINTS_DIR, f"{reference_number}.pdf")
    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4
    y = height - 25 * mm

    def line(text, size=11, gap=7 * mm, bold=False):
        nonlocal y
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(20 * mm, y, text)
        y -= gap

    line("NCRP-Style Cyber Fraud Complaint (Pilot Integration Demo)", 14, bold=True)
    line("Raksha Shield - Auto-Generated Complaint Packet", 10)
    line("-" * 90, 10)
    line(f"Reference Number: {reference_number}", bold=True)
    line(f"Incident ID: {incident.incident_id}")
    line(f"Channel: {incident.channel}")
    line(f"District: {incident.district or 'Not provided'}")
    line(f"Filed At: {dt.datetime.utcnow().isoformat()} UTC")
    line("-" * 90, 10)

    rs = incident.risk_score
    if rs:
        line("Risk Assessment", 12, bold=True)
        line(f"Final Risk Score: {rs.final_risk_score} ({rs.risk_band.upper()})")
        line(f"NLP Scam-Script Probability: {rs.nlp_scam_probability}")
        line(f"Caller Reputation Risk: {rs.caller_reputation_score}")
        signals = json.loads(rs.matched_signals or "[]")
        line("Matched Scam Signals:", bold=True)
        for s in signals:
            line(f"  - {s}", 10, gap=6 * mm)

    line("-" * 90, 10)
    line("Transcript Excerpt", 12, bold=True)
    transcript = (incident.transcript_ref or "")[:1500]
    for chunk_start in range(0, len(transcript), 95):
        line(transcript[chunk_start:chunk_start + 95], 9, gap=5 * mm)
        if y < 30 * mm:
            c.showPage()
            y = height - 25 * mm

    line("-" * 90, 10)
    line(f"Attached Evidence Items: {len(incident.evidence)}", bold=True)
    for ev in incident.evidence:
        line(f"  - [{ev.type}] hash: {ev.hash_signature[:16]}...", 9, gap=5 * mm)

    c.showPage()
    c.save()
    return path


@router.post("/{incident_id}/generate", response_model=schemas.ComplaintOut)
def generate_complaint(incident_id: str, db: Session = Depends(get_db),
                        current_user: models.User = Depends(get_current_user)):
    incident = db.query(models.Incident).filter(models.Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.user_id != current_user.user_id and current_user.role not in ("police", "admin"):
        raise HTTPException(status_code=403, detail="Not authorized")

    existing = db.query(models.Complaint).filter(models.Complaint.incident_id == incident_id).first()
    if existing:
        return existing

    reference_number = _generate_reference_number()
    pdf_path = _render_pdf(incident, reference_number)

    complaint = models.Complaint(
        incident_id=incident_id,
        reference_number=reference_number,
        pdf_path=pdf_path,
        ncrp_mock_status="submitted_pilot_mode" if settings.MOCK_NCRP_MODE else "submitted",
    )
    db.add(complaint)
    incident.status = "reported"
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("/{incident_id}", response_model=schemas.ComplaintOut)
def get_complaint(incident_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    complaint = db.query(models.Complaint).filter(models.Complaint.incident_id == incident_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="No complaint generated yet for this incident")
    return complaint
