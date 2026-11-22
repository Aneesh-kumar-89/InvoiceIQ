import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.db import get_db
from ..core.timeutil import is_expired
from ..domain.duplicates import norm_supplier
from ..models.db import (DEFAULT_CATEGORIES, ROLES, ExpenseCategory, Invitation, Organization, OrganizationMember,
                         Supplier, User)
from .audit import audit
from .deps import Ctx, current_user, require
from .schemas import OrgIn

router = APIRouter(prefix="/api", tags=["organizations"])


def _org(o):
    return {c: getattr(o, c) for c in ("name", "address", "country", "currency", "timezone", "tax_id", "gstin", "plan")} | {"id": str(o.id)}


@router.post("/organizations", status_code=201)
def create_org(body: OrgIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    o = Organization(**body.model_dump())
    db.add(o)
    db.flush()
    db.add(OrganizationMember(organization_id=o.id, user_id=user.id, role="owner"))
    db.add_all(ExpenseCategory(organization_id=o.id, name=n) for n in DEFAULT_CATEGORIES)
    return _org(o)


@router.get("/organizations")
def list_orgs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Organization).join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
                      .where(OrganizationMember.user_id == user.id, Organization.deleted_at.is_(None))).all()
    return [_org(o) for o in rows]


@router.get("/organizations/current")
def get_org(ctx: Ctx = Depends(require("view"))):
    return _org(ctx.db.get(Organization, ctx.org_id))


@router.put("/organizations/current")
def update_org(body: OrgIn, ctx: Ctx = Depends(require("manage_org"))):
    o = ctx.db.get(Organization, ctx.org_id)
    for k, v in body.model_dump().items():
        setattr(o, k, v)
    audit(ctx, "organization.updated", "organization", o.id)
    return _org(o)


@router.get("/team")
def team(ctx: Ctx = Depends(require("view"))):
    rows = ctx.db.execute(select(OrganizationMember, User).join(User, User.id == OrganizationMember.user_id)
                          .where(OrganizationMember.organization_id == ctx.org_id)).all()
    return [{"user_id": str(u.id), "email": u.email, "full_name": u.full_name, "role": m.role} for m, u in rows]


@router.post("/team/invitations", status_code=201)
def invite(body: dict, ctx: Ctx = Depends(require("manage_team"))):
    role = body.get("role")
    if role not in ROLES or role == "owner":
        raise HTTPException(422, "Invalid role")
    raw = secrets.token_urlsafe(32)
    ctx.db.add(Invitation(organization_id=ctx.org_id, email=str(body.get("email", "")).lower(), role=role,
                          token_hash=hashlib.sha256(raw.encode()).hexdigest(),
                          expires_at=datetime.now(timezone.utc) + timedelta(days=7)))
    audit(ctx, "team.invited", "invitation")
    # Email delivery not wired: the inviter shares this one-time token manually (see README).
    return {"invitation_token": raw}


@router.post("/team/invitations/accept")
def accept(body: dict, user: User = Depends(current_user), db: Session = Depends(get_db)):
    h = hashlib.sha256(str(body.get("token", "")).encode()).hexdigest()
    inv = db.scalar(select(Invitation).where(Invitation.token_hash == h, Invitation.accepted_at.is_(None)))
    if not inv or is_expired(inv.expires_at) or inv.email != user.email:
        raise HTTPException(400, "Invitation is invalid, expired, or for a different email")
    exists = db.scalar(select(OrganizationMember).where(OrganizationMember.organization_id == inv.organization_id,
                                                        OrganizationMember.user_id == user.id))
    if not exists:
        db.add(OrganizationMember(organization_id=inv.organization_id, user_id=user.id, role=inv.role))
    inv.accepted_at = datetime.now(timezone.utc)
    return {"organization_id": str(inv.organization_id), "role": inv.role}


@router.get("/suppliers")
def suppliers(ctx: Ctx = Depends(require("view"))):
    rows = ctx.db.scalars(select(Supplier).where(Supplier.organization_id == ctx.org_id,
                                                 Supplier.deleted_at.is_(None)).order_by(Supplier.name)).all()
    return [{"id": str(s.id), "name": s.name, "gstin": s.gstin, "tax_id": s.tax_id, "address": s.address} for s in rows]


@router.post("/suppliers", status_code=201)
def add_supplier(body: dict, ctx: Ctx = Depends(require("edit"))):
    name = str(body.get("name", "")).strip()
    if not name:
        raise HTTPException(422, "Name is required")
    s = Supplier(organization_id=ctx.org_id, name=name, normalized_name=norm_supplier(name) or name.lower(),
                 address=body.get("address"), tax_id=body.get("tax_id"), gstin=body.get("gstin"))
    ctx.db.add(s)
    ctx.db.flush()
    return {"id": str(s.id), "name": s.name}


@router.get("/suppliers/{sid}")
def get_supplier(sid: str, ctx: Ctx = Depends(require("view"))):
    s = ctx.db.scalar(select(Supplier).where(Supplier.id == sid, Supplier.organization_id == ctx.org_id))
    if not s:
        raise HTTPException(404, "Supplier not found")
    return {"id": str(s.id), "name": s.name, "gstin": s.gstin, "tax_id": s.tax_id, "address": s.address}


@router.get("/categories")
def categories(ctx: Ctx = Depends(require("view"))):
    rows = ctx.db.scalars(select(ExpenseCategory).where(ExpenseCategory.organization_id == ctx.org_id,
                                                        ExpenseCategory.is_active.is_(True))).all()
    return [{"id": str(c.id), "name": c.name} for c in rows]
