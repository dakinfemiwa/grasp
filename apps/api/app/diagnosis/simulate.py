"""`python -m app.diagnosis.simulate`: synthetic students with hidden misconceptions.

MECHANICS ONLY. Answers are sampled from the same likelihood tables the model assumes, which is the most
favourable case possible. Nothing here says anything about real students.
"""

import random

from app.diagnosis import misconceptions
from app.diagnosis.select import RECENT, score_probes
from app.diagnosis.summary import WORTH_CHECKING_ITEMS, WORTH_CHECKING_PROBABILITY
from app.knowledge import get_knowledge
from app.knowledge.schema import Knowledge, Probe


def _answer(rng: random.Random, probe: Probe, held: set[str]) -> str:
    """One response. If several of the probe's misconceptions are held, one of them (at random) drives it."""
    mine = [h for h in probe.hypotheses if h.misconception in held]
    h = rng.choice(mine) if mine else rng.choice(probe.hypotheses)
    table = h.given_held if mine else h.given_not_held
    return rng.choices(("correct", "matches", "other_wrong"), (table.correct, table.matches, table.other_wrong))[0], h


def run_student(rng: random.Random, knowledge: Knowledge, policy: str, questions: int, held: set[str]) -> dict:
    p = {m.id: m.prior for m in knowledge.misconceptions.values()}
    support = dict.fromkeys(p, 0)
    skills = {s.id: s.bkt.p0 for s in knowledge.skills.values()}
    asked: list[str] = []
    order = sorted(knowledge.probes)
    for n in range(questions):
        if policy == "static":
            probe = knowledge.probes[order[n % len(order)]]
        else:
            best = score_probes({"skills": skills, "misconceptions": p}, knowledge, asked[-RECENT:])[0]
            probe = knowledge.probes[best["probe"]]
        asked.append(probe.id)
        response, source = _answer(rng, probe, held)
        for h in probe.hypotheses:
            # A matching wrong answer identifies which signature it was; it says nothing against the others.
            if response == "matches" and h.misconception != source.misconception:
                continue
            p[h.misconception] = misconceptions.update(p[h.misconception], response, h.given_held, h.given_not_held)
            support[h.misconception] += response == "matches"
    return {m: p[m] >= WORTH_CHECKING_PROBABILITY and support[m] >= WORTH_CHECKING_ITEMS for m in p}


def evaluate(policy: str, questions: int, students: int = 2000, seed: int = 7) -> dict[str, float]:
    knowledge = get_knowledge()
    ids = sorted(knowledge.misconceptions)
    true_positive = false_positive = held_total = not_held_total = 0
    for i in range(students):
        setup = random.Random(f"{seed}:{i}")  # the same students for every policy
        held = {m for m in ids if setup.random() < 0.3}
        flagged = run_student(random.Random(f"{seed}:{i}:{questions}"), knowledge, policy, questions, held)
        for m in ids:
            if m in held:
                held_total += 1
                true_positive += flagged[m]
            else:
                not_held_total += 1
                false_positive += flagged[m]
    return {"detected": true_positive / held_total, "false_claims": false_positive / not_held_total}


if __name__ == "__main__":
    print("SYNTHETIC students, answers sampled from the model's own tables: mechanics only.")
    print("policy  questions  held-and-reported  not-held-but-reported")
    for questions in (4, 8, 16):
        for policy in ("static", "active"):
            r = evaluate(policy, questions)
            print(f"{policy:<7} {questions:>9} {r['detected']:>18.1%} {r['false_claims']:>22.1%}")
