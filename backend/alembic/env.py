import os
import sys
from pathlib import Path

# Ensure the backend package is importable when Alembic is launched via its console script
# (including the Docker entrypoint), where sys.path[0] may be the virtualenv bin directory.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from alembic import context
from sqlalchemy import create_engine
from app.models.db import Base

url = os.environ["DATABASE_URL"]
target_metadata = Base.metadata


def run_migrations_online():
    engine = create_engine(url)
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
