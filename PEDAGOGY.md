# Grasp pedagogy

This document governs how Grasp teaches, practises and draws conclusions. Read it before changing question generation, selection, feedback, hints or anything that estimates what a student knows.

> **A student should leave Grasp better at mathematics, not merely better at Grasp.**

Rules use "must". Research that informs them is listed at the end with its limits. Where Grasp goes beyond the evidence, that is stated.

## 1. Skills, not templates

- The unit of learning is a mathematical skill. A template, family or topic is only a way to practise one.
- Topics are how students find work. They must not define what a skill is or limit where it appears.
- Success must be described in terms of the skill ("can factorise a quadratic"), never the question type.

Novices tend to sort problems by surface features and experts by underlying principle [1]. Questions that always look the same give students no reason to look past the surface.

## 2. Fluency and understanding together

- Every skill should offer both carrying out a procedure and showing what it means: explaining, choosing, checking, building an example or finding an error.
- Neither has to be finished before the other starts. There is evidence that they develop together, each supporting the other [2].
- Where several methods are valid, all must be accepted. Comparing methods can help students become more flexible [3].

## 3. Useful repetition and empty repetition

| Useful: builds fluency | Empty: builds familiarity |
|---|---|
| The skill is new or hesitant | The student already succeeds reliably |
| Numbers vary so that new cases appear (negatives, zero, fractions) | Numbers vary but nothing else does |
| It is short, then moves on | It continues because more can be generated |
| The student must still think | The student can copy the shape of the last answer |

- Repetition is allowed and expected, especially early on.
- **Repeated success on near-identical questions must not be interpreted as broad mastery.**
- Performance during practice is not a dependable sign of lasting learning [4]. A run of correct answers today is a reason to check later, not a conclusion.

## 4. Variation and transfer

- Vary the structure, direction, representation and context of a skill, not only its numbers.
- A change must have a purpose. Different wording around identical reasoning does not count as variety.
- Representations such as graphs, tables and equations help only when the student can connect them, and can add difficulty when they cannot [5].
- Transfer to unfamiliar problems is hard to define and is not automatic [6]. Grasp must test for it with families the student has not met, and must not assume it.

## 5. Mixing and spacing

- Once a skill is reasonably secure, practise it mixed with others so that the student has to choose the method.
- In mixed practice, headings, badges and answer labels must not reveal the method.
- Mixed practice often feels harder and scores lower at the time. The interface should say so and must not treat the lower score as failure.
- Return to skills after a gap. Trying to recall something strengthens it, more than rereading does over longer delays [7][8].

The strongest classroom evidence for mixing in mathematics is a randomised trial with 54 US classes of 12- and 13-year-olds, which found a large benefit on a later unannounced test [9]. An earlier study points the same way [10]. Neither shows that Grasp's form of mixing works.

## 6. Support that fades

- Start with more structure for new skills: worked examples, separate steps, hints.
- Remove it as the student succeeds. Help that supports a beginner can hold back someone more experienced [11], and gradually removing worked steps is a studied way to make the change [12].
- Work done with help must be recorded as helped, and must count for much less than independent success.
- Repeating a question, or retrying it after seeing the solution, is welcome practice. It may raise an estimate only at a much smaller and shrinking rate, and can never reach "secure" by itself.
- A new question of a kind the student has already answered counts for less than a new kind. `apps/api/app/diagnosis/exposure.py` holds the rates, which were chosen by hand.

## 7. Choosing a strategy

- Recognising which method applies is a skill of its own and must be practised and recorded separately.
- A question that names the method cannot provide evidence that the student can choose it.

## 8. Prerequisites and cognitive load

- Skills must list what they genuinely depend on, and only that.
- A wrong answer in a multi-step problem might come from any step. It must not be blamed on the headline skill without evidence.
- Introduce one new difficulty at a time. When a problem combines skills, the parts should already be familiar.
- Keep the mathematics prominent and the context short. Difficult wording should never be the hard part unless interpreting it is the skill being assessed.

## 9. Honesty about what is known

- Separate three things: what a question *could* assess, what the student's response *showed*, and what Grasp *infers*.
- Record only what was shown. A correct final answer is weak evidence about method.
- Ambiguous, helped or repeated work must count for less, or not at all.
- Failure of the software to check something is never a student's mistake.
- Students see cautious labels with an explanation, never a probability or a grade. "Not enough to say yet" is a good answer.
- Confidence in a skill should need success across different structures and on more than one occasion.
- Estimates exist only for students who opted in (`app/diagnosis/consent.py`).

Grasp's skill model is based on knowledge tracing [13]. Its parameters here were chosen by hand and have not been calibrated on students. They must be described that way.

## 10. Correctness

- Every published question must have a correct answer, a valid worked solution and marking that accepts any correct response to the question asked.
- Answers must be checked by a route that does not reuse the generator's own answer.
- No language model decides whether mathematics is correct.
- A wrong question does more harm than a missing one. If in doubt, do not serve it.

## 11. Accessibility and curriculum

- All tasks must work with a keyboard, a screen reader and touch. Every graph needs an equivalent text or table.
- Do not use speed as evidence of skill. Time taken may be stored but must not lower an estimate.
- Contexts should be familiar to students in the UK and must not depend on cultural knowledge.
- Link objectives to GCSE and A Level specifications, but do not claim full coverage or exam-board endorsement.
- Content stays `draft` until a qualified teacher has reviewed it.

## Checklist for new content

1. Which skill does this develop, and what does it depend on?
2. What must the student think about that the previous question did not require?
3. Could someone succeed by copying the last answer's shape?
4. Does anything on the page reveal the answer or, in mixed practice, the method?
5. What exactly would a correct answer show, and what would it not show?
6. Has the answer been checked independently?

## Research and its limits

Bibliographic details were checked on 25 December 2026. Summaries rely mainly on abstracts and published summaries rather than full papers. **No study here evaluated Grasp.** Several used laboratory tasks, university students or prose rather than school mathematics.

1. Chi, Feltovich and Glaser (1981). *Cognitive Science* 5(2), 121–152. Physics, with a small sample.
2. Rittle-Johnson, Siegler and Alibali (2001). *Journal of Educational Psychology* 93(2), 346–362. [Record](https://eric.ed.gov/?id=EJ638748).
3. Rittle-Johnson and Star (2007). *Journal of Educational Psychology* 99(3), 561–574. [DOI](https://doi.org/10.1037/0022-0663.99.3.561). Linear equations; gains in procedural knowledge and flexibility, with conceptual gains similar between groups.
4. Soderstrom and Bjork (2015). *Perspectives on Psychological Science* 10(2), 176–199. [Record](https://pubmed.ncbi.nlm.nih.gov/25910388/).
5. Ainsworth (2006). *Learning and Instruction* 16(3), 183–198. A framework rather than a test of effectiveness.
6. Barnett and Ceci (2002). *Psychological Bulletin* 128(4), 612–637. [Record](https://pubmed.ncbi.nlm.nih.gov/12081085/).
7. Roediger and Karpicke (2006). *Psychological Science* 17(3), 249–255. [Record](https://pubmed.ncbi.nlm.nih.gov/16507066/). Prose passages; restudying did better after five minutes, testing after days.
8. Cepeda, Pashler, Vul, Wixted and Rohrer (2006). *Psychological Bulletin* 132(3), 354–380. [Record](https://pubmed.ncbi.nlm.nih.gov/16719566/). A review of verbal recall. The best gap depends on how long the material must be remembered, so it does not give Grasp a schedule.
9. Rohrer, Dedrick, Hartwig and Cheung (2020). *Journal of Educational Psychology* 112(1), 40–52. [Study summary](https://ies.ed.gov/use-work/awards/efficacy-study-interleaved-mathematics-practice). US 7th grade, one school district; 61% against 38% on the test, d = 0.83.
10. Rohrer and Taylor (2007). *Instructional Science* 35, 481–498. [DOI](https://doi.org/10.1007/s11251-007-9015-8).
11. Kalyuga, Ayres, Chandler and Sweller (2003). *Educational Psychologist* 38(1), 23–31.
12. Atkinson, Renkl and Merrill (2003). *Journal of Educational Psychology* 95, 774–783. Benefits reported for near transfer.
13. Corbett and Anderson, "Knowledge tracing". *User Modeling and User-Adapted Interaction* 4, 253–278. [DOI](https://doi.org/10.1007/BF01099821). Dated 1994 by the publisher and often cited as 1995. Developed for programming tutors.
