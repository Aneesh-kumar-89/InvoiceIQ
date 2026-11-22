"""Create a demo workspace with SYNTHETIC data only. Usage: python scripts_seed_demo.py
Requires DATABASE_URL/JWT_SECRET. Demo password is read from DEMO_PASSWORD (no default)."""
import os
import sys
from datetime import date

from app.core.db import get_db
from app.core.security import hash_password
from app.models.db import DEFAULT_CATEGORIES, ExpenseCategory, Invoice, Organization, OrganizationMember, User

pw = os.environ.get("DEMO_PASSWORD")
if not pw:
    sys.exit("Set DEMO_PASSWORD to create the demo account.")
db = next(get_db())
u = User(email="demo@example.com", password_hash=hash_password(pw), full_name="Demo User")
o = Organization(name="Demo Traders (synthetic)", country="IN", currency="INR")
db.add_all([u, o]); db.flush()
db.add(OrganizationMember(organization_id=o.id, user_id=u.id, role="owner"))
db.add_all(ExpenseCategory(organization_id=o.id, name=n) for n in DEFAULT_CATEGORIES)
for i in range(1, 6):
    db.add(Invoice(organization_id=o.id, status="pending_review", invoice_number=f"DEMO-{i:04d}",
                   invoice_date=date(2025, 1, i), supplier_name="SIMULATED Supplier Pvt Ltd", currency="INR",
                   subtotal=1000 * i, taxable_amount=1000 * i, cgst=90 * i, sgst=90 * i, total_tax=180 * i,
                   total_amount=1180 * i))
db.commit()
print("Demo workspace created: demo@example.com")
