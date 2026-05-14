import os
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parent


def _default_sqlite_url() -> str:
    return "sqlite:///" + str(BACKEND_ROOT / "app.db").replace("\\", "/")


DATABASE_URL = os.getenv("DATABASE_URL", _default_sqlite_url())

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def apply_sqlite_schema_fixes() -> None:
    """SQLite: create_all ne dodaje kolone starim tabelama — nadogradi shemu ako fali receiver_id."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        rows = conn.execute(text("PRAGMA table_info(santa_pairs)")).fetchall()
        names = {r[1] for r in rows}
        if not names:
            return
        if "receiver_id" not in names:
            conn.execute(text("ALTER TABLE santa_pairs ADD COLUMN receiver_id INTEGER"))
            # Stari redovi bez primaoca nisu validni za trenutni kod
            conn.execute(text("DELETE FROM santa_pairs WHERE receiver_id IS NULL"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
