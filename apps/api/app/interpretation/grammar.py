"""B1: a hand-authored grammar. It names an operation only when exactly one reading is left.

The mathematical context is used for one thing only: phrasings such as "move the 6 across" that do not
say which operation they mean. It is never used to make a stated operation agree with what was done.
"""

import re

from app.mathematics.parse import ParseError, parse_expression
from app.mathematics.poly import Unsupported, const, poly_text, to_poly
from app.mathematics.rules import ADD_BOTH, DIVIDE_BOTH, EXPAND, MULTIPLY_BOTH, SIMPLIFY, SUBTRACT_BOTH, Candidate

GRAMMAR_VERSION = "grammar-1"

_NUMBER_WORDS = {
    w: str(i) for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve".split()
    )
}
# Phrases are replaced first, longest meaning first, so "multiply out" is never read as "multiply".
_PHRASES = [
    (r"\b(multipl\w*|times|timesed)\s+(it\s+|them\s+)?out( the)?( brackets?)?\b", " EXPAND "),
    (r"\b(remove|removed|removing|open|opened|opening|get rid of|got rid of|undo)\s+(the\s+)?brackets?\b", " EXPAND "),
    (r"\b(take|takes|took|taking|taken)\s+(away|off)\b", " SUBTRACT "),
    (r"\b(take|takes|took|taking|taken)\s+(?=\S+\s+(away|off)\b)", " SUBTRACT "),
    (r"\b(move|moved|moving|bring|brought|send|sent|shift|shifted)\b(?=.*\b(over|across|other side|to the)\b)", " MOVE "),
    (r"\bgroup\w*\s+(the\s+)?like terms\b", " SIMPLIFY "),
    (r"\bhalv\w*\b", " DIVIDE by 2 "),
    (r"\bdoubl\w*\b", " MULTIPLY by 2 "),
]
_WORDS = {
    SUBTRACT_BOTH: "SUBTRACT subtract subtracted subtracting subtraction minus minused deduct deducted remove removed",
    ADD_BOTH: "add added adding addition plus plussed",
    DIVIDE_BOTH: "DIVIDE divide divided dividing division split",
    MULTIPLY_BOTH: "MULTIPLY multiply multiplied multiplying multiplication times timesed",
    EXPAND: "EXPAND expand expanded expanding expansion distribute distributed",
    SIMPLIFY: "SIMPLIFY simplify simplified simplifying collect collected collecting combine combined tidy tidied",
}
_VOCAB = {word: rule for rule, words in _WORDS.items() for word in words.split()}
_NEEDS_NUMBER = (ADD_BOTH, SUBTRACT_BOTH, MULTIPLY_BOTH, DIVIDE_BOTH)
_NEGATION = re.compile(r"\b(not|didnt|didn't|dont|don't|never|instead of|without|no idea|dunno)\b")
_TERM = r"-?\d+(?:[./]\d+)?x?|-?x\b"


def _one_edit(a: str, b: str) -> bool:
    """Damerau distance 1: a substitution, insertion, deletion or swap of neighbours."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        return a[i + 1 :] == b[i + 1 :] or (a[i : i + 2] == b[i : i + 2][::-1] and a[i + 2 :] == b[i + 2 :])
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    return longer[i + 1 :] == shorter[i:]


def _correct(word: str) -> str:
    if word in _VOCAB or len(word) < 4 or not word.isalpha() or word.isupper():
        return word
    close = {v for v in _VOCAB if not v.isupper() and len(v) >= 4 and _one_edit(word, v)}
    return min(close) if close and len({_VOCAB[v] for v in close}) == 1 else word


def _normalise(text: str) -> list[str]:
    t = text.lower().replace("÷", " divide ").replace("×", " multiply ").replace("−", "-").replace("’", "'")
    t = " ".join(_NUMBER_WORDS.get(w, w) for w in re.split(r"[\s,;:!?()]+", t) if w).rstrip(".")
    t = re.sub(r"(?<!\S)\+\s*(?=\d|x)", " add ", t)
    t = re.sub(r"(?<!\S)-\s*(?=\d|x)(?=\S+\s+(from|both|on|each))", " subtract ", t)
    t = re.sub(r"(?<!\S)/\s*(?=\d)", " divide by ", t)
    for pattern, replacement in _PHRASES:
        t = re.sub(pattern, replacement, t)
    return [_correct(w) for w in t.split()]


def _canonical(term: str) -> str | None:
    try:
        poly = to_poly(parse_expression(term), "x")
    except (ParseError, Unsupported):
        return None
    k = const(poly)
    if k is None:
        return poly_text(poly, "x")
    return str(k.numerator) if k.denominator == 1 else f"{k.numerator}/{k.denominator}"


def _argument(words: list[str], verb_at: int, rule: str) -> tuple[bool, str | None]:
    """(unambiguous, argument). The number after "by" wins, then the one after the verb, then a lone one."""
    numbers = [(i, w) for i, w in enumerate(words) if re.fullmatch(_TERM, w)]
    if not numbers:
        return True, None
    if rule in (MULTIPLY_BOTH, DIVIDE_BOTH):
        chosen = [w for i, w in numbers if i and words[i - 1] == "by"] or [w for _, w in numbers]
    else:
        chosen = [w for i, w in numbers if i == verb_at + 1] or [w for _, w in numbers]
    return (False, None) if len(set(chosen)) > 1 else (True, _canonical(chosen[0]))


def interpret(text: str | None, candidates: list[Candidate] = []) -> Candidate | None:  # noqa: B006 - read only
    if not text:
        return None
    if _NEGATION.search(text.lower()):
        return None
    words = _normalise(text)
    found: dict[str, int] = {}
    for i, w in enumerate(words):
        if w in _VOCAB:
            found.setdefault(_VOCAB[w], i)
    if "MOVE" in words and not found:
        numbers = {_canonical(w) for w in words if re.fullmatch(_TERM, w)}
        fits = [c for c in candidates if c.rule_id in (ADD_BOTH, SUBTRACT_BOTH) and c.argument and c.argument.lstrip("-") in
                {n.lstrip("-") for n in numbers if n}]
        return fits[0] if len(fits) == 1 else None
    if len(found) != 1:
        return None
    rule, at = next(iter(found.items()))
    if rule not in _NEEDS_NUMBER:
        return Candidate(rule)
    ok, argument = _argument(words, at, rule)
    return Candidate(rule, argument) if ok else None
