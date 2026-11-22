from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .config import get_settings

_engine = None
_Session = None


def get_engine():
    global _engine, _Session
    if _engine is None:
        url = get_settings().database_url
        if not url:
            raise RuntimeError("DATABASE_URL is not set")
        _engine = create_engine(url, pool_pre_ping=True)
        _Session = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def get_db():
    get_engine()
    db = _Session()
    try:
        yield db
        db.commit()          # one transaction per request
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
