import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import get_db
from ..core.timeutil import is_expired
from ..core.security import create_token, hash_password, validate_password_strength, verify_password
from ..models.db import Organization, OrganizationMember, User
from .deps import current_user
from .schemas import LoginIn, RegisterIn

router = APIRouter(prefix="/api/auth", tags=["auth"])
_DUMMY = hash_password("dummy-password-for-timing")


def _token(u: User) -> str:
    return create_token(str(u.id), get_settings().jwt_secret, extra={"tv": u.token_version})


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    problems = validate_password_strength(body.password)
    if problems:
        raise HTTPException(422, "Password needs: " + ", ".join(problems))
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "An account with this email already exists")
    u = User(email=email, password_hash=hash_password(body.password), full_name=body.full_name)
    db.add(u)
    db.flush()
    return {"access_token": _token(u), "token_type": "bearer"}


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    ok = verify_password(body.password, u.password_hash if u else _DUMMY)   # constant-ish time
    if not (u and ok and u.is_active):
        raise HTTPException(401, "Incorrect email or password")
    return {"access_token": _token(u), "token_type": "bearer"}


@router.post("/logout", status_code=204)
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.token_version += 1          # revokes all existing tokens for this user
    db.add(user)


@router.get("/me")
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(OrganizationMember, Organization).join(
        Organization, Organization.id == OrganizationMember.organization_id).where(
        OrganizationMember.user_id == user.id, Organization.deleted_at.is_(None))).all()
    return {"id": str(user.id), "email": user.email, "full_name": user.full_name,
            "organizations": [{"id": str(o.id), "name": o.name, "role": m.role, "currency": o.currency,
                               "country": o.country} for m, o in rows]}


@router.post("/password-reset/request")
def reset_request(body: dict, db: Session = Depends(get_db)):
    """Stores a hashed one-time token. Email delivery is NOT wired: see README 'Known limitations'."""
    u = db.scalar(select(User).where(User.email == str(body.get("email", "")).lower()))
    if u:
        raw = secrets.token_urlsafe(32)
        u.reset_token_hash = hashlib.sha256(raw.encode()).hexdigest()
        u.reset_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        # TODO(email): send `raw` to the user via the configured mail provider.
    return {"message": "If that account exists, a reset link has been sent."}


@router.post("/password-reset/confirm")
def reset_confirm(body: dict, db: Session = Depends(get_db)):
    h = hashlib.sha256(str(body.get("token", "")).encode()).hexdigest()
    u = db.scalar(select(User).where(User.reset_token_hash == h))
    pw = str(body.get("password", ""))
    if not u or is_expired(u.reset_expires_at):
        raise HTTPException(400, "Reset link is invalid or expired")
    problems = validate_password_strength(pw)
    if problems:
        raise HTTPException(422, "Password needs: " + ", ".join(problems))
    u.password_hash, u.reset_token_hash, u.reset_expires_at = hash_password(pw), None, None
    u.token_version += 1
    return {"message": "Password updated"}
