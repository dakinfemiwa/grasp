"""Bayesian Knowledge Tracing, per skill. Pure functions; parameters are heuristics, not calibrated."""

from app.knowledge.schema import BktParams

MODEL_VERSION = "bkt-1"
FLOOR, CEILING = 0.001, 0.999


def _clamp(p: float) -> float:
    return min(CEILING, max(FLOOR, p))


def posterior(p: float, correct: bool, slip: float, guess: float) -> float:
    p = _clamp(p)
    if correct:
        return _clamp(p * (1 - slip) / (p * (1 - slip) + (1 - p) * guess))
    return _clamp(p * slip / (p * slip + (1 - p) * (1 - guess)))


def update(p: float, correct: bool, params: BktParams, *, strength: float = 1.0, learn: bool = False) -> float:
    """One observation. `strength` < 1 moves only part of the way (ambiguous or weak evidence).
    `learn` applies the acquisition transition, for genuine practice opportunities only."""
    after = p + strength * (posterior(p, correct, params.slip, params.guess) - p)
    if learn:
        after += (1 - after) * params.learn
    return _clamp(after)
