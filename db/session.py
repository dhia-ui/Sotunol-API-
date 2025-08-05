import os
import logging
from contextlib import contextmanager
from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import QueuePool
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("db.session")

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/sotunol")

# Engine configuration
engine_config = {
    "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),
    "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "10")),
    "pool_pre_ping": True,
    "pool_recycle": 3600,
}

# Create engine and session
engine = create_engine(DATABASE_URL, **engine_config)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

__all__ = [
    "engine",
    "SessionLocal",
    "Base",
    "get_db",
    "get_db_session",  # Ensure this is included
    "get_db_transaction",
    "get_session",
    "create_tables",
    "drop_tables",
    "check_database_connection",
    "database_health_check",
    "init_database",
]