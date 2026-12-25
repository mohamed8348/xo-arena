"""Backs up xo.db, adds missing tables and checks that no account or game was lost. Run from backend/."""
import os, sqlite3, sys, time
from contextlib import closing

if os.getenv("DATABASE_URL"):
    sys.exit("This script is for local SQLite. Back up PostgreSQL with pg_dump, then start the server.")
if not os.path.exists("xo.db"):
    sys.exit("xo.db not found. Copy your existing xo.db into this backend folder first.")

def counts():
    with closing(sqlite3.connect("xo.db")) as c:
        return [c.execute(f"select count(*) from {t}").fetchone()[0] for t in ("users", "games")]

before, copy = counts(), f"xo.db.backup-{int(time.time())}"
with closing(sqlite3.connect("xo.db")) as a, closing(sqlite3.connect(copy)) as b:
    a.backup(b)
import main  # creates only the tables that are missing
assert counts() == before, f"Row counts changed. Restore {copy}"
print(f"OK: {before[0]} accounts and {before[1]} games kept. Backup: {copy}")
