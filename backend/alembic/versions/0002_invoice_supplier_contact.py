"""Add invoices.supplier_contact (nullable, so existing rows upgrade safely).

Idempotent: a database created from 0001 AFTER the model gained this column already has it
(0001 uses create_all on the live models), while databases created before do not.
Not yet executed against PostgreSQL.
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def _has_column() -> bool:
    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("invoices")}
    return "supplier_contact" in cols


def upgrade():
    if not _has_column():
        op.add_column("invoices", sa.Column("supplier_contact", sa.Text(), nullable=True))


def downgrade():
    if _has_column():
        op.drop_column("invoices", "supplier_contact")
