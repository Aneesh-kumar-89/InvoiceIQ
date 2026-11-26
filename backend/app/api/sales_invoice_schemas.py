from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class SalesInvoiceLineIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str = Field(min_length=1, max_length=2000)
    quantity: Decimal = Field(gt=0, max_digits=18, decimal_places=4)
    unit: str | None = Field(default=None, max_length=30)
    unit_price: Decimal = Field(ge=0, max_digits=18, decimal_places=4)
    discount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=18, decimal_places=2)
    tax_rate: Decimal = Field(default=Decimal("0"), ge=0, le=100, max_digits=7, decimal_places=3)

class SalesInvoiceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    invoice_number: str | None = Field(default=None, min_length=1, max_length=100)
    invoice_date: date
    due_date: date | None = None
    currency: str = Field(default="INR", pattern=r"^[A-Za-z]{3}$")
    seller_name: str = Field(min_length=1, max_length=300)
    seller_address: str | None = None
    seller_email: str | None = Field(default=None, max_length=320)
    seller_phone: str | None = Field(default=None, max_length=50)
    seller_tax_id: str | None = Field(default=None, max_length=64)
    seller_gstin: str | None = Field(default=None, max_length=15)
    seller_country: str = Field(default="IN", pattern=r"^[A-Za-z]{2}$")
    seller_state_code: str | None = Field(default=None, max_length=2)
    customer_name: str = Field(min_length=1, max_length=300)
    customer_address: str | None = None
    customer_email: str | None = Field(default=None, max_length=320)
    customer_tax_id: str | None = Field(default=None, max_length=64)
    customer_gstin: str | None = Field(default=None, max_length=15)
    customer_country: str = Field(default="IN", pattern=r"^[A-Za-z]{2}$")
    customer_state_code: str | None = Field(default=None, max_length=2)
    tax_mode: Literal["india_gst", "international", "none"] = "india_gst"
    tax_label: str | None = Field(default=None, max_length=40)
    notes: str | None = Field(default=None, max_length=5000)
    line_items: list[SalesInvoiceLineIn] = Field(min_length=1, max_length=100)

    @field_validator("currency")
    @classmethod
    def upper_currency(cls, v): return v.upper()
    @field_validator("seller_country", "customer_country")
    @classmethod
    def upper_country(cls, v): return v.upper()
    @field_validator("seller_state_code", "customer_state_code")
    @classmethod
    def upper_state(cls, v): return v.upper() if v else v
