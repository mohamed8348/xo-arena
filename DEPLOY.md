# Testing
Backend: `cd backend && pip install -r requirements-dev.txt && pytest`
Frontend: `cd frontend && npm install && npm test && npm run build`
By hand: log in as two users (normal + private window); try Find match, a room code, refresh mid-game, resign, rematch, replay.

# Docker (fresh PostgreSQL; your local xo.db accounts are not in it)
    cp .env.example .env    # edit both values (Windows: copy)
    docker compose up --build
Open http://localhost:5173. Do not use `docker compose down -v`: it deletes the database.

# Production
1. Push to GitHub. `.gitignore` keeps databases and secrets out.
2. Render: New > Blueprint, pick the repo (uses render.yaml). Keep ONE instance.
3. Vercel: import the repo, root directory `frontend`, set VITE_API_URL to the Render https URL.
4. In Render set CORS_ORIGINS to the Vercel URL (no trailing slash) and redeploy.
Check current Render plan limits: free services sleep and free databases expire.

# Moving your local accounts to production (optional)
Run `python migrate.py` first. Then, before anyone registers online, in `backend/`:
    DATABASE_URL="<Render external database URL>" python copy_to_postgres.py
PowerShell: `$env:DATABASE_URL="..."; python copy_to_postgres.py`
