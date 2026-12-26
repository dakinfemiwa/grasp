# M6 generation architecture

What M6 built (finished 26 December 2026). Work that is not done is only in the last section. To add a topic, follow `EXPANSION_GUIDE.md`; results are in `M6_EVALUATION_REPORT.md`. `PEDAGOGY.md` sets the principles and `M6_IMPLEMENTATION_PLAN.md` the phases.

## Flow

```
parameters ──problem()──> Problem ──describe()──> metadata + fingerprint ──> question_instances.problem_metadata
                             │
                             ├── verify(): checked again from the printed relationships
                             └── ProblemTemplate ──> existing engine, API, storage and marking
```

| Part | Where |
|---|---|
| Structure of a problem | `app/problems/spec.py` |
| Fingerprint, metadata, similarity | `app/problems/fingerprint.py` |
| Adapter to the template engine | `app/problems/template.py` |
| Diversity report | `python -m app.problems.report` |
| Families | `app/engine/templates/quadratic_family.py`, `quadratic_graph.py`, `gradient_family.py`, `stationary_family.py`, `optimisation_family.py`, `calculus_links.py` |
| Which topics may be joined | `app/problems/compose.py` |
| Level rule for opted-in students | `app/diagnosis/choose.py` |
| Comparison of evidence rules | `python -m app.diagnosis.compare` |
| Objective to skill map | `content/objective_skills.yaml`, `app/catalogue/skill_map.py` |
| Graphs as data | `app/mathematics/graph.py`, drawn by `components/maths/graph.tsx` |
| Exact polynomials and calculus | `app/mathematics/poly.py` |

Older templates did not change. They have no metadata, and count as one structure each.

## Representation

A `Problem` holds what is given, what is unknown, the conditions guaranteed, the reasoning steps, and then the wording and answers. Relationships are the existing exact expression trees. Reasoning steps form a directed graph, because each may use only earlier ones. No constraint solver was needed: values are chosen so that the constraints hold.

These are kept separate:

- `built_from`: how the generator made the question, usually backwards from chosen roots.
- `reasoning`: one valid solution.
- `alternatives`: other valid routes. These are recorded for authors. Marking judges the answer, so it accepts any route.
- What a student showed: never stored here. It comes only from marking.

## Metadata (version 1)

Family, task, form, construction, constraints, operations, alternatives, direction, reasoning type, representation, context, scaffolding, and three keys. Objectives, difficulty, template version and seed already have their own columns. The metadata names the method, so the API does not return it.

| Key | Same when |
|---|---|
| `exact_key` | The task and the numbers match |
| `fingerprint` | The reasoning, representation and shape of the givens match |
| `reasoning_key` | The reasoning, direction and unknowns match |

`similarity()` compares two records: exact, numerical, context, representation or different.

**Limits.** A fingerprint knows nothing about how hard or familiar a question feels. It treats `x² = 5x` and `x² - 5x = 0` as different, although a student may not. It relies on authors naming steps consistently. It cannot establish that two questions are educationally equivalent.

## How it affects confidence

`app/diagnosis/exposure.py` counts a new structure in full, a similar question at a third, and each repeat at a fifth of the time before. For described problems, "similar" means the same fingerprint; otherwise it means the same template or workings family.

## The first family: a quadratic and its roots

| Task | Forms | Direction |
|---|---|---|
| Solve | Standard, rearranged, leading coefficient, common factor, difference of squares | Forward |
| Build an equation | Whole numbers, a fraction, one solution | Backward |
| Find a coefficient | Coefficient of x, constant term | Backward |
| Find the mistake | Wrong sign of roots, divided by x, product not zero, wrong factor signs | Error finding |
| Find the curve | y-intercept, another point | Backward |

That is 16 structures and 15 kinds of reasoning. They are served by the new topic "Quadratic equations", which does not ask the same task twice in a row.

### Measured

| Check | Result |
|---|---|
| Answers solved again from the printed words with SymPy | 50,000 questions, no disagreements |
| Fingerprint stable within a form | Yes, over the same 50,000 |
| Generation failures | 0 in 10,000 |
| Median time per question | 1.3 to 2.8 ms (older templates 0.1 to 0.3 ms; target below 5 ms) |
| Difficulty levels | 2, 3 and 4; author's judgement, not calibrated |

Each task has only about 550 to 1,500 distinct questions in 2,000 seeds. The variety is in the structure, not in the count.

### Cost, for the go/no-go decision

The family is 416 lines for five tasks, or about 80 lines a task including shared helpers. The older `StepTemplate`s take about 50 lines each, but every one asks a single kind of question, while these average three. The shared layer is 194 lines (plus a 71-line report) and does not need repeating.

## The second family: a quadratic and its graph (phase 3)

| Task | Forms | Direction |
|---|---|---|
| Read a graph | Crossings and turning point | Forward |
| Solve from a graph | Given height, rearrange to match the curve | Forward |
| Match an equation to one of four graphs | Factorised, completed square, expanded | Forward |
| Find the equation | From crossings, from the turning point | Backward |

That is 8 structures, each with its own reasoning. They are served by the topic "Quadratic graphs". In the matching task the wrong graphs are the usual slips: signs of the crossings, which way up, and both.

**Graphs.** A `Graph` holds the axes, the curve as points, and a table of every whole-number point inside the axes. Everything a question asks for is one of those points, so the table alone is enough to answer it. The API sends points, never the equation. Graphs are rebuilt from the stored parameters, so there is no migration, and they are part of the published fingerprint. `verify` rebuilds each curve from its plotted points.

| Check | Result |
|---|---|
| Solved again with SymPy from the plotted points and printed words | 40,000 questions, no disagreements |
| Median time per question | 0.8 to 2.2 ms |
| Structures per form | 1, including when a coefficient is 0 |

Clean grid points limit the numbers: there are 140 different graphs to read. The match task has about 100 equations per form, in 24 orders.

## The third family: the gradient of a curve (phase 3)

| Task | Forms | Direction |
|---|---|---|
| Gradient at a point | Expand first, crosses the y-axis, crosses the positive x-axis | Forward |
| Where the gradient has a value | Quadratic curve, cubic curve, parallel to a line | Backward |
| Find one coefficient | From a gradient | Backward |
| Find two coefficients | From a point and the gradient there | Backward |

That is 8 structures, each with its own reasoning. They join `AL-DIFFERENTIATE` in the topic "Differentiation". SymPy solved 40,000 of them again from the printed words with no disagreements. Median time is 0.4 to 0.5 ms. "Where the gradient has a value" never asks for a gradient of 0, because that belongs to the stationary points family. The other three tasks can still give one, in about 1 to 2% of questions.

## The fourth family: stationary points (phase 3)

| Task | Forms | Direction | Difficulty |
|---|---|---|---|
| Find and classify the only stationary point | Quadratic curve; cubic with a point of inflection | Forward | 2, 3 |
| Find a maximum and a minimum | Cubic curve, either way up | Forward | 3 |
| Find a curve from its stationary points | One unknown at a time; two x-values; a point, with simultaneous equations | Backward | 3, 3, 4 |
| Use the number of stationary points | Exactly one, so dy/dx has a repeated root | Backward | 4 |

That is 7 structures, each with its own reasoning. They join the topic "Differentiation" and add two objectives: finding stationary points (CAL-07) and deciding their type (CAL-08). The last task does not say what the method is, which is why it is rated 4. SymPy solved 20,000 of them again from the printed words with no disagreements. Median time is 0.5 to 0.7 ms. `verify` classifies by the sign of dy/dx on each side, while the worked solution uses the second derivative.

The last task has the least variety: 324 different questions, from 18 different pairs of leading coefficient and repeated root.

## The fifth family: greatest and least values (phase 3)

| Task | Forms | Direction | Difficulty |
|---|---|---|---|
| Use a model that is given | Profit, cost, water depth (a cubic) | Forward | 2, 2, 3 |
| Form a model, then use it | Three sides against a wall; cuboid with square ends | Forward | 3, 4 |
| Open box | Corners cut from a sheet | Forward | 4 |
| Work back from the greatest value | Unknown coefficient; unknown length | Backward | 4, 5 |

They have their own topic and a new objective, CAL-09. Profit and cost share one line of reasoning. `verify` compares values across the whole possible range instead of differentiating. The open box has the least variety: only some sheets have a whole-number answer, so there are 63 questions from 21 sheets.

## Questions that join topics (phase 3)

| Task | Joins | Listed under | Difficulty |
|---|---|---|---|
| Area between a curve and the x-axis | Factorising, then integration | Integration | 3 |
| Curve from dy/dx and the height of its turning point | Stationary points, then integration | Differentiation and Integration | 4 |
| Crossings from dy/dx and a point | Integration, then factorising | Integration | 3 |

A question is a chain of stages. Two stages join only if one gives what the next needs **and** the pair is in `ALLOWED`. The check runs on import, so a bad pair stops the application from starting. A joined question counts towards every topic that lists it. Finding a curve from its gradient is a new objective, CAL-10.

## Choosing questions (phase 5)

| Mode | What happens |
|---|---|
| One topic, adaptive practice off | A random task, not the same as the last, and never a recent question. Nothing is inferred |
| One topic, adaptive practice on | Starts at the easiest level. Up one after two good, unaided, new answers in a row; down one after a poor answer. At that level, the least practised structure is preferred |
| Mixed (`/practice/mixed`) | The student picks two or more topics. The next topic is random, and the skill names are left out until the answer is marked |

The level is worked out again each time from eligible answers and is never stored or shown. Mixed answers are saved with `practice_mode = "mixed"`, because only they can show that a student chose the method. Nothing uses that yet.

The skill map says which diagnosed skills an objective relies on. It must not move evidence between them: a wrong answer does not show which step failed.

## Adding a family

1. Write a `ProblemTemplate` for each task: `parts`, `sample`, `problem` and `verify`.
2. `verify` must work from the equations as printed (`problem.given`, or the same text), never from the chosen roots or other hidden values.
3. Reuse operation names from existing families where the step is the same.
4. Add a reader to `tests/test_independent_answers.py` that solves the question from its printed words. The tests fail without one.
5. Rate difficulty by how many ideas the student has to connect, not by how long the working is. One or two connected ideas is not a hard question.
6. List the templates in a scenario and a topic, then record their fingerprints in `tests/test_published_versions.py`.
7. Run the diversity report and read samples of every form.

## Not built yet

- Tables of values as a question in their own right. `QUAD-ROOTS-CURVE` still describes its graph in words.
- Real-world contexts for quadratics, gradients and stationary points.
- Hiding the method completely in mixed practice. Some answer labels, such as "Factorised form", still name it, and topics marked line by line cannot be mixed in.
- Using mixed answers as separate evidence of choosing a method.
- More tasks for the older single-task topics.
- Teacher review. Everything is `draft`.
