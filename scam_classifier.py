"""
Scam-script classification module.

Blueprint Section 8 specifies: "Fine-tuned small LLM (Llama 3.1 8B / Gemma 2) or a
DistilBERT classifier on scam-transcript dataset." A trained model isn't available
in this build environment, so per the user's explicit instruction we simulate
realistic inference while keeping the output contract identical to what a trained
classifier would return: a probability in [0, 1] plus the specific matched signals
(explainable, for legal admissibility - Section 17).

This is a transparent, rule-weighted heuristic over known "digital arrest" scam
patterns sourced conceptually from I4C/NCRP public advisories (Section 9 datasets).
Swapping this module for a real fine-tuned model later requires no API changes -
just replace `score_transcript()`'s internals.
"""
import re
from dataclasses import dataclass, field

# Signal weight table - each phrase family maps to a scam-script dimension.
# Weights sum to <=1.0 contribution per category to keep probabilities bounded.
SIGNAL_LIBRARY = {
    "authority_impersonation": {
        "weight": 0.22,
        "patterns": [
            r"\bcbi\b", r"\bed\b", r"\bcustoms\b", r"\bnarcotics\b", r"\brbi\b",
            r"police (officer|department)", r"income tax department",
            r"cyber ?crime (cell|branch)", r"\bfir\b", r"arrest warrant",
        ],
    },
    "isolation_instruction": {
        "weight": 0.22,
        "patterns": [
            r"do(n't| not) (hang up|disconnect|tell anyone|tell your family)",
            r"stay on (the )?(video|call)", r"don'?t (leave|move) (the )?(camera|frame)",
            r"this is confidential", r"do not inform (anyone|family|police)",
        ],
    },
    "urgency_pressure": {
        "weight": 0.18,
        "patterns": [
            r"immediately", r"right now", r"within (\d+ ?)?(minutes|hours)",
            r"last chance", r"before (it'?s )?too late", r"failure to comply",
        ],
    },
    "payment_demand": {
        "weight": 0.22,
        "patterns": [
            r"transfer (the )?(money|funds|amount)", r"pay (a )?(fine|fee|bail)",
            r"upi", r"bank (account|details)", r"verification (fee|deposit)",
            r"refundable (deposit|amount)",
        ],
    },
    "legal_threat": {
        "weight": 0.16,
        "patterns": [
            r"digital arrest", r"you (will|shall) be arrested",
            r"non[- ]bailable", r"money laundering", r"court (order|summons)",
            r"your (aadhaar|pan) (is|has been) (linked|misused)",
        ],
    },
}

READABLE_LABELS = {
    "authority_impersonation": "Impersonation of a law-enforcement/regulatory authority",
    "isolation_instruction": "Instruction to stay isolated / not tell anyone / not hang up",
    "urgency_pressure": "Artificial urgency / time-pressure language",
    "payment_demand": "Demand for money transfer, UPI payment, or bank details",
    "legal_threat": "Fake legal threat (arrest, court order, money laundering)",
}


@dataclass
class ScamClassifierResult:
    probability: float
    matched_signals: list = field(default_factory=list)


def score_transcript(text: str) -> ScamClassifierResult:
    text_lower = text.lower()
    total_score = 0.0
    matched = []

    for category, cfg in SIGNAL_LIBRARY.items():
        hit = any(re.search(p, text_lower) for p in cfg["patterns"])
        if hit:
            total_score += cfg["weight"]
            matched.append(READABLE_LABELS[category])

    # Small non-linear boost when 3+ independent categories co-occur - this is the
    # actual "digital arrest" fingerprint (single-category hits are usually noise).
    if len(matched) >= 3:
        total_score = min(1.0, total_score + 0.12)

    probability = max(0.0, min(1.0, round(total_score, 4)))
    return ScamClassifierResult(probability=probability, matched_signals=matched)
