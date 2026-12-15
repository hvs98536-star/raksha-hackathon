"""
Risk Scoring Engine - explainable ensemble.

Blueprint Section 8: "Gradient-boosted trees (XGBoost) combining NLP score +
caller reputation + transaction context... Explainable - important for judges
and legal admissibility."

For the hackathon build we implement the same weighted-ensemble contract a
GBT model would expose (feature -> contribution -> final score + band) using
transparent fixed weights tuned to the conservative 3-tier policy the
blueprint mandates in Section 18 ("tune for medium-risk = guided verification
instead of binary alarm"). This can be swapped for a trained XGBoost model
without changing the function signature.
"""
from dataclasses import dataclass
from sqlalchemy.orm import Session
from app import models
from app.config import settings

# Ensemble weights (sum to 1.0)
W_NLP = 0.65
W_CALLER_REPUTATION = 0.35


@dataclass
class RiskResult:
    nlp_scam_probability: float
    caller_reputation_score: float
    final_risk_score: float
    risk_band: str


def caller_reputation_score(db: Session, caller_number_hash: str | None) -> float:
    """Looks up whether this caller identifier already exists in the fraud graph
    (Section 8: 'caller reputation + past reports'). More prior reports -> higher
    reputation-risk score, capped at 1.0."""
    if not caller_number_hash:
        return 0.15  # unknown caller baseline risk
    entity = (
        db.query(models.FraudEntity)
        .filter(models.FraudEntity.value_hash == caller_number_hash)
        .first()
    )
    if not entity:
        return 0.15
    # Diminishing-returns curve: 1 report -> ~0.35, 5 reports -> ~0.75, 10+ -> ~0.9
    return round(min(0.95, 0.2 + 0.55 * (1 - 0.8 ** entity.report_count)), 4)


def compute_final_score(nlp_probability: float, reputation_score: float) -> RiskResult:
    final = round((W_NLP * nlp_probability) + (W_CALLER_REPUTATION * reputation_score), 4)
    if final >= settings.RISK_HIGH_THRESHOLD:
        band = "high"
    elif final >= settings.RISK_MEDIUM_THRESHOLD:
        band = "medium"
    else:
        band = "low"
    return RiskResult(
        nlp_scam_probability=nlp_probability,
        caller_reputation_score=reputation_score,
        final_risk_score=final,
        risk_band=band,
    )


ADVISORY_TEMPLATES = {
    "high": {
        "en": "HIGH RISK: This matches known 'digital arrest' scam patterns. Real officers never demand payment over a video call. Hang up now and verify independently.",
        "hi": "उच्च जोखिम: यह ज्ञात 'डिजिटल अरेस्ट' धोखाधड़ी के पैटर्न से मेल खाता है। असली अधिकारी कभी वीडियो कॉल पर भुगतान नहीं मांगते। अभी कॉल काटें और स्वतंत्र रूप से सत्यापित करें।",
        "ta": "அதிக ஆபத்து: இது அறியப்பட்ட 'டிஜிட்டல் கைது' மோசடி முறையுடன் ஒத்துப்போகிறது. உண்மையான அதிகாரிகள் வீடியோ அழைப்பில் பணம் கேட்க மாட்டார்கள். உடனடியாக அழைப்பைத் துண்டியுங்கள்.",
    },
    "medium": {
        "en": "MEDIUM RISK: Some suspicious patterns detected. Do not share OTPs or transfer money. Independently call back the department on their official published number.",
        "hi": "मध्यम जोखिम: कुछ संदिग्ध पैटर्न मिले हैं। OTP साझा न करें या पैसे ट्रांसफर न करें। विभाग को उनके आधिकारिक नंबर पर स्वतंत्र रूप से वापस कॉल करें।",
        "ta": "நடுத்தர ஆபத்து: சில சந்தேகத்திற்குரிய முறைகள் கண்டறியப்பட்டுள்ளன। OTP பகிர வேண்டாம் அல்லது பணம் அனுப்ப வேண்டாம்.",
    },
    "low": {
        "en": "LOW RISK: No strong scam indicators detected in this call. Stay cautious with any request for payment or personal details.",
        "hi": "कम जोखिम: इस कॉल में कोई मजबूत धोखाधड़ी संकेत नहीं मिला। भुगतान या व्यक्तिगत विवरण के किसी भी अनुरोध से सावधान रहें।",
        "ta": "குறைந்த ஆபத்து: இந்த அழைப்பில் வலுவான மோசடி அறிகுறிகள் எதுவும் இல்லை. எச்சரிக்கையாக இருங்கள்.",
    },
}


def get_advisory(risk_band: str, language: str = "en") -> str:
    lang_set = ADVISORY_TEMPLATES.get(risk_band, ADVISORY_TEMPLATES["low"])
    return lang_set.get(language, lang_set["en"])
