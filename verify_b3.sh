#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY'
import hashlib, json
from pathlib import Path
import numpy as np

for pyf in sorted(Path("src").glob("*.py")):
    compile(pyf.read_text(encoding="utf-8"), str(pyf), "exec")

lic = Path("LICENSE").read_text(encoding="utf-8")
assert "NO PATENT LICENSE" in lic and "64/217,178" in lic and "Apache" not in lic, "LICENSE integrity failure"

v100 = json.loads(Path("results/v1_0_0_b3_results.json").read_text(encoding="utf-8"))
v110 = json.loads(Path("results/b3_v1_1_results.json").read_text(encoding="utf-8"))
fg = json.loads(Path("results/formalgen_summary.json").read_text(encoding="utf-8"))

assert v100["schema"] == "b3.silent_zone_retinal_ai.results.v3"
assert v110["schema"] == "b3.silent_zone_retinal_ai.results.v4"
assert v110["release_version"] == "1.1.0"
assert v110["governance_verdict"]["computational_integrity_passed"] is True
assert v110["governance_verdict"]["original_protocol_kill_gates_passed"] is False, "Expected transparent DEV-01 disclosure"
assert v110["governance_verdict"]["cpsat_enumeration_parity_verified"] is True
assert v110["formal_verification"]["lean_theorems_proved"] == 14
assert set(v110["formal_verification"]["lean_axioms_only"]) <= {"Classical.choice", "Quot.sound", "propext"}
assert fg["accepted"] is True and fg["status"] == "passed"
cert_sha = hashlib.sha256(Path("formalgen_replay/certificate.lean").read_bytes()).hexdigest()
assert cert_sha == v110["formal_verification"]["formalgen_certificate_sha256"], "FormalGen proof digest mismatch"
assert v110["cohort"]["n_total_images"] == 1744
assert v110["cohort"]["n_unique_images"] == 1740
assert v110["cohort"]["n_unique_bilateral_exams"] == 870
assert v110["clinician_packet"]["n_blinded_images"] == 100
assert v110["clinician_packet"]["human_graded"] is False
assert v110["factorial_mitigation_ablation"]["available"] is True

core_npzs = sorted(Path("results/raw_scores").glob("*.npz"))
ext_npzs = sorted(Path("results/raw_scores_v1_1").glob("*.npz"))
assert len(core_npzs) == 8 and len(ext_npzs) == 9, f"Expected 8+9 score archives, got {len(core_npzs)}+{len(ext_npzs)}"
for p in core_npzs + ext_npzs:
    with np.load(p) as z:
        assert z["labels"].shape == (1744,), f"Bad shape in {p}"
        for m in ("resnet50", "convnext_small", "efficientnet_b0", "vit_small_dinov2"):
            sc = z[f"score_{m}"]
            assert sc.shape == (1744,) and bool(np.all(np.isfinite(sc))), f"Corrupt score in {p}:{m}"

print("ALL B3 v1.1.0 PUBLIC VERIFICATION INVARIANTS PASSED (17 SCORE ARCHIVES, LEAN+FORMALGEN, NON-COMMERCIAL LICENSE).")
PY
if python3 -B -c "import sklearn, ortools, scipy, pyarrow" >/dev/null 2>&1; then
  python3 -B src/analyze_b3_v1_1.py --verify-public-scores
else
  echo "NOTE: Full scientific replay skipped (install requirements-frozen-20261214.txt to also run: python3 -B src/analyze_b3_v1_1.py --verify-public-scores)"
fi
