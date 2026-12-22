# Baseline (before restructure) — 2026-12-22

Run on Windows 11 / PowerShell, commit `c1b0f1d` plus uncommitted doc changes.

| Check | Result |
|---|---|
| `backend`: `.venv\Scripts\python.exe -m pytest -q` | 206 passed (2.8s) |
| `npx tsc --noEmit` | clean |
| `npm run lint` | 0 errors, 4 warnings (unused vars in `.github/modernize/.runtime/agent-hooks/guardModernizeDelegation.mjs`, not project code) |
| `npm run build` | first run failed with the known OneDrive `EPERM` on `.next`; after deleting `.next`, passed (6 routes) |
| `alembic check` | not run: `backend/.env` points at the hosted Neon DB and the baseline should not touch it. Run against the compose Postgres in M0 step 4. |
| Docker | 28.5.2 available |

Pre-existing: no frontend tests, no Docker/compose files, no CI workflows. `backend/.venv/pyvenv.cfg` still references the old `flexa` path.
