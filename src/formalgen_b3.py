#!/usr/bin/env python3
"""B3 Silent-Zone Retinal AI unmodified upstream FormalGen (84c9d2a5) compositional artifact.

Links:
  Stage 1 (P11 Anterior-Segment Tear-Film + Straylight):
    (dh_tear [m], I_hi [W/m^2], I_lo [W/m^2], L_bg [W/m^2])
    -> (opd_tear = (n_tear - 1) * dh_tear [m], I_hi_v = (1 - s)*I_hi + s*L_bg [W/m^2], I_lo_v = (1 - s)*I_lo + s*L_bg [W/m^2])
  Stage 2 (Linear-Light Retinal Lesion Differential Attenuation & Exact Recovery):
    -> (delta_I_v = I_hi_v - I_lo_v = (1 - s) * (I_hi - I_lo) [W/m^2],
        I_hi_rec = (I_hi_v - s * L_bg) / (1 - s) = I_hi [W/m^2])
"""
from __future__ import annotations

import os

import json
import sys
from pathlib import Path

if os.environ.get("FORMALGEN_WORKSPACE"): sys.path.insert(0, os.environ["FORMALGEN_WORKSPACE"])
from fgo.verify import make_source_record, run_formalgen_verify

OUT_DIR = Path(os.environ.get("B3_BASE_DIR", str(Path(__file__).resolve().parents[1]))) / "formalgen_replay"


def build_b3_formalgen_case() -> tuple[dict, dict, dict, dict]:
    excerpt = (
        "B3 Silent-Zone Retinal AI Anterior-Segment Optical Cascade (SI Units: m, W/m^2, 1): "
        "(1) Pre-breakup tear-film local thinning dh_tear >= 0 (m) with refractive index n_tear in [1.33, 1.35] (1) "
        "induces air-tear optical path difference opd_tear = (n_tear - 1) * dh_tear (m). "
        "(2) CIE intraocular cataract straylight fraction s in [0, 0.5] (1) and veiling luminance L_bg >= 0 (W/m^2) "
        "transform linear retinal lesion intensities I_hi >= I_lo >= 0 (W/m^2) via "
        "I_hi_v = (1 - s) * I_hi + s * L_bg and I_lo_v = (1 - s) * I_lo + s * L_bg, "
        "contracting linear lesion signal difference to delta_I_v = (1 - s) * (I_hi - I_lo) >= 0 "
        "while permitting exact linear-light straylight inversion I_hi_rec = (I_hi_v - s * L_bg) / (1 - s) = I_hi."
    )
    source = make_source_record("b3_silent_zone_optical_cascade", excerpt)
    objects = [
        {
            "name": "retinal_and_tear_inputs",
            "scale": "Pre-breakup tear-film thinning and linear retinal lesion radiances",
            "fields": {"dh_tear": "m", "I_hi": "W/m^2", "I_lo": "W/m^2", "L_bg": "W/m^2"},
            "bounds": {
                "dh_tear": [0, "inf"],
                "I_hi": [0, "inf"],
                "I_lo": [0, "inf"],
                "L_bg": [0, "inf"],
            },
            "conditions": ["dh_tear >= 0", "I_hi >= I_lo", "I_lo >= 0", "L_bg >= 0"],
        },
        {
            "name": "anterior_segment_degraded",
            "scale": "Air-tear OPD and CIE straylight-veiled linear retinal radiances",
            "fields": {"opd_tear": "m", "I_hi_v": "W/m^2", "I_lo_v": "W/m^2", "L_bg_out": "W/m^2"},
            "bounds": {
                "opd_tear": [0, "inf"],
                "I_hi_v": [0, "inf"],
                "I_lo_v": [0, "inf"],
                "L_bg_out": [0, "inf"],
            },
            "conditions": ["opd_tear >= 0", "I_hi_v >= I_lo_v", "I_lo_v >= 0", "L_bg_out >= 0"],
        },
        {
            "name": "lesion_contrast_and_recovery",
            "scale": "Attenuated linear lesion signal difference and straylight-inverted radiance",
            "fields": {"opd_out": "m", "delta_I_v": "W/m^2", "I_hi_rec": "W/m^2"},
            "bounds": {"opd_out": [0, "inf"], "delta_I_v": [0, "inf"], "I_hi_rec": ["-inf", "inf"]},
            "conditions": ["opd_out >= 0", "delta_I_v >= 0"],
        },
    ]
    params = {
        "n_tear": {"unit": "1", "bounds": [1.33, 1.35], "sign": "positive"},
        "s": {"unit": "1", "bounds": [0.0, 0.5], "sign": "nonnegative"},
    }
    param_conds = ["n_tear >= 133/100", "n_tear <= 135/100", "s >= 0", "s <= 1/2"]
    candidate = {
        "objects": objects,
        "params": params,
        "conditions": param_conds,
        "maps": [
            {
                "name": "f_anterior_degrade",
                "src": "retinal_and_tear_inputs",
                "dst": "anterior_segment_degraded",
                "assignments": {
                    "opd_tear": "(n_tear - 1) * dh_tear",
                    "I_hi_v": "(1 - s) * I_hi + s * L_bg",
                    "I_lo_v": "(1 - s) * I_lo + s * L_bg",
                    "L_bg_out": "L_bg",
                },
                "evidence": ["e_p11_cie_cascade"],
            },
            {
                "name": "f_contrast_and_invert",
                "src": "anterior_segment_degraded",
                "dst": "lesion_contrast_and_recovery",
                "assignments": {
                    "opd_out": "opd_tear",
                    "delta_I_v": "I_hi_v - I_lo_v",
                    "I_hi_rec": "(I_hi_v - s * L_bg_out) / (1 - s)",
                },
                "evidence": ["e_contrast_inversion"],
            },
        ],
        "path": ["f_anterior_degrade", "f_contrast_and_invert"],
        "routes": [],
    }
    reference = {
        "objects": objects,
        "params": params,
        "conditions": param_conds,
        "src": "retinal_and_tear_inputs",
        "dst": "lesion_contrast_and_recovery",
        "path": ["f_anterior_degrade", "f_contrast_and_invert"],
        "outputs": {
            "opd_out": "(n_tear - 1) * dh_tear",
            "delta_I_v": "(1 - s) * (I_hi - I_lo)",
            "I_hi_rec": "I_hi",
        },
    }
    proofs = {
        "helpers": [],
        "proofs": {
            "LeanStaticComposition.preserves_map_0": (
                "simp only [ValidParameters, ValidO1, ValidO2, map_0] at hp hx ⊢\n"
                "rcases hp with ⟨_, _, hp2, _, hp4, hp5, _⟩\n"
                "rcases hx with ⟨hx0, hx1, hx2, hx3, _, hx5, _⟩\n"
                "repeat' apply And.intro\n"
                "all_goals nlinarith"
            ),
            "LeanStaticComposition.defined_map_1": (
                "simp only [ValidParameters] at hp\n"
                "rcases hp with ⟨_, _, _, _, _, hp5, _⟩\n"
                "linarith"
            ),
            "LeanStaticComposition.preserves_map_1": (
                "simp only [ValidO2, ValidO3, map_1] at hx ⊢\n"
                "rcases hx with ⟨_, _, _, hx3, _, hx5, _⟩\n"
                "repeat' apply And.intro\n"
                "all_goals linarith"
            ),
            "LeanStaticComposition.nonempty_O1": (
                "refine ⟨⟨1337 / 1000, 1 / 4⟩, ⟨1 / 2, 1 / 5, 3 / 10, 1 / 1000000⟩, ?_⟩\n"
                "norm_num [ValidParameters, ValidO1]"
            ),
            "LeanStaticComposition.candidate_equals_reference": (
                "simp only [Candidate, FrozenReference, map_0, map_1]\n"
                "simp only [ValidParameters] at hp\n"
                "rcases hp with ⟨_, _, _, _, _, hp5, _⟩\n"
                "have h1ms : (1 : ℝ) - p.c1 ≠ 0 := by linarith\n"
                "ext\n"
                "· field_simp [h1ms]\n"
                "· ring\n"
                "· ring"
            ),
        },
    }
    return candidate, reference, source, proofs


def main():
    candidate, reference, source, proofs = build_b3_formalgen_case()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    res = run_formalgen_verify(candidate, reference, source, "static_maps", OUT_DIR, proofs=proofs)
    print(json.dumps(res, indent=2))
    assert res.get("status") == "passed" and res.get("accepted") is True, f"FormalGen verify failed: {res}"
    print("B3_FORMALGEN_CERT_ACCEPTED_OK")


if __name__ == "__main__":
    main()
