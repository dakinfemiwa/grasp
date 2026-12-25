"""How much one result should count, given what the student has already done.

Everything counts for something, but the more an answer resembles earlier work the less it says: repeating a
question shows memory as much as skill. The numbers are hand-chosen, not calibrated, and are the only place this
is decided. Right and wrong answers are weighed alike.
"""

EXPOSURE_VERSION = "exposure-1"
SIMILAR = 1 / 3  # a new question with a structure the student has already answered unaided
REPEAT = 0.2  # the same question again; applied once per repeat, so repeats can never add up to much
HELPED = 0.2  # answered with a hint


class Exposure:
    """Feed it one student's results for one topic or skill, oldest first."""

    def __init__(self) -> None:
        self._questions: dict[str, tuple[float, int]] = {}  # question -> (weight when first seen, times seen)
        self._structures: set[str] = set()

    def weigh(self, question: str, structure: str, *, helped: bool = False) -> float:
        first, seen = self._questions.get(question, (SIMILAR if structure in self._structures else 1.0, 0))
        self._questions[question] = (first, seen + 1)
        if not helped:
            self._structures.add(structure)
        return first * REPEAT**seen * (HELPED if helped else 1.0)
