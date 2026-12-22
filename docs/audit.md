# Grasp: M0 + smallest safe M1 slice

## Context
The brief (prompt.md, v1.0, 22 Dec 2026) asks for an adaptive tutor that interprets step-by-step student workings, verifies them (Lean 4), marks against a rubric and diagnoses under uncertainty. It starts with GCSE 1MA1 linear algebra. The repo today is an A-level 9MA0 *modelling* practice app: structured-field answers, no workings, no Lean, no Docker. Decisions from the user:
- **Restructure to the brief's layout** (`apps/web`, `apps/api`, `services/lean`).
- **Verifier**: a Python exact-rational verifier first, behind a versioned contract. Real Lean is added as a second implementation later.

## Audit findings (repo vs brief)
| Area | Repo today | Brief | Gap |
|---|---|---|---|
| Layout | Next.js at root, `backend/app` | apps/web, apps/api/grasp, services/lean | Restructure (user-approved) |
| Maths repr | `engine/expr.py`: numeric closures, sample-point equivalence, no AST kept | Typed AST, exact rationals, domains, side conditions | New `mathematics` package; reuse tokenizer ideas only |
| Verification | none (no sympy/Lean) | Lean service, statuses VERIFIED/DISPROVED/UNVERIFIED/ERROR | New |
| Questions | Templates in code, Pydantic params; instances pure function of seed | Question revisions, rubrics, pinned release | Keep the template engine; add a workings-based question type |
| Evidence | `student_evidence` per attempt, per-objective roll-up; `student_progress` unused | step-level `attempt_steps`, interpretations, verification, mark awards, skill evidence, BKT | New tables, additive |
| Knowledge | Objectives MOD-01..11 YAML (flat DAG) | Ontology nodes/edges/rules/misconceptions, release importer | New content + importer; objectives table retained |
| Auth/errors | Clerk JWT, `{error:{code,message}}` | same | Reuse as is |
| Frontend | plain `<input>`, no tests | MathLive-style editor, Vitest/Playwright | New workings editor; add Vitest |
| Docker | none | compose: web, api, lean, db | New |
| Env | `backend/.env`, pooled/unpooled Neon URLs | same | Keep; add `.env.example` entries |

Other notes: venv `pyvenv.cfg` still points at the old `flexa` path, so the restructure must rebuild the venv. `backend/claude_plan.md` is empty. Everything is `draft` review status. I have not run the baseline tests; M0 does that first.

## M0: audit and reproducibility (no behaviour change)
1. **Baseline first, before moving anything.** Run `pytest -q`, `alembic check`, `npx tsc --noEmit`, `npm run lint`, `npm run build`. Record pre-existing failures in `docs/baseline.md`.
2. **Restructure in one isolated commit per move, with `git mv`** so history is kept:
   - `backend/` → `apps/api/` (Python package stays `app` for now; the rename to `grasp` is deferred as a separate, optional step to avoid churn).
   - Root Next.js (`app/`, `components/`, `lib/`, `proxy.ts`, `package.json`, `next.config.ts`...) → `apps/web/`.
   - Update `CLAUDE.md`, `README.md`, `AGENTS.md`, `.gitignore`, and commands. Re-run baseline after each move and confirm results are identical.
   - Rebuild `apps/api/.venv` (the old one points at `flexa`).
   - No `.env` files are moved into git; real env files stay untracked. No DB resets or destructive migrations.
3. **Docker Compose** (`compose.yaml`): `db` (postgres, named volume, healthcheck), `api` (Dockerfile, healthcheck on `/api/v1/health`), `web` (Dockerfile), `lean` placeholder profile. Resource limits; internal network. `.env.example` with placeholders only. Local setup works without Neon or any paid account.
4. **Real-Postgres test path**: run `alembic upgrade head` and the existing seed against the compose `db`, as a migration-safety check (SQLite remains the fast unit path).
5. **Lean smoke** (`services/lean/`): pinned `lean-toolchain` + a minimal Lake project proving `grasp_distribute` with `ring`; a `docker build` check. Timeboxed: if Mathlib build is too heavy for this machine, report it and stop rather than work around.
6. `docs/audit.md` (this table, expanded), `docs/progress.md` handover (the brief asks for one; `PROGRESS.md` remains and gets a new section).

Exit: identical baseline results, `docker compose up` healthy, Lean smoke result reported honestly.

## M1: smallest vertical slice (linear equations)
All new code is additive; existing modelling practice is untouched.

**Mathematics (`app/mathematics/`)**
- `ast.py`: frozen, whitelisted nodes (`Num` as `Fraction`, `Var`, `Add`, `Mul`, `Neg`, `Div`, `Pow` with integer exponent), `Equation`, `MathState` (variables, domain=real, assumptions, statements, goal, `schema_version`). Deterministic canonical serialisation + hash.
- `parse.py`: tokeniser to the AST (extending the safe approach in `engine/expr.py`; no eval); keeps surface text separately from the canonical form.
- `normalise.py`: exact polynomial normal form for linear/degree-≤2 (rational coefficients).
- `rules.py`: typed rule contract (id, revision, kind: identity/equivalence/implication, side conditions) with the seed set: `distribute_left`, `add_both`, `subtract_both`, `multiply_both(k≠0)`, `divide_both(k≠0)`, `collect_like_terms`. Rule matching proposes *multiple* candidates from a before/after diff.

**Verification (`app/verification/`)**
- `contract.py`: versioned request/response (`VERIFIED | DISPROVED | UNVERIFIED | EXECUTION_ERROR | TIMEOUT`), claim semantics, reason codes, verifier id + version, latency.
- `exact.py`: the Python exact-rational verifier. It is reported as `verifier="python-exact"`, never as kernel-checked. Equation equivalence is decided by exact solution-set comparison. Squaring, dividing by a possibly zero expression, and non-linear steps return UNVERIFIED with a reason (the `x²=9 → x=3` case returns DISPROVED with counterexample x=-3 where supported). Failed search never means DISPROVED; timeouts never penalise.
- `lean_client.py` stub conforming to the same interface, disabled by default.

**Persistence (migration `0005_workings.py`, additive, no drops)**
`attempts`, `attempt_steps` (unique `(attempt_id, sequence)` and `(attempt_id, client_step_id)`), `step_interpretations`, `verification_results`. Ownership by internal `user_id`. Evidence idempotency key from `client_step_id`.

**API (`api/v1/workings.py`, existing auth/error conventions)**
`POST /attempts`, `POST /attempts/{id}/steps`, `GET /attempts/{id}`, with ownership checks, request size limits, and no answer-key leakage. Raw Lean source in payloads is rejected as invalid input.

**Content**: one original question family (`3(x+2)=21` variants) generated by a template using the derive-don't-filter rule from CLAUDE.md, with both solution paths verified.

**Tests (pytest, SQLite and real Postgres)** map to the brief's acceptance table: both valid paths; `3x+2=21` not equivalent (candidate misread only as a hypothesis); locally valid steps after a wrong line; `x²=9→x=3`; divide by 0/unknown expression; duplicate submit gives one step; another user's attempt gives 404/403; parser edge cases; verifier timeout and malformed response give a pending/unverified result with no penalty.

Out of M1 (stated as limitations): marking engine and workings editor (M2), BKT/diagnosis (M3), classifier and teaching (M4), real Lean verification.

## Risks / decisions to flag
- Restructure touches every path in docs and commands; done as separate commits with the baseline re-run, and no commit without the user asking.
- Lean/Mathlib build size and time on this Windows/OneDrive machine; OneDrive path locking (`.next` EPERM) may affect Docker bind mounts. If so, report it and suggest moving the repo out of OneDrive.
- `student_progress` table is intentionally unused today; BKT in M3 should build new projection tables rather than reuse it, unless you say otherwise.

## Verification
`pytest -q` (api), `alembic upgrade head` and `alembic check` against compose Postgres, `npx tsc --noEmit`, `npm run lint`, `npm run build`, `docker compose up --wait`, Lean smoke build. Report exactly what ran and what didn't.
