"""Belief that one misconception is held: a two-hypothesis Bayesian update per misconception.

"Not held" covers both slips and other errors. Misconceptions are treated as independent of each other
and of skill mastery; that is a modelling convenience, not a claim about how people think.
"""

from app.knowledge.schema import Likelihood

MODEL_VERSION = "misc-1"

# For lines that are not an authored probe.
GENERIC_HELD = Likelihood(correct=0.30, matches=0.55, other_wrong=0.15)
GENERIC_NOT_HELD = Likelihood(correct=0.85, matches=0.03, other_wrong=0.12)


def update(p: float, response: str, held: Likelihood = GENERIC_HELD, not_held: Likelihood = GENERIC_NOT_HELD) -> float:
    with_it = p * getattr(held, response)
    without = (1 - p) * getattr(not_held, response)
    return min(0.999, max(0.001, with_it / (with_it + without)))
