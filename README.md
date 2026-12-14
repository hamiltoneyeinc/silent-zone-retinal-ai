# The Silent Zone of Retinal AI (v1.1.0)

**Quality-Passing Sensitivity Loss in Diabetic Retinopathy AI Under Simulated Anterior-Segment Optical Degradation and Capacity-Constrained Clinical Triage**

> **Preprint v1.1.0 (not yet peer reviewed).** Author: Christopher Hamilton, O.D. (ORCID `0009-0007-5367-8615`; Hamilton Eye Inc, Brandon & Plant City, FL, USA; `christopherhamiltonresearch@gmail.com`).  
> **Zenodo DOI (v1.1.0):** `https://doi.org/10.5281/zenodo.25206918` (Concept DOI: `https://doi.org/10.5281/zenodo.25076752`; Historical v1.0.0: `https://doi.org/10.5281/zenodo.25076753`).  
> **License & IP Notice:** **Patent Pending** (U.S. Provisional Patent Application No. `64/217,178`, filed December 10, 2026). Released strictly under the [Academic & Non-Commercial Research License](LICENSE) (free for peer review and non-commercial academic reproduction; **no commercial use and no patent license granted**). For commercial, OEM, or regulatory-testing licensing, contact `christopherhamiltonresearch@gmail.com`.

## What Is New in v1.1.0 (Post-Hoc Amendment `protocol_amendment_v1_1.json`)
- **Transparent Protocol Governance (`DEV-01`–`DEV-04`):** Preserves historical `protocol.json` and `results/v1_0_0_b3_results.json` unchanged while transparently recording that the original `min_clean_auroc_all_4_models >= 0.94` gate failed on `DINOv2-ViT-Small` (`0.9356` vs. `0.9565–0.9606` for the three CNNs), separating `computational_integrity_passed: true` from `original_protocol_kill_gates_passed: false`.
- **Complete `2³` Factorial Mitigation Ablation + Clean Control (`results/raw_scores_v1_1/`):** Explicitly isolates linear-light straylight inversion (`I`), unsharp masking (`U`), and conditional blue-channel gain (`B`, activated on `1,696/1,744` images) across all 8 factorial arms (`000`–`111`) plus `clean_unsharp_control` and intermediate composite severity (`elderly_mid_combo`) — `118,592` total deterministic float32 inferences across all 17 score archives packaged directly in `results/`.
- **Zero-Leakage Bilateral Patient-Level (`N = 870`), Krause DME Standard Referable DR (`ICDR ≥ 2` or `DME = 1`), and Deduplicated (`N = 1,740`) Sensitivity Analyses:** Confirms all four models fall below `85.0%` bilateral patient-level sensitivity on mild elderly optics (`73.5%–78.6%`), and shows adding adjudicated DME (`151` DME-positive images; `8` DME-only with `ICDR < 2`, giving `465/1,744` all images, `463/1,740` unique images, and `312/870` patients) shifts bilateral sensitivity by `-0.2` to `+1.2 pp` and matched exam-grouped image-level sensitivity by `-0.7` to `+1.4 pp` without altering any qualitative finding.
- **Alternative Open Quality Gates & Hardened CP-SAT Verification:** Requires strict `OPTIMAL`/`INFEASIBLE` solver status 100% cross-verified by independent exhaustive prefix enumeration; shows contrast-only ranking permits `EfficientNet-B0` feasibility at `35.8%` capacity, explicitly qualifying impossibility to monotone-`RIQS` ranking.
- **Replayable Formal Verification Artifacts:** Includes full `lean/` library (14 theorems, Lean 4.33.1, standard axioms only) and sanitized `formalgen_replay/` proof sources (29 theorems, 55 declarations, commit `84c9d2a5`).

## Dataset Credit, AI Disclosure & Epistemic Boundaries
- **Messidor-2 Acknowledgment:** Kindly provided by the Messidor program partners (LaTIM laboratory / ADCIS; https://www.adcis.net/en/third-party/messidor/), accessed via `sngsfydy/Messidor2` (`rev 9eb332df`). Zero PHI.
- **Dual AI Assistance Disclosure:** Multi-model AI assistants (Google Gemini, OpenAI Codex, Anthropic Claude) assisted software engineering, independent statistical/code auditing, and manuscript editing under complete human author oversight. No generative AI was used to synthesize, inpaint, or modify any clinical fundus image.
- **Scope Boundary:** Forward optical perturbations are synthetic relative linear-RGB proxies rather than paired clinical photography; a staged 100-image blinded clinician gradability packet remains ungraded offline.

## Locked v1.1.0 Digests & One-Command Verification
- **Preprint PDF (`paper/paper.pdf`) SHA-256:** `99e1f80adb9bb2e7c6fb6e1b5ebb39ee7e9e0b526be2274570ce380cbec91030`
- **Canonical v1.1.0 Results (`results/b3_v1_1_results.json`) SHA-256:** `9135f07e21f8dd9684425924d634ce74669b74046b0dffdfa9f50db904fa3f0a`
- **Historical v1.0.0 Results (`results/v1_0_0_b3_results.json`) SHA-256:** `523dff81bcb2a3a0f6399e22e54816b7db436ce9618b62bb7f97a840a38e3b8f`

```bash
bash verify_b3.sh
```
