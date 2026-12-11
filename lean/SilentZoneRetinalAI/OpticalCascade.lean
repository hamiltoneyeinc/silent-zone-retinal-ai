import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Positivity
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp

namespace SilentZoneRetinalAI

/-- Linear-light Michelson contrast for positive intensities `Imax`, `Imin`. -/
noncomputable def michelson (Imax Imin : ℝ) : ℝ :=
  (Imax - Imin) / (Imax + Imin)

/-- Linear-light CIE intraocular straylight / veiling-luminance transform. -/
def straylight (s Lbg I : ℝ) : ℝ :=
  (1 - s) * I + s * Lbg

/-- Exact closed-form Michelson contrast after linear-light CIE straylight veiling. -/
theorem straylight_michelson_exact (s Lbg Imax Imin : ℝ) :
    michelson (straylight s Lbg Imax) (straylight s Lbg Imin) =
      ((1 - s) * (Imax - Imin)) / ((1 - s) * (Imax + Imin) + 2 * s * Lbg) := by
  unfold michelson straylight
  have hnum : ((1 - s) * Imax + s * Lbg) - ((1 - s) * Imin + s * Lbg) = (1 - s) * (Imax - Imin) := by ring
  have hsum : ((1 - s) * Imax + s * Lbg) + ((1 - s) * Imin + s * Lbg) = (1 - s) * (Imax + Imin) + 2 * s * Lbg := by ring
  rw [hnum, hsum]

/-- Strict contrast reduction under any positive CIE straylight fraction `s ∈ (0, 1)` with `Lbg > 0`. -/
theorem straylight_strict_contrast_drop (s Lbg Imax Imin : ℝ)
    (hs0 : 0 < s) (hs1 : s < 1) (hL : 0 < Lbg)
    (hImin : 0 ≤ Imin) (hdiff : Imin < Imax) :
    michelson (straylight s Lbg Imax) (straylight s Lbg Imin) < michelson Imax Imin := by
  have hsum_pos : 0 < Imax + Imin := by linarith
  have h1ms : 0 < 1 - s := by linarith
  have hden_pos : 0 < (1 - s) * (Imax + Imin) + 2 * s * Lbg := by
    have h1 : 0 < (1 - s) * (Imax + Imin) := mul_pos h1ms hsum_pos
    have h2 : 0 < 2 * s * Lbg := by positivity
    linarith
  rw [straylight_michelson_exact s Lbg Imax Imin]
  unfold michelson
  rw [div_lt_div_iff₀ hden_pos hsum_pos]
  have hgap : 0 < Imax - Imin := by linarith
  have hterm : 0 < 2 * s * Lbg * (Imax - Imin) := by positivity
  nlinarith

/-- Upper bound `C_post ≤ (1 - s) * C_pre` whenever veiling luminance is at least the lesion mean. -/
theorem straylight_contrast_factor_bound (s Lbg Imax Imin : ℝ)
    (hs0 : 0 ≤ s) (hs1 : s < 1) (hdiff : Imin ≤ Imax)
    (hsum_pos : 0 < Imax + Imin) (hveil : (Imax + Imin) / 2 ≤ Lbg) :
    michelson (straylight s Lbg Imax) (straylight s Lbg Imin) ≤ (1 - s) * michelson Imax Imin := by
  have h1ms : 0 < 1 - s := by linarith
  have hden_ge : Imax + Imin ≤ (1 - s) * (Imax + Imin) + 2 * s * Lbg := by nlinarith
  rw [straylight_michelson_exact s Lbg Imax Imin]
  unfold michelson
  rw [mul_div_assoc]
  exact mul_le_mul_of_nonneg_left (div_le_div_of_nonneg_left (by linarith) hsum_pos hden_ge) (le_of_lt h1ms)

/-- Exact linear-light inversion of CIE straylight when `s ∈ [0, 1)` and `Lbg` are known. -/
theorem linear_straylight_inversion_exact (s Lbg I : ℝ) (hs1 : s < 1) :
    (straylight s Lbg I - s * Lbg) / (1 - s) = I := by
  unfold straylight
  have hne : 1 - s ≠ 0 := by linarith
  field_simp [hne]
  ring

/-- Cascaded optical MTF product across pupil, defocus, tear-film, and straylight stages. -/
def cascade_mtf (Mp Md Mt Ms : ℝ) : ℝ := Mp * Md * Mt * Ms

/-- Any single-stage degradation monotonically reduces the cascaded optical MTF. -/
theorem cascade_mtf_monotone (Mp1 Mp2 Md1 Md2 Mt1 Mt2 Ms1 Ms2 : ℝ)
    (hp1 : 0 ≤ Mp1) (hd1 : 0 ≤ Md1) (ht1 : 0 ≤ Mt1) (hs1 : 0 ≤ Ms1)
    (hp : Mp1 ≤ Mp2) (hd : Md1 ≤ Md2) (ht : Mt1 ≤ Mt2) (hs : Ms1 ≤ Ms2) :
    cascade_mtf Mp1 Md1 Mt1 Ms1 ≤ cascade_mtf Mp2 Md2 Mt2 Ms2 := by
  unfold cascade_mtf
  have hp2 : 0 ≤ Mp2 := le_trans hp1 hp
  have hd2 : 0 ≤ Md2 := le_trans hd1 hd
  have ht2 : 0 ≤ Mt2 := le_trans ht1 ht
  have h12 : Mp1 * Md1 ≤ Mp2 * Md2 := mul_le_mul hp hd hd1 hp2
  have h12_nn : 0 ≤ Mp1 * Md1 := mul_nonneg hp1 hd1
  have h123 : Mp1 * Md1 * Mt1 ≤ Mp2 * Md2 * Mt2 := mul_le_mul h12 ht ht1 (le_trans h12_nn h12)
  have h123_nn : 0 ≤ Mp1 * Md1 * Mt1 := mul_nonneg h12_nn ht1
  exact mul_le_mul h123 hs hs1 (le_trans h123_nn h123)

/-- P11 pre-breakup tear-film anisotropy: greater across-streak OPD variance yields strictly lower Maréchal transfer. -/
theorem marechal_tear_anisotropy (n_tear dh_x dh_y k : ℝ)
    (hn : 1 < n_tear) (hk : 0 < k) (hdy : 0 ≤ dh_y) (hxy : dh_y < dh_x) :
    1 - k * ((n_tear - 1) * dh_x) ^ 2 < 1 - k * ((n_tear - 1) * dh_y) ^ 2 := by
  have hnm : 0 < n_tear - 1 := by linarith
  have hx : (n_tear - 1) * dh_y < (n_tear - 1) * dh_x := mul_lt_mul_of_pos_left hxy hnm
  have hy_nn : 0 ≤ (n_tear - 1) * dh_y := mul_nonneg (le_of_lt hnm) hdy
  have hsq : ((n_tear - 1) * dh_y) ^ 2 < ((n_tear - 1) * dh_x) ^ 2 := by nlinarith
  nlinarith

/-- Silent-Zone Separation Theorem: an optical state can simultaneously pass a low-frequency
    quality gate `q0 * M_low ≥ tau_Q` while failing a high-frequency lesion margin `l0 * M_high < tau_L`. -/
theorem silent_zone_existence (q0 l0 tau_Q tau_L M_low M_high : ℝ)
    (hq0 : 0 < q0) (hl0 : 0 < l0)
    (hlow : tau_Q / q0 ≤ M_low) (hhigh : M_high < tau_L / l0) :
    tau_Q ≤ q0 * M_low ∧ l0 * M_high < tau_L := by
  constructor
  · have := mul_le_mul_of_nonneg_left hlow (le_of_lt hq0)
    have hqne : q0 ≠ 0 := ne_of_gt hq0
    have hcancel : q0 * (tau_Q / q0) = tau_Q := by field_simp [hqne]
    linarith
  · have := mul_lt_mul_of_pos_left hhigh hl0
    have hlne : l0 ≠ 0 := ne_of_gt hl0
    have hcancel : l0 * (tau_L / l0) = tau_L := by field_simp [hlne]
    linarith

end SilentZoneRetinalAI
