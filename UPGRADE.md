# Upgrade an existing XO Arena safely

1. Stop both servers.
2. Rename your project folder to `xo-arena-old`. Keep it until you have checked the new one.
3. Unzip this archive. Copy `xo-arena-old/backend/xo.db` into the new `xo-arena/backend/`
   (also `xo.db-wal` and `xo.db-shm` if they exist). Copy over any `.env` or settings of your own.
   If you edited source files yourself, re-apply those edits.
4. Backend:

        cd xo-arena/backend
        python -m venv .venv
        source .venv/bin/activate          # Windows: .venv\Scripts\activate
        pip install -r requirements.txt
        python migrate.py                  # backs up, adds tables, checks row counts
        uvicorn main:app --reload

5. Frontend, in a second terminal:

        cd xo-arena/frontend
        npm install
        npm run dev                        # http://localhost:5173

6. Log in with an existing account and open Match history.

Roll back: stop the server and use `xo-arena-old`, which was never changed.
AI games played before this upgrade have no date, so they only appear under "All time".

Tests: `pip install -r requirements-dev.txt && pytest` (backend), `npm test` (frontend).
Two-player check on one computer: use a normal window and a private window.
