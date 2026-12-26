# M6 implementation plan

**Status: all phases were built by 26 December 2026.** The work is on branches and waits for the owner's review before it goes to `main`. All content stays `draft` until a teacher approves it.

| Phase | Result |
|---|---|
| 0 to 2 | Done, on `main` |
| 3. Pilot | Done. Quadratic graphs are on `main`; gradients, stationary points, optimisation and joined topics are on branches |
| 4. Evaluation | Done: `M6_EVALUATION_REPORT.md` |
| 5. Selection and evidence | Done: level rule for opted-in students, mixed practice, objective to skill map, offline comparison. The confidence rule was not changed |
| 6. Expansion guide | Done: `EXPANSION_GUIDE.md` |

D1, D2 and D5 were approved on 25 December 2026. For D6, the project owner, a maths tutor, will review some content until a teacher is found. D3 and D4 follow the recommendations. The rest of this file is the plan as it was written.

What phase 0 changed:

- Confidence rises more slowly the more an answer resembles earlier work (table below). At first repeats counted for nothing; the owner then asked for a much smaller rate instead.
- Per-objective counts on the Progress page use first answers only.
- `GCSE-PERCENT`, `GCSE-FACTORISE` and `QUAD-RECT-AREA` have corrected version 2s. Version 1 is untouched, so stored questions still open and are marked as before.
- A question answered recently is not given again, whether or not adaptive practice is on. The privacy policy says so.
- New tests: `test_independent_answers.py` (SymPy, tests only), `test_published_versions.py` and `test_evidence_eligibility.py`.

| Correct answers needed for "secure" | Before | Now |
|---|---|---|
| Topic, all questions of one kind | 5 | 13 |
| Topic, five different kinds | 5 | 5 |
| Topic, the same question repeated | 5 | Never |
| Skill shown once per question, one kind | 3 | 7 |
| Skill, the same equation repeated | 3 | Never |

The rates (a third for similar, a fifth for each repeat, a fifth with a hint) are hand-chosen, not calibrated. The label thresholds did not change, but they now apply to total weight. Phase 5 should compare this with alternatives. F-numbers refer to `docs/M6_ARCHITECTURE_AUDIT.md`.

## Approach in one paragraph

Keep the engine and add a layer in front of it. A new **problem family** builds a structured `Problem` (objects, relationships, givens, unknowns, reasoning steps), and an adapter turns it into the `QuestionTemplate` the API, storage and marking already understand. Existing templates keep working unchanged. Diversity and fingerprints are then measured on the structure, never on the wording.

## What exists and what is missing

| Capability | Today | Needed |
|---|---|---|
| Reproducible, versioned generation | Yes | Reuse |
| Backward generation | Partly: templates derive from chosen answers | Make direction explicit |
| Exact algebra | One variable, degree 4 | Derivative, integral, evaluation, stationary points |
| Problem structure separate from text | No | `Problem` specification |
| Several tasks per skill | No | Families with variants |
| Graphs and tables | No | One accessible display component |
| Independent answer checking | Hand-written templates only | All new families |
| Structural fingerprint and metadata | No | Versioned metadata and diversity report |
| Question in several topics | Blocked | Relax topic rules |
| Evidence eligibility | Consent and help on workings lines only | Also repeats and shown solutions |
| Skills linked to objectives | No | Explicit map |

## Decisions needed

| # | Decision | Recommendation |
|---|---|---|
| D1 | Fix the evidence faults (F1, F2, F4, F5) before building? | **Yes.** New questions would feed the same faulty evidence. The confidence formulas would not change, only which answers count |
| D2 | SymPy: live service or tests only? | **Tests only.** Measured: 79 MB installed, 37 MB extra memory, 0.27 s to import, 2 to 4 ms per operation. Affordable, but the pilot needs only polynomials, which `app/mathematics` does exactly. As a test tool it is a truly independent check |
| D3 | Where does problem metadata live? | **One nullable, versioned JSON column on `question_instances`** (migration 0014, additive). It describes questions, not people |
| D4 | Merge objectives and skills? | **No, map them.** Merging would rewrite stored evidence |
| D5 | May question choice use a student's recent history when adaptive practice is off? | **Only to avoid repeating the same question.** Anything that infers ability stays behind the opt-in. This may need a line in the privacy notice, so it is your decision |
| D6 | Who reviews pilot content? | **A teacher.** All content is `draft` today. The pilot can be built and tested without review, but not released |

## Architecture

```
Problem family ──builds──> Problem ──checked by──> independent check
                              │
                              ├──> prompt, answers, worked solution, marking
                              ├──> metadata + structural fingerprint
                              └──> adapter ──> QuestionTemplate ──> existing API, storage, marking
```

- **Representation:** small typed, immutable Python classes using the existing expression tree. Reasoning is a small directed graph of named operations ("differentiate", "set equal to zero", "solve quadratic"). No general constraint solver: families choose values that satisfy their constraints by construction.
- **Four things kept apart:** how a problem was built, one valid solution, other accepted solutions, and what the student actually showed.
- **Composition is explicit.** Families declare what they need and produce. Compatible pairs are listed and tested; nothing is combined just because it can be.
- **Fingerprint:** a hash of the reasoning graph, the form of the relationships, the direction, the representation and what is asked. Numbers and context are excluded. It supports the five levels in M6.6, from exact duplicate to different reasoning. It cannot show that two problems feel different to a student, and the documentation will say so.

## Phases

Each phase ends with passing tests and a review point.

| Phase | Covers | Work | Depends on | Complexity |
|---|---|---|---|---|
| **0. Trustworthy evidence** | D1 | Stop counting answers after the solution has been shown; count one question once; new versions of `GCSE-PERCENT`, `GCSE-FACTORISE` and `QUAD-RECT-AREA`; permanent independent answer tests | D1 | Small to medium |
| **1. Foundations** | M6.3, M6.4 | `Problem` types; calculus and evaluation in `app/mathematics`; one polynomial writer; adapter; SymPy and Hypothesis as test tools | Phase 0, D2 | Medium |
| **2. First family, end to end** | part of M6.5, M6.6 | Quadratics from roots, forward and backward; metadata, fingerprint, migration 0014 | Phase 1, D3 | Medium |
| **3. Pilot** | M6.5, M6.9 | Remaining pilot families; composition rules; graph and table display | Phase 2 | Large |
| **4. Evaluation** | M6.6, M6.10 | Large seeded samples, diversity report, benchmarks, `M6_EVALUATION_REPORT.md` | Phase 3 | Medium |
| **5. Selection and evidence** | M6.7, M6.8 | Practice modes; rule-based choice; objective–skill map; experimental diversity-aware evidence compared offline with the current model | Phase 4, D4, D5 | Large |
| **6. Expansion guide** | M6.11, M6.12 | Repeatable process, final documentation | Phase 5 | Small |

**Go/no-go after phase 2.** If one family costs far more to write than a template, or its variants are not meaningfully different, the design should change before the pilot.

## Pilot families

Existing topics only. Each family is one structure that supports several tasks.

| Family | Tasks | Shows |
|---|---|---|
| Quadratic and its roots | Solve; build a quadratic from its roots; find a missing coefficient; find the error in a solution | Direct, inverse, construction, error identification, parameters |
| Quadratic graph | Read roots and turning point; match a graph to an equation; write the equation from a graph | Graphical interpretation |
| Gradient of a curve | Find the gradient; find where the gradient has a given value; find an unknown coefficient | Direct, inverse, parameters |
| Stationary points | Find and classify; build a curve with a given turning point | Differentiation combined with quadratics |
| Optimisation in context | Form the model, differentiate, solve, reject impossible values | Modelling, several steps, cross-topic |

Optimisation is new content for Grasp but uses only existing algebra and calculus skills, apart from classifying stationary points, which needs a new objective.

## Acceptance tests

- **Nothing breaks:** all existing backend and browser tests pass. Every stored `(template, version, seed)` still produces the same question.
- **Correctness:** for at least 10,000 seeds per family, every answer agrees with an independent route. No invalid question is served.
- **Marking:** the expected answer, listed equivalent forms and listed wrong answers are all marked correctly.
- **Solvable and unambiguous:** every problem has exactly the solutions its answer lists.
- **Reproducible:** the same version and seed give an identical problem, metadata and fingerprint.
- **Fingerprint:** changing only numbers or context keeps it; changing the direction or reasoning changes it.
- **Diversity:** each pilot family has at least three distinct reasoning structures, confirmed by a reader and not only by the hash.
- **Evidence (phase 0):** the two reproductions in F1 and F2 become tests, and no longer reach "secure".
- **Invalid combinations:** disallowed pairs fail when the application loads, not when a student asks for a question.
- **Performance:** median generation below 5 ms, compared with 0.1 to 0.4 ms today. Memory is recorded.
- **Consent:** with adaptive practice off, no estimate is made or used.

## Risks

| Risk | Response |
|---|---|
| Over-engineering the representation | Build one family fully before generalising; go/no-go after phase 2 |
| Variety that is only cosmetic | Measure structure; have a teacher review samples |
| Some students see "secure" become "not enough to say yet" after phase 0 | Correct, but visible. No public users yet, so this is the cheapest time |
| Changing published templates breaks old questions | New versions beside the old ones, never edits |
| Fingerprint treated as proof of learning value | Document its limits beside every metric |
| Diversity-aware evidence looks better only in simulation | Report it as mechanics; keep the current model until real evaluation |
| Graphs exclude some students | Every graph needs a text or table equivalent before release |
| Teacher review becomes the bottleneck | Keep the pilot small; agree a reviewer early |

## Outside this milestone

Mass curriculum expansion, deployment, real student data, calibrating the model on students, Lean for the pilot, and any language model in the live service. Lean is not proposed because exact polynomial arithmetic plus SymPy tests cover the pilot's mathematics.
