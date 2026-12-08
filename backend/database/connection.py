from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from .models import Base
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost/insightforge")

# Supabase uses PgBouncer (Transaction mode) by default on port 6543, or Session mode on port 5432.
# SQLAlchemy's connection pool should ideally recycle connections regularly to avoid stale drops.
engine = create_engine(
    DATABASE_URL, 
    echo=False, 
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=1800  # 30 minutes
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Removed create_tables(), now handled by Alembic

def get_db():
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def get_sync_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
