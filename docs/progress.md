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
| M1 (see below) | Built; 289 backend tests pass (206 before + 83 new). Uncommitted |

Restructure and Docker files are committed (4 commits). M1 code is not yet committed.

## M1 status (linear-equation workings)
Added, all additive (existing practice flow untouched):
- `app/mathematics/`: `syntax.py` (frozen AST, exact `Fraction`), `parse.py` (safe recursive-descent parser; multi-letter words and any punctuation are rejected as inert text), `poly.py` (exact univariate polynomials, degree <= 4), `rules.py` (operation matching from a before/after pair, plus parsing the student's claimed reason).
- `app/verification/`: versioned contract (`VERIFIED/DISPROVED/UNVERIFIED/EXECUTION_ERROR/TIMEOUT`), `ExactVerifier` (exact solution sets, degree <= 2, rational roots; every result says `verifier=python-exact, kernel_checked=False`), `LeanVerifier` placeholder that only ever returns EXECUTION_ERROR.
- Migration `0005_workings.py` (4 `workings_*` tables). Applies 0001->0005 and `alembic check` is clean **on SQLite only**; not yet run on Postgres.
- `app/workings/` (question family `LIN-BRACKET-SOLVE` v1, step service) and `api/v1/workings.py`: `POST /workings/attempts`, `GET /workings/attempts/{id}`, `POST /workings/attempts/{id}/steps`.
- Each step stores two verifications: `transition` (previous line -> this line) and `original` (start -> this line), so a locally valid step after a wrong line is recognised without calling the original path verified.
- Students never receive counterexamples (they can equal the answer); they are stored for debugging only.
- Verifier crashes, timeouts and malformed replies are stored as EXECUTION_ERROR/TIMEOUT, answered with `retry_later`, and never count as wrong.
- Tests: `tests/test_mathematics.py`, `tests/test_workings_api.py`.

Not done in M1: Lean service, marking/rubrics, finish endpoint, workings UI, rate limiting, evidence/BKT. Limits of the exact verifier: one variable, degree <= 2, irrational roots and division by variable expressions return UNVERIFIED. Bug found and fixed while testing: negative answers (`x = -4`) parse as `Neg(Num)`, which initially stopped `goal_reached` from firing.

## Known caveats
- `compose.yaml` is tracked and secret-free (POSTGRES_PASSWORD is required from the git-ignored `.env`); only `compose.override.yaml` is ignored. A default DB password used to live in history and was scrubbed (see `.githooks/pre-commit` for the guard).
- `neon.ts` / `.neon` stay at the repo root but `@neon/config` is installed under `apps/web/node_modules`; the Neon CLI may not resolve it from the root. Untested.
- `apps/web` `AGENTS.md` instruction (read `node_modules/next/dist/docs/`) now points at `apps/web/node_modules`.
- `.github/` (agent hooks) is git-ignored and untouched; its 4 lint warnings are unrelated.
- The root `.env` is still read by the API (`REPO_ROOT / ".env"`); it overrides `apps/api/.env`, so a Neon URL there beats the compose database only when running outside compose.

## Next
1. Start Docker Desktop, then `docker compose up --wait db api`, run `alembic upgrade head` and `alembic check` against it.
2. Choose and pin Lean/Mathlib versions; build the smoke project.
3. M1 per the plan file: `app/mathematics`, `app/verification`, migration `0005_workings.py`, `api/v1/workings.py`, tests.
