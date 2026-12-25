"""One-time copy of a local xo.db into an EMPTY PostgreSQL database.
Usage (from backend/, after migrate.py): DATABASE_URL=postgresql://... python copy_to_postgres.py"""
import os, sys
from sqlalchemy import create_engine, select, func, text

if not os.getenv("DATABASE_URL", "").startswith("postgres") or not os.path.exists("xo.db"):
    sys.exit("Set DATABASE_URL to PostgreSQL and run this next to xo.db.")
import main  # creates the tables in PostgreSQL
source = create_engine("sqlite:///./xo.db")
with source.connect() as a, main.db_engine.begin() as b:
    if b.scalar(select(func.count()).select_from(main.User.__table__)):
        sys.exit("Target already has accounts. Nothing was copied.")
    for t in main.Base.metadata.sorted_tables:
        rows = [dict(r) for r in a.execute(select(t)).mappings()]
        if rows:
            b.execute(t.insert(), rows)
        print(t.name, len(rows))
    for t in ("games", "matches"):
        b.execute(text(f"select setval(pg_get_serial_sequence('{t}','id'), coalesce(max(id),0)+1, false) from {t}"))
