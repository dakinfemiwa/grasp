# Adding topics to Grasp

The repeatable process from M6. Read `PEDAGOGY.md` first. `docs/M6_GENERATION_ARCHITECTURE.md` explains the parts used here.

## Before writing code

1. **Name the skill**, not the topic: "find where a curve has a given gradient", not "differentiation questions".
2. **List the tasks.** Aim for three or more that make the student think differently: do it forwards, work backwards, find an unknown, spot a mistake, use it in a situation. New numbers or a new story do not make a new task.
3. **Rate each task** by the ideas a student must connect (`docs/M6_DIFFICULTY_REVIEW.md`). A good topic starts at 2 and has something at 4.
4. **Check the tools exist.**

| Needs | Available? |
|---|---|
| Polynomials up to degree 4, exact fractions, derivatives, integrals | Yes, `app/mathematics/poly.py` |
| Graphs of quadratics with whole-number points | Yes, `app/mathematics/graph.py` |
| Sine and cosine in degrees, in answers | Yes, `app/engine/expr.py` |
| Surds, exact π, logarithms or e^x in answers | No |
| Vectors, matrices, probability or statistics diagrams | No |
| Answers in two variables | Simultaneous values only, not expressions |

A "No" is a separate piece of work that several topics can share. Do it first.

## Build

1. Add objectives to `content/objectives/modelling.yaml`, with real success criteria and only the prerequisites that are truly needed. Raise `catalogue_version`, here and in `tests/test_catalogue.py`.
2. Write one `ProblemTemplate` per task in `app/engine/templates/<family>.py`, and import it in `templates/__init__.py`. Choose the answer first and derive the numbers from it.
3. Write `verify` to check the printed relationships by another method. The optimisation family compares values across the whole range; the area task uses Simpson's rule.
4. List the templates in a scenario and in a topic, and raise the version of `topics.yaml`. Add the topic to `apps/web/lib/curriculum.ts`.
5. If a task joins topics, use `chain` from `app/problems/compose.py`, approve the pair in `ALLOWED`, and set `joins_topics = True`. Only then may two topics list it.
6. If it relies on a diagnosed skill, add it to `content/objective_skills.yaml`.

## Prove it works

1. Add a reader to `tests/test_independent_answers.py` that solves the question again from its printed words. Tests fail without one.
2. Test the forms, ratings, marking of common wrong answers, and combinations that must never be served. `tests/test_optimisation_family.py` is a good model.
3. Run `python -m app.problems.report`. Look for one structure per form, no failures, and under 5 ms a question.
4. Run `ANSWER_SEEDS=10000 python -m pytest tests/test_independent_answers.py -k <ID>`.
5. **Read at least five samples of every form.** This is where unclear wording and silly numbers are found.
6. Only then record the fingerprint in `tests/test_published_versions.py`. After that, any change needs a new version.
7. Have a teacher review samples and ratings. Content stays `draft` until they approve it.

## Checklist

- [ ] At least three tasks that need different thinking
- [ ] Ratings by ideas, starting at 2
- [ ] `verify` and the SymPy reader use different methods from the worked solution
- [ ] Nothing in the prompt, labels or help gives away an answer
- [ ] Situations are familiar in the UK, and impossible answers are rejected for a stated reason
- [ ] Works by keyboard, and every graph has a table
- [ ] The number of different questions is recorded if it is under about 200
- [ ] Samples read by a person

## Choosing what comes next

These need no new tools, so they are the cheapest:

| Topic | Tasks it could have |
|---|---|
| Straight-line graphs | Equation from two points, parallel and perpendicular, find a missing coordinate, spot the mistake |
| Quadratic inequalities | Solve, write the inequality from a graph, find k for no real roots |
| The discriminant | Number of roots, find k, link to a graph |
| Tangents and normals | Find each, find where they meet, work back to the curve |
| Factor theorem and cubics | Test a factor, find k, factorise fully, sketch |

The older single-task topics (percentages, simultaneous equations, logarithms, sequences, triangles) would also gain most from more tasks: each still asks one kind of question.
