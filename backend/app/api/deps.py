"""Auth + tenant isolation. Every org route resolves the caller's membership; org id comes from
the membership row, never from client-supplied body data."""
import uuid
from dataclasses import dataclass

import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.db import get_db
from ..core.security import decode_token
from ..models.db import OrganizationMember, User

PERMISSIONS = {
    "view": {"owner", "admin", "finance_manager", "accountant", "viewer"},
    "upload": {"owner", "admin", "finance_manager", "accountant"},
    "edit": {"owner", "admin", "finance_manager", "accountant"},
    "approve": {"owner", "admin", "finance_manager"},
    "export": {"owner", "admin", "finance_manager", "accountant"},
    "delete": {"owner", "admin"},
    "manage_team": {"owner", "admin"},
    "manage_org": {"owner", "admin"},
}


def current_user(authorization: str = Header(default=""), db: Session = Depends(get_db)) -> User:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Not authenticated")
    try:
        claims = decode_token(authorization[7:], get_settings().jwt_secret)
        user = db.get(User, uuid.UUID(claims["sub"]))
    except (jwt.PyJWTError, ValueError, KeyError):
        raise HTTPException(401, "Invalid or expired token")
    if not user or not user.is_active or claims.get("tv") != user.token_version:
        raise HTTPException(401, "Invalid or expired token")
    return user


@dataclass
class Ctx:
    user: User
    org_id: uuid.UUID
    role: str
    db: Session


def require(permission: str):
    def dep(x_organization_id: str = Header(default=""), user: User = Depends(current_user),
            db: Session = Depends(get_db)) -> Ctx:
        try:
            org_id = uuid.UUID(x_organization_id)
        except ValueError:
            raise HTTPException(400, "X-Organization-Id header required")
        m = db.scalar(select(OrganizationMember).where(OrganizationMember.user_id == user.id,
                                                       OrganizationMember.organization_id == org_id))
        if m is None:  # 404, not 403: do not reveal that the org exists
            raise HTTPException(404, "Organization not found")
        if m.role not in PERMISSIONS[permission]:
            raise HTTPException(403, "Your role does not allow this action")
        return Ctx(user, org_id, m.role, db)
    return dep
