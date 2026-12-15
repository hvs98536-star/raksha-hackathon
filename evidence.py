import hashlib
import os
import datetime as dt
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user
from app.config import settings

router = APIRouter(prefix="/api/evidence", tags=["evidence"])

os.makedirs(settings.EVIDENCE_DIR, exist_ok=True)


@router.post("/upload", response_model=schemas.EvidenceOut)
async def upload_evidence(
    incident_id: str = Form(...),
    evidence_type: str = Form(...),  # audio | screenshot | transcript
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    incident = db.query(models.Incident).filter(models.Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.user_id != current_user.user_id and current_user.role not in ("police", "admin"):
        raise HTTPException(status_code=403, detail="Not authorized")

    content = await file.read()
    hash_signature = hashlib.sha256(content).hexdigest()  # tamper-evident hash chain (Section 17)

    timestamp = dt.datetime.utcnow().strftime("%Y%m%d%H%M%S")
    safe_name = f"{incident_id}_{timestamp}_{file.filename}"
    storage_path = os.path.join(settings.EVIDENCE_DIR, safe_name)
    with open(storage_path, "wb") as f:
        f.write(content)

    evidence = models.Evidence(
        incident_id=incident_id,
        type=evidence_type,
        storage_url=storage_path,
        hash_signature=hash_signature,
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence


@router.get("/{incident_id}", response_model=list[schemas.EvidenceOut])
def list_evidence(incident_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    incident = db.query(models.Incident).filter(models.Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.user_id != current_user.user_id and current_user.role not in ("police", "admin"):
        raise HTTPException(status_code=403, detail="Not authorized")
    return db.query(models.Evidence).filter(models.Evidence.incident_id == incident_id).all()
