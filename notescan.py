from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user
from app.ai import note_cv

router = APIRouter(prefix="/api/notescan", tags=["note-scanner"])


@router.post("/scan", response_model=schemas.NoteScanOut)
async def scan_note(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    content = await file.read()
    result = note_cv.analyze_note_image(content)

    scan = models.NoteScan(
        user_id=current_user.user_id,
        denomination=result.denomination,
        authenticity_confidence=result.authenticity_confidence,
        verdict=result.verdict,
        failed_feature=result.failed_feature,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


@router.get("/history", response_model=List[schemas.NoteScanOut])
def scan_history(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return db.query(models.NoteScan).filter(models.NoteScan.user_id == current_user.user_id).all()
