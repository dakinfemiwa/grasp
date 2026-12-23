"""Every step-by-step template, across many seeds, plus the marking traps."""

import pytest

from app.engine import generate, get_template
from app.engine.steps import StepTemplate
from app.engine import all_templates
from app.models.enums import StepOutcome

STEPPED = [t for t in all_templates() if isinstance(t, StepTemplate)]


def test_the_eight_topics_have_a_template():
    assert len(STEPPED) == 8


@pytest.mark.parametrize("template", STEPPED, ids=lambda t: t.id)
def test_many_seeds_generate_and_mark_their_own_answer(template):
    for seed in range(300):
        question = generate(template, seed)  # raises if any check fails
        response = template.response_model.model_validate(question.expected_answer)
        params = template.params_model.model_validate(question.parameters)
        assert all(s.outcome is StepOutcome.CORRECT for s in template.mark(params, template.slots_model(), response))


def mark_one(template_id: str, field: str, value: object, seed: int = 1) -> tuple[StepOutcome, str]:
    template = get_template(template_id)
    params = template.params_model.model_validate(generate(template, seed).parameters)
    steps = template.mark(params, template.slots_model(), template.response_model(**{field: value}))
    step = next(s for s in steps if s.step == field)
    return step.outcome, step.feedback


def test_typing_the_question_back_is_not_factorising():
    template = get_template("GCSE-FACTORISE")
    p = template.params_model.model_validate(generate(template, 1).parameters)
    expanded = f"x^2 + ({p.first + p.second})x + ({p.first * p.second})"
    outcome, feedback = mark_one("GCSE-FACTORISE", "factorised", expanded)
    assert outcome is StepOutcome.INCORRECT and "brackets" in feedback
    swapped = f"(x{p.second:+d})(x{p.first:+d})"
    assert mark_one("GCSE-FACTORISE", "factorised", swapped)[0] is StepOutcome.CORRECT


def test_integration_needs_the_constant():
    template = get_template("AL-INTEGRATE")
    answer = generate(template, 1).expected_answer["integral"]
    assert mark_one("AL-INTEGRATE", "integral", answer)[0] is StepOutcome.CORRECT
    outcome, feedback = mark_one("AL-INTEGRATE", "integral", answer.removesuffix(" + c"))
    assert outcome is StepOutcome.INCORRECT and "+ c" in feedback


@pytest.mark.parametrize("bad", ["", "__import__('os')", "x" * 100])
def test_unreadable_expressions_never_crash(bad):
    assert mark_one("AL-DIFFERENTIATE", "derivative", bad)[0] in (StepOutcome.MISSING, StepOutcome.INCORRECT)
