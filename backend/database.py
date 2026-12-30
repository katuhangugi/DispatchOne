import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

logger = logging.getLogger("dispatchone.db")

DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:Ngugi1710@localhost:5432/dispatchone"
)

def create_db_engine():
    if DATABASE_URL.startswith("sqlite"):
        return create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
    
    try:
        # Fast 2-second timeout to check PostgreSQL connection
        eng = create_engine(
            DATABASE_URL, 
            pool_pre_ping=True, 
            pool_size=10, 
            max_overflow=20,
            connect_args={"connect_timeout": 2}
        )
        with eng.connect() as conn:
            pass
        logger.info(f"Connected to PostgreSQL database: {DATABASE_URL.split('@')[-1]}")
        return eng
    except Exception as e:
        fallback_url = "sqlite:///./dispatchone_dev.db"
        logger.warning(f"PostgreSQL connection failed ({e}). Using local SQLite: {fallback_url}")
        return create_engine(fallback_url, connect_args={"check_same_thread": False})

engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
