import datetime as dt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.auth import hash_identifier, generate_otp, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/request-otp")
def request_otp(payload: schemas.OTPRequest, db: Session = Depends(get_db)):
    """Simulated OTP send. In production this calls an SMS gateway (Twilio/Exotel
    per Section 9). For the demo, the OTP is returned in the response so judges
    can log in without a real SMS provider - clearly a demo-only shortcut."""
    phone_hash = hash_identifier(payload.phone_number)
    user = db.query(models.User).filter(models.User.phone_hash == phone_hash).first()
    otp = generate_otp()
    expires = dt.datetime.utcnow() + dt.timedelta(minutes=5)

    if not user:
        user = models.User(phone_hash=phone_hash, role=payload.role, otp_code=otp, otp_expires_at=expires)
        db.add(user)
    else:
        user.otp_code = otp
        user.otp_expires_at = expires
    db.commit()

    return {"message": "OTP generated", "demo_otp": otp, "expires_in_seconds": 300}


@router.post("/verify-otp", response_model=schemas.TokenResponse)
def verify_otp(payload: schemas.OTPVerify, db: Session = Depends(get_db)):
    phone_hash = hash_identifier(payload.phone_number)
    user = db.query(models.User).filter(models.User.phone_hash == phone_hash).first()
    if not user or user.otp_code != payload.otp_code:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    if user.otp_expires_at and user.otp_expires_at < dt.datetime.utcnow():
        raise HTTPException(status_code=400, detail="OTP expired")

    user.otp_code = None
    user.otp_expires_at = None
    db.commit()

    token = create_access_token(user.user_id, user.role)
    return schemas.TokenResponse(access_token=token, role=user.role, user_id=user.user_id)


@router.post("/login", response_model=schemas.TokenResponse, include_in_schema=False)
def oauth2_compatible_login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2-password-flow-shaped alias (username=phone, password=otp) so the
    interactive /docs 'Authorize' button works out of the box for judges."""
    return verify_otp(schemas.OTPVerify(phone_number=form_data.username, otp_code=form_data.password), db)


@router.get("/me", response_model=schemas.UserOut)
def me(current_user: models.User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=schemas.UserOut)
def update_profile(payload: schemas.UserProfileUpdate, db: Session = Depends(get_db),
                    current_user: models.User = Depends(get_current_user)):
    if payload.display_name is not None:
        current_user.display_name = payload.display_name
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language
    if payload.family_shield_contact is not None:
        current_user.family_shield_contact_hash = hash_identifier(payload.family_shield_contact)
    db.commit()
    db.refresh(current_user)
    return current_user
