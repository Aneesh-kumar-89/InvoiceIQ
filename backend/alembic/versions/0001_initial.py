"""Initial schema (generated from the models via create_all).

For later changes run `alembic revision --autogenerate -m "..."` against a real PostgreSQL instance and
review the output. This baseline revision has NOT been executed against PostgreSQL yet.
"""
from alembic import op
from app.models.db import Base

revision = "0001"
down_revision = None


def upgrade():
    Base.metadata.create_all(bind=op.get_bind())


def downgrade():
    Base.metadata.drop_all(bind=op.get_bind())
