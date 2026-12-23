# Handover: implementation brief progress

Brief: `prompt.md` (git-ignored, v1.0, 22 Dec 2026). Plan: approved M0 + smallest safe M1. Latest update 2026-12-23.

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

Not done in M1 (marking, finish and the UI landed in M2 below): Lean service, rate limiting, evidence/BKT. Limits of the exact verifier: one variable, degree <= 2, irrational roots and division by variable expressions return UNVERIFIED. Bug found and fixed while testing: negative answers (`x = -4`) parse as `Neg(Num)`, which initially stopped `goal_reached` from firing.

## M2 status (marking, finish, workings page)
Added on top of M1, still additive (no migration; nothing applied to Neon):
- `app/workings/rubric.py`: versioned rubric `LIN-BRACKET-SOLVE-MARKS` v1 (3 criteria: valid_method, working_shown, solved) and a pure `mark()` over stored evidence. Original Grasp practice marking, no examiner-equivalence claim. Correctness, completeness and ambiguity are separate fields. Checker failure or unsupported maths gives `pending`, never a lost mark. Locally valid lines after an earlier error are reported (`locally_valid_after_error`) but not marked (no follow-through in this rubric). A false claimed operation is reported separately and costs no marks.
- `POST /api/v1/workings/attempts/{id}/finish` (idempotent; closes the attempt; further lines give 409). `GET /attempts/{id}` now includes `result` once finished. The result is recomputed from stored evidence each time, so a rubric fix is re-evaluable; mark awards are NOT persisted yet (a `workings_mark_awards` table is the next step if audit history is needed).
- Web: `/workings` (editor, resume via `?attempt=`, per-line feedback, result). Nav link added; `/workings` added to the Clerk-protected routes in `apps/web/proxy.ts`. Retries reuse the same `client_step_id`, so a network retry is one logical line.
- Tests: `tests/test_workings_marking.py` (18). Backend suite 307 passed. Web: tsc, lint, build pass. **The workings page was not exercised in a browser** (needs a Clerk sign-in); only the API and types are tested.

Not done in M2: mark-award persistence, Vitest/Playwright for the page, rate limiting, the Lean service, student knowledge summary, and everything in M3/M4.

## Hardening (after M2)
- Rate limiting: `app/core/ratelimit.py`, per-user sliding windows on workings (steps 40/min, finish 20/min, new attempts 30/h) and practice writes (60/min); 429 `RATE_LIMITED` with `Retry-After`. Settings `RATE_LIMIT_*`, disable with `RATE_LIMIT_ENABLED=false`. **In-process store: per API instance only**; move to Postgres/Redis before running several instances. Request bodies over 16 KB get 413 (by Content-Length and by bytes read).
- Error responses now keep headers (`Retry-After`, `WWW-Authenticate`).
- Auth rejections are logged with expected vs actual `iss`/`azp` (never the token): see logger `grasp.auth`.

- Mark persistence (migration `0006_workings_mark_runs`, additive): `finish` stores the marking as an append-only `workings_mark_runs` row, unique per (attempt, rubric id+version, evidence hash), so finishing twice stores one run. Students see the latest run. `python -m app.workings.remark [--attempt N]` re-marks finished attempts with the current rubric and APPENDS a run only if the rubric version or evidence changed; old runs are never edited. Verified: SQLite up/check/down/up, and the same on the compose Postgres. **Not yet applied to the Neon project** (ask first); until it is, finishing an attempt against Neon would fail.

- Browser tests (`apps/web/e2e`, Playwright + `@clerk/testing`): **13 passed** against the real stack (6 signed-out, 7 signed in as the Clerk test user `grasp_e2e`). Each run uses a throwaway SQLite API on :8100 and its own web server on :3100 (`.next-e2e`). Not wired into CI (none exists). Note: an unhandled 500 from the API shows in the browser as a CORS/"API unreachable" error because 500 responses carry no CORS headers.
- Migration 0006 is applied to the Neon project (verified: `alembic current` 0006, `alembic check` clean).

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

## Lean, M3 and M4 status (2026-12-23)
Done and committed locally, not pushed:
- Expansion question families and rubric `ALG-EXPAND-MARKS` v1.
- M3: migration 0007, evidence, BKT and misconception beliefs, probe selection, `/diagnosis/next`, `/students/me/knowledge`, skills view.
- M4: interpretation benchmark, deterministic grammar (off by default), operation dropdown, route search and strategy remarks (migration 0008), hints after repeated evidence.
- Migrations 0007 and 0008: up, check, down, up on SQLite and compose Postgres; applied to Neon (verified: `alembic current` 0008, `alembic check` clean).
- `/practice` no longer asks the student to choose a template or context: the server picks, and never the same model twice running.

Waiting on the user: ~100 held-out phrasings (`apps/api/eval/interpretation/held_out_template.csv`); teacher review of knowledge and teaching content.
Details and limits: `docs/diagnosis.md`.

## Topic pages and the adaptive opt-in (2026-12-23)
- Adaptive tracking off by default and enforced in the API, including rebuilds (migration 0009). `/settings` page.
- Topic menu, account overview, confidence labels (provisional thresholds, not calibrated) and migration 0010.
- 0009 and 0010 applied to Neon (`alembic check` clean); old test estimates deleted.
- Next (privacy): export/reset/delete, 12-month deletion, invite-only, log redaction, notices and records, DPIA.

## Levels and eight new topics (2026-12-23)
- 13 topics with GCSE / A Level labels and a level focus (migration 0012, not yet on Neon).
- New generators: percentages, factorising, simultaneous equations, triangles, differentiation, integration, logarithms, arithmetic sequences. All draft, awaiting teacher review.

## Data rights and retention (2026-12-23)
- Download and delete my account; 12-month deletion job, off unless RETENTION_DELETE_ENABLED=true (migration 0013, applied to Neon).
- Leftover Convex settings removed from the web env file (the code went in October). Neon holds all app data.
