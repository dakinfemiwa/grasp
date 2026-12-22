# Handover: implementation brief progress

Brief: `prompt.md` (git-ignored, v1.0, 22 Dec 2026). Plan: approved M0 + smallest safe M1. Latest update 2026-12-22.

## Decisions (from the user)
- Restructure to `apps/web`, `apps/api` (`services/lean` later).
- Verifier: Python exact-rational first, behind a versioned contract; real Lean as a second implementation.

## M0 status
| Step | State |
|---|---|
| Baseline checks | Done: `docs/baseline.md` |
| `backend/` → `apps/api/` (`git mv`; `REPO_ROOT` in `core/config.py` fixed) | Done; 206 tests pass, same as baseline |
| Next.js → `apps/web/` (`git mv`; `.env.local`, `node_modules` moved) | Done; `tsc` clean, lint 0 errors, build passes |
| `.gitignore` anchors (`/node_modules`, `/.next/` ...) made unanchored | Done; env files verified ignored |
| `CLAUDE.md`, `README.md` paths | Done |
| `compose.yaml`, Dockerfiles, `.env.example` | Written; `docker compose config` validates. **Not run**: Docker daemon was not running |
| `alembic upgrade head` / `alembic check` on compose Postgres | **Not run** (needs the daemon) |
| Lean smoke (`services/lean`) | **Not started**: needs a pinned Lean/Mathlib pair taken from the Mathlib repo, plus a multi-GB build |
| M1 (mathematics, verification, migration 0005, API, tests) | Not started |

Nothing has been committed. Moves are staged renames in the working tree.

## Known caveats
- `neon.ts` / `.neon` stay at the repo root but `@neon/config` is installed under `apps/web/node_modules`; the Neon CLI may not resolve it from the root. Untested.
- `apps/web` `AGENTS.md` instruction (read `node_modules/next/dist/docs/`) now points at `apps/web/node_modules`.
- `.github/` (agent hooks) is git-ignored and untouched; its 4 lint warnings are unrelated.
- The root `.env` is still read by the API (`REPO_ROOT / ".env"`); it overrides `apps/api/.env`, so a Neon URL there beats the compose database only when running outside compose.

## Next
1. Start Docker Desktop, then `docker compose up --wait db api`, run `alembic upgrade head` and `alembic check` against it.
2. Choose and pin Lean/Mathlib versions; build the smoke project.
3. M1 per the plan file: `app/mathematics`, `app/verification`, migration `0005_workings.py`, `api/v1/workings.py`, tests.
