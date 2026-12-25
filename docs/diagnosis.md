# Diagnosis, interpretation and teaching (M3, M4)

Nothing here is validated on students. Every number in the content is a hand-chosen heuristic.

## Flow
A stored line (`workings_steps`) -> `app/diagnosis/evidence.py` adds one append-only `learning_events` row with
skill and misconception evidence -> `project.py` recomputes that student's beliefs from all of their evidence.
A failure here never fails the line. `python -m app.diagnosis.rebuild` replays anything missing and rebuilds.

## Rules
- Only `VERIFIED` and `DISPROVED` lines are evidence. `UNVERIFIED`, errors and timeouts record nothing.
- Only what the line shows is credited. Several possible operations: shared skills in full, the rest at half
  strength. A first-line answer with no visible method is weak evidence (strength 0.3).
- Skills: BKT (`bkt.py`, `bkt-1`), formulas as in the brief. The learning transition applies only to
  demonstrated, unassisted practice lines.
- Misconceptions: one held / not-held Bayesian update each (`misc-1`). "Not held" covers slips and other
  errors, which simplifies the three-way hypothesis set in the plan. One question counts once.
- A pattern is shown as "worth checking" only with two different questions and probability >= 0.5.
- Similar questions count a third, and each repeat of one question a fifth of the time before (`exposure.py`). A label needs a total weight of 3 (skills) or 5 (topics), so varied work gets there sooner.
- Assisted lines (after a hint; or after a "wrong" message inside a diagnostic question) are kept and move nothing.

## Choosing the next question (`select.py`, `select-1`)
Expected information gain over the probe's misconceptions, weighted up for suspected ones, plus a small bonus
for uncertain skills, divided by cost, minus a penalty for recent repeats. Ties break on probe id. Each choice
is stored in `diagnostic_decisions`. A recommended question is marked `diagnostic` by the server.

`python -m app.diagnosis.simulate` (2000 synthetic students, answers sampled from the model's own tables, so
**mechanics only**), held misconceptions reported after 4 / 8 / 16 questions:
fixed order 20% / 32% / 47%, active 28% / 36% / 59%; not-held reported: 0.1% or less throughout.

## Interpretation
Order: operation picked from the list, then the student's words, else unknown. `INTERPRETER=patterns`
(default) or `grammar`. The claim never changes what the line is credited with, and never changes marks.

`python -m app.interpretation.benchmark`, synthetic dev split (n=110). **Synthetic only, and written by the
same author as the grammar, so it shows the code works, not how accurate it is on students.**

| interpreter | coverage | accuracy of accepted | false acceptance |
|---|---|---|---|
| B0 patterns | 5% | 100% | 0% |
| B1 grammar | 96% | 100% | 0% |
| B2 TF-IDF + logistic regression | 92% | 97.9% | 20% |

B2 is offline only (`requirements-ml.txt`). B3 (sentence encoder) was not run: nothing shows B2/B1 are
insufficient on real data yet. No generative model.

**Held-out test (waiting on a human):** fill the `text` column of
`apps/api/eval/interpretation/held_out_template.csv` (100 rows) in your own words, without looking at
`synthetic.yaml` or `grammar.py`. Save a copy, then run the benchmark with `--held-out <file>`. Do not tune on it.

## Strategy remarks and teaching
`strategy.py` gives qualitative remarks on solved equations (route, repeated states, a shorter checked route
from the bounded search in `app/mathematics/search.py`). They never affect marks.
`content/teaching/interventions.yaml` holds one draft hint, example and contrast per misconception; drafts are
offered only in development, never inside a diagnostic question.

## Acceptance scenarios (brief section 11)
| Scenarios | Where tested |
|---|---|
| 1-4 routes, wrong expansion, locally valid line | `test_workings_api.py`, `test_diagnosis.py` |
| 5-7 squaring, division by zero / unknown, `x/x` | `test_mathematics.py`, `tests/lean` |
| 8-10 answer only, false claim, ambiguity | `test_workings_marking.py`, `test_diagnosis.py`, `test_interpretation.py` |
| 11 phrasing variants | `test_interpretation.py` (synthetic only) |
| 12-14 duplicates, replay, slip vs repeated error | `test_diagnosis.py`, `test_workings_persistence.py` |
| 15-19 ownership, Lean outage, raw Lean, bad questions | `test_workings_api.py`, `test_lean_integration_unit.py`, `test_expand_family.py` |
| 20 one skill mapped to GCSE and A-level points | **Not implemented**: there is no curriculum mapping yet |
| 21 fresh setup and migrations | checked by hand on compose Postgres and SQLite, not automated |

## Known limits
- Beliefs are recomputed from all of a student's evidence on each line; fine now, not at large volume.
- The selector considers only the four authored probes; question seeds differ, structures repeat.
- Detectors recognise single-error lines. An error combined with another step is not attributed.
- Content lives in validated YAML with a release hash, not in PostgreSQL as brief 4.4 describes (agreed).
