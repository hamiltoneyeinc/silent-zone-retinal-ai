# The Silent Zone of Retinal AI

**Machine-Checked Optical Models and Capacity-Constrained Triage Uncover Quality-Passing Sensitivity Drops Across Four Retinal Screening Architectures**

> **Preprint (not yet peer reviewed).** Author: Christopher Hamilton, O.D. (ORCID `0009-0007-5367-8615`; Hamilton Eye, Brandon & Plant City, FL, USA; `christopherhamiltonresearch@gmail.com`).
> **License & IP Notice:** **Patent Pending** (U.S. Provisional Patent Application No. `64/217,178`, filed December 10, 2026). Released strictly under the [Academic & Non-Commercial Research License](LICENSE) (free for peer review and non-commercial academic reproduction; **no commercial use and no patent license granted**). For commercial, OEM, or regulatory-testing licensing, contact `christopherhamiltonresearch@gmail.com`.

## Verified Summary
- **Lean 4.33.1 Formal Library (`lean/SilentZoneRetinalAI/`):** 14 machine-checked theorems on idealized linear-RGB contrast, product-MTF monotonicity, Silent-Zone separation, and positive-stratum triage bounds under standard axioms only (`propext`, `Classical.choice`, `Quot.sound`).
- **Passing FormalGen Compositional Artifact (`results/formalgen_summary.json`):** Compiled from our specification using unmodified upstream FormalGen (tool commit `84c9d2a5`, clean tree, `status: passed`, `accepted: true`, `29` theorems, `55` audited declarations, digest prefix `891cabd1554037fa`, standard axioms only).
- **External Image-Level Audit (`Messidor-2`, N = 1,744 eye images from 874 exams; 1,740 unique SHA-256 digests):** Four MIT-licensed pretrained DR grading architectures (`ResNet-50`, `ConvNeXt-Small`, `EfficientNet-B0`, `DINOv2-ViT-Small`) whose stated fine-tuning sets exclude `Messidor-2`, evaluated with image-level stratified 5-fold out-of-fold clean thresholds and parameterized relative-linear-RGB (`IEC 61966-2-1`) optical forward simulations.
- **Headline Finding:** Up to `40.0` percentage points referable-DR sensitivity drop strictly among `RIQS`-passing images (paired clean-to-degraded flip rate `6.8%–43.4%` across five unmitigated degradations; negative positive-class score shift in all `28/28` degraded cells), exact OR-Tools CP-SAT monotone-`RIQS` infeasibility at `5%–20%` all-image overread caps on blur/vignetting and elderly composites, and balanced analysis of a bundled mitigation arm (simulated tear-blur removal + approximate linear-light straylight compensation + mild unsharp masking, not separately ablated) that cuts total misses by `31%–54%` while expanding `RIQS`-passing false negatives (`15–27 -> 64–74`) under frozen thresholds.
- **Scope Boundary:** Forward optical perturbations are parameterized synthetic proxies rather than paired clinical photography; a 100-image blinded clinician gradability packet is staged offline and has not yet been human-graded.
- **Locked PDF SHA-256:** `74b2ff141b0a1f16c923bbb730846e98d8f0686f5e06ffb37e09fa6bda159752`
- **Locked Results SHA-256:** `523dff81bcb2a3a0f6399e22e54816b7db436ce9618b62bb7f97a840a38e3b8f`

```bash
bash verify_b3.sh
```
