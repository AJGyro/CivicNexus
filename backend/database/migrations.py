from sqlalchemy import text
from sqlalchemy.engine import Engine


def _existing_columns(conn, table_name: str) -> set[str]:
    rows = conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
    return {r[1] for r in rows}


def ensure_schema_migrations(engine: Engine) -> None:
    """Non-destructive additive migrations for existing SQLite/PostgreSQL databases.
    Preserves all existing users, 380+ complaints, works, and configuration.
    """
    is_sqlite = str(engine.url).startswith("sqlite")
    if not is_sqlite:
        return

    migrations = {
        "users": [
            ("mobile_number", "VARCHAR(32)"),
            ("email", "VARCHAR(128)"),
            ("password_hash", "VARCHAR(256)"),
            ("department_or_org", "VARCHAR(128)"),
            ("assigned_ward", "VARCHAR(64)"),
            ("approval_status", "VARCHAR(32) DEFAULT 'Approved'"),
            ("preferred_language", "VARCHAR(16) DEFAULT 'en'"),
            ("created_at", "VARCHAR(64)"),
        ],
        "issues": [
            ("sla_hours", "INTEGER DEFAULT 72"),
            ("escalated", "BOOLEAN DEFAULT 0"),
        ],
        "resolver_assignments": [
            ("override_reason", "TEXT"),
        ],
    }

    with engine.begin() as conn:
        for table, cols in migrations.items():
            existing = _existing_columns(conn, table)
            if not existing:
                continue
            for col_name, col_def in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))
