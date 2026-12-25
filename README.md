# Grasp

Grasp is a student-facing A-level Maths practice platform. Its first learning domain is **Pearson Edexcel A level Mathematics (9MA0) → Pure Mathematics → mathematical modelling, excluding calculus**: linear, quadratic and trigonometric modelling, and interpreting and evaluating models. (Calculus is part of the qualification; it is just outside this first question bank.)

A student picks a modelling task, answers it in structured parts (variables, equation, solutions, interpretation), and gets step-by-step feedback and a worked solution. Each marked step is recorded as evidence against the modelling skill it shows.

> Grasp was previously called Flexa. The Git remote, local folder, Neon project and Clerk application may still carry the old name; see "Renaming the repository" below.

## Architecture

```
Next.js 16 (app/, components/, lib/api.ts)  ──Clerk JWT──▶  FastAPI /api/v1 (apps/api/app)
                                                               │
             content (YAML, versioned) ──validated──▶  engine (deterministic Python)
             apps/api/content/objectives                  app/engine/templates/*.py
             apps/api/content/scenarios                   generator · validation · marking
                                                               │
                                                     Neon Postgres (SQLAlchemy + Alembic)
```

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS, small UI primitives in `components/ui/`, Clerk for sign-in. Pages: account overview `/`, topic menu `/practice` (and `/practice/[topic]`), `/progress`, `/settings`. All backend calls go through `lib/api.ts` with the Clerk session token.
- **Backend:** FastAPI modular monolith, versioned REST (`/api/v1`), structured errors `{"error": {code, message, details?}}`. Clerk session JWTs are verified server-side (`app/core/auth.py`); the backend never trusts a client-supplied user id.
- **Database:** Neon Postgres via SQLAlchemy 2 and Alembic (pooled URL for the app, direct URL for migrations).
- **No LLM at runtime.** Parameter generation, constraints, solutions, validation and marking are deterministic Python.

### Core concepts (kept separate)

| Concept            | Where                                                               | Notes                                                                                                                                       |
| ------------------ | ------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| Learning objective | `apps/api/content/objectives/modelling.yaml` → `learning_objectives` | MOD-01..MOD-11, Grasp-internal ids (not Edexcel ids); success criteria, prerequisites (a DAG), domains, evidence types, Edexcel `spec_refs` |
| Question template  | `apps/api/app/engine/templates/*.py` (code, no table)                | Typed params, constraints, prompt rendering, solution, answer spec, step marking, validation, review status; immutable `(id, version)`      |
| Scenario           | `apps/api/content/scenarios/*.yaml` (versioned YAML, no table)       | Context + wording slots, explicit compatible template versions, assumptions, narrowing-only parameter bounds, review status                 |
| Generated instance | `question_instances` + `question_instance_objectives`               | Template + scenario ids/versions, seed, parameters, prompt, expected answer, worked solution, validation results, objective tags            |
| Student evidence   | `student_evidence` + `evidence_objectives`                          | Structured response, overall + per-step marking, hints used, attempt number, time; per-objective outcome                                    |

`student_progress` (a per-objective rollup table) exists but nothing writes to it yet: Grasp shows evidence counts, not a mastery estimate.

### Templates

| Template            | Domain        | Edexcel 9MA0 refs     | Marked steps (objective)                                                                                             |
| ------------------- | ------------- | --------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `QUAD-RECT-AREA`    | quadratic     | 2.3, OT3.1, OT2.3     | define variables (MOD-02), form equation (MOD-05), solve (MOD-07), reject negative root (MOD-09), interpret (MOD-08) |
| `LIN-TWO-POINT`     | linear        | 3.1, OT3.2–3.4        | gradient (MOD-07), equation (MOD-05), gradient meaning (MOD-08), prediction (MOD-07), reliability (MOD-10)           |
| `TRIG-WHEEL-HEIGHT` | trigonometric | 5.9, 5.7, 2.11, OT3.5 | features (MOD-01), model (MOD-05), solve (MOD-07), times in first revolution (MOD-09), assumption (MOD-04)           |

Thirteen scenarios cover gardens, workshops, marquees, sports grounds, taxi fares, °C→°F, phone plans, a cyclist, Ferris and observation wheels and a mill waterwheel. `spec_refs` are references for teachers, not a claim of complete specification coverage.

**Review status.** Templates and scenarios start as `draft`. Only `approved` content is served outside `ENVIRONMENT=development`. Every item is currently `draft`: a teacher must review it before production. **Set `ENVIRONMENT=production` when deploying**, because the default is `development`.

### Topics and adaptive practice

Students choose a topic (`apps/api/content/topics/topics.yaml`, synced by `python -m app.seed`), each labelled GCSE and/or A Level; templates and question families are only what generate its questions. Estimates about a student are made only after they turn adaptive practice on in `/settings`, only from work done while it is on, and are deleted when they turn it off.

### Step-by-step workings, diagnosis and hints

The algebra topics take solutions one line at a time (linear equations with a bracket, and expansions), checks each line, marks against a versioned rubric, keeps cautious skill estimates and can suggest the next question. Design, limits and measured (synthetic-only) results: [docs/diagnosis.md](docs/diagnosis.md). Open questions: [docs/research-needed.md](docs/research-needed.md).

```powershell
# from apps/api
.venv\Scripts\python.exe -m app.diagnosis.rebuild            # rebuild beliefs from stored work
.venv\Scripts\python.exe -m app.diagnosis.simulate           # synthetic mechanics check
.venv\Scripts\python.exe -m pip install -r requirements-ml.txt  # only for the classifier baseline
.venv\Scripts\python.exe -m app.interpretation.benchmark
```

## Run with Docker (local Postgres + API)

Compose reads the repo-root `.env` (git-ignored). The only required value is `POSTGRES_PASSWORD`; choose your own, letters and digits only. `.env.example` lists the optional ones. If `neon env pull` rewrites `.env`, add the line back (compose stops with a clear "set POSTGRES_PASSWORD" message if it is missing). The `api` container always uses the local `db` service, never a Neon URL.

```powershell
docker compose up -d --build --wait db api      # API on http://localhost:8000, Postgres on localhost:5433
docker compose exec api python -m alembic upgrade head
docker compose exec api python -m app.seed
docker compose logs -f api                      # follow logs
docker compose down                             # stop; data is kept in the grasp_pgdata volume
docker compose down -v                          # stop AND delete the local database
```

Postgres is published on host port 5433 (set `DB_HOST_PORT` in `.env` to change it), so it does not clash with a PostgreSQL service already using 5432. Changing `POSTGRES_PASSWORD` after the volume exists does not change the stored password: run `docker compose down -v` first (this deletes the local data). The web app is optional: `docker compose --profile web up -d --build` needs the Clerk keys in `.env`; for development, `npm run dev` from `apps/web/` is simpler.

Enable the commit-time secret check once per clone: `git config core.hooksPath .githooks`.

## Run locally

```powershell
cd apps\web; npm install; cd ..\..
python -m venv apps\api\.venv
apps\api\.venv\Scripts\python.exe -m pip install -r apps\api\requirements-dev.txt  # app plus test tools
```

Configure `apps/api/.env` (or the repo-root `.env` written by `neon env pull`) and `apps/web/.env.local`; see `apps/web/.env.example` and `apps/api/.env.example` (`DATABASE_URL`, optional `DATABASE_URL_UNPOOLED`, `FRONTEND_URL`, `CLERK_ISSUER`; `NEXT_PUBLIC_API_URL`, Clerk keys). The web app defaults to the same-origin `/api-proxy` route, which avoids browser access to the backend's `localhost` address. It forwards to `API_PROXY_TARGET` (default `http://127.0.0.1:8000`), which is fixed when the app is built, so rebuild after changing it. Then, from `apps/api/`:

```powershell
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m app.seed            # sync the objective catalogue
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

In a second terminal, from `apps/web/`: `npm run dev`, then open `http://localhost:3000`.

## Generating questions

From `apps/api/`:

```powershell
.venv\Scripts\python.exe -m app.engine.cli list                                   # templates and their scenarios
.venv\Scripts\python.exe -m app.engine.cli generate QUAD-RECT-AREA --count 20 --show
.venv\Scripts\python.exe -m app.engine.cli generate LIN-TWO-POINT --scenario SCN-LIN-TEMPERATURE --count 20
.venv\Scripts\python.exe -m app.engine.cli generate TRIG-WHEEL-HEIGHT --count 20 --save   # persist to the DB
```

Each instance is a pure function of (template id + version, scenario id + version, seed). Generation picks independent values and derives dependent ones, so a clean, valid solution is guaranteed. Every instance must pass all validation checks before it is used, otherwise generation raises.

API under `/api/v1` (Clerk token required): `GET /objectives`, `GET /templates`, `POST /practice/instances` (`template_id`, `scenario_id`, `seed` all optional), `GET /practice/instances/{id}`, `POST /practice/instances/{id}/attempts`, `GET /practice/evidence/summary`.

## Adding a template

1. Create `apps/api/app/engine/templates/<name>.py` with a subclass of `QuestionTemplate[Params, Slots, Response]` (`app/engine/base.py`):
   - Pydantic models: strict `Params` (sampled fields need `ge`/`le`; mark dependent ones `json_schema_extra={"derived": True}`), `Slots` (scenario wording) and `Response` (the structured answer);
   - `constraints`, `marking_criteria` (step → objective), `response_fields`, optional `hints`, `spec_refs`, `default_scenario`;
   - methods `sample(rng, bounds)`, `render_prompt`, `expected_answer`, `worked_solution`, `mark`, `difficulty`, and optional `fields(slots)` and `checks` (template-specific validation).
2. Decorate it with `@register` and import it in `app/engine/templates/__init__.py`.
3. Add at least one scenario that lists it under `compatible_templates`.
4. Add tests modelled on `tests/test_quadratic_template.py`, and run the CLI for 20+ seeds per scenario.
5. Never change a published `(id, version)`; bump `version` instead, so stored instances stay reproducible.

The generic pipeline rejects a template whose expected answer isn't marked fully correct, whose objectives aren't in the catalogue, or whose marking doesn't assess its primary objective.

## Adding a scenario

Add an entry to a YAML file in `apps/api/content/scenarios/`: id `SCN-…`, version, description, entities, relationships, assumptions, presentation, `review_status`, and for each compatible template version its `slots` and optional `bounds`. The library is validated at load against the template registry: slots must fit the template's `Slots` model, and bounds may only narrow parameter ranges. Wording must not reveal the model or a solution; the per-template checks enforce this for each generated prompt.

## Browser tests

Playwright, from `apps/web/`: `npm run test:e2e`. It starts its own throwaway API (SQLite file `apps/api/e2e-test.db`, never Neon or Docker) on port 8100 and its own web server on port 3100 in `.next-e2e`, so it does not clash with a dev server you have open. First time only: `npx playwright install chromium`.

- Signed-out tests always run.
- `visual.spec.ts` compares the main pages with stored screenshots at 360, 768, 1024 and 1440px. See `DESIGN_SYSTEM.md` for the design and for updating them.
- Signed-in scenarios (both solution routes, wrong line, resume, finish, keyboard entry, unreadable input) need a Clerk test user in the development instance. Set `E2E_CLERK_USER` and `E2E_CLERK_USER_PASSWORD` in `apps/web/.env.local` (git-ignored; never print or commit them). Without them these scenarios are skipped. Create the user with `npx clerk@latest users create --username <name> --password <random> --yes` (this instance signs in by username, not email).

## Quality checks

```powershell
cd apps/web
npm run lint
npx tsc --noEmit
npm run build
cd ../api
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m alembic check
```
