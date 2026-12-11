#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY'
import json
from pathlib import Path
res = json.loads(Path("results/b3_results.json").read_text())
fg = json.loads(Path("results/formalgen_summary.json").read_text())
lic = Path("LICENSE").read_text()
assert "NO PATENT LICENSE" in lic and "Apache" not in lic, "B3 LICENSE must preserve commercial & patent rights"
assert res["schema"] == "b3.silent_zone_retinal_ai.results.v3"
assert res["formal_verification"]["formalgen_passed"] is True
assert res["formal_verification"]["formalgen_accepted"] is True
assert res["formal_verification"]["formalgen_axioms_only"] == ["Classical.choice", "Quot.sound", "propext"]
assert fg["accepted"] is True and fg["status"] == "passed"
assert fg["axioms_only"] == ["Classical.choice", "Quot.sound", "propext"]
assert res["kill_gate_verdict"]["all_passed"] is True
assert res["cohort"]["n_total"] == 1744
assert res["cohort"]["n_unique_image_sha256"] == 1740
assert res["cohort"]["n_referable_dr"] == 457
assert res["formal_verification"]["lean_theorems_proved"] == 14
assert res["clinician_packet"]["n_blinded_images"] == 100
assert res["clinician_packet"]["human_graded"] is False
print("ALL B3 PUBLIC VERIFICATION INVARIANTS PASSED (ACADEMIC/NON-COMMERCIAL LICENSE VERIFIED).")
PY
