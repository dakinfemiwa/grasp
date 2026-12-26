"""A published (template, version) never changes: stored questions must regenerate exactly.

Each value fingerprints 200 seeds. If one fails, restore the old behaviour and register a new version instead of
updating the value. Add a line when a new version is published.
"""

import hashlib
import json
from dataclasses import asdict

import pytest

from app.engine import all_templates, generate, get_template

PUBLISHED = {
    ("CALC-MIX-AREA", 1): "be582d84431a61c0",
    ("CALC-MIX-CROSS", 1): "383fd4af0ffd7c44",
    ("CALC-MIX-CURVE", 1): "44aa0d3d6af4bd08",
    ("CALC-OPT-BOX", 1): "b9d264fa6506aa9b",
    ("CALC-OPT-FORM", 1): "cc9d0ac90c950f5e",
    ("CALC-OPT-MODEL", 1): "d6a880691b929a33",
    ("CALC-OPT-REVERSE", 1): "99c49a41d6e5e5f1",
    ("CALC-STAT-COUNT", 1): "d4f22190d80806d5",
    ("CALC-STAT-BUILD", 1): "23c7789e5b76d9bc",
    ("CALC-STAT-TWO", 1): "d17cb1f1b71a881a",
    ("CALC-STAT-POINT", 1): "baa3fe8511ff2160",
    ("CALC-GRAD-TWO", 1): "adc57b3a11fa326b",
    ("CALC-GRAD-COEFFICIENT", 1): "00b4bc4b143757e8",
    ("CALC-GRAD-WHERE", 1): "351e22ef68834003",
    ("CALC-GRAD-POINT", 1): "6a13dba08658608c",
    ("QUAD-ROOTS-CURVE", 2): "06b3eb59fcc3611b",
    ("QUAD-GRAPH-EQUATION", 1): "f52c419e3575acc6",
    ("QUAD-GRAPH-MATCH", 1): "6470a51a7b20d526",
    ("QUAD-GRAPH-READ", 1): "c492b9fdd903ba3b",
    ("QUAD-GRAPH-SOLVE", 1): "e8223621328bb630",
    ("QUAD-ROOTS-BUILD", 1): "08764b6cfe647305",
    ("QUAD-ROOTS-COEFFICIENT", 1): "b053b6227bc0b1dc",
    ("QUAD-ROOTS-CURVE", 1): "a66308553c075402",
    ("QUAD-ROOTS-MISTAKE", 1): "d6ef86a1cf4dbca6",
    ("QUAD-ROOTS-SOLVE", 1): "8fbc4bed1084315f",
    ("AL-ARITHMETIC", 1): "76fa2be5c623db8d",
    ("AL-DIFFERENTIATE", 1): "dd441d4b5c54bad9",
    ("AL-INTEGRATE", 1): "fb975d5a02be34db",
    ("AL-LOGS", 1): "f6acb9d586bb9be2",
    ("GCSE-FACTORISE", 1): "eb14263bd58a234f",
    ("GCSE-FACTORISE", 2): "0c61e7a63cde1c28",
    ("GCSE-PERCENT", 1): "4bc3bc2f2a5a806e",
    ("GCSE-PERCENT", 2): "8f915ff520f05ba0",
    ("GCSE-SIMULTANEOUS", 1): "9f3ab3763ca85ece",
    ("GCSE-TRIANGLE", 1): "6deeeec31a89b894",
    ("LIN-TWO-POINT", 1): "eba1a34ea4e9534b",
    ("QUAD-RECT-AREA", 1): "0e7a5318b7bba009",
    ("QUAD-RECT-AREA", 2): "0f11df8e2ca1f78c",
    ("TRIG-WHEEL-HEIGHT", 1): "6c4f930fdf23bee1",
}


def fingerprint(template) -> str:
    digest = hashlib.sha256()
    for seed in range(200):
        question = asdict(generate(template, seed))
        question.pop("validation")
        question.pop("metadata")  # describes the question; not part of it
        if not question["figures"]:  # these values were recorded before questions could have diagrams
            question.pop("figures")
        digest.update(json.dumps(question, sort_keys=True, default=str).encode())
    return digest.hexdigest()[:16]


@pytest.mark.parametrize("key", PUBLISHED, ids=lambda k: f"{k[0]}-v{k[1]}")
def test_questions_are_unchanged(key):
    assert fingerprint(get_template(*key)) == PUBLISHED[key]


def test_every_version_is_recorded():
    assert {(t.id, t.version) for t in all_templates() if not t.id.startswith("TEST-")} == set(PUBLISHED)
