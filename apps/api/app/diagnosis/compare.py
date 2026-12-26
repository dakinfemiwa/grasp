"""`python -m app.diagnosis.compare`: how three ways of weighing answers treat simulated students.

MECHANICS ONLY. The students are invented, so this shows how each rule behaves, not which is right for real people.
- `count`: every answer counts in full (how Grasp worked before M6);
- `exposure`: what Grasp does now (app.diagnosis.exposure);
- `kinds`: `exposure`, and "secure" also needs three kinds of question answered well, unaided.
"""

import random
from collections.abc import Callable

from app.diagnosis.exposure import Exposure
from app.services.overview import SECURE_AT, confidence_label

KINDS = 6
MIN_KINDS = 3
Answer = tuple[str, str, float]  # question, kind, score

# name -> (chance of being right on a kind they know, on any other kind, how many kinds they know)
STUDENTS = {
    "knows every kind": (0.92, 0.92, KINDS),
    "knows one kind only": (0.95, 0.25, 1),
    "knows half the kinds": (0.92, 0.3, 3),
    "mostly guessing": (0.3, 0.3, 0),
}


def count(answers: list[Answer]) -> str:
    return confidence_label([(score, 1.0) for _, _, score in answers])


def exposure(answers: list[Answer]) -> str:
    e = Exposure()
    return confidence_label([(score, e.weigh(question, kind)) for question, kind, score in answers])


def kinds(answers: list[Answer]) -> str:
    label = exposure(answers)
    good = {kind for _, kind, score in answers if score >= SECURE_AT}
    return "developing" if label == "secure" and len(good) < MIN_KINDS else label


MODELS: dict[str, Callable[[list[Answer]], str]] = {"count": count, "exposure": exposure, "kinds": kinds}


def practise(rng: random.Random, student: str, questions: int, *, varied: bool) -> list[Answer]:
    known, unknown, how_many = STUDENTS[student]
    answers = []
    for n in range(questions):
        kind = rng.randrange(KINDS) if varied else 0
        right = rng.random() < (known if kind < how_many else unknown)
        answers.append((f"q{n}", f"k{kind}", float(right)))
    return answers


def secure_rate(model: str, student: str, questions: int, *, varied: bool, students: int = 2000, seed: int = 11) -> float:
    label = MODELS[model]
    return sum(
        label(practise(random.Random(f"{seed}:{student}:{varied}:{i}"), student, questions, varied=varied)) == "secure"
        for i in range(students)
    ) / students


def main() -> None:
    print("SIMULATED students: how often each rule says \"secure\". Mechanics only.\n")
    print(f"{'student':22}{'practice':12}{'questions':>10}" + "".join(f"{m:>10}" for m in MODELS))
    for student in STUDENTS:
        for varied in (False, True):
            for questions in (5, 15, 30):
                rates = "".join(f"{secure_rate(m, student, questions, varied=varied):10.0%}" for m in MODELS)
                print(f"{student:22}{'varied' if varied else 'one kind':12}{questions:10}{rates}")


if __name__ == "__main__":
    main()
