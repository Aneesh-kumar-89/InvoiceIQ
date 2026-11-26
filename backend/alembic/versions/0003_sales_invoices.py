"""Add isolated outgoing sales invoice tables."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"

def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    if "sales_invoices" not in tables:
        op.create_table(
            "sales_invoices",
            sa.Column("invoice_number", sa.String(100), nullable=False),
            sa.Column("invoice_date", sa.Date(), nullable=False),
            sa.Column("due_date", sa.Date(), nullable=True),
            sa.Column("currency", sa.String(3), nullable=False),
            sa.Column("seller_name", sa.String(300), nullable=False),
            sa.Column("seller_address", sa.Text(), nullable=True),
            sa.Column("seller_email", sa.String(320), nullable=True),
            sa.Column("seller_phone", sa.String(50), nullable=True),
            sa.Column("seller_tax_id", sa.String(64), nullable=True),
            sa.Column("seller_gstin", sa.String(15), nullable=True),
            sa.Column("seller_country", sa.String(2), nullable=False),
            sa.Column("seller_state_code", sa.String(2), nullable=True),
            sa.Column("customer_name", sa.String(300), nullable=False),
            sa.Column("customer_address", sa.Text(), nullable=True),
            sa.Column("customer_email", sa.String(320), nullable=True),
            sa.Column("customer_tax_id", sa.String(64), nullable=True),
            sa.Column("customer_gstin", sa.String(15), nullable=True),
            sa.Column("customer_country", sa.String(2), nullable=False),
            sa.Column("customer_state_code", sa.String(2), nullable=True),
            sa.Column("tax_mode", sa.String(24), nullable=False),
            sa.Column("tax_label", sa.String(40), nullable=True),
            sa.Column("subtotal", sa.Numeric(18,2), nullable=False),
            sa.Column("discount", sa.Numeric(18,2), nullable=False),
            sa.Column("taxable_amount", sa.Numeric(18,2), nullable=False),
            sa.Column("cgst", sa.Numeric(18,2), nullable=False),
            sa.Column("sgst", sa.Numeric(18,2), nullable=False),
            sa.Column("igst", sa.Numeric(18,2), nullable=False),
            sa.Column("other_tax", sa.Numeric(18,2), nullable=False),
            sa.Column("total_tax", sa.Numeric(18,2), nullable=False),
            sa.Column("total_amount", sa.Numeric(18,2), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("organization_id", sa.Uuid(), nullable=False),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("organization_id", "invoice_number", name="uq_sales_invoice_org_number"),
        )
        op.create_index("ix_sales_invoices_organization_id", "sales_invoices", ["organization_id"])
    if "sales_invoice_line_items" not in tables:
        op.create_table(
            "sales_invoice_line_items",
            sa.Column("invoice_id", sa.Uuid(), nullable=False),
            sa.Column("position", sa.Integer(), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("quantity", sa.Numeric(18,4), nullable=False),
            sa.Column("unit", sa.String(30), nullable=True),
            sa.Column("unit_price", sa.Numeric(18,4), nullable=False),
            sa.Column("discount", sa.Numeric(18,2), nullable=False),
            sa.Column("tax_rate", sa.Numeric(7,3), nullable=False),
            sa.Column("taxable_amount", sa.Numeric(18,2), nullable=False),
            sa.Column("tax_amount", sa.Numeric(18,2), nullable=False),
            sa.Column("line_total", sa.Numeric(18,2), nullable=False),
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("organization_id", sa.Uuid(), nullable=False),
            sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
            sa.ForeignKeyConstraint(["invoice_id"], ["sales_invoices.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_sales_invoice_line_items_invoice_id", "sales_invoice_line_items", ["invoice_id"])
        op.create_index("ix_sales_invoice_line_items_organization_id", "sales_invoice_line_items", ["organization_id"])

def downgrade():
    op.drop_table("sales_invoice_line_items")
    op.drop_table("sales_invoices")
