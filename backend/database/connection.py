"""
Database connection and session management for MeetNMeal.
"""

import os
from contextlib import contextmanager
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from .models import Base

# Automatically load .env from backend/.env or root
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(BASE_DIR, ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)
else:
    load_dotenv()

# Fetch database URL from environment or .env
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    os.getenv("POSTGRES_URL", "postgresql://postgres:postgres@localhost:5432/meetnmeal")
)

# Render / Supabase / Neon fix: 'postgres://' -> 'postgresql://' for SQLAlchemy 1.4+
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=300,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """
    FastAPI dependency that yields a database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context():
    """
    Context manager for scripts, background tasks, and ingestion.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db(engine_instance=engine):
    """
    Creates pgvector extension, all tables, and indexes defined in models and schema.sql.
    """
    with engine_instance.connect() as conn:
        # Enable pgvector extension
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        conn.commit()

    # Create tables
    Base.metadata.create_all(bind=engine_instance)

    # Run any remaining indexes from schema.sql that aren't natively created by SQLAlchemy
    schema_sql_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    if os.path.exists(schema_sql_path):
        with open(schema_sql_path, "r", encoding="utf-8") as f:
            sql_content = f.read()

        with engine_instance.connect() as conn:
            for statement in sql_content.split(";"):
                stmt = statement.strip()
                if stmt:
                    try:
                        conn.execute(text(stmt))
                        conn.commit()
                    except Exception as e:
                        # Ignore already exists errors
                        if "already exists" not in str(e).lower():
                            print(f"Warning executing statement: {e}")
                        conn.rollback()
