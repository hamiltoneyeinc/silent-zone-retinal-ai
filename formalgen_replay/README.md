# Replayable FormalGen Proof Artifacts

Contains the verbatim Lean 4.33.1 proof sources (`generated.lean` and the companion upstream Lean proof module checked by `verify_b3.sh`) and sanitized verification summaries (`inputs.json`, `driver_summary.json`, `verification.json`) produced by unmodified upstream FormalGen (commit `84c9d2a5`, Apache-2.0, clean tree; 29 theorems, 55 audited declarations, zero unproved theorems, standard axioms only).

To regenerate from scratch, set `FORMALGEN_WORKSPACE` to a checkout of upstream FormalGen (`84c9d2a5`) and run `python3 src/formalgen_b3.py`.
