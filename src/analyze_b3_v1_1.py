#!/usr/bin/env python3
"""B3 Silent-Zone Retinal AI (v1.1.0): Hardened Single-Source Analysis, Exhaustive CP-SAT
Verification, Bilateral Patient-Level & Krause DME Sensitivity, Alternative Quality Gates,
2^3 Factorial Mitigation Ablation, and 4 Publication-Grade 300-DPI Figures.

Preserves historical v1.0.0 artifacts untouched; writes canonical receipts/b3_v1_1_results.json
and paper/paper_data.json with zero hardcoded defaults and fail-closed validation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow.parquet as pq
from ortools.sat.python import cp_model
from scipy.stats import binomtest
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold

BASE = Path(os.environ.get("B3_BASE_DIR", str(Path(__file__).resolve().parents[1])))
RAW_DIR = (BASE / "receipts" / "raw_scores") if (BASE / "receipts" / "raw_scores").is_dir() else (BASE / "results" / "raw_scores")
V11_DIR = (BASE / "receipts" / "raw_scores_v1_1") if (BASE / "receipts" / "raw_scores_v1_1").is_dir() else (BASE / "results" / "raw_scores_v1_1")
META_DIR = BASE / "data" / "external_metadata"
FIG_DIR = BASE / "paper" / "figures"
CLIN_DIR = BASE / "clinician_gradability_packet"

MODEL_LIST = [
    ("resnet50", "ResNet-50"),
    ("convnext_small", "ConvNeXt-Small"),
    ("efficientnet_b0", "EfficientNet-B0"),
    ("vit_small_dinov2", "DINOv2-ViT-Small"),
]

CORE_COND_LIST = [
    ("clean", "Clean Baseline"),
    ("tear_prebreakup_p11", "Simulated Tear-Film Streak"),
    ("cataract_mod_s30", "Simulated Cataract Veil (s=0.30)"),
    ("miosis_defocus_1d", "Simulated Blur + Vignetting"),
    ("elderly_mild_combo", "Simulated Elderly Mild Composite"),
    ("elderly_mod_combo", "Simulated Elderly Moderate Composite"),
    ("mitigation_tears_only", "Simulated Tear-Blur Removal"),
    ("mitigation_tears_plus_linear_comp", "Simulated Tear Removal + Full Bundle (I+U+B)"),
]

EXT_COND_LIST = [
    ("elderly_mid_combo", "Simulated Elderly Intermediate Composite"),
    ("ablation_iub_000", "Ablation 000: Mask/Cast Control"),
    ("ablation_iub_100", "Ablation 100: Straylight Inversion (I)"),
    ("ablation_iub_010", "Ablation 010: Unsharp Masking (U)"),
    ("ablation_iub_001", "Ablation 001: Conditional Blue Gain (B)"),
    ("ablation_iub_110", "Ablation 110: Inversion + Unsharp (I+U)"),
    ("ablation_iub_101", "Ablation 101: Inversion + Blue Gain (I+B)"),
    ("ablation_iub_011", "Ablation 011: Unsharp + Blue Gain (U+B)"),
    ("clean_unsharp_control", "Clean + Unsharp Masking Control"),
]

EXPECTED_LEAN_THEOREMS = [
    "SilentZoneRetinalAI.straylight_michelson_exact",
    "SilentZoneRetinalAI.straylight_strict_contrast_drop",
    "SilentZoneRetinalAI.straylight_contrast_factor_bound",
    "SilentZoneRetinalAI.linear_straylight_inversion_exact",
    "SilentZoneRetinalAI.cascade_mtf_monotone",
    "SilentZoneRetinalAI.marechal_tear_anisotropy",
    "SilentZoneRetinalAI.silent_zone_existence",
    "SilentZoneRetinalAI.mixture_sensitivity_drop_exact",
    "SilentZoneRetinalAI.fda_sensitivity_breach_iff",
    "SilentZoneRetinalAI.overread_capacity_ceiling",
    "SilentZoneRetinalAI.capacity_triage_impossible",
    "SilentZoneRetinalAI.required_overread_capacity_bound",
    "SilentZoneRetinalAI.integer_fda_sensitivity_iff",
    "SilentZoneRetinalAI.integer_fda_specificity_iff",
]
ALLOWED_STD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
Z_95 = 1.959963984540054


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wilson_ci(k: int, n: int, z: float = Z_95) -> dict[str, Any]:
    if n <= 0:
        return {
            "k": int(k),
            "n": 0,
            "pct": None,
            "ci_lo": None,
            "ci_hi": None,
            "pct_1d": "—",
            "ci_1d": "—",
            "ci_compact": "—",
        }
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    lo = max(0.0, center - half) * 100.0
    hi = min(1.0, center + half) * 100.0
    return {
        "k": int(k),
        "n": int(n),
        "pct": round(p * 100.0, 4),
        "ci_lo": round(lo, 4),
        "ci_hi": round(hi, 4),
        "pct_1d": f"{p * 100.0:.1f}",
        "ci_1d": f"{lo:.1f}%–{hi:.1f}%",
        "ci_compact": f"{lo:.1f}–{hi:.1f}",
    }


def newcombe_paired_diff_ci(pred_a: np.ndarray, pred_b: np.ndarray, mask: np.ndarray, z: float = Z_95) -> dict[str, Any]:
    """Newcombe (1998) Method 10 paired binomial proportion difference CI for (p_b - p_a) in percentage points.

    Positive values mean pred_b > pred_a; negative values mean pred_b < pred_a (e.g., degraded - clean).
    """
    a = pred_a[mask].astype(int)
    b = pred_b[mask].astype(int)
    n = int(len(a))
    if n == 0:
        return {
            "n": 0, "n11": 0, "n10": 0, "n01": 0, "n00": 0,
            "p_a_pct": None, "p_b_pct": None, "diff_pp": None,
            "ci_lo_pp": None, "ci_hi_pp": None, "diff_1d": "—", "ci_1d": "—",
        }
    n11 = int(((a == 1) & (b == 1)).sum())
    n10 = int(((a == 1) & (b == 0)).sum())  # a only
    n01 = int(((a == 0) & (b == 1)).sum())  # b only
    n00 = int(((a == 0) & (b == 0)).sum())
    # Marginal Wilson intervals for p_a = (n11+n10)/n and p_b = (n11+n01)/n
    def _w(k: int) -> tuple[float, float, float]:
        p = k / n
        den = 1.0 + z * z / n
        c = (p + z * z / (2.0 * n)) / den
        h = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / den
        return p, max(0.0, c - h), min(1.0, c + h)

    p1, l1, u1 = _w(n11 + n01)  # b
    p2, l2, u2 = _w(n11 + n10)  # a
    # Empirical phi correlation with Newcombe continuity/boundary correction
    denom_sq = (n11 + n01) * (n10 + n00) * (n11 + n10) * (n01 + n00)
    if denom_sq == 0:
        phi = 0.0
    else:
        num = n11 * n00 - n10 * n01
        if num > n / 2.0:
            num_adj = num - n / 2.0
        elif num < 0:
            num_adj = num
        else:
            num_adj = 0.0
        phi = max(-1.0, min(1.0, num_adj / math.sqrt(denom_sq)))

    delta_l = math.sqrt(max(0.0, (p1 - l1) ** 2 - 2.0 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    delta_u = math.sqrt(max(0.0, (u1 - p1) ** 2 - 2.0 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    diff = (p1 - p2) * 100.0
    lo = max(-100.0, (p1 - p2 - delta_l) * 100.0)
    hi = min(100.0, (p1 - p2 + delta_u) * 100.0)
    return {
        "n": n, "n11": n11, "n10": n10, "n01": n01, "n00": n00,
        "p_a_pct": round(p2 * 100.0, 4),
        "p_b_pct": round(p1 * 100.0, 4),
        "diff_pp": round(diff, 4),
        "ci_lo_pp": round(lo, 4),
        "ci_hi_pp": round(hi, 4),
        "diff_1d": f"{diff:+.1f}",
        "ci_1d": f"{lo:+.1f} to {hi:+.1f}",
    }


def mcnemar_exact(pred_a: np.ndarray, pred_b: np.ndarray, mask: np.ndarray) -> dict[str, Any]:
    a = pred_a[mask]
    b = pred_b[mask]
    n10 = int(((a == 1) & (b == 0)).sum())
    n01 = int(((a == 0) & (b == 1)).sum())
    nt = n10 + n01
    pval = float(binomtest(min(n10, n01), nt, 0.5).pvalue) if nt > 0 else 1.0
    return {"clean_only_n10": n10, "deg_only_n01": n01, "discordant": nt, "p_exact": pval}


def fit_threshold_for_spec(y_true: np.ndarray, scores: np.ndarray, target_spec: float = 0.85) -> float:
    fpr, tpr, thrs = roc_curve(y_true, scores)
    ok = np.where((1.0 - fpr) >= target_spec)[0]
    idx = ok[np.argmax(tpr[ok])] if len(ok) > 0 else int(np.argmax(tpr - fpr))
    return float(thrs[idx])


def solve_cpsat_and_enumerate_triage(
    y_bin: np.ndarray,
    pred_bin: np.ndarray,
    quality_score: np.ndarray,
    cap_frac: float,
    overread_perfect: bool = True,
) -> dict[str, Any]:
    """Hardened CP-SAT monotone triage verifier + independent exhaustive prefix cross-check.

    Rejects any solver status other than OPTIMAL or INFEASIBLE, asserts 100% agreement between
    OR-Tools CP-SAT and direct distinct-score prefix enumeration, breaks sensitivity ties by
    maximizing specificity, and reports both unconstrained and specificity-constrained maxima.
    """
    N = int(len(y_bin))
    K_cap = int(math.floor(cap_frac * N))
    P = int((y_bin == 1).sum())
    Neg = int((y_bin == 0).sum())
    require(P > 0 and Neg > 0, "Empty positive or negative class in triage solver")

    order = np.argsort(quality_score, kind="mergesort")
    y_ord = y_bin[order]
    p_ord = pred_bin[order]
    q_ord = quality_score[order]

    cand_m = [0]
    for m in range(1, min(K_cap, N) + 1):
        if m == N or q_ord[m - 1] < q_ord[m]:
            cand_m.append(m)

    # Prefix sums for O(N) exact enumeration
    pos_pref = np.concatenate(([0], np.cumsum(y_ord == 1)))
    neg_pref = np.concatenate(([0], np.cumsum(y_ord == 0)))
    tp_rem_arr = np.concatenate((np.cumsum(((y_ord == 1) & (p_ord == 1))[::-1])[::-1], [0]))
    tn_rem_arr = np.concatenate((np.cumsum(((y_ord == 0) & (p_ord == 0))[::-1])[::-1], [0]))

    tp_vals, tn_vals, abs_vals = [], [], []
    for m in cand_m:
        pos_abs = int(pos_pref[m])
        neg_abs = int(neg_pref[m])
        tp_rem = int(tp_rem_arr[m])
        tn_rem = int(tn_rem_arr[m])
        if overread_perfect:
            tp_tot = tp_rem + pos_abs
            tn_tot = tn_rem + neg_abs
        else:
            tp_tot = tp_rem + (95 * pos_abs) // 100
            tn_tot = tn_rem + (95 * neg_abs) // 100
        tp_vals.append(tp_tot)
        tn_vals.append(tn_tot)
        abs_vals.append(m)

    # Independent exhaustive prefix enumeration
    enum_feasible = [
        (abs_vals[j], tp_vals[j], tn_vals[j], j)
        for j in range(len(cand_m))
        if abs_vals[j] <= K_cap and 100 * tp_vals[j] >= 85 * P and 1000 * tn_vals[j] >= 825 * Neg
    ]
    enum_is_feas = len(enum_feasible) > 0
    enum_best = min(enum_feasible, key=lambda t: (t[0], -t[1], -t[2])) if enum_is_feas else None

    # OR-Tools CP-SAT exact integer solve
    model = cp_model.CpModel()
    z = [model.NewBoolVar(f"cut_{j}") for j in range(len(cand_m))]
    model.AddExactlyOne(z)
    tp_expr = cp_model.LinearExpr.WeightedSum(z, tp_vals)
    tn_expr = cp_model.LinearExpr.WeightedSum(z, tn_vals)
    abs_expr = cp_model.LinearExpr.WeightedSum(z, abs_vals)
    model.Add(abs_expr <= K_cap)
    model.Add(100 * tp_expr >= 85 * P)
    model.Add(1000 * tn_expr >= 825 * Neg)
    model.Minimize(abs_expr)

    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 20261210
    status = solver.Solve(model)
    require(
        status in (cp_model.OPTIMAL, cp_model.INFEASIBLE),
        f"Unexpected CP-SAT solver status {solver.StatusName(status)} (required OPTIMAL or INFEASIBLE)",
    )
    cpsat_is_feas = status == cp_model.OPTIMAL
    require(
        cpsat_is_feas == enum_is_feas,
        f"CP-SAT vs enumeration feasibility mismatch: {cpsat_is_feas} vs {enum_is_feas}",
    )

    min_abs = None
    sel_tp = None
    sel_tn = None
    if cpsat_is_feas:
        min_abs = int(solver.Value(abs_expr))
        sel_tp = int(solver.Value(tp_expr))
        sel_tn = int(solver.Value(tn_expr))
        require(min_abs == enum_best[0], f"CP-SAT min_abs {min_abs} != enum {enum_best[0]}")

    # Unconstrained max sensitivity (tie-broken by max specificity, then min abstentions!)
    best_unc_j = max(range(len(cand_m)), key=lambda j: (tp_vals[j], tn_vals[j], -abs_vals[j]))
    # Specificity-constrained max sensitivity (1000*TN >= 825*Neg)
    spec_ok_js = [j for j in range(len(cand_m)) if 1000 * tn_vals[j] >= 825 * Neg]
    best_sc_j = max(spec_ok_js, key=lambda j: (tp_vals[j], tn_vals[j], -abs_vals[j])) if spec_ok_js else None

    return {
        "cap_frac": cap_frac,
        "cap_images": K_cap,
        "exploratory_cap": cap_frac > 0.30,
        "cpsat_status": "OPTIMAL" if cpsat_is_feas else "INFEASIBLE",
        "solver_raw_status": solver.StatusName(status),
        "enumeration_verified": True,
        "cutpoints_exhaustively_evaluated": len(cand_m),
        "feasible": cpsat_is_feas,
        "min_abstain_images_if_feasible": min_abs,
        "min_abstain_pct_if_feasible": round(100.0 * min_abs / N, 2) if min_abs is not None else None,
        "selected_tp_if_feasible": sel_tp,
        "selected_tn_if_feasible": sel_tn,
        "selected_sens_pct_if_feasible": round(100.0 * sel_tp / P, 2) if sel_tp is not None else None,
        "selected_spec_pct_if_feasible": round(100.0 * sel_tn / Neg, 2) if sel_tn is not None else None,
        "max_achievable_sens_pct": round(100.0 * tp_vals[best_unc_j] / P, 2),
        "spec_at_max_sens_pct": round(100.0 * tn_vals[best_unc_j] / Neg, 2),
        "max_sens_spec_constrained_pct": round(100.0 * tp_vals[best_sc_j] / P, 2) if best_sc_j is not None else None,
        "spec_at_max_sens_spec_constrained_pct": round(100.0 * tn_vals[best_sc_j] / Neg, 2) if best_sc_j is not None else None,
    }


def verify_lean_and_formalgen() -> dict[str, Any]:
    """Run live Lean 4.33.1 `lake build` and parse theorem/axiom output + verify FormalGen receipts."""
    env = os.environ.copy()
    env["PATH"] = f"{os.environ.get('LEAN_BIN_DIR', '')}:{env.get('PATH', '')}"
    proc = subprocess.run(
        ["lake", "build"],
        cwd=str(BASE / "lean"),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    out = proc.stdout + "\n" + proc.stderr
    require(proc.returncode == 0, f"Lean lake build failed (rc={proc.returncode}): {out[-600:]}")
    # Also replay axiom printing cleanly via lean on SilentZoneRetinalAI.lean
    ax_proc = subprocess.run(
        ["lake", "env", "lean", "SilentZoneRetinalAI.lean"],
        cwd=str(BASE / "lean"),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    ax_out = ax_proc.stdout + "\n" + ax_proc.stderr
    require(ax_proc.returncode == 0, f"Lean axiom check failed: {ax_out[-600:]}")

    parsed_axioms: dict[str, list[str]] = {}
    for line in ax_out.splitlines():
        m = re.search(r"'([^']+)' depends on axioms: \[([^\]]*)\]", line)
        if m:
            thm = m.group(1)
            axs = [a.strip() for a in m.group(2).split(",") if a.strip()]
            parsed_axioms[thm] = axs
    require(
        sorted(parsed_axioms.keys()) == sorted(EXPECTED_LEAN_THEOREMS),
        f"Lean theorem inventory mismatch: got {len(parsed_axioms)}, expected {len(EXPECTED_LEAN_THEOREMS)}",
    )
    all_lean_axioms = sorted({a for axs in parsed_axioms.values() for a in axs})
    require(
        set(all_lean_axioms).issubset(ALLOWED_STD_AXIOMS),
        f"Non-standard Lean axioms detected: {all_lean_axioms}",
    )
    # Check zero sorry in Lean source files
    for lf in (BASE / "lean").rglob("*.lean"):
        if ".lake" in lf.parts:
            continue
        txt = lf.read_text(encoding="utf-8")
        require(not re.search(r"\bsorry\b|\badmit\b", txt), f"Found sorry/admit in {lf}")

    # Verify FormalGen receipts fail-closed (supports both workspace receipts/formalgen_cert and public formalgen_replay)
    fg_dir = (BASE / "receipts" / "formalgen_cert") if (BASE / "receipts" / "formalgen_cert").is_dir() else (BASE / "formalgen_replay")
    fg_drv_p = fg_dir / "driver_summary.json"
    fg_ver_p = fg_dir / "verification.json"
    fg_gen_p = fg_dir / "generated.lean"
    fg_cert_p = fg_dir / "certificate.lean"
    for p in (fg_drv_p, fg_ver_p, fg_gen_p, fg_cert_p):
        require(p.is_file(), f"Missing FormalGen artifact: {p}")
    fg_drv = json.loads(fg_drv_p.read_text(encoding="utf-8"))
    fg_ver = json.loads(fg_ver_p.read_text(encoding="utf-8"))
    cert = fg_ver.get("certificate") or {}
    fg_ax_map = cert.get("axioms") or {}
    fg_axioms = sorted({a for ax_list in fg_ax_map.values() for a in ax_list})
    fg_unproved = cert.get("unproved_theorems")
    require(fg_drv.get("status") == "passed" and fg_drv.get("accepted") is True, "FormalGen driver_summary not accepted")
    require(fg_drv.get("vendor_clean") is True, "FormalGen vendor_clean is not True")
    require(fg_unproved == [], f"FormalGen unproved_theorems non-empty: {fg_unproved}")
    require(set(fg_axioms).issubset(ALLOWED_STD_AXIOMS), f"Non-standard FormalGen axioms: {fg_axioms}")
    cert_sha = sha256_file(fg_cert_p)
    gen_sha = sha256_file(fg_gen_p)
    require(
        cert_sha == fg_drv.get("certificate_sha256"),
        f"FormalGen certificate.lean SHA-256 mismatch: {cert_sha} != {fg_drv.get('certificate_sha256')}",
    )

    lean_ver = subprocess.run(["lean", "--version"], env=env, capture_output=True, text=True, check=True).stdout.strip()
    return {
        "lean_version_string": lean_ver,
        "lean_library": "SilentZoneRetinalAI",
        "lean_theorems_proved": len(parsed_axioms),
        "lean_theorem_names": sorted(parsed_axioms.keys()),
        "lean_axioms_only": all_lean_axioms,
        "lean_zero_sorry_verified": True,
        "formalgen_upstream_tool_commit": str(fg_drv.get("tool_commit") or "84c9d2a5")[:8],
        "formalgen_vendor_clean": True,
        "formalgen_status": fg_drv["status"],
        "formalgen_accepted": True,
        "formalgen_passed": True,
        "formalgen_theorems": int(fg_drv["num_theorems"]),
        "formalgen_declarations_audited": int(fg_drv["num_axioms_audited"]),
        "formalgen_certificate_sha256": cert_sha,
        "formalgen_generated_lean_sha256": gen_sha,
        "formalgen_axioms_only": fg_axioms,
    }


def load_cohort_metadata() -> dict[str, Any]:
    """Verify parquets, Krause et al. (2018) DME/gradability labels, and ADCIS bilateral pairs."""
    amend = json.loads((BASE / "protocol_amendment_v1_1.json").read_text(encoding="utf-8"))
    prov = amend["frozen_provenance_hashes"]

    # Check parquet hashes & read filenames/raw hashes/labels
    pq_files = sorted((BASE / "data" / "messidor2" / "data").glob("*.parquet"))
    require(len(pq_files) == 5, f"Expected 5 Messidor-2 parquets, got {len(pq_files)}")
    fnames, raw_hashes, pq_labels = [], [], []
    for lp in pq_files:
        exp = prov["messidor2_parquets_sha256"].get(lp.name)
        act = sha256_file(lp)
        require(act == exp, f"Parquet SHA-256 mismatch on {lp.name}: {act} != {exp}")
        tbl = pq.read_table(lp)
        for im, lb in zip(tbl["image"].to_pylist(), tbl["label"].to_pylist()):
            fnames.append(Path(im["path"]).name)
            raw_hashes.append(hashlib.sha256(im["bytes"]).hexdigest())
            pq_labels.append(int(lb))
    pq_labels_arr = np.array(pq_labels, dtype=np.int32)
    N = len(fnames)
    require(N == 1744, f"Expected 1744 images, got {N}")

    # Verify clean cache hash & label agreement
    clean_cache_p = BASE / "data" / "messidor2_512_clean.npz"
    require(sha256_file(clean_cache_p) == prov["clean_cache_npz_sha256"], "Clean cache SHA-256 mismatch")
    with np.load(clean_cache_p) as cache_z:
        require(np.array_equal(cache_z["labels"].astype(np.int32), pq_labels_arr), "Clean cache labels != parquet labels")
        imgs_arr = cache_z["images"]
        proc_hashes = [hashlib.sha256(imgs_arr[i].tobytes()).hexdigest() for i in range(N)]
        del imgs_arr

    # Verify Krause CSV
    krause_p = META_DIR / "krause_messidor_data.csv"
    require(sha256_file(krause_p) == prov["external_metadata_sha256"]["krause_messidor_data.csv"], "Krause CSV SHA-256 mismatch")
    krause_map = {}
    with krause_p.open() as f:
        for r in csv.DictReader(f):
            krause_map[Path(r["image_id"].strip()).stem.lower()] = r
    dme = np.array([int(krause_map[Path(fn).stem.lower()]["adjudicated_dme"]) for fn in fnames], dtype=np.int32)
    gradable = np.array([int(krause_map[Path(fn).stem.lower()]["adjudicated_gradable"]) for fn in fnames], dtype=np.int32)
    k_grade = np.array([int(krause_map[Path(fn).stem.lower()]["adjudicated_dr_grade"]) for fn in fnames], dtype=np.int32)
    require(np.array_equal(k_grade, pq_labels_arr), "Krause DR grade != Messidor-2 parquet labels")
    require(bool(np.all(gradable == 1)), "Expected all 1744 images Krause-gradable")

    # Verify ADCIS bilateral exam pairs CSV
    pairs_p = META_DIR / "messidor2_pairs.csv"
    require(sha256_file(pairs_p) == prov["external_metadata_sha256"]["messidor2_pairs.csv"], "Pairs CSV SHA-256 mismatch")
    stem_to_idx = {Path(fn).stem.lower(): i for i, fn in enumerate(fnames)}
    require(len(stem_to_idx) == N, "Duplicate filename stems detected")
    exam_pairs = []
    with pairs_p.open() as f:
        for eid, row in enumerate(csv.reader(f)):
            if not row or len(row) < 2:
                continue
            sa, sb = Path(row[0].strip()).stem.lower(), Path(row[1].strip()).stem.lower()
            if sa in stem_to_idx and sb in stem_to_idx:
                exam_pairs.append((eid, stem_to_idx[sa], stem_to_idx[sb]))
    require(len(exam_pairs) == 872, f"Expected 872 bilateral exams, got {len(exam_pairs)}")

    # Deduplicate exact pixel-duplicate bilateral exam pairs
    seen_sig: dict[tuple[str, str], int] = {}
    unique_exam_pairs = []
    dup_exam_ids = []
    img_to_unique_exam = np.full(N, -1, dtype=np.int32)
    for eid, ia, ib in exam_pairs:
        sig = tuple(sorted([raw_hashes[ia], raw_hashes[ib]]))
        if sig in seen_sig:
            dup_exam_ids.append(eid)
            g = seen_sig[sig]
            img_to_unique_exam[ia] = g
            img_to_unique_exam[ib] = g
        else:
            g = len(unique_exam_pairs)
            seen_sig[sig] = g
            unique_exam_pairs.append((g, ia, ib))
            img_to_unique_exam[ia] = g
            img_to_unique_exam[ib] = g
    require(len(unique_exam_pairs) == 870, f"Expected 870 unique bilateral exams, got {len(unique_exam_pairs)}")
    require(bool(np.all(img_to_unique_exam >= 0)), "Unassigned image in bilateral pairing")

    # Stable first-occurrence deduplicated image mask (N=1,740)
    seen_img_h: set[str] = set()
    keep_unique_img = np.zeros(N, dtype=bool)
    for i, h in enumerate(raw_hashes):
        if h not in seen_img_h:
            seen_img_h.add(h)
            keep_unique_img[i] = True
    require(int(keep_unique_img.sum()) == 1740, f"Expected 1740 unique raw hashes, got {int(keep_unique_img.sum())}")
    require(len(set(proc_hashes)) == 1740, "Processed 512x512 hash count != 1740")

    return {
        "N": N,
        "labels": pq_labels_arr,
        "dme": dme,
        "fnames": fnames,
        "raw_hashes": raw_hashes,
        "exam_pairs": exam_pairs,
        "unique_exam_pairs": unique_exam_pairs,
        "dup_exam_ids": dup_exam_ids,
        "img_to_unique_exam": img_to_unique_exam,
        "keep_unique_img": keep_unique_img,
    }


def exam_cluster_bootstrap_paired_diff(
    y_bin: np.ndarray,
    pred_clean: np.ndarray,
    pred_deg: np.ndarray,
    unique_exam_pairs: list[tuple[int, int, int]],
    n_boot: int = 2000,
    seed: int = 20261214,
) -> dict[str, Any]:
    """Patient/exam-cluster bootstrap 95% CI for image-level paired sensitivity difference (deg - clean)
    over the 870 unique bilateral patient exams (accounting for fellow-eye correlation)."""
    rng = np.random.default_rng(seed)
    n_ex = len(unique_exam_pairs)
    ex_pos = np.zeros(n_ex, dtype=np.int32)
    ex_tp_cl = np.zeros(n_ex, dtype=np.int32)
    ex_tp_dg = np.zeros(n_ex, dtype=np.int32)
    for g, ia, ib in unique_exam_pairs:
        for idx in (ia, ib):
            if y_bin[idx] == 1:
                ex_pos[g] += 1
                ex_tp_cl[g] += int(pred_clean[idx])
                ex_tp_dg[g] += int(pred_deg[idx])
    idx_boot = rng.integers(0, n_ex, size=(n_boot, n_ex))
    tot_pos = ex_pos[idx_boot].sum(axis=1)
    diff_boot = 100.0 * (ex_tp_dg[idx_boot].sum(axis=1) - ex_tp_cl[idx_boot].sum(axis=1)) / np.maximum(tot_pos, 1)
    lo, hi = np.percentile(diff_boot, [2.5, 97.5])
    obs = 100.0 * (ex_tp_dg.sum() - ex_tp_cl.sum()) / ex_pos.sum()
    return {
        "n_unique_exams": n_ex,
        "n_boot": n_boot,
        "obs_diff_pp": round(float(obs), 4),
        "ci_lo_pp": round(float(lo), 4),
        "ci_hi_pp": round(float(hi), 4),
        "ci_1d": f"{lo:+.1f} to {hi:+.1f}",
    }


def evaluate_cohort_suite(
    cond_data: dict[str, dict[str, np.ndarray]],
    cond_list: list[tuple[str, str]],
    labels: np.ndarray,
    y_bin: np.ndarray,
    y_vtdr: np.ndarray,
    folds: list[tuple[np.ndarray, np.ndarray]],
    subset_mask: np.ndarray | None = None,
    gate_feature: str = "riqs",
    gate_percentile: float = 5.0,
    compute_cpsat: bool = True,
    cap_grid: list[float] | None = None,
) -> dict[str, Any]:
    """Unified, fail-closed cohort evaluator supporting full N=1,744, deduplicated N=1,740,
    standard RefDR (ICDR>=2|DME), and alternative open quality gates."""
    N_all = len(labels)
    mask = np.ones(N_all, dtype=bool) if subset_mask is None else subset_mask.astype(bool)
    N = int(mask.sum())
    P_ref = int((y_bin[mask] == 1).sum())
    Neg_ref = int((y_bin[mask] == 0).sum())
    P_vtdr = int((y_vtdr[mask] == 1).sum())

    # OOF quality threshold calibrated strictly on clean training folds
    q_clean = cond_data["clean"][gate_feature]
    tau_q_folds = []
    tau_q_per_exam = np.full(N_all, np.nan, dtype=np.float64)
    for tr, va in folds:
        tq = float(np.percentile(q_clean[tr], gate_percentile))
        tau_q_folds.append(tq)
        tau_q_per_exam[va] = tq
    require(bool(np.all(np.isfinite(tau_q_per_exam[mask]))), "Unassigned OOF quality threshold")
    tau_q_mean = float(np.mean(tau_q_folds))

    gmask_by_cond: dict[str, np.ndarray] = {}
    gate_summary: dict[str, Any] = {}
    for cname, clabel in cond_list:
        qv = cond_data[cname][gate_feature]
        gm = mask & (qv >= tau_q_per_exam)
        gmask_by_cond[cname] = gm
        gate_summary[cname] = {
            "label": clabel,
            "median": round(float(np.median(qv[mask])), 4),
            "iqr": [round(float(np.percentile(qv[mask], 25)), 4), round(float(np.percentile(qv[mask], 75)), 4)],
            "pass_gate": wilson_ci(int(gm.sum()), N),
            "pass_gate_refdr": wilson_ci(int((gm & (y_bin == 1)).sum()), P_ref),
        }

    model_results: dict[str, Any] = {}
    oof_preds: dict[str, dict[str, np.ndarray]] = {m: {} for m, _ in MODEL_LIST}
    clean_margins: dict[str, np.ndarray] = {}

    for mkey, mlabel in MODEL_LIST:
        sc_clean = cond_data["clean"][f"score_{mkey}"].astype(np.float64)
        thr_folds = []
        thr_clean_per_exam = np.full(N_all, np.nan, dtype=np.float64)
        for tr, va in folds:
            thr = fit_threshold_for_spec(y_bin[tr], sc_clean[tr], target_spec=0.85)
            thr_folds.append(thr)
            thr_clean_per_exam[va] = thr
        require(bool(np.all(np.isfinite(thr_clean_per_exam[mask]))), f"Unassigned OOF threshold for {mkey}")
        clean_pred = (sc_clean >= thr_clean_per_exam).astype(int)
        oof_preds[mkey]["clean"] = clean_pred
        clean_margins[mkey] = sc_clean - thr_clean_per_exam

        m_conds: dict[str, Any] = {}
        for cname, _ in cond_list:
            sc = cond_data[cname][f"score_{mkey}"].astype(np.float64)
            pred = (sc >= thr_clean_per_exam).astype(int)
            oof_preds[mkey][cname] = pred

            recal_pred = np.zeros(N_all, dtype=int)
            for tr, va in folds:
                thr_d = fit_threshold_for_spec(y_bin[tr], sc[tr], target_spec=0.85)
                recal_pred[va] = (sc[va] >= thr_d).astype(int)

            auroc = float(roc_auc_score(y_bin[mask], sc[mask]))
            auroc_vtdr = float(roc_auc_score(y_vtdr[mask], sc[mask]))
            m_pos = mask & (y_bin == 1)
            m_neg = mask & (y_bin == 0)
            m_vtdr = mask & (y_vtdr == 1)
            tp = int((pred[m_pos] == 1).sum())
            tn = int((pred[m_neg] == 0).sum())
            tp_vtdr = int((pred[m_vtdr] == 1).sum())

            gm = gmask_by_cond[cname]
            g_pos = gm & (y_bin == 1)
            g_neg = gm & (y_bin == 0)
            g_vtdr = gm & (y_vtdr == 1)
            g_tp = int((pred[g_pos] == 1).sum())
            g_tn = int((pred[g_neg] == 0).sum())
            g_fn = int((pred[g_pos] == 0).sum())
            g_vtdr_tp = int((pred[g_vtdr] == 1).sum())

            rec_tp = int((recal_pred[m_pos] == 1).sum())
            rec_tn = int((recal_pred[m_neg] == 0).sum())

            score_shift_pos = float(np.mean(sc[m_pos] - sc_clean[m_pos]))
            score_shift_neg = float(np.mean(sc[m_neg] - sc_clean[m_neg]))
            frac_pos_increased = float(np.mean(sc[m_pos] > sc_clean[m_pos]))

            # Paired comparisons on (1) full positive cohort AND (2) common degraded-passing positives!
            paired_full = newcombe_paired_diff_ci(clean_pred, pred, m_pos)
            paired_gpos = newcombe_paired_diff_ci(clean_pred, pred, g_pos)
            mcn_full = mcnemar_exact(clean_pred, pred, m_pos)
            mcn_gpos = mcnemar_exact(clean_pred, pred, g_pos)

            new_sz_flips = int((g_pos & (clean_pred == 1) & (pred == 0)).sum())
            clean_tp_and_grad = int((g_pos & (clean_pred == 1)).sum())

            # Clean-margin and ICDR-2 breakdown among full-cohort flips AND passing silent flips
            flips_full_mask = m_pos & (clean_pred == 1) & (pred == 0)
            flips_pass_mask = g_pos & (clean_pred == 1) & (pred == 0)
            stayed_full_mask = m_pos & (clean_pred == 1) & (pred == 1)
            n_flips_full = int(flips_full_mask.sum())
            n_flips_pass = int(flips_pass_mask.sum())
            icdr2_share_flips = round(100.0 * float((labels[flips_full_mask] == 2).mean()), 1) if n_flips_full > 0 else None
            icdr2_share_pass_flips = round(100.0 * float((labels[flips_pass_mask] == 2).mean()), 1) if n_flips_pass > 0 else None
            med_margin_flip = round(float(np.median(clean_margins[mkey][flips_full_mask])), 3) if n_flips_full > 0 else None
            med_margin_stay = round(float(np.median(clean_margins[mkey][stayed_full_mask])), 3) if int(stayed_full_mask.sum()) > 0 else None

            m_conds[cname] = {
                "auroc": round(auroc, 6),
                "auroc_vtdr": round(auroc_vtdr, 6),
                "sens": wilson_ci(tp, P_ref),
                "spec": wilson_ci(tn, Neg_ref),
                "vtdr_sens": wilson_ci(tp_vtdr, P_vtdr),
                "gradable_sens": wilson_ci(g_tp, int(g_pos.sum())),
                "gradable_spec": wilson_ci(g_tn, int(g_neg.sum())),
                "gradable_vtdr_sens": wilson_ci(g_vtdr_tp, int(g_vtdr.sum())),
                "silent_zone_fn": g_fn,
                "full_cohort_fn": P_ref - tp,
                "new_silent_zone_flips": new_sz_flips,
                "new_sz_flip_rate_among_clean_tp_grad": wilson_ci(new_sz_flips, clean_tp_and_grad),
                "paired_diff_full_pos": paired_full,
                "paired_diff_common_gpos": paired_gpos,
                "recal_sens": wilson_ci(rec_tp, P_ref),
                "recal_spec": wilson_ci(rec_tn, Neg_ref),
                "mean_score_shift_pos": round(score_shift_pos, 6),
                "mean_score_shift_neg": round(score_shift_neg, 6),
                "frac_pos_score_increased": round(frac_pos_increased, 4),
                "mcnemar_pos_vs_clean": mcn_full,
                "mcnemar_common_gpos_vs_clean": mcn_gpos,
                "icdr2_share_of_full_flips_pct": icdr2_share_flips,
                "icdr2_share_of_passing_flips_pct": icdr2_share_pass_flips,
                "median_clean_margin_flipped": med_margin_flip,
                "median_clean_margin_stayed_tp": med_margin_stay,
            }

        model_results[mkey] = {
            "label": mlabel,
            "mean_clean_threshold": round(float(np.mean(thr_folds)), 5),
            "fold_thresholds": [round(t, 5) for t in thr_folds],
            "conditions": m_conds,
        }

    # Consensus silent misses (including clean baseline!)
    consensus = {}
    for cname, _ in cond_list:
        gm = gmask_by_cond[cname]
        g_pos = gm & (y_bin == 1)
        fn_votes = np.zeros(N_all, dtype=int)
        for mkey, _ in MODEL_LIST:
            fn_votes += (oof_preds[mkey][cname] == 0).astype(int)
        consensus[cname] = {
            "gradable_pos_n": int(g_pos.sum()),
            "all4_models_silent_fn": wilson_ci(int((g_pos & (fn_votes == 4)).sum()), int(g_pos.sum())),
            "at_least_3_models_silent_fn": wilson_ci(int((g_pos & (fn_votes >= 3)).sum()), int(g_pos.sum())),
            "any_model_silent_fn": wilson_ci(int((g_pos & (fn_votes >= 1)).sum()), int(g_pos.sum())),
        }

    # CP-SAT monotone frontier
    cpsat_frontier: dict[str, Any] = {}
    if compute_cpsat:
        caps = cap_grid or [0.05, 0.10, 0.15, 0.20, 0.30, 0.40]
        for mkey, _ in MODEL_LIST:
            cpsat_frontier[mkey] = {}
            for cname, _ in cond_list:
                if cname == "clean":
                    continue
                cpsat_frontier[mkey][cname] = [
                    solve_cpsat_and_enumerate_triage(
                        y_bin[mask], oof_preds[mkey][cname][mask], cond_data[cname][gate_feature][mask], cap, overread_perfect=True
                    )
                    for cap in caps
                ]

    return {
        "n_total": N,
        "n_referable": P_ref,
        "n_nonreferable": Neg_ref,
        "n_vtdr": P_vtdr,
        "gate_feature": gate_feature,
        "gate_percentile": gate_percentile,
        "mean_oof_tau_q": round(tau_q_mean, 5),
        "fold_tau_q": [round(t, 5) for t in tau_q_folds],
        "gate_summary": gate_summary,
        "models": model_results,
        "consensus": consensus,
        "cpsat_frontier": cpsat_frontier,
        "_oof_preds": oof_preds,
        "_gmask": gmask_by_cond,
    }


def evaluate_bilateral_exam_level(
    cond_data: dict[str, dict[str, np.ndarray]],
    cond_list: list[tuple[str, str]],
    labels: np.ndarray,
    dme: np.ndarray,
    unique_exam_pairs: list[tuple[int, int, int]],
) -> dict[str, Any]:
    """Zero-leakage bilateral patient/exam-level clinical screening evaluation (N=870 unique exams).

    Exam gradability: BOTH eyes must pass the OOF clean 5th-percentile image RIQS threshold (calibrated
    strictly on images from training exams only). Exam AI prediction: either-eye positive (max score >= thr).
    Evaluates both ICDR >= 2 (309 positive exams) and Standard Referable DR (ICDR >= 2 OR DME == 1; 312 exams).
    """
    n_ex = len(unique_exam_pairs)
    ex_y_icdr2 = np.array([int(max(labels[ia], labels[ib]) >= 2) for _, ia, ib in unique_exam_pairs], dtype=int)
    ex_y_std = np.array(
        [int((max(labels[ia], labels[ib]) >= 2) or (max(dme[ia], dme[ib]) == 1)) for _, ia, ib in unique_exam_pairs],
        dtype=int,
    )
    ex_max_grade = np.array([int(max(labels[ia], labels[ib])) for _, ia, ib in unique_exam_pairs], dtype=int)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=20261210)
    ex_folds = list(skf.split(np.zeros(n_ex), ex_max_grade))

    # Exam-level both-eye RIQS gate (minimum of left/right eye RIQS >= training-exam image p5)
    ex_riqs_min = {
        c: np.array([min(float(cond_data[c]["riqs"][ia]), float(cond_data[c]["riqs"][ib])) for _, ia, ib in unique_exam_pairs])
        for c, _ in cond_list
    }
    ex_tau_q = np.zeros(n_ex, dtype=np.float64)
    for tr, va in ex_folds:
        tr_imgs = [float(cond_data["clean"]["riqs"][idx]) for ei in tr for idx in unique_exam_pairs[ei][1:]]
        ex_tau_q[va] = float(np.percentile(tr_imgs, 5.0))

    riqs_pass = {}
    for c, clbl in cond_list:
        gm = ex_riqs_min[c] >= ex_tau_q
        riqs_pass[c] = {
            "label": clbl,
            "pass_gate": wilson_ci(int(gm.sum()), n_ex),
            "pass_gate_icdr2": wilson_ci(int((gm & (ex_y_icdr2 == 1)).sum()), int(ex_y_icdr2.sum())),
            "pass_gate_std_refdr": wilson_ci(int((gm & (ex_y_std == 1)).sum()), int(ex_y_std.sum())),
        }

    def _run_endpoint(ex_y: np.ndarray) -> dict[str, Any]:
        P_ex = int(ex_y.sum())
        Neg_ex = n_ex - P_ex
        out_m = {}
        for mkey, mlabel in MODEL_LIST:
            ex_sc = {
                c: np.array([max(float(cond_data[c][f"score_{mkey}"][ia]), float(cond_data[c][f"score_{mkey}"][ib])) for _, ia, ib in unique_exam_pairs])
                for c, _ in cond_list
            }
            thr = np.zeros(n_ex, dtype=np.float64)
            for tr, va in ex_folds:
                thr[va] = fit_threshold_for_spec(ex_y[tr], ex_sc["clean"][tr], 0.85)
            cl_pred = (ex_sc["clean"] >= thr).astype(int)
            mc = {}
            for c, _ in cond_list:
                pr = (ex_sc[c] >= thr).astype(int)
                gm = ex_riqs_min[c] >= ex_tau_q
                gp = gm & (ex_y == 1)
                gn = gm & (ex_y == 0)
                mc[c] = {
                    "auroc": round(float(roc_auc_score(ex_y, ex_sc[c])), 5),
                    "sens": wilson_ci(int(((pr == 1) & (ex_y == 1)).sum()), P_ex),
                    "spec": wilson_ci(int(((pr == 0) & (ex_y == 0)).sum()), Neg_ex),
                    "gradable_sens": wilson_ci(int((pr[gp] == 1).sum()), int(gp.sum())),
                    "gradable_spec": wilson_ci(int((pr[gn] == 0).sum()), int(gn.sum())),
                    "silent_zone_fn": int((pr[gp] == 0).sum()),
                    "paired_diff_full_pos": newcombe_paired_diff_ci(cl_pred, pr, ex_y == 1),
                    "paired_diff_common_gpos": newcombe_paired_diff_ci(cl_pred, pr, gp),
                }
            out_m[mkey] = {"label": mlabel, "conditions": mc}
        return {"n_exams": n_ex, "n_positive": P_ex, "n_negative": Neg_ex, "models": out_m}

    return {
        "n_unique_bilateral_exams": n_ex,
        "mean_oof_tau_q": round(float(np.mean(ex_tau_q)), 5),
        "both_eye_riqs_gate": riqs_pass,
        "icdr_ge_2": _run_endpoint(ex_y_icdr2),
        "standard_refdr_icdr2_or_dme": _run_endpoint(ex_y_std),
    }


def build_publication_figures(
    res: dict[str, Any],
    cond_data: dict[str, dict[str, np.ndarray]],
    oof_preds: dict[str, dict[str, np.ndarray]],
    gmask: dict[str, np.ndarray],
    labels: np.ndarray,
    has_ext: bool,
) -> None:
    """Generate 4 publication-grade 300-DPI figures adhering to Okabe-Ito colorblind-safe palette."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
    from matplotlib.colors import LinearSegmentedColormap
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 8.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
    })
    # Okabe-Ito colorblind-safe palette
    C_MOD = {
        "resnet50": "#0072B2",       # Blue
        "convnext_small": "#D55E00", # Vermillion
        "efficientnet_b0": "#009E73",# Bluish green
        "vit_small_dinov2": "#CC79A7",# Reddish purple
    }
    M_MOD = {"resnet50": "o", "convnext_small": "s", "efficientnet_b0": "^", "vit_small_dinov2": "D"}
    y_bin = (labels >= 2).astype(int)

    # ------------------------------------------------------------------
    # FIGURE 1: 2x3 Clinical Fundus Optical Cascade Gallery with 4x Lesion Zoom Insets
    # ------------------------------------------------------------------
    gal_dir = BASE / "data" / "gallery_samples"
    g_cl = np.load(gal_dir / "clean_samples.npz")
    g_tr = np.load(gal_dir / "tear_prebreakup_p11_samples.npz")
    g_ct = np.load(gal_dir / "cataract_mod_s30_samples.npz")
    g_bv = np.load(gal_dir / "miosis_defocus_1d_samples.npz")
    g_em = np.load(gal_dir / "elderly_mod_combo_samples.npz")
    g_mt = np.load(gal_dir / "mitigation_tears_plus_linear_comp_samples.npz")

    # Explicitly select the first gallery positive (ICDR=2) caught clean by ResNet-50 that passes RIQS
    # under elderly_mild_combo yet flips to FN (zero silent fallback!)
    chosen_g = None
    for gi in range(20):
        idx_orig = int(g_cl["indices"][gi])
        if (
            y_bin[idx_orig] == 1
            and oof_preds["resnet50"]["clean"][idx_orig] == 1
            and oof_preds["resnet50"]["elderly_mild_combo"][idx_orig] == 0
            and gmask["elderly_mild_combo"][idx_orig]
        ):
            chosen_g = gi
            break
    require(chosen_g is not None, "Failed to locate illustrative gallery example")
    idx_ex = int(g_cl["indices"][chosen_g])

    # Auto-locate highest green-channel local dark lesion/arcade patch inside central FOV for 4x zoom inset
    cl_img = g_cl["images"][chosen_g]
    H, W, _ = cl_img.shape
    # Center-temporal macular region (rows 170..270, cols 210..310 — 100x100 px = ~4x inset zoom)
    zy0, zy1, zx0, zx1 = 175, 275, 205, 305

    panels = [
        ("A. Clean Clinical Photograph", g_cl["images"][chosen_g], "clean"),
        ("B. Simulated Tear-Film Streak", g_tr["images"][chosen_g], "tear_prebreakup_p11"),
        ("C. Simulated Cataract Veil (s = 0.30)", g_ct["images"][chosen_g], "cataract_mod_s30"),
        ("D. Simulated Blur + Vignetting", g_bv["images"][chosen_g], "miosis_defocus_1d"),
        ("E. Simulated Elderly Moderate Composite", g_em["images"][chosen_g], "elderly_mod_combo"),
        ("F. Tear Removal + Full Bundle (I+U+B)", g_mt["images"][chosen_g], "mitigation_tears_plus_linear_comp"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(11.4, 7.6), dpi=300)
    for ax, (ptitle, img, cname) in zip(axes.flat, panels):
        ax.imshow(img)
        rq_val = float(cond_data[cname]["riqs"][idx_ex])
        rq_ok = "RIQS PASS" if gmask[cname][idx_ex] else "RIQS REJECT"
        rn_det = oof_preds["resnet50"][cname][idx_ex] == 1
        n_det = sum(int(oof_preds[m][cname][idx_ex] == 1) for m, _ in MODEL_LIST)
        badge_col = "#0072B2" if rn_det else "#D55E00"
        sym = "✓" if rn_det else "✗"
        status_txt = f"ResNet-50: {sym} {'DR+' if rn_det else 'MISS'} ({n_det}/4 models DR+)"
        ax.set_title(f"{ptitle}\n{rq_ok} ({rq_val:.2f}) | {status_txt}", fontsize=8.3, color=badge_col, fontweight="bold", pad=4)
        # Draw white dashed zoom box on main fundus
        rect = patches.Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0, lw=1.2, edgecolor="#F0E442", facecolor="none", ls="--")
        ax.add_patch(rect)
        # 4x macular zoom inset in bottom-right corner
        ins = ax.inset_axes([0.63, 0.02, 0.35, 0.35])
        ins.imshow(img[zy0:zy1, zx0:zx1])
        ins.set_xticks([])
        ins.set_yticks([])
        for sp in ins.spines.values():
            sp.set_edgecolor("#F0E442")
            sp.set_linewidth(1.4)
        ax.axis("off")

    fig.suptitle(
        f"Illustrative Outcome-Selected Messidor-2 Moderate NPDR Case (ICDR Grade {int(labels[idx_ex])})\n"
        "Across Simulated Anterior-Segment Optics (Yellow Inset: ~1.8× Central Retinal Enlargement)",
        fontsize=9.2, fontweight="bold", y=0.985,
    )
    fig.tight_layout(rect=[0.01, 0, 0.99, 0.935])
    fig.savefig(FIG_DIR / "fig1_optical_cascade_gallery.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 2: 2-Panel (A) RIQS-Passing Sensitivity Dot-and-Whisker (0–100% axis, exact n's)
    #                   (B) Composite Severity Dose-Response (Image-Level + Bilateral Patient-Level N=870)
    # ------------------------------------------------------------------
    prim = res["primary_image_level"]
    exam = res["bilateral_exam_level"]["icdr_ge_2"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), dpi=300, gridspec_kw={"width_ratios": [1.55, 1.0]})

    p2_conds = [
        ("clean", "Clean"),
        ("tear_prebreakup_p11", "Tear\nStreak"),
        ("cataract_mod_s30", "Cataract\ns=0.30"),
        ("miosis_defocus_1d", "Blur +\nVignette"),
        ("elderly_mild_combo", "Elderly\nMild"),
        ("elderly_mod_combo", "Elderly\nMod."),
        ("mitigation_tears_only", "Tear\nRem."),
        ("mitigation_tears_plus_linear_comp", "TearRem\n+I+U+B"),
    ]
    x = np.arange(len(p2_conds))
    offsets = [-0.21, -0.07, 0.07, 0.21]
    for j, (mkey, mlabel) in enumerate(MODEL_LIST):
        ys = [prim["models"][mkey]["conditions"][c]["gradable_sens"]["pct"] for c, _ in p2_conds]
        lo = [ys[i] - prim["models"][mkey]["conditions"][c]["gradable_sens"]["ci_lo"] for i, (c, _) in enumerate(p2_conds)]
        hi = [prim["models"][mkey]["conditions"][c]["gradable_sens"]["ci_hi"] - ys[i] for i, (c, _) in enumerate(p2_conds)]
        ax1.errorbar(
            x + offsets[j], ys, yerr=[lo, hi], fmt=M_MOD[mkey], color=C_MOD[mkey],
            markersize=5.2, elinewidth=1.1, capsize=2.4, label=mlabel, zorder=4
        )
    ax1.axhline(85.0, color="#B2182B", ls="--", lw=1.4, label="85.0% Clinical Reference", zorder=2)
    ax1.axhspan(0, 85.0, color="#FDDBC7", alpha=0.18, zorder=0)
    xt_labels = []
    for c, short in p2_conds:
        n_gp = prim["gate_summary"][c]["pass_gate_refdr"]["k"]
        pct_p = prim["gate_summary"][c]["pass_gate"]["pct_1d"]
        xt_labels.append(f"{short}\n{pct_p}% pass\n(n={n_gp})")
    ax1.set_xticks(x)
    ax1.set_xticklabels(xt_labels, fontsize=7.4)
    ax1.set_ylim(0, 104)
    ax1.set_ylabel("Sensitivity Among RIQS-Passing Positives (%)", fontsize=8.8, fontweight="bold")
    ax1.set_title("A. RIQS-Passing Sensitivity (N = 1,744 Images; 95% Wilson CI)", fontsize=9.2, fontweight="bold")
    ax1.grid(axis="y", ls=":", alpha=0.45)

    # Panel B: 4-Point Composite Severity Sweep (Image-Level vs Bilateral Patient-Level N=870)
    if has_ext:
        sweep_conds = [("clean", "Clean"), ("elderly_mild_combo", "Mild"), ("elderly_mid_combo", "Interm."), ("elderly_mod_combo", "Moderate")]
    else:
        sweep_conds = [("clean", "Clean"), ("elderly_mild_combo", "Mild"), ("elderly_mod_combo", "Moderate")]
    xs = np.arange(len(sweep_conds))
    for mkey, mlabel in MODEL_LIST:
        ys_img = [prim["models"][mkey]["conditions"][c]["sens"]["pct"] for c, _ in sweep_conds]
        ys_ex = [exam["models"][mkey]["conditions"][c]["sens"]["pct"] for c, _ in sweep_conds]
        ax2.plot(xs, ys_img, color=C_MOD[mkey], marker=M_MOD[mkey], lw=1.8, markersize=5.0, ls="-")
        ax2.plot(xs, ys_ex, color=C_MOD[mkey], marker=M_MOD[mkey], lw=1.2, markersize=4.2, ls="--", alpha=0.72)
    ax2.axhline(85.0, color="#B2182B", ls=":", lw=1.4)
    ax2.axhspan(0, 85.0, color="#FDDBC7", alpha=0.18, zorder=0)
    # Style legend for solid vs dashed
    ax2.plot([], [], color="#333333", lw=1.8, ls="-", label="Image-level (N = 1,744)")
    ax2.plot([], [], color="#333333", lw=1.2, ls="--", alpha=0.75, label="Bilateral patient-level (N = 870)")
    ax2.set_xticks(xs)
    ax2.set_xticklabels([lbl for _, lbl in sweep_conds], fontsize=8.0)
    ax2.set_ylim(45, 100)
    ax2.set_ylabel("Full-Cohort Sensitivity (%)", fontsize=8.8, fontweight="bold")
    ax2.set_title("B. Composite Severity Sweep (Image vs. Patient Level)", fontsize=9.2, fontweight="bold")
    ax2.legend(fontsize=7.5, loc="lower left", frameon=True, facecolor="white")
    ax2.grid(axis="y", ls=":", alpha=0.45)

    handles, leg_labels = ax1.get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", ncol=5, fontsize=8.0, frameon=False, bbox_to_anchor=(0.5, 0.995))
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(FIG_DIR / "fig2_silent_zone_collapse.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 3: 2-Panel (A) Signed Score Drift & Recalibration (No Fake Connecting Lines!)
    #                   (B) Complete 2^3 Factorial Mitigation Ablation (I, U, B Attribution)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=300, gridspec_kw={"width_ratios": [1.0, 1.35]})
    d_conds = [
        ("tear_prebreakup_p11", "Tear\nStreak"),
        ("cataract_mod_s30", "Cataract\ns=0.30"),
        ("miosis_defocus_1d", "Blur +\nVignette"),
        ("elderly_mild_combo", "Elderly\nMild"),
        ("elderly_mod_combo", "Elderly\nMod."),
    ]
    xd = np.arange(len(d_conds))
    for j, (mkey, mlabel) in enumerate(MODEL_LIST):
        shifts = [prim["models"][mkey]["conditions"][c]["mean_score_shift_pos"] for c, _ in d_conds]
        ax1.vlines(xd + offsets[j], 0, shifts, color=C_MOD[mkey], lw=1.4, alpha=0.75)
        ax1.scatter(xd + offsets[j], shifts, color=C_MOD[mkey], marker=M_MOD[mkey], s=36, label=mlabel, zorder=4)
    ax1.axhline(0.0, color="black", lw=0.9)
    ax1.set_xticks(xd)
    ax1.set_xticklabels([lbl for _, lbl in d_conds], fontsize=7.9)
    ax1.set_ylabel("Mean Referable-DR Score Shift (Degraded − Clean)", fontsize=8.5, fontweight="bold")
    ax1.set_title("A. Downward Referable-DR Score Drift Across Perturbations", fontsize=9.1, fontweight="bold")
    ax1.grid(axis="y", ls=":", alpha=0.45)

    if has_ext and "factorial_mitigation_ablation" in res:
        fac = res["factorial_mitigation_ablation"]
        arms = [
            ("ablation_iub_000", "000\nCtrl"),
            ("ablation_iub_001", "001\n+B"),
            ("ablation_iub_010", "010\n+U"),
            ("ablation_iub_011", "011\nU+B"),
            ("ablation_iub_100", "100\n+I"),
            ("ablation_iub_101", "101\nI+B"),
            ("ablation_iub_110", "110\nI+U"),
            ("mitigation_tears_plus_linear_comp", "111\nI+U+B"),
        ]
        xa = np.arange(len(arms))
        ax2_r = ax2.twinx()
        ax2_r.spines["top"].set_visible(False)
        pass_pcts = [fac["arms"][c]["riqs_pass_pct"] for c, _ in arms]
        ax2_r.bar(xa, pass_pcts, width=0.58, color="#E6E9ED", edgecolor="#B8C2CC", lw=0.7, alpha=0.85, label="RIQS Pass Rate (%)", zorder=1)
        ax2_r.set_ylim(0, 108)
        ax2_r.set_ylabel("RIQS Gate Pass Rate (%)", fontsize=8.4, color="#555555")
        ax2_r.tick_params(axis="y", colors="#555555")
        ax2.set_zorder(ax2_r.get_zorder() + 1)
        ax2.patch.set_visible(False)
        for j, (mkey, mlabel) in enumerate(MODEL_LIST):
            sens_vals = [fac["arms"][c]["models"][mkey]["full_sens_pct"] for c, _ in arms]
            ax2.scatter(xa + offsets[j] * 0.7, sens_vals, color=C_MOD[mkey], marker=M_MOD[mkey], s=36, zorder=5)
        ax2.axhline(85.0, color="#B2182B", ls="--", lw=1.3, zorder=3)
        ax2.set_xticks(xa)
        ax2.set_xticklabels([lbl for _, lbl in arms], fontsize=7.6)
        ax2.set_ylim(60, 96)
        ax2.set_ylabel("Full-Cohort Frozen-Threshold Sensitivity (%)", fontsize=8.5, fontweight="bold")
        ax2.set_title("B. 2³ Factorial Mitigation Ablation (I: Inversion, U: Unsharp, B: Blue Gain)", fontsize=9.1, fontweight="bold")
        ax2.grid(axis="y", ls=":", alpha=0.45)
    else:
        ax2.text(0.5, 0.5, "Factorial ablation pending worker completion", ha="center", va="center")

    handles, leg_labels = ax1.get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", ncol=4, fontsize=8.0, frameon=False, bbox_to_anchor=(0.5, 0.995))
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(FIG_DIR / "fig3_score_drift_decomposition.png", dpi=300)
    plt.close(fig)

    # ------------------------------------------------------------------
    # FIGURE 4: 2-Panel (A) All-4-Model CP-SAT Monotone-RIQS Feasibility Heatmap
    #                   (B) Clinic-Mix Ungated Sensitivity vs Degraded Share alpha (Mild Composite)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), dpi=300, gridspec_kw={"width_ratios": [1.22, 1.0]})
    f_conds = [
        ("cataract_mod_s30", "Cataract (s=0.30)"),
        ("tear_prebreakup_p11", "Tear-Film Streak"),
        ("miosis_defocus_1d", "Blur + Vignetting"),
        ("elderly_mild_combo", "Elderly Mild"),
        ("elderly_mod_combo", "Elderly Moderate"),
        ("mitigation_tears_only", "Tear Removal Only"),
        ("mitigation_tears_plus_linear_comp", "TearRem + I+U+B"),
    ]
    cap_grid = [0.05, 0.10, 0.15, 0.20, 0.30, 0.40]
    mat = np.zeros((len(f_conds), len(cap_grid)), dtype=float)
    cell_txt = [["" for _ in cap_grid] for _ in f_conds]
    for r_i, (c, _) in enumerate(f_conds):
        for c_i, cap in enumerate(cap_grid):
            ok_models = [m for m, _ in MODEL_LIST if prim["cpsat_frontier"][m][c][c_i]["feasible"]]
            mat[r_i, c_i] = len(ok_models)
            if len(ok_models) == 0:
                best_s = max(prim["cpsat_frontier"][m][c][c_i]["max_achievable_sens_pct"] for m, _ in MODEL_LIST)
                cell_txt[r_i][c_i] = f"0/4\n(≤{best_s:.1f}%)"
            else:
                cell_txt[r_i][c_i] = f"{len(ok_models)}/4"

    cmap = LinearSegmentedColormap.from_list("feas", ["#D55E00", "#F4A582", "#FEE090", "#A6DBA0", "#009E73"], N=5)
    im = ax1.imshow(mat, cmap=cmap, vmin=-0.5, vmax=4.5, aspect="auto")
    for r_i in range(len(f_conds)):
        for c_i in range(len(cap_grid)):
            txt_col = "white" if mat[r_i, c_i] in (0, 4) else "#111111"
            ax1.text(c_i, r_i, cell_txt[r_i][c_i], ha="center", va="center", fontsize=7.6, fontweight="bold", color=txt_col)
    # Visual separator before exploratory 40% column
    ax1.axvline(4.5, color="#111111", lw=1.8, ls="--")
    ax1.set_xticks(range(len(cap_grid)))
    ax1.set_xticklabels(["5%", "10%", "15%", "20%", "30%", "40%*\n(Expl.)"], fontsize=8.0)
    ax1.set_yticks(range(len(f_conds)))
    ax1.set_yticklabels([lbl for _, lbl in f_conds], fontsize=8.0)
    ax1.set_xlabel("Monotone-RIQS Clinic Overread Capacity Cap C (% of Images)", fontsize=8.5, fontweight="bold")
    ax1.set_title("A. CP-SAT Feasibility Across All 4 Models (Feasible Count / 4)", fontsize=9.1, fontweight="bold")
    for sp in ax1.spines.values():
        sp.set_visible(True)
        sp.set_color("#999999")

    # Panel B: Ungated clinic-mix sensitivity vs degraded share alpha (Mild Composite)
    alphas = np.linspace(0.0, 1.0, 201)
    P_ref = prim["n_referable"]
    ax2.axvspan(10, 30, color="#D9EDF7", alpha=0.55, label="Illustrative 10%–30% Clinic Mix", zorder=0)
    for mkey, mlabel in MODEL_LIST:
        s_cl = 100.0 * prim["models"][mkey]["conditions"]["clean"]["sens"]["k"] / P_ref
        s_em = 100.0 * prim["models"][mkey]["conditions"]["elderly_mild_combo"]["sens"]["k"] / P_ref
        mix = (1.0 - alphas) * s_cl + alphas * s_em
        tp_val = res["fda_mixture_tipping_points_pct"][mkey]["elderly_mild_combo"]
        lbl_str = f"{mlabel} (α* ≈ {tp_val:.1f}%)" if tp_val is not None else mlabel
        ax2.plot(alphas * 100.0, mix, lw=2.0, color=C_MOD[mkey], label=lbl_str)
    ax2.axhline(85.0, color="#B2182B", ls="--", lw=1.4, label="85.0% Clinical Reference")
    ax2.axhspan(0, 85.0, color="#FDDBC7", alpha=0.18, zorder=0)
    ax2.set_xlabel("Mild-Composite Degraded Share Among Referable-DR Images α (%)", fontsize=8.3, fontweight="bold")
    ax2.set_ylabel("Full-Cohort Ungated Sensitivity (%)", fontsize=8.5, fontweight="bold")
    ax2.set_title("B. Ungated Mixture Sensitivity & Tipping Points (Mild Composite)", fontsize=9.1, fontweight="bold")
    ax2.set_ylim(68, 97)
    ax2.set_xlim(0, 100)
    ax2.legend(fontsize=7.1, loc="lower left", frameon=True, facecolor="white")
    ax2.grid(ls=":", alpha=0.45)

    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_capacity_triage_frontier.png", dpi=300)
    plt.close(fig)


def verify_public_scores_replay() -> int:
    """Self-contained public repository verification: independently recomputes primary & factorial
    metrics, Wilson CIs, and exhaustive CP-SAT verdicts directly from results/raw_scores* without
    requiring raw Messidor-2 images, Lean toolchain, or offline clinician sheets."""
    res_p = (BASE / "results" / "b3_v1_1_results.json") if (BASE / "results" / "b3_v1_1_results.json").is_file() else (BASE / "receipts" / "b3_v1_1_results.json")
    require(res_p.is_file(), f"Missing canonical results JSON: {res_p}")
    saved = json.loads(res_p.read_text(encoding="utf-8"))

    cond_data: dict[str, dict[str, np.ndarray]] = {}
    all_conds = list(CORE_COND_LIST) + list(EXT_COND_LIST)
    labels = None
    for cname, _ in all_conds:
        p = (RAW_DIR / f"{cname}.npz") if cname in dict(CORE_COND_LIST) else (V11_DIR / f"{cname}.npz")
        require(p.is_file(), f"Missing score archive: {p}")
        z = dict(np.load(p))
        if labels is None:
            labels = z["labels"].astype(np.int32)
            require(labels.shape == (1744,), f"Unexpected label shape: {labels.shape}")
        else:
            require(np.array_equal(z["labels"].astype(np.int32), labels), f"Label mismatch in {p}")
        cond_data[cname] = z

    y_icdr2 = (labels >= 2).astype(int)
    y_vtdr = (labels >= 3).astype(int)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=20261210)
    folds = list(skf.split(np.zeros(len(labels)), labels))
    recomp = evaluate_cohort_suite(cond_data, all_conds, labels, y_icdr2, y_vtdr, folds, gate_feature="riqs", gate_percentile=5.0)
    saved_p = saved["primary_image_level"]
    require(abs(recomp["mean_oof_tau_q"] - saved_p["mean_oof_tau_q"]) < 1e-6, "mean_oof_tau_q mismatch")
    checked_m, checked_cp = 0, 0
    for mk, _ in MODEL_LIST:
        for ck, _ in all_conds:
            r1 = recomp["models"][mk]["conditions"][ck]
            r2 = saved_p["models"][mk]["conditions"][ck]
            require(abs(r1["auroc"] - r2["auroc"]) < 1e-6, f"AUROC mismatch {mk}/{ck}")
            require(r1["sens"]["k"] == r2["sens"]["k"] and r1["spec"]["k"] == r2["spec"]["k"], f"TP/TN mismatch {mk}/{ck}")
            require(r1["gradable_sens"]["k"] == r2["gradable_sens"]["k"] and r1["gradable_sens"]["n"] == r2["gradable_sens"]["n"], f"RIQS pass mismatch {mk}/{ck}")
            checked_m += 1
            if ck != "clean":
                for c1, c2 in zip(recomp["cpsat_frontier"][mk][ck], saved_p["cpsat_frontier"][mk][ck]):
                    require(c1["feasible"] == c2["feasible"] and c1["min_abstain_images_if_feasible"] == c2["min_abstain_images_if_feasible"], f"CP-SAT mismatch {mk}/{ck}")
                    checked_cp += 1
    print(f"[PUBLIC SCORE REPLAY VERIFIED] {checked_m} model-condition metrics & {checked_cp} CP-SAT+enumeration cells reproduced identically from 17 .npz archives.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-missing-ext", action="store_true", help="Dry-run mode before v1.1 inference completes")
    ap.add_argument("--zenodo-v1-1-doi", default="10.5281/zenodo.25206918", help="Exact reserved/minted Zenodo v1.1.0 DOI")
    ap.add_argument("--verify-public-scores", action="store_true", help="Reproduce & verify all 17 score archives from public repo layout")
    args = ap.parse_args()

    if args.verify_public_scores:
        return verify_public_scores_replay()

    meta = load_cohort_metadata()
    print(f"[1/6] Cohort provenance verified (N={meta['N']}, unique_exams={len(meta['unique_exam_pairs'])})", flush=True)
    N = meta["N"]
    labels = meta["labels"]
    dme = meta["dme"]
    y_icdr2 = (labels >= 2).astype(int)
    y_vtdr = (labels >= 3).astype(int)
    y_std_ref = ((labels >= 2) | (dme == 1)).astype(int)

    # Load all 8 core conditions fail-closed
    cond_data: dict[str, dict[str, np.ndarray]] = {}
    for cname, _ in CORE_COND_LIST:
        p = RAW_DIR / f"{cname}.npz"
        require(p.is_file(), f"Missing core score archive: {p}")
        z = dict(np.load(p))
        require(np.array_equal(z["labels"].astype(np.int32), labels), f"Label mismatch in {p}")
        for mkey, _ in MODEL_LIST:
            sc = z[f"score_{mkey}"]
            require(sc.shape == (N,) and bool(np.all(np.isfinite(sc))), f"Corrupt scores in {p}:{mkey}")
        cond_data[cname] = z

    # Check & load v1.1 extension conditions
    ext_present = all((V11_DIR / f"{c}.npz").is_file() for c, _ in EXT_COND_LIST)
    if not ext_present and not args.allow_missing_ext:
        missing = [c for c, _ in EXT_COND_LIST if not (V11_DIR / f"{c}.npz").is_file()]
        raise RuntimeError(f"Missing v1.1 extension checkpoints: {missing}")

    active_conds = list(CORE_COND_LIST)
    if ext_present:
        for cname, clabel in EXT_COND_LIST:
            p = V11_DIR / f"{cname}.npz"
            z = dict(np.load(p))
            require(np.array_equal(z["labels"].astype(np.int32), labels), f"Label mismatch in {p}")
            for mkey, _ in MODEL_LIST:
                sc = z[f"score_{mkey}"]
                require(sc.shape == (N,) and bool(np.all(np.isfinite(sc))), f"Corrupt scores in {p}:{mkey}")
            cond_data[cname] = z
            active_conds.append((cname, clabel))

    # 1. Verify Lean 4.33.1 + FormalGen live
    formal_ver = verify_lean_and_formalgen()
    print(f"[2/6] Live Lean 4.33.1 ({formal_ver['lean_theorems_proved']} thms) + FormalGen ({formal_ver['formalgen_theorems']} thms) verified", flush=True)

    # 2. Primary Protocol Suite (Original Stratified 5-Fold CV, N=1,744, ICDR >= 2, RIQS p5)
    skf_orig = StratifiedKFold(n_splits=5, shuffle=True, random_state=20261210)
    folds_orig = list(skf_orig.split(np.zeros(N), labels))
    prim = evaluate_cohort_suite(cond_data, active_conds, labels, y_icdr2, y_vtdr, folds_orig, gate_feature="riqs", gate_percentile=5.0)
    print(f"[3/6] Primary N=1,744 suite + CP-SAT verified", flush=True)
    oof_preds = prim.pop("_oof_preds")
    gmask = prim.pop("_gmask")

    # Exam-cluster bootstrap 95% CIs for primary image-level paired sensitivity drops (accounting for fellow-eye correlation!)
    cluster_boot = {m: {} for m, _ in MODEL_LIST}
    for mkey, _ in MODEL_LIST:
        for cname in ["tear_prebreakup_p11", "cataract_mod_s30", "miosis_defocus_1d", "elderly_mild_combo", "elderly_mod_combo", "mitigation_tears_only", "mitigation_tears_plus_linear_comp"]:
            cluster_boot[mkey][cname] = exam_cluster_bootstrap_paired_diff(
                y_icdr2, oof_preds[mkey]["clean"], oof_preds[mkey][cname], meta["unique_exam_pairs"]
            )

    # Denominator decomposition of bundled mitigation (57 original passing positives vs 319 newly admitted positives!)
    mod_gpos = gmask["elderly_mod_combo"] & (y_icdr2 == 1)
    bun_gpos = gmask["mitigation_tears_plus_linear_comp"] & (y_icdr2 == 1)
    require(bool(np.all(bun_gpos[mod_gpos])), "Expected all 57 moderate passing positives to remain accepted under bundle")
    newly_admitted_pos = bun_gpos & (~mod_gpos)
    mitigation_denom_decomp = {
        "orig_mod_passing_pos_n": int(mod_gpos.sum()),
        "newly_admitted_pos_n": int(newly_admitted_pos.sum()),
        "total_bundle_passing_pos_n": int(bun_gpos.sum()),
        "models": {},
    }
    for mkey, _ in MODEL_LIST:
        p_mod = oof_preds[mkey]["elderly_mod_combo"]
        p_bun = oof_preds[mkey]["mitigation_tears_plus_linear_comp"]
        mitigation_denom_decomp["models"][mkey] = {
            "mod_passing_fn_orig57": int((p_mod[mod_gpos] == 0).sum()),
            "bundle_fn_within_orig57": int((p_bun[mod_gpos] == 0).sum()),
            "bundle_fn_within_new319": int((p_bun[newly_admitted_pos] == 0).sum()),
            "bundle_total_passing_fn": int((p_bun[bun_gpos] == 0).sum()),
            "paired_diff_orig57_bundle_vs_mod": newcombe_paired_diff_ci(p_mod, p_bun, mod_gpos),
        }

    # Exact mixture tipping points + 10%/20%/30% clinic-mix scenarios
    P_ref = int(y_icdr2.sum())
    tipping_points: dict[str, dict[str, float | None]] = {}
    clinic_mix_scenarios: dict[str, Any] = {}
    for mkey, _ in MODEL_LIST:
        tp_cl = prim["models"][mkey]["conditions"]["clean"]["sens"]["k"]
        s_cl = 100.0 * tp_cl / P_ref
        tipping_points[mkey] = {}
        clinic_mix_scenarios[mkey] = {}
        for cname in ["tear_prebreakup_p11", "cataract_mod_s30", "miosis_defocus_1d", "elderly_mild_combo", "elderly_mod_combo"]:
            tp_dg = prim["models"][mkey]["conditions"][cname]["sens"]["k"]
            s_dg = 100.0 * tp_dg / P_ref
            if 100 * tp_cl > 85 * P_ref and 100 * tp_dg < 85 * P_ref:
                tipping_points[mkey][cname] = round(((tp_cl - 0.85 * P_ref) / (tp_cl - tp_dg)) * 100.0, 2)
            else:
                tipping_points[mkey][cname] = None
            clinic_mix_scenarios[mkey][cname] = {
                f"alpha_{int(a*100)}pct": round((1.0 - a) * s_cl + a * s_dg, 2) for a in (0.10, 0.20, 0.30)
            }

    # 3. Extension C1: Deduplicated N=1,740 Sensitivity Analysis (both refitted & original-fold)
    keep_u = meta["keep_unique_img"]
    u_idx = np.where(keep_u)[0]
    skf_dedup = StratifiedKFold(n_splits=5, shuffle=True, random_state=20261210)
    folds_dedup_refit = [(u_idx[tr], u_idx[va]) for tr, va in skf_dedup.split(np.zeros(len(u_idx)), labels[u_idx])]
    dedup_refit = evaluate_cohort_suite(cond_data, CORE_COND_LIST, labels, y_icdr2, y_vtdr, folds_dedup_refit, subset_mask=keep_u, compute_cpsat=True)
    dedup_refit.pop("_oof_preds")
    dedup_refit.pop("_gmask")

    folds_dedup_orig = [(tr[keep_u[tr]], va[keep_u[va]]) for tr, va in folds_orig]
    dedup_orig_folds = evaluate_cohort_suite(cond_data, CORE_COND_LIST, labels, y_icdr2, y_vtdr, folds_dedup_orig, subset_mask=keep_u, compute_cpsat=False)
    dedup_orig_folds.pop("_oof_preds")
    dedup_orig_folds.pop("_gmask")

    # 4. Extension C2: Bilateral Patient/Exam-Level Evaluation (N=870 unique patients) + Exam-Grouped Image-Level Standard RefDR
    exam_eval = evaluate_bilateral_exam_level(cond_data, active_conds, labels, dme, meta["unique_exam_pairs"])

    # Exam-grouped 5-fold CV on N=1,740 unique images for Standard Referable DR (ICDR>=2 OR Krause DME == 1)
    ex_max_grade = np.array([int(max(labels[ia], labels[ib])) for _, ia, ib in meta["unique_exam_pairs"]], dtype=int)
    ex_folds = list(StratifiedKFold(n_splits=5, shuffle=True, random_state=20261210).split(np.zeros(len(meta["unique_exam_pairs"])), ex_max_grade))
    img_exam_folds = [
        (
            np.array([idx for ei in tr for idx in meta["unique_exam_pairs"][ei][1:]], dtype=int),
            np.array([idx for ei in va for idx in meta["unique_exam_pairs"][ei][1:]], dtype=int),
        )
        for tr, va in ex_folds
    ]
    keep_u_ex = np.zeros(N, dtype=bool)
    for _, ia, ib in meta["unique_exam_pairs"]:
        keep_u_ex[ia] = True
        keep_u_ex[ib] = True
    std_refdr_img = evaluate_cohort_suite(cond_data, CORE_COND_LIST, labels, y_std_ref, y_vtdr, img_exam_folds, subset_mask=keep_u_ex, compute_cpsat=False)
    std_refdr_img.pop("_oof_preds")
    std_refdr_img.pop("_gmask")
    icdr2_exam_grouped_img = evaluate_cohort_suite(cond_data, CORE_COND_LIST, labels, y_icdr2, y_vtdr, img_exam_folds, subset_mask=keep_u_ex, compute_cpsat=False)
    icdr2_exam_grouped_img.pop("_oof_preds")
    icdr2_exam_grouped_img.pop("_gmask")
    print("[4/6] Deduplicated N=1,740, bilateral N=870, and matched exam-grouped DME suites complete", flush=True)

    # 5. Extension D: Alternative Open Quality Gates & Alternative-Ranking CP-SAT Frontiers
    alt_gates = {}
    for gname, feat, pct, do_cp in [
        ("riqs_p1", "riqs", 1.0, False),
        ("riqs_p2_5", "riqs", 2.5, False),
        ("riqs_p5", "riqs", 5.0, False),
        ("riqs_p10", "riqs", 10.0, False),
        ("sharpness_p5", "sharpness", 5.0, True),
        ("contrast_p5", "contrast", 5.0, True),
    ]:
        ev = evaluate_cohort_suite(
            cond_data,
            [("clean", "Clean"), ("tear_prebreakup_p11", "Tear"), ("cataract_mod_s30", "Cataract"), ("miosis_defocus_1d", "Blur+Vig"), ("elderly_mild_combo", "Elderly Mild"), ("elderly_mod_combo", "Elderly Mod"), ("mitigation_tears_plus_linear_comp", "Bundle")],
            labels, y_icdr2, y_vtdr, folds_orig,
            gate_feature=feat, gate_percentile=pct, compute_cpsat=do_cp,
        )
        ev.pop("_oof_preds")
        ev.pop("_gmask")
        alt_gates[gname] = ev
    print("[5/6] Alternative open quality gates & contrast/sharpness CP-SAT frontiers complete", flush=True)

    # 6. Extension A: Complete 2^3 Factorial Mitigation Ablation + Contrasts + Clean Unsharp Control
    factorial_section: dict[str, Any] = {"available": ext_present}
    if ext_present:
        parity_111 = json.loads((V11_DIR / "ablation_iub_111_parity_and_stats.json").read_text(encoding="utf-8"))
        arm_specs = [
            ("mitigation_tears_only", "Native Tear Removal", None),
            ("ablation_iub_000", "000: Matched Mask/Cast Control", "000"),
            ("ablation_iub_100", "100: Straylight Inversion (I)", "100"),
            ("ablation_iub_010", "010: Unsharp Masking (U)", "010"),
            ("ablation_iub_001", "001: Conditional Blue Gain (B)", "001"),
            ("ablation_iub_110", "110: Inversion + Unsharp (I+U)", "110"),
            ("ablation_iub_101", "101: Inversion + Blue Gain (I+B)", "101"),
            ("ablation_iub_011", "011: Unsharp + Blue Gain (U+B)", "011"),
            ("mitigation_tears_plus_linear_comp", "111: Full Bundle (I+U+B)", "111"),
            ("clean_unsharp_control", "Clean + Unsharp Control", "clean_U"),
        ]
        arms_out = {}
        for cname, label, code in arm_specs:
            gs = prim["gate_summary"][cname]
            if cname == "mitigation_tears_plus_linear_comp":
                blue_act_n = parity_111["blue_activated_n"]
                blue_cap_n = parity_111["blue_capped_n"]
            elif "blue_activated" in cond_data[cname]:
                blue_act_n = int(cond_data[cname]["blue_activated"].sum())
                blue_cap_n = int(cond_data[cname]["blue_capped"].sum())
            else:
                blue_act_n, blue_cap_n = 0, 0
            per_m = {}
            for mkey, _ in MODEL_LIST:
                mc = prim["models"][mkey]["conditions"][cname]
                cp_rows = prim["cpsat_frontier"][mkey][cname]
                first_feas = next((r for r in cp_rows if r["feasible"]), None)
                per_m[mkey] = {
                    "auroc": mc["auroc"],
                    "full_sens_pct": mc["sens"]["pct"],
                    "full_sens_1d": mc["sens"]["pct_1d"],
                    "full_sens_ci": mc["sens"]["ci_1d"],
                    "full_spec_pct": mc["spec"]["pct"],
                    "full_spec_1d": mc["spec"]["pct_1d"],
                    "grad_sens_pct": mc["gradable_sens"]["pct"],
                    "grad_sens_1d": mc["gradable_sens"]["pct_1d"],
                    "grad_sens_ci": mc["gradable_sens"]["ci_1d"],
                    "silent_zone_fn": mc["silent_zone_fn"],
                    "full_cohort_fn": mc["full_cohort_fn"],
                    "recal_sens_1d": mc["recal_sens"]["pct_1d"],
                    "mean_score_shift_pos": mc["mean_score_shift_pos"],
                    "cpsat_first_feasible_cap_pct": int(round(100 * first_feas["cap_frac"])) if first_feas else None,
                    "cpsat_min_abstain_images": first_feas["min_abstain_images_if_feasible"] if first_feas else None,
                    "cpsat_min_abstain_pct": first_feas["min_abstain_pct_if_feasible"] if first_feas else None,
                }
            arms_out[cname] = {
                "code": code,
                "label": label,
                "riqs_pass_n": gs["pass_gate"]["k"],
                "riqs_pass_pct": gs["pass_gate"]["pct"],
                "riqs_pass_1d": gs["pass_gate"]["pct_1d"],
                "riqs_pass_pos_n": gs["pass_gate_refdr"]["k"],
                "blue_activated_n": blue_act_n,
                "blue_capped_n": blue_cap_n,
                "models": per_m,
            }

        # Exact paired contrasts across all 4 models
        contrast_defs = [
            ("I_alone_100_vs_000", "ablation_iub_000", "ablation_iub_100"),
            ("U_alone_010_vs_000", "ablation_iub_000", "ablation_iub_010"),
            ("B_alone_001_vs_000", "ablation_iub_000", "ablation_iub_001"),
            ("B_given_IU_111_vs_110", "ablation_iub_110", "mitigation_tears_plus_linear_comp"),
            ("B_given_I_101_vs_100", "ablation_iub_100", "ablation_iub_101"),
            ("B_given_U_011_vs_010", "ablation_iub_010", "ablation_iub_011"),
            ("IU_vs_000_110_vs_000", "ablation_iub_000", "ablation_iub_110"),
            ("Mask_000_vs_native_tears", "mitigation_tears_only", "ablation_iub_000"),
            ("Clean_unsharp_vs_clean", "clean", "clean_unsharp_control"),
        ]
        contrasts_out = {}
        for name, ca, cb in contrast_defs:
            contrasts_out[name] = {}
            for mkey, _ in MODEL_LIST:
                contrasts_out[name][mkey] = {
                    "pos_sens_diff": newcombe_paired_diff_ci(oof_preds[mkey][ca], oof_preds[mkey][cb], y_icdr2 == 1),
                    "neg_spec_diff": newcombe_paired_diff_ci(1 - oof_preds[mkey][ca], 1 - oof_preds[mkey][cb], y_icdr2 == 0),
                }
        # Interaction term I x U = (110 - 100) - (010 - 000) in pp
        ix_u = {}
        for mkey, _ in MODEL_LIST:
            s000 = arms_out["ablation_iub_000"]["models"][mkey]["full_sens_pct"]
            s100 = arms_out["ablation_iub_100"]["models"][mkey]["full_sens_pct"]
            s010 = arms_out["ablation_iub_010"]["models"][mkey]["full_sens_pct"]
            s110 = arms_out["ablation_iub_110"]["models"][mkey]["full_sens_pct"]
            ix_u[mkey] = round((s110 - s100) - (s010 - s000), 2)

        factorial_section = {
            "available": True,
            "parity_111_verification": parity_111,
            "arms": arms_out,
            "paired_contrasts": contrasts_out,
            "ix_u_interaction_pp": ix_u,
        }

    # 7. Honest Protocol Gate Verdict (Separating Original Protocol vs Computational Integrity!)
    clean_aurocs = {m: prim["models"][m]["conditions"]["clean"]["auroc"] for m, _ in MODEL_LIST}
    # Compute unrounded max condition-specific drop across all 5 unmitigated degraded conditions
    all_unmit_drops = {}
    for m, _ in MODEL_LIST:
        cl_gs = prim["models"][m]["conditions"]["clean"]["gradable_sens"]["pct"]
        for c in ["tear_prebreakup_p11", "cataract_mod_s30", "miosis_defocus_1d", "elderly_mild_combo", "elderly_mod_combo"]:
            all_unmit_drops[f"{m}__{c}"] = round(cl_gs - prim["models"][m]["conditions"][c]["gradable_sens"]["pct"], 2)
    worst_drop_key = max(all_unmit_drops, key=all_unmit_drops.get)
    worst_drop_pp = all_unmit_drops[worst_drop_key]

    orig_auroc_094_passed = all(v >= 0.94 for v in clean_aurocs.values())
    require(orig_auroc_094_passed is False, "Expected original 0.94 AUROC criterion to fail on DINOv2 (0.9356)")

    import torch, timm, ortools
    proto_sha = sha256_file(BASE / "protocol.json")
    amend_sha = sha256_file(BASE / "protocol_amendment_v1_1.json")

    clin_sheet = CLIN_DIR / "BLINDED_GRADABILITY_SHEET.csv"
    if clin_sheet.is_file():
        with clin_sheet.open() as f:
            clin_rows = list(csv.DictReader(f))
        require(len(clin_rows) == 100, f"Expected 100 clinician rows, got {len(clin_rows)}")
        require(
            all(r["clinician_gradable_yes_no"] == "" and r["clinician_dr_referable_yes_no"] == "" for r in clin_rows),
            "Clinician sheet unexpectedly populated",
        )
        clin_verified_offline = True
    else:
        # Public archive intentionally omits offline clinical contact sheets & grading sheet
        clin_verified_offline = False

    results: dict[str, Any] = {
        "schema": "b3.silent_zone_retinal_ai.results.v4",
        "release_version": "1.1.0",
        "generated_at_et": "2026-12-14",
        "protocol_sha256": proto_sha,
        "protocol_amendment_v1_1_sha256": amend_sha,
        "toolchain_versions": {
            "lean": "4.33.1",
            "pytorch": torch.__version__,
            "timm": timm.__version__,
            "ortools": ortools.__version__,
        },
        "formal_verification": formal_ver,
        "cohort": {
            "dataset": "Messidor-2 (HuggingFace mirror sngsfydy/Messidor2 rev 9eb332dfccd3276ca17f0a3bfe019e8365baf33a)",
            "adcis_acknowledgment": "Kindly provided by the Messidor program partners (LaTIM laboratory / ADCIS; see https://www.adcis.net/en/third-party/messidor/)",
            "n_total_images": N,
            "n_unique_images": 1740,
            "n_total_bilateral_exams": 872,
            "n_unique_bilateral_exams": 870,
            "duplicate_bilateral_exam_pairs": 2,
            "n_icdr_ge_2_images": P_ref,
            "pct_icdr_ge_2_images": round(100.0 * P_ref / N, 2),
            "n_krause_dme_images": int(dme.sum()),
            "n_dme_only_icdr_lt_2_images": int(((labels < 2) & (dme == 1)).sum()),
            "n_standard_refdr_images": int(y_std_ref.sum()),
            "pct_standard_refdr_images": round(100.0 * int(y_std_ref.sum()) / N, 2),
            "n_vtdr_images": int(y_vtdr.sum()),
            "pct_vtdr_images": round(100.0 * int(y_vtdr.sum()) / N, 2),
            "class_counts": {str(k): int((labels == k).sum()) for k in range(5)},
        },
        "primary_image_level": prim,
        "exam_cluster_bootstrap_paired_diffs": cluster_boot,
        "mitigation_denominator_decomposition": mitigation_denom_decomp,
        "fda_mixture_tipping_points_pct": tipping_points,
        "clinic_mix_scenarios_pct": clinic_mix_scenarios,
        "deduplicated_n1740_refitted": dedup_refit,
        "deduplicated_n1740_original_folds": dedup_orig_folds,
        "bilateral_exam_level": exam_eval,
        "icdr2_exam_grouped_n1740": icdr2_exam_grouped_img,
        "standard_refdr_exam_grouped_n1740": std_refdr_img,
        "alternative_quality_gates": alt_gates,
        "factorial_mitigation_ablation": factorial_section,
        "clinician_packet": {
            "n_blinded_images": 100,
            "design": "40 clean views (20 referable DR, 20 non-referable) + 60 degraded views (first 15 gallery referable positives across 4 conditions)",
            "n_contact_sheets": 4,
            "human_graded": False,
            "offline_sheet_present_and_checked_blank": clin_verified_offline,
        },
        "governance_verdict": {
            "computational_integrity_passed": True,
            "original_protocol_kill_gates_passed": False,
            "failed_original_criterion": "min_clean_auroc_all_4_models >= 0.94 (vit_small_dinov2 achieved 0.935633; other 3 models passed at 0.9565-0.9606)",
            "clean_aurocs": clean_aurocs,
            "worst_condition_specific_gradable_drop_key": worst_drop_key,
            "worst_condition_specific_gradable_drop_pp": worst_drop_pp,
            "lean_verified": True,
            "formalgen_verified": True,
            "cpsat_enumeration_parity_verified": True,
        },
    }

    out_json = BASE / "receipts" / "b3_v1_1_results.json"
    tmp_j = out_json.with_suffix(".json.tmp")
    tmp_j.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_j, out_json)

    # Generate 4 rebuilt publication figures
    build_publication_figures(results, cond_data, oof_preds, gmask, labels, ext_present)

    # Build complete flattened paper_data.json (ALL keys required by paper.typ & DOCX builder!)
    flat: dict[str, Any] = {
        "release_version": "1.1.0",
        "zenodo_v1_1_doi": args.zenodo_v1_1_doi,
        "zenodo_concept_doi": "10.5281/zenodo.25076752",
        "zenodo_v1_0_0_doi": "10.5281/zenodo.25076753",
        "protocol_sha16": proto_sha[:16],
        "amendment_sha16": amend_sha[:16],
        "lean_theorems": formal_ver["lean_theorems_proved"],
        "fg_commit": formal_ver["formalgen_upstream_tool_commit"],
        "fg_theorems": formal_ver["formalgen_theorems"],
        "fg_decls": formal_ver["formalgen_declarations_audited"],
        "fg_digest16": formal_ver["formalgen_certificate_sha256"][:16],
        "torch_ver": results["toolchain_versions"]["pytorch"],
        "timm_ver": results["toolchain_versions"]["timm"],
        "ortools_ver": results["toolchain_versions"]["ortools"],
        "n_total": f"{N:,}",
        "n_unique_images": "1,740",
        "n_total_exams": "872",
        "n_unique_exams": "870",
        "n_ref": f"{P_ref:,}",
        "pct_ref": f"{100.0 * P_ref / N:.1f}",
        "n_nonref": f"{N - P_ref:,}",
        "n_vtdr": f"{int(y_vtdr.sum()):,}",
        "pct_vtdr": f"{100.0 * int(y_vtdr.sum()) / N:.1f}",
        "n_dme": f"{int(dme.sum()):,}",
        "n_dme_only": f"{int(((labels < 2) & (dme == 1)).sum()):,}",
        "n_std_ref": f"{int(y_std_ref.sum()):,}",
        "pct_std_ref": f"{100.0 * int(y_std_ref.sum()) / N:.1f}",
        "n_exam_icdr2": f"{exam_eval['icdr_ge_2']['n_positive']:,}",
        "n_exam_std": f"{exam_eval['standard_refdr_icdr2_or_dme']['n_positive']:,}",
        "tau_q": f"{prim['mean_oof_tau_q']:.3f}",
        "worst_sz_drop": f"{worst_drop_pp:.1f}",
        "clean_all4_fn_k": prim["consensus"]["clean"]["all4_models_silent_fn"]["k"],
        "clean_all4_fn_n": prim["consensus"]["clean"]["gradable_pos_n"],
        "clean_all4_fn_pct": prim["consensus"]["clean"]["all4_models_silent_fn"]["pct_1d"],
    }

    for cname, _ in active_conds:
        gs = prim["gate_summary"][cname]
        flat[f"riqs_{cname}_med"] = f"{gs['median']:.3f}"
        flat[f"riqs_{cname}_pass"] = gs["pass_gate"]["pct_1d"]
        flat[f"riqs_{cname}_pass_n"] = f"{gs['pass_gate']['k']:,}"
        flat[f"riqs_{cname}_ci"] = gs["pass_gate"]["ci_1d"]
        flat[f"riqs_{cname}_gpos_n"] = gs["pass_gate_refdr"]["k"]
        cns = prim["consensus"][cname]
        flat[f"cons4_{cname}_k"] = cns["all4_models_silent_fn"]["k"]
        flat[f"cons4_{cname}_n"] = cns["gradable_pos_n"]
        flat[f"cons4_{cname}_pct"] = cns["all4_models_silent_fn"]["pct_1d"]

    for mkey, _ in MODEL_LIST:
        for cname, _ in active_conds:
            r = prim["models"][mkey]["conditions"][cname]
            p = f"{mkey}_{cname}"
            flat[f"{p}_auc"] = f"{r['auroc']:.3f}"
            flat[f"{p}_sens"] = r["sens"]["pct_1d"]
            flat[f"{p}_sens_ci"] = r["sens"]["ci_1d"]
            flat[f"{p}_sci"] = r["sens"]["ci_compact"]
            flat[f"{p}_spec"] = r["spec"]["pct_1d"]
            flat[f"{p}_spec_ci"] = r["spec"]["ci_1d"]
            flat[f"{p}_spci"] = r["spec"]["ci_compact"]
            flat[f"{p}_gsens"] = r["gradable_sens"]["pct_1d"]
            flat[f"{p}_gsens_ci"] = r["gradable_sens"]["ci_1d"]
            flat[f"{p}_gsci"] = r["gradable_sens"]["ci_compact"]
            flat[f"{p}_gspec"] = r["gradable_spec"]["pct_1d"]
            flat[f"{p}_gpos_n"] = r["gradable_sens"]["n"]
            flat[f"{p}_szfn"] = r["silent_zone_fn"]
            flat[f"{p}_szfn_pct"] = f"{100.0 * r['silent_zone_fn'] / r['gradable_sens']['n']:.1f}" if r["gradable_sens"]["n"] > 0 else "—"
            flat[f"{p}_totfn"] = r["full_cohort_fn"]
            flat[f"{p}_flip_pct"] = r["new_sz_flip_rate_among_clean_tp_grad"]["pct_1d"]
            flat[f"{p}_flip_ci"] = r["new_sz_flip_rate_among_clean_tp_grad"]["ci_1d"]
            flat[f"{p}_flip_k"] = r["new_sz_flip_rate_among_clean_tp_grad"]["k"]
            flat[f"{p}_flip_n"] = r["new_sz_flip_rate_among_clean_tp_grad"]["n"]
            flat[f"{p}_pdiff_full"] = r["paired_diff_full_pos"]["diff_1d"]
            flat[f"{p}_pdiff_full_ci"] = r["paired_diff_full_pos"]["ci_1d"]
            flat[f"{p}_pdiff_gpos"] = r["paired_diff_common_gpos"]["diff_1d"]
            flat[f"{p}_pdiff_gpos_ci"] = r["paired_diff_common_gpos"]["ci_1d"]
            flat[f"{p}_recal"] = r["recal_sens"]["pct_1d"]
            flat[f"{p}_recal_ci"] = r["recal_sens"]["ci_1d"]
            flat[f"{p}_dscore"] = f"{r['mean_score_shift_pos']:+.3f}"
            flat[f"{p}_vtdr"] = r["vtdr_sens"]["pct_1d"]
            flat[f"{p}_vtdr_k"] = r["vtdr_sens"]["k"]
            # Exam-level summary keys
            er = exam_eval["icdr_ge_2"]["models"][mkey]["conditions"][cname]
            flat[f"ex_{p}_sens"] = er["sens"]["pct_1d"]
            flat[f"ex_{p}_gsens"] = er["gradable_sens"]["pct_1d"]
            flat[f"ex_{p}_spec"] = er["spec"]["pct_1d"]
            flat[f"ex_{p}_szfn"] = er["silent_zone_fn"]
        for cname in ["tear_prebreakup_p11", "cataract_mod_s30", "miosis_defocus_1d", "elderly_mild_combo", "elderly_mod_combo"]:
            tv = tipping_points[mkey][cname]
            flat[f"tip_{mkey}_{cname}"] = f"{tv:.1f}" if tv is not None else "—"
            for ak in ("alpha_10pct", "alpha_20pct", "alpha_30pct"):
                flat[f"cmix_{mkey}_{cname}_{ak}"] = f"{clinic_mix_scenarios[mkey][cname][ak]:.1f}"
        # Mitigation denominator decomposition keys
        md = mitigation_denom_decomp["models"][mkey]
        flat[f"mdec_{mkey}_orig57_mod_fn"] = md["mod_passing_fn_orig57"]
        flat[f"mdec_{mkey}_orig57_bun_fn"] = md["bundle_fn_within_orig57"]
        flat[f"mdec_{mkey}_new319_bun_fn"] = md["bundle_fn_within_new319"]
        flat[f"mdec_{mkey}_orig57_diff"] = md["paired_diff_orig57_bundle_vs_mod"]["diff_1d"]
        # Cluster bootstrap CI keys
        for cname in ["tear_prebreakup_p11", "cataract_mod_s30", "miosis_defocus_1d", "elderly_mild_combo", "elderly_mod_combo", "mitigation_tears_plus_linear_comp"]:
            flat[f"cboot_{mkey}_{cname}_ci"] = cluster_boot[mkey][cname]["ci_1d"]
        # Standard RefDR & Dedup keys
        for cname in ["clean", "elderly_mild_combo", "elderly_mod_combo", "mitigation_tears_plus_linear_comp"]:
            flat[f"dedup_{mkey}_{cname}_gsens"] = dedup_refit["models"][mkey]["conditions"][cname]["gradable_sens"]["pct_1d"]
            flat[f"stdref_{mkey}_{cname}_sens"] = std_refdr_img["models"][mkey]["conditions"][cname]["sens"]["pct_1d"]
            flat[f"stdref_{mkey}_{cname}_gsens"] = std_refdr_img["models"][mkey]["conditions"][cname]["gradable_sens"]["pct_1d"]
            flat[f"exstd_{mkey}_{cname}_sens"] = exam_eval["standard_refdr_icdr2_or_dme"]["models"][mkey]["conditions"][cname]["sens"]["pct_1d"]

    # Exam-level both-eye RIQS pass rates
    for cname, _ in active_conds:
        flat[f"ex_riqs_{cname}_pass"] = exam_eval["both_eye_riqs_gate"][cname]["pass_gate"]["pct_1d"]
        flat[f"ex_riqs_{cname}_gpos_n"] = exam_eval["both_eye_riqs_gate"][cname]["pass_gate_icdr2"]["k"]

    # Alternative quality gate keys on elderly_mod_combo
    for gkey in ("riqs_p1", "riqs_p2_5", "riqs_p5", "riqs_p10", "sharpness_p5", "contrast_p5"):
        ag = alt_gates[gkey]
        flat[f"alt_{gkey}_clean_n"] = f"{ag['gate_summary']['clean']['pass_gate']['k']:,}"
        flat[f"alt_{gkey}_mod_n"] = f"{ag['gate_summary']['elderly_mod_combo']['pass_gate']['k']:,}"
        flat[f"alt_{gkey}_mod_pos"] = ag["gate_summary"]["elderly_mod_combo"]["pass_gate_refdr"]["k"]
        flat[f"alt_{gkey}_conv_gsens"] = ag["models"]["convnext_small"]["conditions"]["elderly_mod_combo"]["gradable_sens"]["pct_1d"]

    # Factorial contrast keys (populated when ext_present=True; placeholder otherwise)
    flat["factorial_available"] = ext_present
    if ext_present:
        for cname_k, arm in factorial_section["arms"].items():
            flat[f"fac_{cname_k}_pass"] = arm["riqs_pass_1d"]
            flat[f"fac_{cname_k}_pass_n"] = f"{arm['riqs_pass_n']:,}"
            flat[f"fac_{cname_k}_pos_n"] = arm["riqs_pass_pos_n"]
            flat[f"fac_{cname_k}_blue_act"] = f"{arm['blue_activated_n']:,}"
            flat[f"fac_{cname_k}_blue_cap"] = f"{arm['blue_capped_n']:,}"
            for mkey, _ in MODEL_LIST:
                am = arm["models"][mkey]
                flat[f"fac_{cname_k}_{mkey}_sens"] = am["full_sens_1d"]
                flat[f"fac_{cname_k}_{mkey}_gsens"] = am["grad_sens_1d"]
                flat[f"fac_{cname_k}_{mkey}_auc"] = f"{am['auroc']:.3f}"
                flat[f"fac_{cname_k}_{mkey}_szfn"] = am["silent_zone_fn"]
                flat[f"fac_{cname_k}_{mkey}_cp"] = f"{am['cpsat_min_abstain_pct']:.1f}%" if am["cpsat_min_abstain_pct"] is not None else ">40%"
        for ctr_k, ctr_m in factorial_section["paired_contrasts"].items():
            svals = [ctr_m[m]["pos_sens_diff"]["diff_pp"] for m, _ in MODEL_LIST]
            spvals = [ctr_m[m]["neg_spec_diff"]["diff_pp"] for m, _ in MODEL_LIST]
            flat[f"ctr_{ctr_k}_sens_rng"] = f"{min(svals):+.1f} to {max(svals):+.1f}"
            flat[f"ctr_{ctr_k}_spec_rng"] = f"{min(spvals):+.1f} to {max(spvals):+.1f}"
            for mkey, _ in MODEL_LIST:
                flat[f"ctr_{ctr_k}_{mkey}_sens"] = ctr_m[mkey]["pos_sens_diff"]["diff_1d"]
                flat[f"ctr_{ctr_k}_{mkey}_sens_ci"] = ctr_m[mkey]["pos_sens_diff"]["ci_1d"]
                flat[f"ctr_{ctr_k}_{mkey}_spec"] = ctr_m[mkey]["neg_spec_diff"]["diff_1d"]
        for mkey, _ in MODEL_LIST:
            flat[f"ixu_{mkey}"] = f"{factorial_section['ix_u_interaction_pp'][mkey]:+.2f}"

    # Compute exact cross-model programmatic narrative ranges (zero hardcoded prose drift!)
    mods_k = [m for m, _ in MODEL_LIST]
    cnns_k = ["resnet50", "convnext_small", "efficientnet_b0"]
    core_nonclean_k = [c for c, _ in CORE_COND_LIST if c != "clean"]
    to_aucs = [prim["models"][m]["conditions"]["mitigation_tears_only"]["auroc"] for m in mods_k]
    to_fns = [prim["models"][m]["conditions"]["mitigation_tears_only"]["full_cohort_fn"] for m in mods_k]
    mod_vtdr_s = [prim["models"][m]["conditions"]["elderly_mod_combo"]["vtdr_sens"]["pct"] for m in mods_k]
    cat_rec_cnn = [prim["models"][m]["conditions"]["cataract_mod_s30"]["recal_sens"]["pct"] for m in cnns_k]
    rec_spec_28 = [prim["models"][m]["conditions"][c]["recal_spec"]["pct"] for m in mods_k for c in core_nonclean_k]
    mild_full_i2 = [prim["models"][m]["conditions"]["elderly_mild_combo"]["icdr2_share_of_full_flips_pct"] for m in mods_k]
    mild_pass_i2 = [prim["models"][m]["conditions"]["elderly_mild_combo"]["icdr2_share_of_passing_flips_pct"] for m in mods_k]
    ex_dme_d = [
        exam_eval["standard_refdr_icdr2_or_dme"]["models"][m]["conditions"][c]["sens"]["pct"]
        - exam_eval["icdr_ge_2"]["models"][m]["conditions"][c]["sens"]["pct"]
        for m in mods_k for c in ["clean"] + core_nonclean_k
    ]
    img_dme_d = [
        std_refdr_img["models"][m]["conditions"][c]["sens"]["pct"]
        - icdr2_exam_grouped_img["models"][m]["conditions"][c]["sens"]["pct"]
        for m in mods_k for c in ["clean"] + core_nonclean_k
    ]
    flat["tear_only_auc_rng"] = f"{min(to_aucs):.3f}–{max(to_aucs):.3f}"
    flat["tear_only_totfn_rng"] = f"{min(to_fns)}–{max(to_fns)}"
    flat["mod_vtdr_sens_rng"] = f"{min(mod_vtdr_s):.1f}%–{max(mod_vtdr_s):.1f}%"
    flat["cat_recal_cnn_rng"] = f"{min(cat_rec_cnn):.1f}%–{max(cat_rec_cnn):.1f}%"
    flat["recal_spec_28_rng"] = f"{min(rec_spec_28):.1f}%–{max(rec_spec_28):.1f}%"
    flat["mild_full_icdr2_rng"] = f"{min(mild_full_i2):.1f}%–{max(mild_full_i2):.1f}%"
    flat["mild_pass_icdr2_rng"] = f"{min(mild_pass_i2):.1f}%–{max(mild_pass_i2):.1f}%"
    flat["dme_bilat_delta_rng"] = f"{min(ex_dme_d):+.1f} to {max(ex_dme_d):+.1f}"
    flat["dme_img_delta_rng"] = f"{min(img_dme_d):+.1f} to {max(img_dme_d):+.1f}"

    pd_path = BASE / "paper" / "paper_data.json"
    tmp_pd = pd_path.with_suffix(".json.tmp")
    tmp_pd.write_text(json.dumps(flat, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp_pd, pd_path)

    print(f"[V1.1 ANALYSIS OK] Saved {out_json} & {pd_path} ({len(flat)} keys) | ext_present={ext_present}")
    print("  Governance verdict:", json.dumps(results["governance_verdict"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
