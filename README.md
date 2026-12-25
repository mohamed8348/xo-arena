# XO Arena
See UPGRADE.md (keep your data) and DEPLOY.md (tests, Docker, hosting). Run ONE backend process: live games are kept in memory.
Environment: DATABASE_URL (default SQLite), JWT_SECRET (set in production), CORS_ORIGINS, VITE_API_URL, TURN_SECONDS, GRACE_SECONDS.
Not included: Axios, Alembic, sound effects, component/browser tests.
