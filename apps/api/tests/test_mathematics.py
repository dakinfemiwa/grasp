"""Parser, rule matching and the exact verifier, including the brief's acceptance cases."""

import pytest

from app.mathematics.parse import ParseError, parse_equation, parse_expression
from app.mathematics.poly import Unsupported, equation_poly, to_poly
from app.mathematics.rules import (
    ADD_BOTH,
    DIVIDE_BOTH,
    EXPAND,
    SUBTRACT_BOTH,
    claim_status,
    parse_claimed_reason,
    propose,
)
from app.mathematics.syntax import MathState, to_text
from app.verification import Claim, ExactVerifier, Status, VerificationRequest
from app.verification.exact import solution_set


def verify(a: str, b: str, claim: Claim = Claim.EQUIVALENT):
    return ExactVerifier().verify(VerificationRequest(MathState(parse_equation(a)), MathState(parse_equation(b)), claim))


def rules(a: str, b: str) -> set[str]:
    return {c.rule_id for c in propose(parse_equation(a), parse_equation(b))}


# --- parser ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    ["3(x+2)=21", "3 ( x + 2 ) = 21", "2x-4=0", "x²=9", "x^2 = 9", "0.5x = 2", "−x=5", "3×x=6", "x/2=4", "(x+1)(x-1)=0"],
)
def test_accepts_school_notation(text):
    parse_equation(text)


@pytest.mark.parametrize(
    "text",
    [
        "theorem foo := by sorry",
        "import Mathlib",
        "x = y; rm -rf /",
        "x=\\alpha",
        "2 3 = 6",
        "x=",
        "=5",
        "x=1=2",
        "x^9=1",
        "x^2^2=1",
        "x^1.5=1",
        "sin(x)=1",
        "x" * 200,
        "",
    ],
)
def test_rejects_unsupported_or_hostile_input_as_inert_text(text):
    with pytest.raises(ParseError):
        parse_equation(text)


def test_canonical_form_is_deterministic_and_keeps_strategy_distinct():
    assert to_text(parse_equation("3(x+2)=21")) == to_text(parse_equation("3 (x + 2) = 21"))
    assert to_text(parse_equation("3(x+2)=21")) != to_text(parse_equation("3x+6=21"))  # same meaning, different strategy


def test_polynomial_arithmetic_is_exact():
    assert to_poly(parse_expression("0.1x + 0.2x"), "x") == to_poly(parse_expression("0.3x"), "x")
    assert equation_poly(parse_equation("x/3 = 1/3"), "x")  # no float rounding anywhere


# --- verifier: acceptance scenarios ----------------------------------------------------------


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("3(x+2)=21", "x+2=7"),
        ("x+2=7", "x=5"),
        ("3(x+2)=21", "3x+6=21"),
        ("3x+6=21", "3x=15"),
        ("3x=15", "x=5"),
        ("2x=4", "4=2x"),
    ],
)
def test_valid_transitions_verify(a, b):
    r = verify(a, b)
    assert r.status is Status.VERIFIED
    assert r.verifier == "python-exact" and r.kernel_checked is False


def test_incomplete_distribution_is_disproved_not_assumed():
    r = verify("3(x+2)=21", "3x+2=21")
    assert r.status is Status.DISPROVED
    assert r.counterexample == "5"


def test_squaring_step_is_not_equivalent_and_has_the_missing_root():
    r = verify("x^2=9", "x=3")
    assert r.status is Status.DISPROVED and r.counterexample == "-3"
    assert verify("x^2=9", "x=3", Claim.IMPLIES).status is Status.DISPROVED
    assert verify("x=3", "x^2=9", Claim.IMPLIES).status is Status.VERIFIED  # but this direction does hold


def test_locally_valid_step_after_a_wrong_line():
    # The student's own previous line is the starting point for the local check.
    assert verify("3x+2=21", "3x=19").status is Status.VERIFIED
    assert verify("3(x+2)=21", "3x=19").status is Status.DISPROVED  # not valid from the original


@pytest.mark.parametrize(
    ("a", "b", "code"),
    [
        ("x=1", "x/x=1", "division_by_variable_expression"),
        ("x=1", "1/(x-1)=1", "division_by_variable_expression"),
        ("x=2", "x/0=1", "division_by_zero"),
        ("x^2=2", "x=1", "irrational_roots"),
        ("x^3=8", "x=2", "degree_unsupported"),
        ("x+y=2", "x=1", "multiple_variables"),
    ],
)
def test_unsupported_or_conditional_steps_are_unverified_never_faked(a, b, code):
    r = verify(a, b)
    assert r.status is Status.UNVERIFIED
    assert r.reason_code == code


def test_identities_and_contradictions():
    assert verify("x=x", "0=0").status is Status.VERIFIED  # all reals
    assert verify("x+1=x", "1=2").status is Status.VERIFIED  # no solutions both
    assert verify("x=x", "1=2").status is Status.DISPROVED


def test_solution_set_basics():
    assert solution_set(equation_poly(parse_equation("x^2=9"), "x")) == frozenset({3, -3})
    assert solution_set(equation_poly(parse_equation("x^2=-1"), "x")) == "none"
    with pytest.raises(Unsupported):
        solution_set(equation_poly(parse_equation("x^2=3"), "x"))


# --- rule matching ---------------------------------------------------------------------------


def test_rule_matching_on_both_solution_paths():
    assert rules("3(x+2)=21", "x+2=7") == {DIVIDE_BOTH}
    assert rules("x+2=7", "x=5") == {SUBTRACT_BOTH}
    assert rules("3(x+2)=21", "3x+6=21") == {EXPAND}
    assert rules("3x+6=21", "3x=15") == {SUBTRACT_BOTH}
    assert rules("3x=15", "x=5") == {DIVIDE_BOTH}
    assert rules("x=5", "x+2=7") == {ADD_BOTH}


def test_invalid_step_has_no_invented_operation():
    assert rules("3(x+2)=21", "3x+2=21") == set()


def test_claimed_reason_is_checked_separately_from_validity():
    cands = propose(parse_equation("3(x+2)=21"), parse_equation("x+2=7"))
    assert claim_status(parse_claimed_reason("divide both sides by 3"), cands) == "consistent"
    # The line is valid, but the stated reason is not what was done.
    assert claim_status(parse_claimed_reason("subtract 3 from both sides"), cands) == "inconsistent"
    assert claim_status(parse_claimed_reason("it just works"), cands) == "unrecognised"


@pytest.mark.parametrize(
    "phrase",
    ["divide both sides by 3", "Divide both sides by 3", "divide each side by 3"],
)
def test_phrasing_variants_give_one_representation(phrase):
    c = parse_claimed_reason(phrase)
    assert (c.rule_id, c.argument) == (DIVIDE_BOTH, "3")
