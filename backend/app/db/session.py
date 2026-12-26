from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {"connect_timeout": 10}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

_ADDED_COLUMNS = {
    "test_cases": {"priority": "VARCHAR(20) DEFAULT 'normal'"},
    "test_runs": {
        "test_case_id": "INTEGER",
        "status": "VARCHAR(20) DEFAULT ''",
        "actual_result": "TEXT DEFAULT ''",
        "executed_by": "VARCHAR(160) DEFAULT ''",
    },
    "defects": {
        "found_in": "VARCHAR(160) DEFAULT ''",
        "root_cause": "TEXT DEFAULT ''",
        "fix": "TEXT DEFAULT ''",
    },
}

def ensure_added_columns() -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as conn:
        for table, columns in _ADDED_COLUMNS.items():
            if table not in tables:
                continue
            existing = {c["name"] for c in inspector.get_columns(table)}
            for name, ddl in columns.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
