import re
from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field(default="", max_length=200)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class OrgIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    address: Optional[str] = None
    country: str = Field(default="IN", pattern=r"^[A-Z]{2}$")
    currency: str = Field(default="INR", pattern=r"^[A-Z]{3}$")
    timezone: str = "Asia/Kolkata"
    tax_id: Optional[str] = None
    gstin: Optional[str] = Field(default=None, max_length=15)


class LineItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: Optional[str] = None
    quantity: Optional[str] = None
    unit: Optional[str] = None
    unit_price: Optional[str] = None
    discount: Optional[str] = None
    tax_rate: Optional[str] = None
    tax_amount: Optional[str] = None
    line_total: Optional[str] = None


class InvoiceUpdate(BaseModel):
    """Editable fields only. Unknown keys are rejected (no mass assignment)."""
    model_config = ConfigDict(extra="forbid")
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    due_date: Optional[str] = None
    po_number: Optional[str] = None
    invoice_type: Optional[str] = None
    currency: Optional[str] = Field(default=None, pattern=r"^[A-Za-z]{3}$")
    supplier_name: Optional[str] = None
    supplier_address: Optional[str] = None
    supplier_tax_id: Optional[str] = None
    supplier_gstin: Optional[str] = None
    supplier_contact: Optional[str] = None
    customer_name: Optional[str] = None
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    customer_tax_id: Optional[str] = None
    customer_gstin: Optional[str] = None
    subtotal: Optional[str] = None
    discount: Optional[str] = None
    taxable_amount: Optional[str] = None
    cgst: Optional[str] = None
    sgst: Optional[str] = None
    igst: Optional[str] = None
    other_taxes: Optional[str] = None
    total_tax: Optional[str] = None
    total_amount: Optional[str] = None
    amount_payable: Optional[str] = None
    notes: Optional[str] = None
    category_id: Optional[str] = None
    line_items: Optional[list[LineItemIn]] = None


class DecisionIn(BaseModel):
    note: Optional[str] = Field(default=None, max_length=2000)
    acknowledge_warnings: bool = False
