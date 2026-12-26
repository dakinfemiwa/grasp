# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

@AGENTS.md

## What this is

Grasp (formerly Flexa) is a student-facing A-level Maths practice platform. The first domain is Edexcel 9MA0 Pure modelling, without calculus: linear, quadratic and trigonometric models. It now also covers GCSE topics, calculus, logarithms and sequences (`apps/api/content/topics/topics.yaml`). The repo has two parts: a Next.js 16 frontend in `apps/web/` and a FastAPI backend in `apps/api/` (the Python package is still named `app`). `neon.ts` and `.neon` stay at the repo root for the Neon CLI. `docs/` holds the audit, baseline and handover notes. `README.md` is the main reference. `PROGRESS.md` records stage history and decisions. `instructions.md` is the original product brief.

The Git remote, local folder, Neon project and Clerk app may still use the old name "Flexa". Leave those external names unchanged.

## Commands

Windows / PowerShell. The backend venv is `apps\api\.venv`.

Run these from `apps/web/` (frontend):
```powershell
npm run dev            # http://localhost:3000
npm run lint
npx tsc --noEmit
npm run build          # if OneDrive locks .next (EPERM), delete .next and retry
```

Run these from `apps/api/`:
```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest tests/test_trig_template.py -q          # one file
.venv\Scripts\python.exe -m pytest -q -k "negative_root"                   # by name
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m alembic check                                  # model/migration drift
.venv\Scripts\python.exe -m app.seed                                       # sync objective catalogue YAML -> DB
.venv\Scripts\python.exe -m app.engine.cli list
.venv\Scripts\python.exe -m app.engine.cli generate QUAD-RECT-AREA --count 20 --show [--scenario SCN-…] [--save]
```

Browser tests are in `apps/web/e2e` (`npm run test:e2e`). Backend tests need `requirements-dev.txt` (SymPy is for tests only: never import it in the app). They use in-memory SQLite (`tests/conftest.py` sets `DATABASE_URL=sqlite://` before the app is imported). They also sign Clerk-shaped JWTs with a local RSA key through the `make_token` fixture and override the token verifier, so they need no network, Postgres or Clerk.

## Architecture

```
Next.js (app/, components/, lib/api.ts) --Clerk Bearer JWT--> FastAPI /api/v1 (apps/api/app)
   content YAML (apps/api/content) --validated--> engine (apps/api/app/engine) --> Neon Postgres (SQLAlchemy 2 + Alembic)
```

**No LLM at runtime.** Parameter generation, validation and marking are deterministic Python. The original brief asked for this logic in TypeScript, but it was deliberately placed in the Python backend.

### Five concepts, kept separate
- **Learning objectives** (MOD-01..MOD-11, Grasp-internal ids, not Edexcel ids). The source of truth is `apps/api/content/objectives/modelling.yaml`, validated by `app/catalogue/schema.py`: prerequisites must form a DAG, and every problem is reported at once. `python -m app.seed` syncs the YAML into `learning_objectives` and `objective_prerequisites`.
- **Question templates** are code in `apps/api/app/engine/templates/*.py` and have no DB table. Each is a subclass of `QuestionTemplate[Params, Slots, Response]` (`engine/base.py`), registered with `@register` and imported in `templates/__init__.py`. Each `(id, version)` is immutable once published: to change a published template, register a new `version` beside the old one so stored instances stay reproducible (`tests/test_published_versions.py` enforces this). New questions use `latest_templates()`.
- **Scenarios** are versioned YAML in `apps/api/content/scenarios/` and have no DB table. When loaded, they are cross-validated against the template registry (`engine/scenarios.py`): slots must fit the template's `Slots` model, and `bounds` may only narrow parameter ranges, never on derived params.
- **Question instances** (`question_instances` + `question_instance_objectives`): each is a pure function of (template id+version, scenario id+version, seed). `engine/generator.py`'s RNG is seeded from `"{id}:v{version}:{seed}"` and ignores the scenario, so scenarios affect sampling only through bounds. `generate()` / `build()` run the generic checks and then `template.checks()`, and raise rather than return an invalid instance. One generic check requires the template's own expected answer to be marked fully correct.
- **Student evidence** (`student_evidence` + `evidence_objectives`): per-step marking rolls up to a per-objective outcome (`services/practice.py`). `student_progress` exists, but nothing writes to it on purpose. The UI shows evidence counts and explicitly says they are not a mastery estimate. Don't add mastery or prerequisite diagnosis unless asked.

### Pedagogy
**Read `PEDAGOGY.md` before changing question generation, selection, hints, feedback or anything that estimates what a student knows.** Repeated success on near-identical questions is not evidence of broad mastery, and work done after help or after seeing the solution is not independent success. Similar, repeated and helped answers raise an estimate at much smaller rates, set only in `app/diagnosis/exposure.py`. `docs/M6_ARCHITECTURE_AUDIT.md` lists where the code does not meet the rest yet; `docs/M6_IMPLEMENTATION_PLAN.md` has the plan and status.

### Problem families (`docs/M6_GENERATION_ARCHITECTURE.md`)
New question types should be `ProblemTemplate`s (`app/problems/`): describe the structure as a `Problem`, and make `verify` check it from the printed equations, not from hidden values such as chosen roots. Each needs a SymPy reader in `tests/test_independent_answers.py`. `python -m app.problems.report` measures variety. Never return `problem_metadata` to students: it names the method. A question that joins topics uses `chain` from `app/problems/compose.py`, which only accepts approved pairs. **To add a topic, follow `docs/EXPANSION_GUIDE.md`.** Rate difficulty by ideas to connect (`docs/M6_DIFFICULTY_REVIEW.md`).

### Generation design rule
Templates sample independent values and **derive** the dependent ones, so a clean solution is guaranteed. For example, pick a width and a difference, then compute the area. Never randomise every value and filter afterwards. Derived params are marked with `json_schema_extra={"derived": True}`.

### Answer parsing
`engine/expr.py` is a safe, whitelisted tokenizer and AST compiler, not a CAS. It handles implicit multiplication, powers up to 4, and opt-in `sin`/`cos` in degrees (brackets required). To decide whether two equations or relations match, it evaluates them numerically at fixed sample points. Students answer in structured fields only. Free-form working is never marked. Also DO NOT commit or push ANY API keys or passwords. Enable the guard once per clone with `git config core.hooksPath .githooks` (`.githooks/pre-commit` blocks staged env files and key-shaped strings). Compose reads `POSTGRES_PASSWORD` from the git-ignored root `.env`; never give it a default in `compose.yaml`.

### Workings (step-by-step solutions)
Separate from the structured-answer flow above. `app/mathematics/` (AST, parser, exact polynomials, rule matching) must stay independent of the database and curriculum. `app/verification/` is the versioned verifier contract: today `ExactVerifier` (Python, exact rationals, not kernel-checked); Lean is a later second implementation. A failed proof search is never DISPROVED and a verifier error/timeout is never a student error. Students never receive counterexamples. Endpoints are under `/api/v1/workings` (attempts, steps, finish). Marking is `app/workings/rubric.py`: a pure, versioned function of stored evidence; checker failures are `pending`, never lost marks. Each finish stores an append-only `workings_mark_runs` row (`python -m app.workings.remark` re-marks with a new rubric version). The student page is `/workings` in `apps/web`.

### Diagnosis, interpretation, teaching (`docs/diagnosis.md`)
`app/diagnosis/` turns verified/disproved lines into append-only evidence; skill and misconception beliefs are projections rebuilt from it (`python -m app.diagnosis.rebuild`). Content: `content/knowledge/` (hashed onto every event) and `content/teaching/`. Students get coarse labels, never probabilities. Question families live in `app/workings/families.py` (`equation` and `expand`); use `step.demonstrated`, not `step.interpretations`, for what a line shows (the latter also holds the student's claim). `app/interpretation/`: `INTERPRETER=grammar` stays off by default until the human held-out set has been measured; never tune on that set.

### Topics, overview and the adaptive opt-in
The practice menu is `apps/api/content/topics/topics.yaml`, synced to the `topics` table by `python -m app.seed`. Templates and question families only generate questions for a topic; each belongs to exactly one, unless its template sets `joins_topics`. `/` is the account overview, `/practice/[topic]` is where students practise, and `/workings` redirects there. Adaptive tracking is off by default: anything that infers something about a student must go through `app/diagnosis/consent.py` and use only rows marked `profiling_eligible`.

With it on, `app/diagnosis/choose.py` picks the level of the next question. `/practice/mixed` mixes topics the student picks and hides the skill names until the answer is marked.

### Agreement gate
`get_current_user` refuses users who have not agreed (403 `AGREEMENT_REQUIRED`); only `/me` and `/me/agreement` use `get_identity`. A material change to `/terms` or `/privacy` means bumping `AGREEMENT_VERSION` in `app/core/agreement.py`. Tests treat new users as agreed unless marked `new_user`.

### Data rights and retention
Any new table about a user must cascade from `users.id` and be added to `export_account` (`app/services/accounts.py`). Accounts unused for 12 months are deleted by `app/retention.py`, only when `RETENTION_DELETE_ENABLED=true`.

### Backend conventions
- Rate limits and the body-size cap live in `app/core/ratelimit.py` (`limited(...)` dependency replaces `get_current_user` on write routes). The limiter is per-process; tests clear it via an autouse fixture.
- `app/main.py` holds `create_app()`. `app/api/v1/router.py` is the single versioned router.
- Every error has the shape `{"error": {code, message, details?}}` (`core/errors.py`). The frontend's `ApiError` and `describeApiError` in `lib/api.ts` mirror it.
- Auth (`core/auth.py`) verifies Clerk RS256 session JWTs against JWKS: `iss` must equal `CLERK_ISSUER` and `azp` must be in `FRONTEND_URL`. `get_current_user` gets or creates a user by `sub`. Never accept a client-supplied user id.
- Review status: content is `draft` → `reviewed` → `approved`. Drafts are served only when `ENVIRONMENT=development`, which is the default. Everything is currently `draft`.
- Settings (`core/config.py`) read `apps/api/.env` first, then the repo-root `.env` written by `neon env pull`. Later files win, and real env vars beat both. The app uses the pooled `DATABASE_URL`. Alembic uses `DATABASE_URL_UNPOOLED`. `postgres://` URLs are rewritten to `postgresql+psycopg://`.
- DB enums are VARCHAR + CHECK, not native PG enums; the Python values are in `app/models/enums.py`. Migrations are hand-numbered (`0001_…` to `0016_…`). Destructive steps refuse to run when tables contain data.

### Frontend conventions
- Next.js 16 conventions apply. `proxy.ts` replaces `middleware.ts` and protects `/`, `/practice`, `/progress`, `/workings` and `/settings` with Clerk. In Clerk v7, `<SignedIn>`/`<SignedOut>` are gone; use `<Show when=…>`.
- All backend calls go through `apiFetch` / `practiceApi` in `lib/api.ts`. Its types mirror the backend Pydantic schemas in `apps/api/app/schemas/`, so update both together. Client components get the token through `useWithToken()` (`lib/use-practice-api.ts`).
- **Read `DESIGN_SYSTEM.md` before changing anything visual.** It is the approved design: do not restyle, add an accent colour or swap fonts unless asked. Tokens are in `app/globals.css`; components never use raw hex values. Every page uses `PageShell`.
- Show maths through `components/maths/notation.tsx` (`Expression`, or `MathText` for prose), never as raw text. It typesets only: it must not judge an answer. It displays a true minus sign (U+2212) and some non-breaking spaces, so tests that read maths from the page must allow for both (`questionText` in `e2e/helpers.ts`).
- The catalogue's domain headings come from `lib/curriculum.ts` (topic slug → domain). A topic missing from it is listed under "Other topics".
- UI primitives are in `components/ui/` (shadcn-style, Tailwind v4). The practice form is generated from each template's `response_fields` (choice, expression, equation, number, number_list).

## Adding a template (summary; full steps in README)
For a question that is a set of independent answer boxes, subclass `StepTemplate` (`app/engine/steps.py`) and declare `parts`; see `templates/gcse.py`.

1. Create `templates/<name>.py`. Define Pydantic `Params` (sampled fields need `ge`/`le`), `Slots` and `Response`, plus `constraints`, `marking_criteria` (step → objective), `response_fields`, `spec_refs` and `default_scenario`. Implement `sample`, `render_prompt`, `expected_answer`, `worked_solution`, `mark`, `difficulty`, and optionally `fields` and `checks`.
2. Decorate it with `@register` and import it in `templates/__init__.py`.
3. Add at least one scenario that lists it under `compatible_templates`.
4. Add tests modelled on `tests/test_quadratic_template.py`. `test_every_template_is_wired_to_the_library` checks that the wiring is in place.
