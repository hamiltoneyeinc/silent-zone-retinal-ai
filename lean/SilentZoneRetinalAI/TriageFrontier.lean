import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp

namespace SilentZoneRetinalAI

/-- Mixture sensitivity across clean fraction `(1 - alpha)` and optically degraded Silent-Zone fraction `alpha`. -/
def mixture_rate (alpha r_clean r_silent : ℝ) : ℝ :=
  (1 - alpha) * r_clean + alpha * r_silent

/-- Exact sensitivity loss relative to clean benchmark validation. -/
theorem mixture_sensitivity_drop_exact (alpha s_clean s_silent : ℝ) :
    s_clean - mixture_rate alpha s_clean s_silent = alpha * (s_clean - s_silent) := by
  unfold mixture_rate
  ring

/-- Exact tipping-point threshold on Silent-Zone prevalence `alpha` breaching FDA sensitivity floor `tau_S`. -/
theorem fda_sensitivity_breach_iff (alpha s_clean s_silent tau_S : ℝ)
    (hgap : s_silent < s_clean) :
    mixture_rate alpha s_clean s_silent < tau_S ↔
      (s_clean - tau_S) / (s_clean - s_silent) < alpha := by
  have hpos : 0 < s_clean - s_silent := by linarith
  unfold mixture_rate
  rw [div_lt_iff₀ hpos]
  constructor <;> intro h <;> nlinarith

/-- Effective sensitivity when a fraction `beta ≤ C` of Silent-Zone positives is routed to human overread (`s_overread`). -/
def overread_sensitivity (alpha beta s_clean s_silent s_overread : ℝ) : ℝ :=
  (1 - alpha) * s_clean + (alpha - beta) * s_silent + beta * s_overread

/-- Monotonicity upper bound: under clinic overread capacity cap `beta ≤ C`, effective sensitivity
    cannot exceed the full-capacity ceiling `overread_sensitivity alpha C ...`. -/
theorem overread_capacity_ceiling (alpha beta C s_clean s_silent s_overread : ℝ)
    (hcap : beta ≤ C) (hover : s_silent ≤ s_overread) :
    overread_sensitivity alpha beta s_clean s_silent s_overread ≤
      overread_sensitivity alpha C s_clean s_silent s_overread := by
  unfold overread_sensitivity
  nlinarith

/-- Capacity-Constrained Clinical Triage Impossibility: if even exhausting clinic overread capacity `C`
    on Silent-Zone eyes falls below FDA floor `tau_S`, no capacity-feasible policy `beta ≤ C` can reach `tau_S`. -/
theorem capacity_triage_impossible (alpha beta C s_clean s_silent s_overread tau_S : ℝ)
    (hcap : beta ≤ C) (hover : s_silent ≤ s_overread)
    (hfail : overread_sensitivity alpha C s_clean s_silent s_overread < tau_S) :
    overread_sensitivity alpha beta s_clean s_silent s_overread < tau_S :=
  lt_of_le_of_lt (overread_capacity_ceiling alpha beta C s_clean s_silent s_overread hcap hover) hfail

/-- Exact minimum clinic overread capacity `C_min` needed to restore FDA floor `tau_S`. -/
theorem required_overread_capacity_bound (alpha beta s_clean s_silent s_overread tau_S : ℝ)
    (hover : s_silent < s_overread)
    (hmeet : tau_S ≤ overread_sensitivity alpha beta s_clean s_silent s_overread) :
    (tau_S - mixture_rate alpha s_clean s_silent) / (s_overread - s_silent) ≤ beta := by
  have hpos : 0 < s_overread - s_silent := by linarith
  rw [div_le_iff₀ hpos]
  unfold overread_sensitivity mixture_rate at *
  nlinarith

/-- Exact integer-cohort bridge to FDA IDx-DR sensitivity floor (`85.0% = 85/100`) for CP-SAT verification. -/
theorem integer_fda_sensitivity_iff (TP FN : ℕ) (hpos : 0 < TP + FN) :
    (TP : ℝ) / ((TP + FN : ℕ) : ℝ) < (85 : ℝ) / 100 ↔ 100 * TP < 85 * (TP + FN) := by
  have hrpos : (0 : ℝ) < ((TP + FN : ℕ) : ℝ) := Nat.cast_pos.mpr hpos
  have h100 : (0 : ℝ) < 100 := by norm_num
  rw [div_lt_div_iff₀ hrpos h100]
  norm_cast
  omega

/-- Exact integer-cohort bridge to FDA IDx-DR specificity floor (`82.5% = 825/1000`) for CP-SAT verification. -/
theorem integer_fda_specificity_iff (TN FP : ℕ) (hpos : 0 < TN + FP) :
    (825 : ℝ) / 1000 ≤ (TN : ℝ) / ((TN + FP : ℕ) : ℝ) ↔ 825 * (TN + FP) ≤ 1000 * TN := by
  have hrpos : (0 : ℝ) < ((TN + FP : ℕ) : ℝ) := Nat.cast_pos.mpr hpos
  have h1000 : (0 : ℝ) < 1000 := by norm_num
  rw [div_le_div_iff₀ h1000 hrpos]
  norm_cast
  omega

end SilentZoneRetinalAI
