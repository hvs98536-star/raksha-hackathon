"""
Counterfeit note detection module.

Blueprint Section 8: "CNN (ResNet/EfficientNet fine-tuned) on note micro-features...
train on public FICN/RBI feature datasets + synthetic augmentation." Section 18
explicitly treats this as a stretch module and says "a smaller pretrained model...
can still produce a credible live demo."

We keep the exact API contract a real fine-tuned CNN would expose (confidence
score + specific failed security feature) and derive a deterministic-but-varied
verdict from real image statistics (sharpness/contrast/color-channel balance via
Pillow) so the demo behaves consistently for a given photo instead of being pure
random noise. Swap `analyze_note_image()` internals for a real model later.
"""
import hashlib
from dataclasses import dataclass
from PIL import Image, ImageStat
import io

SECURITY_FEATURES = [
    "microprint clarity",
    "security thread continuity",
    "latent image alignment",
    "color-shift ink registration",
    "watermark visibility",
    "serial number font consistency",
]

DENOMINATIONS = ["10", "20", "50", "100", "200", "500", "2000"]


@dataclass
class NoteScanResult:
    denomination: str
    authenticity_confidence: float
    verdict: str
    failed_feature: str | None


def analyze_note_image(image_bytes: bytes) -> NoteScanResult:
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        stat = ImageStat.Stat(img)
        # Sharper, higher-contrast, well-lit images score as more likely genuine -
        # a rough proxy for "clean enough capture to trust the microprint check."
        mean_brightness = sum(stat.mean) / 3
        contrast = sum(stat.stddev) / 3
        sharpness_proxy = min(1.0, contrast / 80.0)
        lighting_proxy = 1.0 - abs(mean_brightness - 128) / 128.0
        base_quality = max(0.0, min(1.0, 0.55 * sharpness_proxy + 0.45 * lighting_proxy))
    except Exception:
        base_quality = 0.4  # unreadable/corrupt image -> low-confidence fallback

    # Deterministic per-image "model seed" so repeated scans of the same photo
    # give a stable verdict (useful for demo reproducibility), derived from bytes.
    digest = hashlib.sha256(image_bytes).hexdigest()
    seed_val = int(digest[:8], 16) / 0xFFFFFFFF  # 0..1

    confidence = round(max(0.05, min(0.99, 0.35 * seed_val + 0.65 * base_quality)), 4)
    denomination = DENOMINATIONS[int(digest[8:10], 16) % len(DENOMINATIONS)]

    if confidence >= 0.75:
        verdict = "genuine"
        failed_feature = None
    else:
        verdict = "suspected_fake"
        failed_feature = SECURITY_FEATURES[int(digest[10:12], 16) % len(SECURITY_FEATURES)]

    return NoteScanResult(
        denomination=denomination,
        authenticity_confidence=confidence,
        verdict=verdict,
        failed_feature=failed_feature,
    )
