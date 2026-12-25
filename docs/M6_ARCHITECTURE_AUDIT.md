# M6.1: Architecture and pedagogical audit

Audited on 25 December 2026 at commit `9a12a0d`. The findings below describe that commit.

**Since fixed (phase 0):** F1, F2, F4, the `MOD-09` and `ALG-01` parts of F5, the repeated-question part of F10, and F11 for the step templates. **Still open:** the rest, including evaluating a wrong derivative correctly (`CAL-02` in F5).

Findings marked **measured** were reproduced by running the code, not read from documentation. Paths are relative to `apps/api/` unless they start with `apps/web/`. "Skeleton" means a prompt with every number replaced by `#`.

## Summary

The engine is sound at what it was built for. It is deterministic and versioned, and it derives answers rather than hoping for them. An independent check of 24,000 generated questions found no wrong answer. It is worth extending, not replacing.

It is not yet a compositional system. Each topic is one fixed task with changing numbers, and the confidence labels cannot tell repetition from competence. Five findings matter most:

1. **Copying the displayed solution produces "secure".** Retries of a question count as new questions, even after its answer has been shown (F1).
2. **One identical question answered three times produces "secure" skills** (F2).
3. **Fourteen of the 15 generators set the same task every time.** Variation is numerical, plus the context in two of those (F3).
4. **The percentages question prints one of its own answers in the prompt, every time** (F4).
5. **There are two unconnected models of what a student knows**: objectives and skills (F6).

## 1. How questions are generated

There are two separate pipelines.

| | Practice templates | Workings families |
|---|---|---|
| Code | `app/engine/`, 11 templates | `app/workings/questions.py`, 4 families |
| Entry point | `generate()` in `app/engine/generator.py` | `generate()` in `app/workings/questions.py` |
| Student gives | Structured answer boxes | Lines of algebra |
| Marked by | Each template's `mark()` | Verifier plus `app/workings/rubric.py` |
| Knowledge model | Objectives (`MOD-05`, `CAL-01`) | Skills (`algebra.expand.single_bracket`) |
| Feeds diagnosis | No | Yes, if the student opted in |

A practice question is a pure function of template, scenario, their versions and a seed. `rng_for()` seeds the generator from a string, so results are stable across machines. `sample()` picks independent values and derives the rest. `validate()` then runs 12 generic checks plus the template's own `checks()`, and an invalid question is raised as an error rather than served.

Two kinds of template exist:

- **Hand-written** (3): `linear_two_point.py`, `quadratic_rectangle.py`, `trig_wheel_height.py`. They have scenarios, tailored feedback and their own checks. The first two allow follow-through from an earlier error.
- **`StepTemplate`** (8): `gcse.py` and `a_level.py`, built on `engine/steps.py`. They are short to write, but have one scenario each, no follow-through and no checks of their own.

## 2. Diversity beyond numbers (measured)

2,000 seeds per generator. The last column is a judgement from reading the code; the others are counts.

| Generator | Distinct prompts | Skeletons, ignoring sign | Scenarios | Difficulty levels used | Different tasks |
|---|---:|---:|---:|---|---:|
| `AL-ARITHMETIC` | 1,721 | 5 | 1 | 3 | 1 |
| `AL-DIFFERENTIATE` | 1,821 | 57 | 1 | 2 | 1 |
| `AL-INTEGRATE` | 1,392 | 4 | 1 | 3 | 1 |
| `AL-LOGS` | 1,293 | 1 | 1 | 3 | 1 |
| `GCSE-FACTORISE` | 153 | 4 | 1 | 2, 3 | 1 |
| `GCSE-PERCENT` | 1,494 | 1 | 1 | 2 | 1 |
| `GCSE-SIMULTANEOUS` | 1,995 | 61 | 1 | 3 | 1 |
| `GCSE-TRIANGLE` | 324 | 1 | 1 | 2 | 1 |
| `LIN-TWO-POINT` | 1,677 | 4 | 4 | 1, 2, 3 | 2 |
| `QUAD-RECT-AREA` | 607 | 5 | 5 | 1, 2, 3 | 1 |
| `TRIG-WHEEL-HEIGHT` | 1,256 | 4 | 4 | 2, 3 | 1 |
| `LIN-BRACKET-SOLVE` | 1,451 | 2 | none | none | 1 |
| `ALG-EXPAND-LINEAR` | 144 | 1 | none | none | 1 |
| `ALG-EXPAND-NEGATIVE` | 144 | 1 | none | none | 1 |
| `ALG-EXPAND-NUMERIC` | 620 | 1 | none | none | 1 |

**Skeleton counts mislead.** `AL-DIFFERENTIATE` scores 57 only because terms such as `0x` and `1x` are written differently. Every one asks the same thing. This is direct evidence that M6.6 cannot fingerprint text.

`LIN-TWO-POINT` is counted as two tasks because judging an estimate inside the data differs from judging one beyond it.

Against the dimensions in M6.5:

- **Numerical:** everywhere.
- **Contextual:** the three hand-written templates only.
- **Structural, directional, representational, information:** essentially absent. There are no graphs, tables, "find the constant" questions or error-spotting questions. The reverse percentage is the only place where a forward calculation is deliberately turned round.

## 3. Findings

### F1. Confidence can be reached by copying the answer (measured, high)

`submit_attempt` in `app/api/v1/practice.py` returns `expected_answer` and `worked_solution` after every attempt, including the first. `topic_progress()` in `app/services/overview.py` then scores every `Evidence` row, and ignores `attempt_number` and `hints_used`.

Reproduced through the API: submit a blank answer, use every hint, then submit the returned answer four times. The fifth submission shows `questions=5, confidence=secure`. The per-objective counts on the Progress page rise in the same way.

The normal "Try this question again" button does this, so a well-meaning student can trigger it by accident.

### F2. Repeating one question makes skills "secure" (measured, high)

Solving `9(x + 8) = 108` by the same two lines three times gives "secure" for adding/subtracting and multiplying/dividing. "Do the same to both sides" is secure after two.

- With the content's parameters, **every** one of the ten skills reaches "secure" after three correct, unassisted, demonstrated lines. That is also the minimum `MIN_EVIDENCE` allows (`app/diagnosis/summary.py`).
- The idempotency key in `record_step()` contains the attempt id, so the same question in a new attempt counts again.
- Misconceptions are protected from this by `item_key` (`misconception_beliefs()` in `app/diagnosis/project.py`). Skills have no equivalent.

Bayesian Knowledge Tracing treats observations as conditionally independent given mastery. Near-identical questions break that assumption. So yes: repeated exposure does inflate confidence.

### F3. Topics are question banks of one (measured, high)

Eleven of the 13 topics offer a single task. The exceptions are "Expanding brackets", with three similar families, and "Linear models". A student meets the second and tenth question in "Differentiation" with the same wording, the same boxes and the same order of work.

### F4. `GCSE-PERCENT` gives away an answer (measured, high)

`answers()` in `app/engine/templates/gcse.py` returns `price` as the tablet's original price, and the prompt states the same `price` for the bike. In 2,000 of 2,000 seeds, part 3's answer is printed in the first sentence. Evidence for `NUM-02` from this template cannot be trusted.

### F5. Some evidence credits what was not shown (measured, medium)

- **`MOD-09` in `QUAD-RECT-AREA`:** "rejects the negative solution" is awarded for any positive width and length. Entering 1 and 1 with nothing else earns it.
- **`ALG-01` in `GCSE-FACTORISE`:** `(1+x)(3+x)` and `(-x-1)(-x-3)` are marked wrong, with the message "write it as two brackets multiplied together", which they are. The cause is the `form` pattern in `gcse.py`.
- **`CAL-02` in `AL-DIFFERENTIATE`:** correctly evaluating a wrong derivative is marked wrong, so one mistake counts against two objectives. All `StepTemplate`s behave this way, by design.
- **All practice templates:** a correct final answer is credited in full. The workings pipeline is more careful: it gives an answer with no method a strength of 0.3 (`ANSWER_ONLY_STRENGTH`).

### F6. Two models of knowledge that never meet (high)

- Practice answers create objective outcomes. Workings lines create skill evidence. Nothing maps one to the other.
- Diagnosis covers 4 of 15 generators, and `select.py` chooses among 4 authored probes. (`docs/diagnosis.md` says eight; that is out of date.)
- `ALG-01` ("Factorise a quadratic") and `algebra.expand.single_bracket` are plainly related, but no code knows it.

### F7. Objectives are uneven (measured, medium)

- All 15 newer objectives, from `NUM-01` to `SEQ-02`, have the same placeholder success criterion ("Gives the correct result") and no prerequisites. The 11 `MOD` objectives are properly defined.
- Integrating therefore does not depend on differentiating, and solving by factorising does not depend on factorising.
- `MOD-03` (identify relationships), `MOD-06` (select a method) and `MOD-11` (transfer) are **never assessed**. Those three are closest to what M6 is about.
- Granularity varies. "Differentiate a polynomial" is one objective for everything from `x²` to a cubic with negative terms.

### F8. Cross-topic composition is blocked by design (medium)

- `TopicCatalogue.check_sources` in `app/catalogue/topics.py` rejects a source used by two topics.
- `topic_progress()` inverts topics to sources, so a question counts towards exactly one topic.
- `apps/web/components/topics/topic-practice.tsx` passes only `topic.sources[0]`. A second template added to a topic would never be shown.

### F9. The interface names the method first (medium)

The topic heading, the objective badges ("Differentiate a polynomial") and the answer labels ("Factorised form") are all visible before the student starts. That suits focused practice. It would defeat mixed practice, where choosing the method is the point.

### F10. Practice does not adapt or remember (medium)

`create_instance` in `app/api/v1/practice.py` picks a random seed. It does not check whether the student has seen the question, or consider difficulty or time since last practice. `GCSE-FACTORISE` has only 153 questions, so repeats are likely in regular use: there is an even chance of one within about 15 questions.

### F11. The self-check is circular for simple templates (medium)

The `answer_marking_aligned` check marks the template's own expected answer. For `StepTemplate`s, both sides come from the same `answers()` method, so a wrong formula would pass. `tests/test_step_templates.py` has the same limit, across 300 seeds.

For this audit I re-derived each answer from the **printed prompt** with separate code: 3,000 seeds for each of the 8 templates, no failures. The answers are right today, but nothing in the repository would catch it if one became wrong.

### F12. Difficulty is a label, not a measurement (low)

Seven of the 11 templates return a constant. `QUAD-RECT-AREA` uses the size of the area. Nothing has been calibrated and selection does not use it.

## 4. Duplicated mathematics

| Operation | Where it appears |
|---|---|
| Parsing algebra | `engine/expr.py` (floats, sample points) and `mathematics/parse.py` (exact tree) |
| Writing polynomials | `term()` and `signed()` in `steps.py`, `_signed()` in `quadratic_rectangle.py`, `_sum_text()` in `questions.py`, `poly_text()` in `poly.py` |
| Deciding equivalence | `equivalent()` and `proportional()` in `expr.py`; `ExactVerifier` in `verification/exact.py`; `_proportional()` there and `_ratio()` in `rules.py` |
| Solving quadratics | `solution_set()` in `exact.py`; hand-derived roots in two templates |
| Differentiating, integrating, evaluating | Written by hand inside `a_level.py` |
| Finding prerequisite cycles | `catalogue/schema.py` and `knowledge/schema.py` |
| Template boilerplate | `add`, `check`, `_close` and `_derived` helpers repeated across the hand-written templates |

`app/mathematics/` is the better foundation: exact fractions, an immutable tree, and explicit "unsupported" results. Its limits are one variable, degree 4 and no functions. The verifier handles degree 2 with rational roots.

## 5. Answers to the audit questions

1. **How are questions generated?** Two deterministic pipelines (section 1).
2. **What is duplicated?** Parsing, printing, equivalence, solving and calculus (section 4).
3. **How much diversity is there?** Very little beyond numbers (section 2, F3).
4. **Are objectives granular enough?** The modelling ones are. The other 15 are placeholders (F7).
5. **Does evidence reflect what students show?** In workings, mostly. In practice templates, not reliably (F1, F4, F5).
6. **Is cross-topic composition supported?** No, and three places actively prevent it (F8).
7. **Can repetition inflate confidence?** Yes, demonstrated in two ways (F1, F2).
8. **What should be kept?** See below.

## 6. Keep, extend or replace

| Part | Decision | Why |
|---|---|---|
| Seeded generation, version immutability, `build()` | Keep | Sound and well tested |
| Sample-then-derive rule | Keep | Guarantees clean answers; already a form of backward generation |
| `QuestionTemplate` interface | Keep, behind an adapter | API, storage and marking all depend on it |
| `app/mathematics/` | Extend | Exact; needs derivative, integral and evaluation |
| `engine/expr.py` | Keep for now | Still needed for trigonometry and two variables |
| `StepTemplate` | Extend | Add independent checks and optional follow-through |
| Generic validation | Extend | Add a check that does not reuse the template's own answer |
| Scenarios | Extend | Context should be able to serve several families |
| Topics | Extend | Allow a problem to belong to more than one topic |
| Objectives and skills | Connect with an explicit map | Merging them would rewrite stored history |
| BKT and topic labels | Keep the models; decide which evidence counts | Required by the brief; F1 and F2 are about eligibility |
| Diagnostic selection | Extend later | Good logging and explanations, but only four probes |

## 7. Tests and performance

- 522 backend tests pass and 13 are skipped. Coverage is good for engine mechanics, marking traps, consent and account rights.
- There is no property-based testing, no diversity measurement, no benchmark and no test for F1 or F2. `test_topics.py` asserts that five similar questions give "secure", so it encodes the current behaviour.
- Generation takes 0.1 to 0.4 ms per question, so there is ample room for richer validation.

## 8. Documentation that no longer matches the code

- `CLAUDE.md` says the scope is modelling "without calculus" and that there are no frontend tests. Differentiation, integration and a Playwright suite exist.
- The header of `content/objectives/modelling.yaml` also says "excluding calculus", though the file defines `CAL-01` to `CAL-04`.
- `docs/diagnosis.md` says the selector considers eight probes. There are four.

## 9. Limits of this audit

- No student data was used, so nothing here shows how often F1 or F2 happens in practice.
- "Different tasks" is one reader's judgement. A teacher should confirm it.
- The independent answer check covered the 8 `StepTemplate`s. The hand-written templates have stronger checks of their own and were not re-derived.
- The measurement scripts were temporary. Making them permanent tests is part of the plan.
