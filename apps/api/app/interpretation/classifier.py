"""B2: character n-gram TF-IDF + logistic regression over operation ids, with abstention.

Offline evaluation only. It needs `requirements-ml.txt`, is trained in memory (no model file is loaded)
and is not wired into the API. The argument is extracted by the deterministic grammar, never predicted.
"""

import re

from app.interpretation.dataset import Example, synthetic
from app.interpretation.grammar import _NEEDS_NUMBER, _TERM, _canonical, _normalise
from app.mathematics.rules import Candidate

NONE = "none"


class Classifier:
    def __init__(self, train: list[Example] | None = None, threshold: float = 0.5) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline

        train = train or synthetic("train")
        self.model = make_pipeline(
            TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True),
            LogisticRegression(C=30.0, max_iter=2000, random_state=0),
        )
        self.model.fit([_mask(e.text) for e in train], [e.rule_id or NONE for e in train])
        self.threshold = threshold

    def interpret(self, text: str | None, candidates: list[Candidate] = []) -> Candidate | None:  # noqa: B006
        if not text:
            return None
        probabilities = self.model.predict_proba([_mask(text)])[0]
        best = probabilities.argmax()
        rule = str(self.model.classes_[best])
        if rule == NONE or probabilities[best] < self.threshold:
            return None
        if rule not in _NEEDS_NUMBER:
            return Candidate(rule)
        numbers = {_canonical(w) for w in _normalise(text) if _is_term(w)}
        return Candidate(rule, numbers.pop() if len(numbers) == 1 else None)


def _is_term(word: str) -> bool:
    return re.fullmatch(_TERM, word) is not None


def _mask(text: str) -> str:
    """Numbers carry no information about which operation was meant."""
    return re.sub(r"\d+(?:[./]\d+)?", "0", text.lower())
