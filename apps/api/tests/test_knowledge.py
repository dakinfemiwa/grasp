import copy

import pytest
import yaml

from app.knowledge import KnowledgeError, get_knowledge, load_knowledge
from app.mathematics.rules import ADD_BOTH, DIVIDE_BOTH, EXPAND, MULTIPLY_BOTH, SIMPLIFY, SUBTRACT_BOTH


def test_shipped_content_is_valid_and_complete():
    k = get_knowledge()
    assert len(k.skills) >= 10 and len(k.misconceptions) == 4 and len(k.probes) >= 4
    assert len(k.content_hash) == 64 and k.release
    for rule in (ADD_BOTH, SUBTRACT_BOTH, MULTIPLY_BOTH, DIVIDE_BOTH, EXPAND, SIMPLIFY):
        assert rule in k.rule_skills, f"matcher rule {rule} has no skill mapping"


def test_content_hash_is_deterministic():
    assert load_knowledge().content_hash == load_knowledge().content_hash


def _write(tmp_path, mutate):
    data = yaml.safe_load((__import__("app.knowledge.schema", fromlist=["x"]).KNOWLEDGE_DIR / "algebra_linear.yaml").read_text(encoding="utf-8"))
    data = copy.deepcopy(data)
    mutate(data)
    (tmp_path / "k.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d["skills"][3].update(prerequisites=["no.such_skill"]), "unknown prerequisite"),
        (lambda d: d["skills"].append(copy.deepcopy(d["skills"][0])), "duplicate skill id"),
        (lambda d: d["rule_skills"][0].update(skills=["ghost.skill"]), "unknown skill"),
        (lambda d: d["probes"][0]["hypotheses"][0].update(misconception="ghost.belief"), "unknown misconception"),
        (lambda d: d["probes"][0]["hypotheses"][0]["given_held"].update(correct=0.9), "sum to 1"),
        (lambda d: d["skills"][0]["bkt"].update(slip=0.6, guess=0.5), r"slip \+ guess"),
        (lambda d: d["skills"][0].update(unexpected="field"), "Extra inputs"),
    ],
)
def test_invalid_content_is_rejected_with_a_reason(tmp_path, mutate, message):
    with pytest.raises(KnowledgeError, match=message):
        load_knowledge(_write(tmp_path, mutate))


def test_prerequisite_cycles_are_rejected(tmp_path):
    def cycle(d):
        d["skills"][0]["prerequisites"] = ["algebra.expand.single_bracket"]  # negatives <- expand <- negatives

    with pytest.raises(KnowledgeError, match="prerequisite cycle"):
        load_knowledge(_write(tmp_path, cycle))


def test_changing_content_changes_the_release_hash(tmp_path):
    before = get_knowledge().content_hash
    other = load_knowledge(_write(tmp_path, lambda d: d["skills"][0].update(title="Changed")))
    assert other.content_hash != before
