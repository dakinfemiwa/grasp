# M6 evaluation report

Measured on 26 December 2026 on the `m6/complete` branch. **No student has used these questions.** This report shows that they are correct, varied and fast. It cannot show that they teach well or that the ratings are right.

## Result

| Test from the plan | Result |
|---|---|
| Answers agree with an independent route, 10,000 seeds | **Met.** 320,000 questions from 32 templates, no disagreements |
| No invalid question is served | **Met.** No generation failures in 2,000 seeds for each of 35 templates |
| Published questions unchanged | **Met.** Every recorded version still gives the same questions |
| At least three kinds of reasoning per family | **Met by fingerprint.** 7 or more in every new family except joined topics, which has 4. A teacher has not confirmed it |
| Median under 5 ms a question | **Met.** 0.1 to 4.3 ms |
| Pairs that are not allowed stop the application loading | **Met.** Tested |
| No estimate with adaptive practice off | **Met.** Tested |
| Existing tests pass | **Backend met:** 779 pass, 13 skipped. **Signed-in browser tests not run:** they need a Clerk test user |
| Teacher review before release | **Not done.** All content is `draft` |

The independent route is SymPy reading the printed words and graphs. It does not cover `LIN-TWO-POINT`, `QUAD-RECT-AREA` or `TRIG-WHEEL-HEIGHT`, which have their own checks.

## Variety

| | Before M6 | Now |
|---|---:|---:|
| Practice templates | 11 | 35 |
| Described structures | 0 | 56 |
| Kinds of reasoning described | 0 | 49 |
| Templates that work backwards, among the new 24 | – | 13 |

A structure is a fingerprint, so 56 overstates what a student would notice: a missing term counts as a new one. The 49 kinds of reasoning are a fairer count.

**Few different questions** (from 2,000 seeds). A student who practises these a lot will see repeats:

| Template | Different questions | Why |
|---|---:|---|
| Open box | 63 | Few sheets give a whole-number answer |
| Read a graph | 140 | Points must be whole numbers inside the grid |
| Area between a curve and the axis | 140 | The area must be whole |
| Factorise (older) | 153 | Small numbers only |
| Form a model | 162 | One length and six stories |

## Speed and memory

Memory rose from 59 MB to 63 MB after generating 17,500 questions. Three optimisation tasks take about 4 ms because `verify` compares 241 values.

Choosing a question for an opted-in student generates 24 to 30 candidates, which takes 11 to 81 ms depending on the topic. The first request for a topic after a restart takes up to 0.8 seconds more, while the available levels are worked out.

## Which evidence rule is fairest

`python -m app.diagnosis.compare` simulates students. It shows how often each rule says "secure". **The students are invented, so this shows only how the rules behave.**

| Student | Practice | Questions | Before M6 | Now | Now, plus three kinds needed |
|---|---|---:|---:|---:|---:|
| Knows every kind | Varied | 5 | 95% | 8% | 8% |
| Knows every kind | Varied | 15 | 96% | 86% | 86% |
| Knows every kind | Varied | 30 | 96% | 95% | 95% |
| Knows one kind only | That kind | 5 | 98% | 0% | 0% |
| Knows one kind only | That kind | 15 | 99% | **99%** | 0% |
| Knows half the kinds | Varied | 30 | 19% | 18% | 18% |
| Mostly guessing | Varied | 30 | 0% | 0% | 0% |

The rule used now delays a false "secure" but does not prevent it: 15 good answers to one kind of question still earn it. Needing three kinds would prevent it, and cost nothing in varied practice. It cannot be switched on yet, because topics with only one or two kinds could then never be "secure". **I recommend adding it once those topics have more tasks.** Nothing was changed.

## Limits

- Difficulty ratings are a judgement. See `M6_DIFFICULTY_REVIEW.md`.
- The level rule for the next question is hand-written and has not been tried with students.
- Mixed practice hides the skill names, but some answer labels still hint at the method.
- The stored screenshots of the Practice page are out of date, because it now has a link to mixed practice. They need a Clerk test user to retake.
