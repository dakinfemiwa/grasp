"""One family, four tasks: the greatest or least value of a quantity in a real situation.

The best value of x is chosen first and the measurements derived from it. `verify` rebuilds the model from the
relationships stated in the question and compares values across everything that is possible in the situation, so it does
not rely on the derivative the worked solution uses. spec_refs cite Edexcel 9MA0 (7.3).
"""

import random
from fractions import Fraction

from pydantic import Field

from app.catalogue import Domain
from app.engine.base import Bounds, Constraint, FieldKind
from app.engine.registry import register
from app.engine.steps import Params, Part
from app.engine.templates.gradient_family import curve_of, number_of, poly, with_values
from app.engine.templates.quadratic_family import steps, text
from app.mathematics.parse import parse_equation
from app.mathematics.poly import Poly, derivative, evaluate, mul, poly_text, pretty, sub, to_poly
from app.mathematics.syntax import Equation
from app.problems.spec import Operation, Problem
from app.problems.template import ProblemTemplate

FAMILY = "optimisation"
SCENARIO = "SCN-PRACTICE-OPTIMISATION"
STEPS_ACROSS = 240


def best(q: Poly, low: Fraction | int, high: Fraction | int, *, greatest: bool = True) -> list[Fraction]:
    """Where q is greatest (or least) among evenly spaced values from low to high, both included."""
    places = [low + (Fraction(high) - low) * i / STEPS_ACROSS for i in range(STEPS_ACROSS + 1)]
    values = [evaluate(q, x) for x in places]
    target = max(values) if greatest else min(values)
    return [x for x, v in zip(places, values, strict=True) if v == target]


def beats_the_rest(q: Poly, x: Fraction, low: Fraction | int, high: Fraction | int, *, greatest: bool = True) -> bool:
    """x is possible, and nothing else that is possible does as well."""
    if not low <= x <= high:
        return False
    sign = 1 if greatest else -1
    others = best(q, low, high, greatest=greatest)
    return all(o == x or sign * evaluate(q, o) < sign * evaluate(q, x) for o in others)


def fraction(value: float) -> Fraction:
    return Fraction(value).limit_denominator(1000)


class OptimisationTask(ProblemTemplate):
    version = 1
    domain = Domain.CALCULUS
    default_scenario = SCENARIO
    spec_refs = ("7.3",)


# --- 1. the model is given ----------------------------------------------------------------------------------------


class ModelParams(Params):
    form: int = Field(ge=0, le=2)
    a: int = Field(ge=1, le=6)
    at: int = Field(ge=1, le=20)
    gap: int = Field(ge=0, le=4)
    c: int = Field(ge=5, le=60)

    @property
    def curve(self) -> Poly:
        square = poly(self.a, -2 * self.a * self.at, self.a * self.at**2)  # a(x - at)²
        if self.form == 0:  # profit: greatest value a·at² - c
            return sub(poly(self.a * self.at**2 - self.c), square)
        if self.form == 1:  # cost: least value c
            return {**square, 0: square[0] + self.c}
        end = self.at + self.gap  # depth: rises until at, then falls until end
        return poly(self.a, -3 * self.a * (self.at + end) // 2, 3 * self.a * self.at * end, self.c)


@register
class OptimiseModel(OptimisationTask):
    """The equation is given, but nothing says "stationary point": the student has to see that greatest means dy/dx = 0."""

    id = "CALC-OPT-MODEL"
    title = "Find the greatest or least value of a model"
    params_model = ModelParams
    parts = (
        Part("x", "CAL-09", "Find x", "Value of x", FieldKind.NUMBER,
             "Picture the graph. What is its gradient at the highest or lowest point?"),
        Part("value", "CAL-09", "Find the greatest or least value", "Greatest or least value", FieldKind.NUMBER,
             "The model tells you the value of the quantity for any x."),
    )
    FORMS = ("greatest_quadratic", "least_quadratic", "greatest_cubic")
    constraints = (
        Constraint("gap_only_for_depth", "gap is used only by the cubic model",
                   lambda p: (p.form == 2) == (p.gap > 0)),
        Constraint("sensible_depth", "the depth must turn twice, keep whole coefficients and stay above 0",
                   lambda p: p.form != 2 or (p.gap in (2, 4) and p.a <= 3 and p.gap <= 2 * p.at <= 12)),
        Constraint("makes_a_profit", "the greatest profit must be above 0 and x must not be tiny",
                   lambda p: p.form == 2 or (p.at >= 4 and (p.form == 1 or p.a * p.at**2 > p.c))),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> ModelParams:
        form, c = rng.randint(*bounds["form"]), rng.randint(*bounds["c"])
        if form == 2:
            gap = rng.choice((2, 4))
            return ModelParams(form=form, a=rng.randint(1, 3), at=rng.randint(gap // 2, 6), gap=gap, c=c)
        a = rng.randint(*bounds["a"])
        low = next(v for v in range(4, 21) if form == 1 or a * v * v > c)
        return ModelParams(form=form, a=a, at=rng.randint(low, bounds["at"][1]), gap=0, c=c)

    def problem(self, p: ModelParams) -> Problem:
        form, q = self.FORMS[p.form], p.curve
        slope, end = derivative(q), p.at + p.gap
        value = evaluate(q, p.at)
        size = derivative(slope)
        given: tuple[Equation, ...] = (parse_equation(f"y = {poly_text(q)}"),)
        if p.form == 2:
            given += (parse_equation(f"x = {end}"),)
            context = "water_depth"
            prompt = (f"The depth of water in a tank, y cm, is modelled by y = {pretty(q)}, where x is the number of hours "
                      f"after midday and 0 ≤ x ≤ {end}. Find the value of x when the water is deepest, and the greatest "
                      "depth.")
            why = (f"The gradient is 0 when the depth is greatest: {pretty(slope)} = 0. This is "
                   f"{3 * p.a}(x - {p.at})(x - {end}) = 0, so x = {p.at} or x = {end}. "
                   f"d²y/dx² = {pretty(size)}. At x = {p.at} this is {evaluate(size, p.at)}, which is negative, so x = {p.at} "
                   "gives the maximum.")
            reasoning = (Operation("interpret_best_as_stationary"), Operation("differentiate"),
                         Operation("set_gradient_zero", (0, 1)), Operation("factorise", (2,)), Operation("zero_product", (3,)),
                         Operation("second_derivative_test", (1, 4)), Operation("choose_solution", (4, 5)),
                         Operation("substitute_in_curve", (6,)))
            others: tuple[tuple[str, ...], ...] = ()
        else:
            least = p.form == 1
            context = "cost" if least else "profit"
            what = ("The cost of making one toy, £y, is modelled by" if least else
                    "A shop's daily profit from selling mugs at £x each, £y, is modelled by")
            ask = (", where x is the number of toys made each day, in hundreds. Find the value of x that makes the cost as "
                   "small as possible, and that cost." if least else
                   ". Find the price that makes the profit as large as possible, and that profit.")
            prompt = f"{what} y = {pretty(q)}{ask}"
            why = (f"The gradient is 0 when y is {'least' if least else 'greatest'}: {pretty(slope)} = 0, so x = {p.at}. "
                   f"d²y/dx² = {size[0]}, which is {'positive' if least else 'negative'}, so this is a "
                   f"{'minimum' if least else 'maximum'}.")
            reasoning = steps("interpret_best_as_stationary", "differentiate", "set_gradient_zero", "solve_linear",
                              "second_derivative_test", "substitute_in_curve")
            others = (("complete_square", "read_turning_point"),)
        return Problem(
            family=FAMILY, task="use_model", form=form, given=given, unknowns=("x", "value"),
            constraints=("one best value inside the range", "whole-number answers"), built_from="chosen best value of x",
            reasoning=reasoning, alternatives=others, direction="forward",
            reasoning_type="calculate", representation="equation", context=context, scaffolding=1,
            difficulty=(2, 2, 3)[p.form], prompt=prompt, answers={"x": float(p.at), "value": float(value)},
            explanations={"x": why, "value": f"Substitute x = {p.at} into the model: {value}."},
        )

    def verify(self, p: ModelParams, problem: Problem) -> list[str]:
        q, a = curve_of(problem.given[0]), problem.answers
        x = fraction(a["x"])
        high = number_of(problem.given[1]) if len(problem.given) == 2 else 2 * x + 1
        right = beats_the_rest(q, x, 0, high, greatest=p.form != 1) and evaluate(q, x) == fraction(a["value"])
        return [] if right else ["another possible value of x does as well or better, or the value is wrong"]


# --- 2. form the model, then use it -------------------------------------------------------------------------------


class FormParams(Params):
    form: int = Field(ge=0, le=1)
    setting: int = Field(ge=0, le=2)
    size: int = Field(ge=4, le=30)


SIDES = (  # three straight sides, with a fourth that costs nothing
    ("pen", "A farmer uses {n} m of fencing to make a rectangular pen against a long straight wall. The wall is one side, so "
     "only the other three sides need fencing", "fencing"),
    ("garden", "A school uses {n} m of edging to mark out a rectangular garden beside a long straight path. The path is one "
     "side, so only the other three sides need edging", "edging"),
    ("swimming", "A lifeguard uses {n} m of rope to mark out a rectangular swimming area beside a long straight beach. The "
     "beach is one side, so only the other three sides need rope", "rope"),
)
PARCELS = (
    ("parcel", "A parcel is a cuboid with square ends of side x cm. Its length added to the distance around one square end is "
     "{n} cm"),
    ("suitcase", "A long case is a cuboid with square ends of side x cm. Its length added to the distance around one square "
     "end is {n} cm"),
    ("box", "A gift box is a cuboid with square ends of side x cm. Its length added to the length of ribbon that goes once "
     "around a square end is {n} cm"),
)


def other_length(e: Equation) -> Poly:
    """y in terms of x, from a statement such as 80 = 2x + y."""
    zero = {"y": Fraction(0)}
    return sub(to_poly(e.lhs, "x"), to_poly(with_values(e.rhs, zero), "x"))


@register
class FormAndOptimise(OptimisationTask):
    id = "CALC-OPT-FORM"
    title = "Form a model and find its greatest value"
    params_model = FormParams
    parts = (
        Part("model", "MOD-05", "Form the model", "Area or volume in terms of x", FieldKind.EXPRESSION,
             "Write the other length in terms of x first. The total you are given lets you do that.", help="Use x only"),
        Part("x", "CAL-09", "Find x", "Value of x for the greatest area or volume", FieldKind.NUMBER,
             "What is the gradient of the model at its greatest value? Check that your x is possible."),
        Part("value", "CAL-09", "Find the greatest value", "Greatest area or volume", FieldKind.NUMBER,
             "Put your value of x into your model."),
    )
    FORMS = ("three_sides", "square_ended_cuboid")

    def sample(self, rng: random.Random, bounds: Bounds) -> FormParams:
        return FormParams(**{name: rng.randint(*bounds[name]) for name in bounds})

    def problem(self, p: FormParams) -> Problem:
        form, x = self.FORMS[p.form], p.size
        if form == "three_sides":
            total = 4 * x
            context, story, _ = SIDES[p.setting]
            q = poly(-2, total, 0)
            prompt = (f"{story.format(n=total)}. The two equal sides are each x metres long. Find the area in terms of x, "
                      "the value of x that gives the greatest area, and that area in m².")
            model = f"The third side is {total} - 2x, so the area is x({total} - 2x) = {pretty(q)}."
            given = (parse_equation(f"{total} = 2x + y"), parse_equation("a = x*y"))
            solve = f"The gradient is 0 when the area is greatest: {pretty(derivative(q))} = 0, so x = {x}."
            reasoning = steps("form_constraint", "eliminate_variable", "form_product", "differentiate", "set_gradient_zero",
                              "solve_linear", "substitute_in_curve")
            others: tuple[tuple[str, ...], ...] = (("form_constraint", "eliminate_variable", "form_product", "complete_square",
                                                    "read_turning_point"),)
        else:
            total = 6 * x
            context, story = PARCELS[p.setting]
            q = poly(-4, total, 0, 0)
            prompt = (f"{story.format(n=total)}. Find the volume in terms of x, the value of x that gives the greatest volume, "
                      "and that volume in cm³.")
            model = f"The length is {total} - 4x, so the volume is x²({total} - 4x) = {pretty(q)}."
            given = (parse_equation(f"{total} = 4x + y"), parse_equation("v = x^2*y"))
            solve = (f"The gradient is 0 when the volume is greatest: {pretty(derivative(q))} = 0. This is 12x({x} - x) = 0, so "
                     f"x = 0 or x = {x}. A side of 0 cm is impossible, so x = {x}.")
            reasoning = steps("form_constraint", "eliminate_variable", "form_product", "differentiate", "set_gradient_zero",
                              "factorise", "zero_product", "reject_impossible", "substitute_in_curve")
            others = ()
        value = evaluate(q, x)
        return Problem(
            family=FAMILY, task="form_and_use_model", form=form, given=given, unknowns=("model", "x", "value"),
            constraints=("lengths are positive", "whole-number answers"), built_from="chosen best value of x",
            reasoning=reasoning, alternatives=others, direction="forward", reasoning_type="construct",
            representation="equation", context=context, scaffolding=1, difficulty=(3, 4)[p.form], prompt=prompt,
            answers={"model": poly_text(q), "x": float(x), "value": float(value)},
            explanations={"model": model, "x": solve, "value": f"Substitute x = {x} into the model: {value}."},
        )

    def verify(self, p: FormParams, problem: Problem) -> list[str]:
        constraint, product = problem.given
        y = other_length(constraint)
        power = to_poly(with_values(product.rhs, {"y": Fraction(1)}), "x")
        q, a = mul(power, y), problem.answers
        x, longest = fraction(a["x"]), y[0] / -y[1]  # where the other length runs out
        if to_poly(parse_equation(f"y = {a['model']}").rhs, "x") != q:
            return ["the model does not match the situation"]
        right = beats_the_rest(q, x, 0, longest) and evaluate(q, x) == fraction(a["value"])
        return [] if right else ["another possible value of x does as well or better, or the value is wrong"]


# --- 3. the open box, with no steps suggested -----------------------------------------------------------------------

# Cards (long side, short side, best cut) for which the best cut is a whole number: the cut is
# (p + q - √(p² - pq + q²)) / 6, so only some rectangles work. Fixed for version 1.
CARDS = (
    (8, 5, 1), (12, 12, 2), (16, 10, 2), (18, 18, 3), (21, 16, 3), (24, 9, 2), (24, 15, 3), (24, 24, 4), (30, 14, 3),
    (30, 30, 5), (32, 20, 4), (36, 36, 6), (40, 25, 5), (42, 32, 6), (45, 24, 5), (48, 18, 4), (48, 30, 6), (48, 48, 8),
    (56, 35, 7), (60, 28, 6), (60, 60, 10),
)
SHEETS = (("tray", "piece of card", "tray"), ("tank", "sheet of metal", "tank"), ("planter", "sheet of plastic", "planter"))


class BoxParams(Params):
    card: int = Field(ge=0, le=len(CARDS) - 1)
    setting: int = Field(ge=0, le=2)


@register
class OpenBox(OptimisationTask):
    id = "CALC-OPT-BOX"
    title = "Find the greatest volume of an open box"
    params_model = BoxParams
    parts = (
        Part("x", "CAL-09", "Find the size of the squares", "Side of each square (cm)", FieldKind.NUMBER,
             "Call the side of each square x. How long, wide and deep is the box?"),
        Part("volume", "CAL-09", "Find the greatest volume", "Greatest volume (cm³)", FieldKind.NUMBER,
             "Put your value of x into your expression for the volume."),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> BoxParams:
        return BoxParams(**{name: rng.randint(*bounds[name]) for name in bounds})

    def problem(self, p: BoxParams) -> Problem:
        long, short, cut = CARDS[p.card]
        context, sheet, thing = SHEETS[p.setting]
        q = mul(mul(poly(-2, long), poly(-2, short)), poly(1, 0))
        slope = derivative(q)
        rejected = Fraction(long + short, 3) - cut  # the two solutions add up to (long + short)/3
        volume = evaluate(q, cut)
        size = f"a square {sheet} with sides of {long} cm" if long == short else f"a rectangular {sheet} {long} cm long and {short} cm wide"
        return Problem(
            family=FAMILY, task="open_box", form="cut_corners",
            given=(parse_equation(f"v = x({long} - 2x)({short} - 2x)"), parse_equation(f"x = {text(Fraction(short, 2))}")),
            unknowns=("x", "volume"), constraints=("one of the two solutions is impossible", "whole-number answers"),
            built_from="chosen size of cut", reasoning=steps(
                "introduce_variable", "form_product", "expand", "differentiate", "set_gradient_zero", "solve_quadratic",
                "reject_impossible", "substitute_in_curve"),
            direction="forward", reasoning_type="construct", representation="equation", context=context, difficulty=4,
            prompt=f"An open {thing} is made from {size}. Equal squares are cut from the four corners, and the sides are folded "
            "up. Find the side of each square that gives the greatest volume, and that volume.",
            answers={"x": float(cut), "volume": float(volume)},
            explanations={
                "x": f"Let each square have side x cm. The {thing} is {long} - 2x long, {short} - 2x wide and x deep, so its "
                     f"volume is x({long} - 2x)({short} - 2x) = {pretty(q)}. The gradient is 0 when the volume is greatest: "
                     f"{pretty(slope)} = 0. The solutions are x = {cut} and x = {text(rejected)}. The width {short} - 2x must "
                     f"be more than 0, so x is less than {text(Fraction(short, 2))} and x = {cut}.",
                "volume": f"Substitute x = {cut}: {cut} × {long - 2 * cut} × {short - 2 * cut} = {volume}.",
            },
        )

    def verify(self, p: BoxParams, problem: Problem) -> list[str]:
        q, a = curve_of(problem.given[0]), problem.answers
        x = fraction(a["x"])
        right = beats_the_rest(q, x, 0, number_of(problem.given[1])) and evaluate(q, x) == fraction(a["volume"])
        return [] if right else ["another cut does as well or better, or the volume is wrong"]


# --- 4. backwards: the best value is known --------------------------------------------------------------------------


class ReverseParams(Params):
    form: int = Field(ge=0, le=1)
    setting: int = Field(ge=0, le=2)
    a: int = Field(ge=1, le=5)
    at: int = Field(ge=4, le=25)
    c: int = Field(ge=0, le=60)


@register
class ReverseOptimum(OptimisationTask):
    """The greatest value is given and the measurement is not, so the best x has to be found in terms of a letter."""

    id = "CALC-OPT-REVERSE"
    title = "Work back from a greatest value"
    params_model = ReverseParams
    parts = (
        Part("k", "CAL-09", "Find the unknown", "Value of k", FieldKind.NUMBER,
             "Treat k as a number you do not know yet. Which x gives the greatest value, in terms of k?"),
    )
    FORMS = ("unknown_coefficient", "unknown_length")
    constraints = (
        Constraint("no_unused_values", "a and c are used only by the profit model, and setting only by the area",
                   lambda p: (p.setting == 0 and p.c > 0) if p.form == 0 else (p.a == 1 and p.c == 0)),
        Constraint("makes_a_profit", "the greatest profit must be above 0",
                   lambda p: p.form == 1 or p.a * p.at**2 > p.c),
    )

    def sample(self, rng: random.Random, bounds: Bounds) -> ReverseParams:
        form, at = rng.randint(*bounds["form"]), rng.randint(*bounds["at"])
        if form == 1:
            return ReverseParams(form=1, setting=rng.randint(*bounds["setting"]), a=1, at=at, c=0)
        a = rng.randint(*bounds["a"])
        return ReverseParams(form=0, setting=0, a=a, at=at, c=rng.randint(1, min(bounds["c"][1], a * at**2 - 1)))

    def problem(self, p: ReverseParams) -> Problem:
        form = self.FORMS[p.form]
        if form == "unknown_coefficient":
            k, value = 2 * p.a * p.at, p.a * p.at**2 - p.c
            lead = poly_text(poly(-p.a, 0, 0))
            context, given = "profit", (parse_equation(f"y = {lead} + k*x - {p.c}"), parse_equation(f"y = {value}"))
            prompt = (f"A shop's daily profit from selling mugs at £x each, £y, is modelled by y = {pretty(poly(-p.a, 0, 0))} + "
                      f"kx - {p.c}, where k is a positive constant. The greatest possible daily profit is £{value}. Find the "
                      "value of k.")
            explain = (f"Differentiating, dy/dx = {pretty(poly(-2 * p.a, 0))} + k, which is 0 when x = k/{2 * p.a}. The profit there "
                       f"is k²/{4 * p.a} - {p.c}, and this is {value}. So k² = {k * k}, and k is positive, so k = {k}.")
            reasoning = steps("differentiate_with_constant", "set_gradient_zero", "solve_for_x_in_terms_of_constant",
                              "substitute_in_curve", "equate_to_known_value", "solve_quadratic", "reject_impossible")
        else:
            k, value = 4 * p.at, 2 * p.at**2
            context, story, material = SIDES[p.setting]
            given = (parse_equation("y = x*(k - 2x)"), parse_equation(f"y = {value}"))
            prompt = f"{story.format(n='k')}. The greatest area that can be made is {value} m². Find the value of k."
            explain = (f"Let the two equal sides be x metres. The third side is k - 2x, because the {material} is k metres long, so "
                       "the area is x(k - 2x) = kx - 2x². Its gradient is k - 4x, which is 0 when x = k/4. The area there is k²/8, "
                       f"and this is {value}. So k² = {k * k}, and a length is positive, so k = {k}.")
            reasoning = steps("introduce_variable", "form_constraint", "eliminate_variable", "form_product",
                              "differentiate_with_constant", "set_gradient_zero", "solve_for_x_in_terms_of_constant",
                              "substitute_in_curve", "equate_to_known_value", "solve_quadratic", "reject_impossible")
        return Problem(
            family=FAMILY, task="work_back", form=form, given=given, unknowns=("k",),
            constraints=("k is positive", "whole-number answers"), built_from="chosen best value of x", reasoning=reasoning,
            alternatives=(("complete_square", "equate_to_known_value"),), direction="backward", reasoning_type="find_unknown",
            representation="equation", context=context, difficulty=(4, 5)[p.form], prompt=prompt, answers={"k": float(k)},
            explanations={"k": explain},
        )

    def verify(self, p: ReverseParams, problem: Problem) -> list[str]:
        k, value = fraction(problem.answers["k"]), number_of(problem.given[1])
        if k <= 0:
            return ["k must be positive"]

        def greatest(size: Fraction) -> Fraction:
            q = to_poly(with_values(problem.given[0].rhs, {"k": size}), "x")
            # A quadratic is symmetrical, so its highest point is midway between two places with equal values.
            return evaluate(q, -q[1] / q[2] / 2)

        # The greatest value rises with k, so only one positive k can give the stated one.
        return [] if greatest(k) == value and greatest(k + 1) > value else ["k does not give the stated greatest value"]


