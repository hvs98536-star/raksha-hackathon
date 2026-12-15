"""
WhatsApp Bot Flow - mock webhook.

Blueprint Section 9 explicitly instructs: NCRP/telecom integrations should be
"simulated" and "clearly labeled as a pilot integration point for judges." The
same applies to the real Meta WhatsApp Business Cloud API, which requires a
verified business account this hackathon build doesn't have. This endpoint
exposes the exact conversational contract (Section 12: "forward message ->
bot replies with risk verdict + guided next steps within seconds") that a real
webhook handler would implement, so swapping in real Meta credentials later is
a drop-in change, not a redesign.
"""
import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app import models
from app.ai import scam_classifier, risk_engine

router = APIRouter(prefix="/api/whatsapp", tags=["whatsapp-bot (mock)"])


class WhatsAppMessageIn(BaseModel):
    from_number: str
    message_text: str
    language: str = "en"


@router.post("/webhook")
def whatsapp_webhook(payload: WhatsAppMessageIn, db: Session = Depends(get_db)):
    """Stateless webhook handler (Section 14). Session context in a real deployment
    is kept in Redis for multi-turn conversation; single-turn scoring shown here."""
    nlp_result = scam_classifier.score_transcript(payload.message_text)
    reputation = risk_engine.caller_reputation_score(db, None)  # WhatsApp forwards rarely include verified caller ID
    result = risk_engine.compute_final_score(nlp_result.probability, reputation)
    advisory = risk_engine.get_advisory(result.risk_band, payload.language)

    bot_reply = (
        f"🛡️ Raksha Shield Verdict: {result.risk_band.upper()} RISK "
        f"(score: {result.final_risk_score})\n\n{advisory}"
    )
    if nlp_result.matched_signals:
        bot_reply += "\n\nWhy: " + "; ".join(nlp_result.matched_signals)

    return {
        "reply_text": bot_reply,
        "risk_band": result.risk_band,
        "final_risk_score": result.final_risk_score,
        "matched_signals": nlp_result.matched_signals,
        "mode": "mock_meta_cloud_api_pilot_integration",
    }
