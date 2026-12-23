import Mathlib.Tactic.Linarith
import Mathlib.Data.Real.Basic

-- Smoke check for the first brief example: 3(x + 2) = 21  <->  x + 2 = 7  (over the reals).
theorem grasp_divide_both (x : ℝ) : 3 * (x + 2) = 21 ↔ x + 2 = 7 := by
  constructor <;> intro h <;> linarith

-- Must NOT be provable as an equivalence: x^2 = 9 -> x = 3 is only one direction.
theorem grasp_square_forward (x : ℝ) : x = 3 → x ^ 2 = 9 := by
  intro h; subst h; norm_num
