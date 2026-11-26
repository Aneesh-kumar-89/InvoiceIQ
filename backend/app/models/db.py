"""SQLAlchemy 2.0 models. Every org-owned table carries organization_id (multi-tenancy).
Uuid/JSON types are portable; JSONB is used on PostgreSQL."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (JSON, Boolean, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, Text,
                        UniqueConstraint, Uuid)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

JSONType = JSON().with_variant(JSONB(), "postgresql")
Money = Numeric(18, 2)


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Stamped:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class OrgOwned(Stamped):
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), index=True)


ROLES = ("owner", "admin", "finance_manager", "accountant", "viewer")


class User(Stamped, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(200), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    reset_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reset_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    token_version: Mapped[int] = mapped_column(Integer, default=0)  # bump to revoke (logout)


class Organization(Stamped, Base):
    __tablename__ = "organizations"
    name: Mapped[str] = mapped_column(String(200))
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    country: Mapped[str] = mapped_column(String(2), default="IN")
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    tax_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)
    plan: Mapped[str] = mapped_column(String(32), default="free")           # billing-ready, no provider wired
    invoice_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OrganizationMember(Stamped, Base):
    __tablename__ = "organization_members"
    __table_args__ = (UniqueConstraint("organization_id", "user_id"),)
    organization_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("organizations.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), index=True)
    role: Mapped[str] = mapped_column(String(32))


class Invitation(OrgOwned, Base):
    __tablename__ = "invitations"
    email: Mapped[str] = mapped_column(String(320))
    role: Mapped[str] = mapped_column(String(32))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Supplier(OrgOwned, Base):
    __tablename__ = "suppliers"
    __table_args__ = (UniqueConstraint("organization_id", "normalized_name"),)
    name: Mapped[str] = mapped_column(String(300))
    normalized_name: Mapped[str] = mapped_column(String(300), index=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    tax_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExpenseCategory(OrgOwned, Base):
    __tablename__ = "expense_categories"
    __table_args__ = (UniqueConstraint("organization_id", "name"),)
    name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


DEFAULT_CATEGORIES = ["Raw Materials", "Office Supplies", "Transportation", "Equipment", "Utilities",
                      "Professional Services", "Software", "Maintenance", "Marketing", "Other"]

STATUSES = ("uploaded", "processing", "pending_review", "approved", "rejected", "failed")


class Invoice(OrgOwned, Base):
    __tablename__ = "invoices"
    __table_args__ = (Index("ix_inv_org_status", "organization_id", "status"),
                      Index("ix_inv_org_date", "organization_id", "invoice_date"))
    status: Mapped[str] = mapped_column(String(20), default="uploaded")
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("suppliers.id"), nullable=True)
    category_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("expense_categories.id"), nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    invoice_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    po_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    invoice_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    supplier_name: Mapped[str | None] = mapped_column(String(300), nullable=True)
    supplier_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    supplier_tax_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    supplier_gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)
    supplier_contact: Mapped[str | None] = mapped_column(Text, nullable=True)
    customer_name: Mapped[str | None] = mapped_column(String(300), nullable=True)
    billing_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    shipping_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    customer_tax_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    customer_gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)
    subtotal: Mapped[float | None] = mapped_column(Money, nullable=True)
    discount: Mapped[float | None] = mapped_column(Money, nullable=True)
    taxable_amount: Mapped[float | None] = mapped_column(Money, nullable=True)
    cgst: Mapped[float | None] = mapped_column(Money, nullable=True)
    sgst: Mapped[float | None] = mapped_column(Money, nullable=True)
    igst: Mapped[float | None] = mapped_column(Money, nullable=True)
    other_taxes: Mapped[float | None] = mapped_column(Money, nullable=True)
    total_tax: Mapped[float | None] = mapped_column(Money, nullable=True)
    total_amount: Mapped[float | None] = mapped_column(Money, nullable=True)
    amount_payable: Mapped[float | None] = mapped_column(Money, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    has_duplicate_warning: Mapped[bool] = mapped_column(Boolean, default=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    line_items = relationship("InvoiceLineItem", cascade="all, delete-orphan", order_by="InvoiceLineItem.position")
    document = relationship("InvoiceDocument", uselist=False)


class InvoiceLineItem(OrgOwned, Base):
    __tablename__ = "invoice_line_items"
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("invoices.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    quantity: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    unit: Mapped[str | None] = mapped_column(String(30), nullable=True)
    unit_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    discount: Mapped[float | None] = mapped_column(Money, nullable=True)
    tax_rate: Mapped[float | None] = mapped_column(Numeric(7, 3), nullable=True)
    tax_amount: Mapped[float | None] = mapped_column(Money, nullable=True)
    line_total: Mapped[float | None] = mapped_column(Money, nullable=True)


class InvoiceDocument(OrgOwned, Base):
    __tablename__ = "invoice_documents"
    __table_args__ = (UniqueConstraint("organization_id", "sha256"),)   # duplicate FILE detection
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("invoices.id"), index=True)
    original_filename: Mapped[str] = mapped_column(String(200))
    storage_key: Mapped[str] = mapped_column(String(500))
    mime_type: Mapped[str] = mapped_column(String(50))
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"))


class ExtractionResult(OrgOwned, Base):
    __tablename__ = "extraction_results"
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("invoices.id"), index=True)
    provider: Mapped[str] = mapped_column(String(30))
    simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)   # sensitive: never logged
    extracted: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    errors: Mapped[list | None] = mapped_column(JSONType, nullable=True)


class ValidationResult(OrgOwned, Base):
    __tablename__ = "validation_results"
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("invoices.id"), index=True)
    issues: Mapped[list] = mapped_column(JSONType)
    duplicates: Mapped[list] = mapped_column(JSONType, default=list)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)


class InvoiceApproval(OrgOwned, Base):
    __tablename__ = "invoice_approvals"
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("invoices.id"), index=True)
    decision: Mapped[str] = mapped_column(String(20))
    decided_by: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)


class AuditLog(OrgOwned, Base):
    __tablename__ = "audit_logs"
    user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    action: Mapped[str] = mapped_column(String(60), index=True)
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    changes: Mapped[dict | None] = mapped_column(JSONType, nullable=True)   # field -> [old, new]


class ProcessingJob(OrgOwned, Base):
    __tablename__ = "processing_jobs"
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("invoices.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="queued")   # queued|running|done|failed
    stage: Mapped[str | None] = mapped_column(String(40), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class SalesInvoice(OrgOwned, Base):
    """Outgoing invoices created by a workspace; deliberately separate from uploaded purchase invoices."""
    __tablename__ = "sales_invoices"
    __table_args__ = (UniqueConstraint("organization_id", "invoice_number", name="uq_sales_invoice_org_number"),)
    invoice_number: Mapped[str] = mapped_column(String(100))
    invoice_date: Mapped[datetime] = mapped_column(Date)
    due_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    seller_name: Mapped[str] = mapped_column(String(300))
    seller_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    seller_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    seller_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    seller_tax_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    seller_gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)
    seller_country: Mapped[str] = mapped_column(String(2), default="IN")
    seller_state_code: Mapped[str | None] = mapped_column(String(2), nullable=True)
    customer_name: Mapped[str] = mapped_column(String(300))
    customer_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    customer_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    customer_tax_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    customer_gstin: Mapped[str | None] = mapped_column(String(15), nullable=True)
    customer_country: Mapped[str] = mapped_column(String(2), default="IN")
    customer_state_code: Mapped[str | None] = mapped_column(String(2), nullable=True)
    tax_mode: Mapped[str] = mapped_column(String(24), default="india_gst")
    tax_label: Mapped[str | None] = mapped_column(String(40), nullable=True)
    subtotal: Mapped[float] = mapped_column(Money, default=0)
    discount: Mapped[float] = mapped_column(Money, default=0)
    taxable_amount: Mapped[float] = mapped_column(Money, default=0)
    cgst: Mapped[float] = mapped_column(Money, default=0)
    sgst: Mapped[float] = mapped_column(Money, default=0)
    igst: Mapped[float] = mapped_column(Money, default=0)
    other_tax: Mapped[float] = mapped_column(Money, default=0)
    total_tax: Mapped[float] = mapped_column(Money, default=0)
    total_amount: Mapped[float] = mapped_column(Money, default=0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    line_items = relationship("SalesInvoiceLineItem", cascade="all, delete-orphan",
                              order_by="SalesInvoiceLineItem.position")


class SalesInvoiceLineItem(OrgOwned, Base):
    __tablename__ = "sales_invoice_line_items"
    invoice_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("sales_invoices.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    description: Mapped[str] = mapped_column(Text)
    quantity: Mapped[float] = mapped_column(Numeric(18, 4))
    unit: Mapped[str | None] = mapped_column(String(30), nullable=True)
    unit_price: Mapped[float] = mapped_column(Numeric(18, 4))
    discount: Mapped[float] = mapped_column(Money, default=0)
    tax_rate: Mapped[float] = mapped_column(Numeric(7, 3), default=0)
    taxable_amount: Mapped[float] = mapped_column(Money, default=0)
    tax_amount: Mapped[float] = mapped_column(Money, default=0)
    line_total: Mapped[float] = mapped_column(Money, default=0)
