#import "opto_paper.typ": opto_paper, R

#let D = json("paper_data.json")
#let HAS_FAC = D.at("factorial_available", default: false)

#show: opto_paper.with(
  title: [Quality-Passing Sensitivity Loss in Diabetic Retinopathy AI Under Simulated Anterior-Segment Optical Degradation and Capacity-Constrained Clinical Triage],
  header_title: [Simulated Anterior-Segment Optics & Retinal AI Triage (v1.1.0)],
  subtitle: [Preprint v1.1.0 (not yet peer reviewed) — External Image-Level (N = 1,744) & Bilateral Patient-Level (N = 870) Messidor-2 Audit, 2#super[3] Factorial Mitigation Ablation, and Exact Monotone-RIQS Triage Optimization],
  authors: ("Christopher Hamilton, O.D. (ORCID: 0009-0007-5367-8615)",),
  affiliations: ("Hamilton Eye Inc, Brandon & Plant City, FL, USA", "christopherhamiltonresearch@gmail.com"),
  date: "December 14, 2026 · Zenodo v1.1.0 DOI: https://doi.org/" + R(D, "zenodo_v1_1_doi") + " (Concept DOI: 10.5281/zenodo.25076752)",
  abstract: [
    *Background:* Autonomous diabetic retinopathy (DR) screening artificial intelligence (AI) systems rely on automated image quality gates to reject ungradable photographs. Sub-catastrophic anterior-segment optical changes in older adults—tear-film irregularity, cataract straylight, and small-pupil defocus—may preserve major vessels while eroding microaneurysm contrast.

    *Methods:* Four open-weight DR models (`ResNet-50`, `ConvNeXt-Small`, `EfficientNet-B0`, `DINOv2-ViT-Small`) were evaluated on #R(D, "n_total") `Messidor-2` images (#R(D, "n_ref") ICDR ≥ 2; #R(D, "n_std_ref") including adjudicated macular edema) and #R(D, "n_unique_exams") unique bilateral patient exams (#R(D, "n_exam_icdr2") ICDR ≥ 2) using relative linear-RGB (`IEC 61966-2-1`) optical simulations, an open sharpness-contrast gate (`RIQS`, `95.0%` clean pass), exact monotone-`RIQS` triage optimization (`OR-Tools CP-SAT` cross-verified by exhaustive prefix enumeration), and a 2#super[3] factorial mitigation ablation (straylight inversion `I`, unsharp masking `U`, conditional blue-channel gain `B`) plus clean-image control.

    *Results:* Clean external AUROC was #R(D, "vit_small_dinov2_clean_auc")–#R(D, "convnext_small_clean_auc") (`DINOv2` #R(D, "vit_small_dinov2_clean_auc") fell below the original prespecified `0.94` criterion, disclosed), with sensitivity #R(D, "vit_small_dinov2_clean_sens")%–#R(D, "efficientnet_b0_clean_sens")%. Across simulated perturbations, #R(D, "riqs_elderly_mild_combo_pass")%–#R(D, "riqs_cataract_mod_s30_pass")% passed `RIQS` (`12.9%` moderate elderly), full-cohort paired sensitivity fell `7.0–37.2` percentage points (paired common-subset `RIQS`-passing drop up to `40.4` pp; condition-specific `40.0` pp, $n = 57$), and bilateral patient-level sensitivity fell below `85.0%` in all four models under mild elderly optics (`73.5%–78.6%`). Mean referable-DR scores shifted downward in `20/20` unmitigated cells; #R(D, "mild_full_icdr2_rng") of mild-elderly full-cohort flips were moderate NPDR (`ICDR 2`). Monotone-`RIQS` triage was infeasible for `85.0%` sensitivity at `5%–20%` caps under blur/vignetting and elderly composites. #if HAS_FAC [Factorial ablation isolated inversion (#R(D, "ctr_I_alone_100_vs_000_sens_rng") pp), unsharp masking (#R(D, "ctr_U_alone_010_vs_000_sens_rng") pp), and blue gain alone (#R(D, "ctr_B_alone_001_vs_000_sens_rng") pp; conditional on `I+U`: #R(D, "ctr_B_given_IU_111_vs_110_sens_rng") pp); expanding acceptance (`12.9% → 80.2%`) cut total misses `31%–54%` while raising accepted false negatives from `15–27` to `64–74`.] else [Bundled mitigation expanded acceptance (`12.9% → 80.2%`) and cut total misses `31%–54%` while raising accepted false negatives from `15–27` to `64–74`.]

    *Conclusions:* Simulated anterior-segment optical degradation causes quality-passing sensitivity loss across DR architectures at image and patient levels; quality-pass rates alone do not reflect safety, warranting optics-aware gating and prospective clinical validation.
  ],
  keywords: (
    "Diabetic retinopathy",
    "Retinal AI safety",
    "Anterior-segment optics",
    "Intraocular straylight",
    "Tear-film breakup",
    "Clinical triage",
    "Image quality assessment",
  ),
  epistemic_note: [
    Preprint v1.1.0 — not yet peer reviewed. Anterior-segment perturbations are parameterized relative linear-RGB forward simulations on real `Messidor-2` fundus photographs (kindly provided by the Messidor program partners, LaTIM laboratory / ADCIS, https://www.adcis.net/en/third-party/messidor/) rather than prospective paired patient photography. Automated `RIQS` and its subcomponents do not replace learned quality networks or masked clinician grading; a staged 100-image blinded clinician gradability packet remains ungraded offline. Lean 4.33.1 (`14` theorems) and unmodified upstream FormalGen (`29` theorems) check idealized contrast and mixture inequalities under standard axioms only—not neural weights, Python pipelines, or clinical efficacy. Original v1.0.0 criterion `clean AUROC >= 0.94` across all four models failed on `DINOv2-ViT-Small` (`0.9356`) and is disclosed transparently (`DEV-01`).
  ],
  coi_note: [
    *Patent & Competing Interests:* Christopher Hamilton, O.D. is a practicing optometrist, owner of Hamilton Eye Inc (Brandon & Plant City, FL), and sole named inventor on *U.S. Provisional Patent Application No. 64/217,178* (filed December 10, 2026) covering optics-aware retinal AI quality gating, coupled linear-light compensation and threshold calibration, and capacity-constrained clinical triage. *License:* Source-available strictly under the Academic & Non-Commercial Research License (free for peer review and non-commercial academic reproduction; *no commercial use and no patent license granted*; commercial inquiries: `christopherhamiltonresearch@gmail.com`). *Dual AI Assistance Disclosure:* Multi-model AI assistants (Google Gemini, OpenAI Codex, Anthropic Claude) assisted software engineering, independent statistical/code auditing, and manuscript editing under full human author oversight; no generative AI was used to synthesize, inpaint, or modify clinical fundus photographs. No external funding; zero PHI.
  ],
)

= Introduction

Autonomous artificial intelligence (AI) systems for diabetic retinopathy (DR) screening have entered primary care following US Food and Drug Administration (FDA) De Novo authorization of `IDx-DR` (`DEN180001`, April 2018) @abramoff2018 and subsequent 510(k) clearances of `EyeArt` (`K200667`, August 2020) @ipp2021 and `AEYE-DS` (`K221183`, November 2022), benchmarked against pivotal-trial patient-level superiority endpoints of `85.0%` sensitivity and `82.5%` specificity. Although deep learning systems and retinal foundation architectures achieve strong retrospective discrimination on curated datasets @gulshan2016 @ting2017 @zhou2023, real-world multicenter validation and clinic deployment studies have revealed substantial accuracy variability and elevated ungradable-image rates when older patients with diabetes are photographed without pharmacologic dilation @lee2021 @beede2020 @scanlon2005.

Autonomous screening workflows depend on automated retinal image quality assessment (RIQA) gates @fu2019 to reject degraded photographs and route them to human overread or dilated examination. In older primary-care populations, however, three common anterior-segment optical degradations routinely occur before photographs appear grossly ungradable:
+ *Pre-breakup tear-film irregularity:* Evaporative tear-film thinning between blinks induces directional air–tear optical path differences $"OPD" = (n_"tear" - 1) Delta h$ ($n_"tear" approx 1.337$) and rapid high-spatial-frequency contrast loss @montesmico2007 @montesmico2010 @liu2010 @ridder2009.
+ *Age-related cataract intraocular straylight:* Nuclear and cortical lens opacities scatter retinal light into a wide-angle veiling halo while attenuating short wavelengths @vandenberg2007 @cie1999.
+ *Senile miosis and mild refractive defocus:* Non-mydriatic elderly pupils (`2.5–3.5 mm`) combine peripheral retinal vignetting with mild defocus @scanlon2005.

Because major vascular arcades and the optic disc occupy low-to-mid spatial frequencies whereas microaneurysms and small dot hemorrhages (`15–50` #sym.mu;m) occupy high spatial frequencies near native contrast thresholds, sub-catastrophic anterior-segment optics can create a quality-passing *Silent Zone*: photographs pass automated quality gating while losing the subtle lesion contrast needed for positive DR detection. We test this hypothesis across all #R(D, "n_total") external `Messidor-2` eye images and #R(D, "n_unique_exams") unique bilateral patient exams using four open-weight DR architectures, parameterized linear-RGB forward simulations, exact capacity-constrained triage optimization, and a complete 2#super[3] factorial mitigation ablation.

= Methods

== Study Design, Protocol Governance, and External Cohort

This computational diagnostic stress-test followed a post-pilot locked protocol (updated after 100–200 image exploratory checkpoint probes on `Messidor-2` and frozen prior to full-cohort inference; SHA-256 prefix #raw(R(D, "protocol_sha16"))) together with a dated post-hoc exploratory amendment (`protocol_amendment_v1_1.json`, SHA-256 prefix #raw(R(D, "amendment_sha16")), drafted prior to v1.1.0 inference with one parquet hash transcription typo corrected after the initial 111 parity check and early EfficientNet checkpoint prior to full-suite execution; TRIPOD+AI reporting checklist @collins2024 in the Supplementary Appendix). One prespecified v1.0.0 acceptance gate—clean external AUROC `≥ 0.94` across all four architectures—failed on `DINOv2-ViT-Small` (`0.936` vs. `0.957–0.961` for the three CNNs; v1.0.0 code erroneously substituted `0.90`). Rather than retroactively relaxing the gate, we preserve historical v1.0.0 artifacts unchanged, record `original_protocol_kill_gates_passed = false` separately from `computational_integrity_passed = true` (`DEV-01`), retain `DINOv2-ViT-Small` with full disclosure, and classify the `40%` overread capacity cap (`DEV-02`), 2#super[3] factorial ablation (`DEV-03`), intermediate composite severity point, bilateral patient-level evaluation, and alternative quality-gate analyses as exploratory.

We evaluated all #R(D, "n_total") clinical fundus photographs from the public `Messidor-2` release (`sngsfydy/Messidor2`, Hugging Face revision `9eb332df`; kindly provided by the Messidor program partners, LaTIM laboratory / ADCIS, https://www.adcis.net/en/third-party/messidor/) @decenciere2014 @abramoff2013 @krause2018, comprising #R(D, "n_ref") (#R(D, "pct_ref")%) referable DR (`ICDR ≥ 2`) and #R(D, "n_vtdr") (#R(D, "pct_vtdr")%) severe-or-worse DR (`ICDR ≥ 3`). Exact cross-linkage to the official bilateral exam table and Krause et al. adjudicated macular edema labels @krause2018 (`1,744/1,744` exact DR-grade agreement; all `1,744` adjudicated gradable; `151` DME-positive) identified #R(D, "n_total_exams") bilateral exams containing `2` exact pixel-duplicate bilateral exam pairs (`4` duplicate images), yielding #R(D, "n_unique_images") unique images and #R(D, "n_unique_exams") unique bilateral patients (#R(D, "n_exam_icdr2") [`35.5%`] `ICDR ≥ 2`; #R(D, "n_exam_std") [`35.9%`] standard referable DR [`ICDR ≥ 2` or DME, adding #R(D, "n_dme_only") DME-only eyes with `ICDR < 2`: #R(D, "n_std_ref")/#R(D, "n_total") all images, `463/1,740` unique images]). Because the original image-level 5-fold splits divided `701` fellow-eye pairs across folds, the exploratory bilateral patient-level analysis provides a zero-leakage grouped benchmark.

== Architectures, Forward Optical Cascade, and 2#super[3] Factorial Mitigation

We audited four MIT-licensed `FundusDRGrading` continuous regression models (`ResNet-50`, `ConvNeXt-Small`, `EfficientNet-B0` at `512 × 512`; `DINOv2-ViT-Small` at `518 × 518`) trained on `APTOS`, `EyePACS`, `IDRiD`, and `DDR` (stated fine-tuning sets exclude `Messidor-2`; `DINOv2` self-supervised pretraining cannot be audited for indirect image exposure) in deterministic `float32` PyTorch #R(D, "torch_ver") / `timm` #R(D, "timm_ver") @playout2024. Tightly cropped circular fundus images ($approx 45°$ FOV; `~26` #sym.mu;m/pixel) were decoded to relative linear RGB (`IEC 61966-2-1`) @iec1999 and perturbed strictly inside the detected retinal FOV mask $M = bb(1)[max(R,G,B) > 10]$ using mask-normalized Gaussian convolutions:
+ *Simulated tear-film streak blur:* Anisotropic Gaussian ($sigma_x = 2.6$ px, $sigma_y = 0.5$ px) motivated by pre-breakup directional tear roughness @montesmico2007.
+ *Simulated moderate cataract veiling (`cataract_mod_s30`):* Affine linear-RGB mixing ($s = 0.30$) with a wide-angle halo ($sigma = 0.10 times "FOV"$) plus short-wavelength nuclear attenuation (blue gain `0.76`, green gain `0.90`).
+ *Simulated blur plus vignetting (`miosis_defocus_1d`):* Isotropic blur ($sigma = 1.8$ px) plus radial peripheral vignetting (`0.55` edge gain).
+ *Elderly composites (severity sweep):* `elderly_mild_combo` ($sigma_"tear" = (1.4, 0.4)$, $sigma_"def" = 1.0$, $s = 0.15$, blue `0.88`, green `0.96`, vignette `0.70`), exploratory midpoint `elderly_mid_combo` ($sigma_"tear" = (1.9, 0.45)$, $sigma_"def" = 1.2$, $s = 0.215$, blue `0.83`, green `0.94`, vignette `0.64`), and `elderly_mod_combo` ($sigma_"tear" = (2.4, 0.5)$, $sigma_"def" = 1.4$, $s = 0.28$, blue `0.78`, green `0.92`, vignette `0.58`).

Starting from `elderly_mod_combo`, simulated tear-blur removal set $sigma_"tear" = 0$. Because the initial bundled compensation executed three sequential linear-light operations—approximate straylight inversion (`I`: $(L - s_"est" L_"bg")/max(1 - s_"est", 0.50)$, $s_"est" = 0.25$, halo $sigma = 51.2$ px), unsharp masking (`U`: $alpha = 0.45$, $sigma = 1.6$ px), and conditional blue-channel white-balance scaling (`B`: scaling blue by $min(1.35, 0.30 / (b_m / g_m))$ when $|M| > 500$ and $b_m / g_m < 0.30$, which activated on `1,696/1,744` [`97.25%`] images and reached the `1.35×` cap on `1,529` [`87.67%`])—we executed a complete 2#super[3] factorial ablation (`000` matched mask/uint8 control through `111` parity-verified full bundle) plus a `clean_unsharp_control` arm.

== Quality Gate, Statistical Analysis, and Exact CP-SAT Triage

In the primary image-level protocol (`N = 1,744`), clean operating thresholds (maximizing training-fold sensitivity subject to training specificity `≥ 85.0%`) and our open Retinal Image Quality Score (`RIQS`, 5th percentile of clean training folds, mean $tau_Q =$ #R(D, "tau_q")) were fit via stratified 5-fold cross-validation (`seed = 20261210`) and applied unchanged out-of-fold. Inside the 10-pixel eroded FOV mask $M_10$ (green channel $g = G/255$), `RIQS` combines 90th-percentile Sobel gradient magnitude $S = "p90"(|nabla g|_(M_10))$, percentile Michelson-like contrast $C = ("p95" - "p05") / max("p95" + "p05", 10^(-4))$, and exposure balance $E = "clip"(1 - |"p50" - 0.38|/0.38, 0, 1)$ as:
$ "RIQS" = 0.45 dot min(S / 0.12, 1.5) + 0.40 dot min(C / 0.45, 1.5) + 0.15 dot E. $
Sensitivity analyses evaluated: (1) zero-leakage bilateral patient-level 5-fold CV (`N = 870` unique patients; both eyes required to pass `RIQS`; either-eye positive), (2) deduplicated unique images (`N = 1,740`), (3) exam-grouped standard referable DR (`ICDR ≥ 2` or DME), and (4) alternative open gates (`RIQS` p1, p2.5, p5, p10; sharpness-only p5; contrast-only p5). Out-of-fold degraded threshold recalibration (training specificity `≥ 85.0%`) separated operating-point drift from threshold-resistant loss. Proportions carry nominal 95% Wilson intervals; paired differences on common image sets use Newcombe Method 10 95% intervals @newcombe1998 alongside 2,000-draw bilateral patient-cluster bootstrap intervals (`870` exams) and exact two-sided McNemar tests.

For clinical triage, OR-Tools CP-SAT (#R(D, "ortools_ver"), requiring strict `OPTIMAL` or `INFEASIBLE` status and 100% cross-verified by independent exhaustive distinct-score prefix enumeration) tested whether any monotone quality-score abstention cutoff respecting all-image overread cap $C in {5%, 10%, 15%, 20%, 30% ["prespecified"], 40% ["exploratory"]}$ could jointly satisfy $100 "TP" >= 85 times 457$ (`≥ 85.0%` sensitivity) and $1000 "TN" >= 825 times 1287$ (`≥ 82.5%` specificity) assuming `100%` specialist overread accuracy. Idealized contrast and mixture-tipping inequalities were independently checked in Lean 4.33.1 (`SilentZoneRetinalAI`, #R(D, "lean_theorems") theorems, standard axioms only) @demoura2021 and unmodified upstream FormalGen (#R(D, "fg_theorems") theorems, commit #raw(R(D, "fg_commit"))) @marom2026 (Appendix A).

= Results

== Clean Performance and Quality-Passing Sensitivity Loss

On clean `Messidor-2` images (`N = 1,744`), clean AUROC was #R(D, "resnet50_clean_auc") (`ResNet-50`), #R(D, "convnext_small_clean_auc") (`ConvNeXt-Small`), #R(D, "efficientnet_b0_clean_auc") (`EfficientNet-B0`), and #R(D, "vit_small_dinov2_clean_auc") (`DINOv2-ViT-Small`), with full-cohort sensitivity #R(D, "vit_small_dinov2_clean_sens")%–#R(D, "efficientnet_b0_clean_sens")% and specificity #R(D, "efficientnet_b0_clean_spec")%–#R(D, "vit_small_dinov2_clean_spec")% (@table_main; `95.0%` `RIQS` pass, $n = 435$ passing positives; all-four-model clean baseline misses: #R(D, "clean_all4_fn_k")/#R(D, "clean_all4_fn_n") [#R(D, "clean_all4_fn_pct")%]).

#figure(
  image("figures/fig1_optical_cascade_gallery.png", width: 96%),
  caption: [Illustrative outcome-selected `Messidor-2` moderate NPDR photograph (`ICDR` grade 2) across simulated linear-RGB anterior-segment optics with `~1.8×` central retinal enlargement insets (yellow boxes; `100 × 100` px crop from `512 × 512` px displayed at `35%` panel width). Under tear streaks, blur/vignetting, and moderate elderly optics, the image passes `RIQS` (`0.67–0.87` vs. mean cutoff #R(D, "tau_q")) while `3/4` to `4/4` models flip to false negative.],
) <fig_gallery>

Across isolated tear streaks (#R(D, "riqs_tear_prebreakup_p11_pass")% pass), moderate cataract veiling (#R(D, "riqs_cataract_mod_s30_pass")% pass), blur/vignetting (#R(D, "riqs_miosis_defocus_1d_pass")% pass), and mild elderly optics (#R(D, "riqs_elderly_mild_combo_pass")% pass), most degraded photographs passed `RIQS` while sensitivity fell sharply across all four architectures (@table_main, @fig_collapse). Full-cohort paired sensitivity fell `9.6–18.8` pp under tear streaks (`ResNet-50` #R(D, "resnet50_tear_prebreakup_p11_pdiff_full") pp, Newcombe CI #R(D, "resnet50_tear_prebreakup_p11_pdiff_full_ci"), cluster bootstrap #R(D, "cboot_resnet50_tear_prebreakup_p11_ci")), `7.0–9.8` pp under cataract veiling, `9.8–21.9` pp under blur/vignetting, `11.2–18.2` pp under mild elderly optics, and `22.8–37.2` pp under moderate elderly optics (all `20/20` unmitigated exact McNemar $P < 0.001$). Strictly among `RIQS`-passing positives, sensitivity dropped below `85.0%` in `3/4` models under tear streaks and mild elderly optics and `4/4` models under blur/vignetting and moderate elderly optics (condition-specific drop up to #R(D, "worst_sz_drop") pp on `ConvNeXt-Small` moderate elderly: #R(D, "convnext_small_elderly_mod_combo_gsens")% [CI #R(D, "convnext_small_elderly_mod_combo_gsens_ci"), $n = 57$] vs. #R(D, "convnext_small_clean_gsens")% clean [$n = 435$]; on the identical `57` passing positives, paired sensitivity fell #R(D, "convnext_small_elderly_mod_combo_pdiff_gpos") pp [CI #R(D, "convnext_small_elderly_mod_combo_pdiff_gpos_ci")], conditional flip rate #R(D, "convnext_small_elderly_mod_combo_flip_k")/#R(D, "convnext_small_elderly_mod_combo_flip_n") [#R(D, "convnext_small_elderly_mod_combo_flip_pct")%]). Across the composite severity sweep (@fig_collapse Panel B), full-cohort sensitivity declined monotonically from clean through moderate optics. Strikingly, #R(D, "mild_full_icdr2_rng") of full-cohort mild-elderly flips (#R(D, "mild_pass_icdr2_rng") of `RIQS`-passing flips) occurred in moderate NPDR (`ICDR 2`) with lower clean score margins (median `0.50–1.00` vs. `1.36–1.63`), while severe-or-worse DR (`ICDR ≥ 3`, $n = 110$) retained #R(D, "mod_vtdr_sens_rng") sensitivity even under moderate elderly optics.

#figure(
  {
    set text(size: 7.0pt)
    table(
      columns: (1.02fr, 0.58fr, 1.25fr, 1.25fr, 1.25fr, 1.25fr),
      inset: 2.6pt,
      align: (left, right, right, right, right, right),
      stroke: (x: none, y: 0.4pt + luma(190)),
      table.header(
        [*Condition*], [*RIQS (n+)*], [*ResNet-50*#super[a]], [*ConvNeXt-S*#super[a]], [*EffNet-B0*#super[a]], [*DINOv2-ViT*#super[a]],
      ),
      [Clean Baseline], [#R(D, "riqs_clean_pass")% (#R(D, "riqs_clean_gpos_n"))],
        [#R(D, "resnet50_clean_gsens")% / #R(D, "resnet50_clean_sens")%\ [#R(D, "resnet50_clean_sci")] · Sp #R(D, "resnet50_clean_spec")% · #R(D, "resnet50_clean_auc")],
        [#R(D, "convnext_small_clean_gsens")% / #R(D, "convnext_small_clean_sens")%\ [#R(D, "convnext_small_clean_sci")] · Sp #R(D, "convnext_small_clean_spec")% · #R(D, "convnext_small_clean_auc")],
        [#R(D, "efficientnet_b0_clean_gsens")% / #R(D, "efficientnet_b0_clean_sens")%\ [#R(D, "efficientnet_b0_clean_sci")] · Sp #R(D, "efficientnet_b0_clean_spec")% · #R(D, "efficientnet_b0_clean_auc")],
        [#R(D, "vit_small_dinov2_clean_gsens")% / #R(D, "vit_small_dinov2_clean_sens")%\ [#R(D, "vit_small_dinov2_clean_sci")] · Sp #R(D, "vit_small_dinov2_clean_spec")% · #R(D, "vit_small_dinov2_clean_auc")],
      [Tear-Film Streak], [#R(D, "riqs_tear_prebreakup_p11_pass")% (#R(D, "riqs_tear_prebreakup_p11_gpos_n"))],
        [#R(D, "resnet50_tear_prebreakup_p11_gsens")% / #R(D, "resnet50_tear_prebreakup_p11_sens")%\ [#R(D, "resnet50_tear_prebreakup_p11_sci")] · Sp #R(D, "resnet50_tear_prebreakup_p11_spec")% · #R(D, "resnet50_tear_prebreakup_p11_auc")],
        [#R(D, "convnext_small_tear_prebreakup_p11_gsens")% / #R(D, "convnext_small_tear_prebreakup_p11_sens")%\ [#R(D, "convnext_small_tear_prebreakup_p11_sci")] · Sp #R(D, "convnext_small_tear_prebreakup_p11_spec")% · #R(D, "convnext_small_tear_prebreakup_p11_auc")],
        [#R(D, "efficientnet_b0_tear_prebreakup_p11_gsens")% / #R(D, "efficientnet_b0_tear_prebreakup_p11_sens")%\ [#R(D, "efficientnet_b0_tear_prebreakup_p11_sci")] · Sp #R(D, "efficientnet_b0_tear_prebreakup_p11_spec")% · #R(D, "efficientnet_b0_tear_prebreakup_p11_auc")],
        [#R(D, "vit_small_dinov2_tear_prebreakup_p11_gsens")% / #R(D, "vit_small_dinov2_tear_prebreakup_p11_sens")%\ [#R(D, "vit_small_dinov2_tear_prebreakup_p11_sci")] · Sp #R(D, "vit_small_dinov2_tear_prebreakup_p11_spec")% · #R(D, "vit_small_dinov2_tear_prebreakup_p11_auc")],
      [Cataract $s = 0.30$], [#R(D, "riqs_cataract_mod_s30_pass")% (#R(D, "riqs_cataract_mod_s30_gpos_n"))],
        [#R(D, "resnet50_cataract_mod_s30_gsens")% / #R(D, "resnet50_cataract_mod_s30_sens")%\ [#R(D, "resnet50_cataract_mod_s30_sci")] · Sp #R(D, "resnet50_cataract_mod_s30_spec")% · #R(D, "resnet50_cataract_mod_s30_auc")],
        [#R(D, "convnext_small_cataract_mod_s30_gsens")% / #R(D, "convnext_small_cataract_mod_s30_sens")%\ [#R(D, "convnext_small_cataract_mod_s30_sci")] · Sp #R(D, "convnext_small_cataract_mod_s30_spec")% · #R(D, "convnext_small_cataract_mod_s30_auc")],
        [#R(D, "efficientnet_b0_cataract_mod_s30_gsens")% / #R(D, "efficientnet_b0_cataract_mod_s30_sens")%\ [#R(D, "efficientnet_b0_cataract_mod_s30_sci")] · Sp #R(D, "efficientnet_b0_cataract_mod_s30_spec")% · #R(D, "efficientnet_b0_cataract_mod_s30_auc")],
        [#R(D, "vit_small_dinov2_cataract_mod_s30_gsens")% / #R(D, "vit_small_dinov2_cataract_mod_s30_sens")%\ [#R(D, "vit_small_dinov2_cataract_mod_s30_sci")] · Sp #R(D, "vit_small_dinov2_cataract_mod_s30_spec")% · #R(D, "vit_small_dinov2_cataract_mod_s30_auc")],
      [Blur + Vignetting], [#R(D, "riqs_miosis_defocus_1d_pass")% (#R(D, "riqs_miosis_defocus_1d_gpos_n"))],
        [#R(D, "resnet50_miosis_defocus_1d_gsens")% / #R(D, "resnet50_miosis_defocus_1d_sens")%\ [#R(D, "resnet50_miosis_defocus_1d_sci")] · Sp #R(D, "resnet50_miosis_defocus_1d_spec")% · #R(D, "resnet50_miosis_defocus_1d_auc")],
        [#R(D, "convnext_small_miosis_defocus_1d_gsens")% / #R(D, "convnext_small_miosis_defocus_1d_sens")%\ [#R(D, "convnext_small_miosis_defocus_1d_sci")] · Sp #R(D, "convnext_small_miosis_defocus_1d_spec")% · #R(D, "convnext_small_miosis_defocus_1d_auc")],
        [#R(D, "efficientnet_b0_miosis_defocus_1d_gsens")% / #R(D, "efficientnet_b0_miosis_defocus_1d_sens")%\ [#R(D, "efficientnet_b0_miosis_defocus_1d_sci")] · Sp #R(D, "efficientnet_b0_miosis_defocus_1d_spec")% · #R(D, "efficientnet_b0_miosis_defocus_1d_auc")],
        [#R(D, "vit_small_dinov2_miosis_defocus_1d_gsens")% / #R(D, "vit_small_dinov2_miosis_defocus_1d_sens")%\ [#R(D, "vit_small_dinov2_miosis_defocus_1d_sci")] · Sp #R(D, "vit_small_dinov2_miosis_defocus_1d_spec")% · #R(D, "vit_small_dinov2_miosis_defocus_1d_auc")],
      [Elderly Mild], [#R(D, "riqs_elderly_mild_combo_pass")% (#R(D, "riqs_elderly_mild_combo_gpos_n"))],
        [#R(D, "resnet50_elderly_mild_combo_gsens")% / #R(D, "resnet50_elderly_mild_combo_sens")%\ [#R(D, "resnet50_elderly_mild_combo_sci")] · Sp #R(D, "resnet50_elderly_mild_combo_spec")% · #R(D, "resnet50_elderly_mild_combo_auc")],
        [#R(D, "convnext_small_elderly_mild_combo_gsens")% / #R(D, "convnext_small_elderly_mild_combo_sens")%\ [#R(D, "convnext_small_elderly_mild_combo_sci")] · Sp #R(D, "convnext_small_elderly_mild_combo_spec")% · #R(D, "convnext_small_elderly_mild_combo_auc")],
        [#R(D, "efficientnet_b0_elderly_mild_combo_gsens")% / #R(D, "efficientnet_b0_elderly_mild_combo_sens")%\ [#R(D, "efficientnet_b0_elderly_mild_combo_sci")] · Sp #R(D, "efficientnet_b0_elderly_mild_combo_spec")% · #R(D, "efficientnet_b0_elderly_mild_combo_auc")],
        [#R(D, "vit_small_dinov2_elderly_mild_combo_gsens")% / #R(D, "vit_small_dinov2_elderly_mild_combo_sens")%\ [#R(D, "vit_small_dinov2_elderly_mild_combo_sci")] · Sp #R(D, "vit_small_dinov2_elderly_mild_combo_spec")% · #R(D, "vit_small_dinov2_elderly_mild_combo_auc")],
      [Elderly Moderate], [#R(D, "riqs_elderly_mod_combo_pass")% (#R(D, "riqs_elderly_mod_combo_gpos_n"))],
        [#R(D, "resnet50_elderly_mod_combo_gsens")% / #R(D, "resnet50_elderly_mod_combo_sens")%\ [#R(D, "resnet50_elderly_mod_combo_sci")] · Sp #R(D, "resnet50_elderly_mod_combo_spec")% · #R(D, "resnet50_elderly_mod_combo_auc")],
        [#R(D, "convnext_small_elderly_mod_combo_gsens")% / #R(D, "convnext_small_elderly_mod_combo_sens")%\ [#R(D, "convnext_small_elderly_mod_combo_sci")] · Sp #R(D, "convnext_small_elderly_mod_combo_spec")% · #R(D, "convnext_small_elderly_mod_combo_auc")],
        [#R(D, "efficientnet_b0_elderly_mod_combo_gsens")% / #R(D, "efficientnet_b0_elderly_mod_combo_sens")%\ [#R(D, "efficientnet_b0_elderly_mod_combo_sci")] · Sp #R(D, "efficientnet_b0_elderly_mod_combo_spec")% · #R(D, "efficientnet_b0_elderly_mod_combo_auc")],
        [#R(D, "vit_small_dinov2_elderly_mod_combo_gsens")% / #R(D, "vit_small_dinov2_elderly_mod_combo_sens")%\ [#R(D, "vit_small_dinov2_elderly_mod_combo_sci")] · Sp #R(D, "vit_small_dinov2_elderly_mod_combo_spec")% · #R(D, "vit_small_dinov2_elderly_mod_combo_auc")],
      [*Tear-Blur Removal*], [#R(D, "riqs_mitigation_tears_only_pass")% (#R(D, "riqs_mitigation_tears_only_gpos_n"))],
        [#R(D, "resnet50_mitigation_tears_only_gsens")% / #R(D, "resnet50_mitigation_tears_only_sens")%\ [#R(D, "resnet50_mitigation_tears_only_sci")] · Sp #R(D, "resnet50_mitigation_tears_only_spec")% · #R(D, "resnet50_mitigation_tears_only_auc")],
        [#R(D, "convnext_small_mitigation_tears_only_gsens")% / #R(D, "convnext_small_mitigation_tears_only_sens")%\ [#R(D, "convnext_small_mitigation_tears_only_sci")] · Sp #R(D, "convnext_small_mitigation_tears_only_spec")% · #R(D, "convnext_small_mitigation_tears_only_auc")],
        [#R(D, "efficientnet_b0_mitigation_tears_only_gsens")% / #R(D, "efficientnet_b0_mitigation_tears_only_sens")%\ [#R(D, "efficientnet_b0_mitigation_tears_only_sci")] · Sp #R(D, "efficientnet_b0_mitigation_tears_only_spec")% · #R(D, "efficientnet_b0_mitigation_tears_only_auc")],
        [#R(D, "vit_small_dinov2_mitigation_tears_only_gsens")% / #R(D, "vit_small_dinov2_mitigation_tears_only_sens")%\ [#R(D, "vit_small_dinov2_mitigation_tears_only_sci")] · Sp #R(D, "vit_small_dinov2_mitigation_tears_only_spec")% · #R(D, "vit_small_dinov2_mitigation_tears_only_auc")],
      [*TearRem + I+U+B*#super[b]], [#R(D, "riqs_mitigation_tears_plus_linear_comp_pass")% (#R(D, "riqs_mitigation_tears_plus_linear_comp_gpos_n"))],
        [#R(D, "resnet50_mitigation_tears_plus_linear_comp_gsens")% / #R(D, "resnet50_mitigation_tears_plus_linear_comp_sens")%\ [#R(D, "resnet50_mitigation_tears_plus_linear_comp_sci")] · Sp #R(D, "resnet50_mitigation_tears_plus_linear_comp_spec")% · #R(D, "resnet50_mitigation_tears_plus_linear_comp_auc")],
        [#R(D, "convnext_small_mitigation_tears_plus_linear_comp_gsens")% / #R(D, "convnext_small_mitigation_tears_plus_linear_comp_sens")%\ [#R(D, "convnext_small_mitigation_tears_plus_linear_comp_sci")] · Sp #R(D, "convnext_small_mitigation_tears_plus_linear_comp_spec")% · #R(D, "convnext_small_mitigation_tears_plus_linear_comp_auc")],
        [#R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_gsens")% / #R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_sens")%\ [#R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_sci")] · Sp #R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_spec")% · #R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_auc")],
        [#R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_gsens")% / #R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_sens")%\ [#R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_sci")] · Sp #R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_spec")% · #R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_auc")],
    )
  },
  caption: [Primary image-level evaluation across all #R(D, "n_total") `Messidor-2` eye images (#R(D, "n_ref") referable DR, `ICDR ≥ 2`). #super[a]Top line: `RIQS-passing Sens / Full-cohort Sens`; bottom line: `[Full-cohort 95% Wilson CI, %] · Sp (Full-cohort Spec) · Full-cohort AUROC`. #super[b]Full 3-step bundle (`I`: straylight inversion, `U`: unsharp masking, `B`: conditional blue gain)#if HAS_FAC [; complete 2#super[3] factorial ablation in @table_factorial].],
) <table_main>

#figure(
  image("figures/fig2_silent_zone_collapse.png", width: 96%),
  caption: [(A) Referable-DR sensitivity strictly among `RIQS`-passing images across four architectures (`N = `#R(D, "n_total") images; nominal 95% Wilson intervals; exact passing-positive denominator $n$ printed under each condition). (B) Composite elderly optical severity sweep comparing image-level (`N = 1,744`) against zero-leakage bilateral patient-level (`N = 870`, either-eye positive) full-cohort sensitivity.],
) <fig_collapse>

== Patient-Level, Macular Edema, Deduplication, and Alternative-Gate Robustness

Results replicated across all sensitivity analyses (@table_sens). At the zero-leakage bilateral patient level (`N = 870` unique patients, both-eye `RIQS` gate, either-eye positive), clean sensitivity was #R(D, "ex_vit_small_dinov2_clean_sens")%–#R(D, "ex_resnet50_clean_sens")%, but under `elderly_mild_combo` (#R(D, "ex_riqs_elderly_mild_combo_pass")% both-eye pass, $n =$ #R(D, "ex_riqs_elderly_mild_combo_gpos_n") positive patients) *all four models* fell below `85.0%` in both full-cohort (#R(D, "ex_convnext_small_elderly_mild_combo_sens")%–#R(D, "ex_efficientnet_b0_elderly_mild_combo_sens")%) and both-eye passing sensitivity (#R(D, "ex_resnet50_elderly_mild_combo_gsens")%–#R(D, "ex_vit_small_dinov2_elderly_mild_combo_gsens")%). Including Krause et al. adjudicated DME (`ICDR ≥ 2` or DME, `n = 465/1,744` all images, `463/1,740` unique images, `312/870` patients) shifted bilateral sensitivity by #R(D, "dme_bilat_delta_rng") pp (exam-grouped image-level #R(D, "dme_img_delta_rng") pp) without altering qualitative findings, and removing the 4 exact duplicate images (`N = 1,740`, refitted or original folds) preserved all primary conclusions. Across alternative open quality gates on `elderly_mod_combo`, sharpness-only p5 rejected `99.9%` of images (#R(D, "alt_sharpness_p5_mod_n")/1,744 passing), whereas contrast-only p5 accepted #R(D, "alt_contrast_p5_mod_n")/1,744 images (`95.5%`) at #R(D, "alt_contrast_p5_conv_gsens")% `ConvNeXt-Small` passing sensitivity; varying `RIQS` from p1 (#R(D, "alt_riqs_p1_mod_n") passing) to p10 (#R(D, "alt_riqs_p10_mod_n") passing) left `ConvNeXt-Small` passing sensitivity at `52.6%–59.0%`.

#figure(
  {
    set text(size: 7.4pt)
    table(
      columns: (1.85fr, 1.05fr, 1.05fr, 1.05fr, 1.05fr),
      inset: 2.5pt,
      align: (left, right, right, right, right),
      stroke: (x: none, y: 0.4pt + luma(190)),
      table.header([*Sensitivity Analysis (Condition)*], [*ResNet-50*], [*ConvNeXt-S*], [*EffNet-B0*], [*DINOv2-ViT*]),
      [Bilateral `N=870` — Clean (pass #R(D, "ex_riqs_clean_pass")%)],
        [#R(D, "ex_resnet50_clean_sens")% / #R(D, "ex_resnet50_clean_gsens")%],
        [#R(D, "ex_convnext_small_clean_sens")% / #R(D, "ex_convnext_small_clean_gsens")%],
        [#R(D, "ex_efficientnet_b0_clean_sens")% / #R(D, "ex_efficientnet_b0_clean_gsens")%],
        [#R(D, "ex_vit_small_dinov2_clean_sens")% / #R(D, "ex_vit_small_dinov2_clean_gsens")%],
      [Bilateral `N=870` — Elderly Mild (pass #R(D, "ex_riqs_elderly_mild_combo_pass")%)],
        [#R(D, "ex_resnet50_elderly_mild_combo_sens")% / #R(D, "ex_resnet50_elderly_mild_combo_gsens")%],
        [#R(D, "ex_convnext_small_elderly_mild_combo_sens")% / #R(D, "ex_convnext_small_elderly_mild_combo_gsens")%],
        [#R(D, "ex_efficientnet_b0_elderly_mild_combo_sens")% / #R(D, "ex_efficientnet_b0_elderly_mild_combo_gsens")%],
        [#R(D, "ex_vit_small_dinov2_elderly_mild_combo_sens")% / #R(D, "ex_vit_small_dinov2_elderly_mild_combo_gsens")%],
      [Bilateral `N=870` — Elderly Mod. (pass #R(D, "ex_riqs_elderly_mod_combo_pass")%)],
        [#R(D, "ex_resnet50_elderly_mod_combo_sens")% / #R(D, "ex_resnet50_elderly_mod_combo_gsens")%],
        [#R(D, "ex_convnext_small_elderly_mod_combo_sens")% / #R(D, "ex_convnext_small_elderly_mod_combo_gsens")%],
        [#R(D, "ex_efficientnet_b0_elderly_mod_combo_sens")% / #R(D, "ex_efficientnet_b0_elderly_mod_combo_gsens")%],
        [#R(D, "ex_vit_small_dinov2_elderly_mod_combo_sens")% / #R(D, "ex_vit_small_dinov2_elderly_mod_combo_gsens")%],
      [Std. RefDR (`ICDR ≥ 2 | DME`) `N=1,740` — Clean],
        [#R(D, "stdref_resnet50_clean_sens")% / #R(D, "stdref_resnet50_clean_gsens")%],
        [#R(D, "stdref_convnext_small_clean_sens")% / #R(D, "stdref_convnext_small_clean_gsens")%],
        [#R(D, "stdref_efficientnet_b0_clean_sens")% / #R(D, "stdref_efficientnet_b0_clean_gsens")%],
        [#R(D, "stdref_vit_small_dinov2_clean_sens")% / #R(D, "stdref_vit_small_dinov2_clean_gsens")%],
      [Std. RefDR (`ICDR ≥ 2 | DME`) `N=1,740` — Elderly Mild],
        [#R(D, "stdref_resnet50_elderly_mild_combo_sens")% / #R(D, "stdref_resnet50_elderly_mild_combo_gsens")%],
        [#R(D, "stdref_convnext_small_elderly_mild_combo_sens")% / #R(D, "stdref_convnext_small_elderly_mild_combo_gsens")%],
        [#R(D, "stdref_efficientnet_b0_elderly_mild_combo_sens")% / #R(D, "stdref_efficientnet_b0_elderly_mild_combo_gsens")%],
        [#R(D, "stdref_vit_small_dinov2_elderly_mild_combo_sens")% / #R(D, "stdref_vit_small_dinov2_elderly_mild_combo_gsens")%],
      [Dedup. Refitted `N=1,740` — Elderly Mod. Pass Sens],
        [#R(D, "dedup_resnet50_elderly_mod_combo_gsens")%],
        [#R(D, "dedup_convnext_small_elderly_mod_combo_gsens")%],
        [#R(D, "dedup_efficientnet_b0_elderly_mod_combo_gsens")%],
        [#R(D, "dedup_vit_small_dinov2_elderly_mod_combo_gsens")%],
    )
  },
  caption: [Zero-leakage bilateral patient-level (`N = 870` unique patients, either-eye positive), exam-grouped standard referable DR (`ICDR ≥ 2` or Krause DME, `N = 1,740`), and deduplicated (`N = 1,740`) sensitivity analyses. Cells show `Full-cohort Sens / Gate-passing Sens`.],
) <table_sens>

== Score Drift, Monotone-RIQS Triage Frontier, and 2#super[3] Factorial Mitigation Ablation

Mean continuous referable-DR scores shifted downward in `20/20` unmitigated cells (and `28/28` core degraded/mitigated cells; @fig_decomp Panel A), with `ResNet-50` mean shifts of #R(D, "resnet50_cataract_mod_s30_dscore") (`cataract_mod_s30`) and #R(D, "resnet50_elderly_mod_combo_dscore") (`elderly_mod_combo`) and `ConvNeXt-Small` #R(D, "convnext_small_mitigation_tears_plus_linear_comp_dscore") on the full mitigation bundle. Out-of-fold degraded threshold recalibration (pooled held-out specificity #R(D, "recal_spec_28_rng")) recovered most isolated-cataract loss in CNNs (#R(D, "cat_recal_cnn_rng")) but left large threshold-resistant deficits under blur-dominated perturbations (`65.0%–70.9%` on `elderly_mod_combo`). Under exact OR-Tools CP-SAT (@fig_triage Panel A; 100% verified by exhaustive prefix enumeration), monotone-`RIQS` abstention proved `INFEASIBLE` at `5%–20%` caps across all four models under blur/vignetting and elderly composites (and through exploratory `40%` on moderate elderly optics, max `75.3%–84.0%`), even assuming `100%` specialist accuracy; by contrast, contrast-only ranking allowed `EfficientNet-B0` feasibility at `35.8%` (`624` abstentions), explicitly qualifying impossibility to monotone-`RIQS` ordering. In ungated clinic mixtures (@fig_triage Panel B), `20%–30%` moderate-elderly prevalence among referable DR already breached `85.0%` for `ConvNeXt-Small` (#R(D, "cmix_convnext_small_elderly_mod_combo_alpha_20pct")%–#R(D, "cmix_convnext_small_elderly_mod_combo_alpha_30pct")%), `DINOv2` (#R(D, "cmix_vit_small_dinov2_elderly_mod_combo_alpha_20pct")%–#R(D, "cmix_vit_small_dinov2_elderly_mod_combo_alpha_30pct")%), and `ResNet-50` at `30%` (#R(D, "cmix_resnet50_elderly_mod_combo_alpha_30pct")%).

#figure(
  image("figures/fig3_score_drift_decomposition.png", width: 96%),
  caption: [(A) Downward mean referable-DR score shift across the five unmitigated perturbations (`20/20` negative). (B) Complete 2#super[3] factorial mitigation ablation (`I` straylight inversion, `U` unsharp masking, `B` conditional blue gain) showing `RIQS` pass rate (gray bars) alongside full-cohort sensitivity across all four architectures.],
) <fig_decomp>

#if HAS_FAC [
The 2#super[3] factorial ablation (@fig_decomp Panel B, @table_factorial) separated all three operations against matched mask/uint8 control `000` (#R(D, "fac_ablation_iub_000_pass")% pass): straylight inversion alone (`100`) lifted `RIQS` pass rate to #R(D, "fac_ablation_iub_100_pass")% with sensitivity change #R(D, "ctr_I_alone_100_vs_000_sens_rng") pp; unsharp masking alone (`010`) raised pass rate to #R(D, "fac_ablation_iub_010_pass")% with sensitivity change #R(D, "ctr_U_alone_010_vs_000_sens_rng") pp; conditional blue gain alone (`001`) shifted sensitivity by #R(D, "ctr_B_alone_001_vs_000_sens_rng") pp; combining `I+U` (`110`) achieved #R(D, "fac_ablation_iub_110_pass")% pass rate with higher sensitivity (`79.4%–82.3%`) and lower CP-SAT abstentions (`7.3%–26.8%`); and adding conditional blue gain on top of `I+U` (`111` vs. `110`, `0` RIQS pass changes) slightly lowered or left unchanged sensitivity (#R(D, "ctr_B_given_IU_111_vs_110_sens_rng") pp). On clean images, unsharp masking alone (`clean_unsharp_control`) shifted sensitivity by #R(D, "ctr_Clean_unsharp_vs_clean_sens_rng") pp and reduced specificity by #R(D, "ctr_Clean_unsharp_vs_clean_spec_rng") pp. Decomposing the gate-expansion trade-off revealed its exact clinical mechanism: within the original `57` moderate-composite passing positives (all `57` remained accepted under `111`), bundled mitigation significantly reduced false negatives across all four models (`ResNet-50`: #R(D, "mdec_resnet50_orig57_mod_fn") → #R(D, "mdec_resnet50_orig57_bun_fn") [#R(D, "mdec_resnet50_orig57_diff") pp]; `ConvNeXt`: #R(D, "mdec_convnext_small_orig57_mod_fn") → #R(D, "mdec_convnext_small_orig57_bun_fn") [#R(D, "mdec_convnext_small_orig57_diff") pp]; `EfficientNet`: #R(D, "mdec_efficientnet_b0_orig57_mod_fn") → #R(D, "mdec_efficientnet_b0_orig57_bun_fn") [#R(D, "mdec_efficientnet_b0_orig57_diff") pp]; `DINOv2`: #R(D, "mdec_vit_small_dinov2_orig57_mod_fn") → #R(D, "mdec_vit_small_dinov2_orig57_bun_fn") [#R(D, "mdec_vit_small_dinov2_orig57_diff") pp]), while admitting `319` newly passing positives introduced `58–67` additional frozen-threshold misses (`64–74` total accepted FNs, `17.0%–19.7%` vs. `7.4%–11.5%` on clean).

#figure(
  {
    set text(size: 7.2pt)
    table(
      columns: (1.55fr, 0.72fr, 1.05fr, 1.05fr, 1.05fr, 1.05fr),
      inset: 2.3pt,
      align: (left, right, right, right, right, right),
      stroke: (x: none, y: 0.4pt + luma(190)),
      table.header([*Factorial Arm (IUB)*], [*RIQS (n+)*], [*ResNet-50*], [*ConvNeXt-S*], [*EffNet-B0*], [*DINOv2-ViT*]),
      [000: Mask/Cast Ctrl], [#R(D, "fac_ablation_iub_000_pass")% (#R(D, "fac_ablation_iub_000_pos_n"))],
        [#R(D, "fac_ablation_iub_000_resnet50_sens")% | FN #R(D, "fac_ablation_iub_000_resnet50_szfn") | #R(D, "fac_ablation_iub_000_resnet50_cp")],
        [#R(D, "fac_ablation_iub_000_convnext_small_sens")% | FN #R(D, "fac_ablation_iub_000_convnext_small_szfn") | #R(D, "fac_ablation_iub_000_convnext_small_cp")],
        [#R(D, "fac_ablation_iub_000_efficientnet_b0_sens")% | FN #R(D, "fac_ablation_iub_000_efficientnet_b0_szfn") | #R(D, "fac_ablation_iub_000_efficientnet_b0_cp")],
        [#R(D, "fac_ablation_iub_000_vit_small_dinov2_sens")% | FN #R(D, "fac_ablation_iub_000_vit_small_dinov2_szfn") | #R(D, "fac_ablation_iub_000_vit_small_dinov2_cp")],
      [100: Inversion (`I`)], [#R(D, "fac_ablation_iub_100_pass")% (#R(D, "fac_ablation_iub_100_pos_n"))],
        [#R(D, "fac_ablation_iub_100_resnet50_sens")% | FN #R(D, "fac_ablation_iub_100_resnet50_szfn") | #R(D, "fac_ablation_iub_100_resnet50_cp")],
        [#R(D, "fac_ablation_iub_100_convnext_small_sens")% | FN #R(D, "fac_ablation_iub_100_convnext_small_szfn") | #R(D, "fac_ablation_iub_100_convnext_small_cp")],
        [#R(D, "fac_ablation_iub_100_efficientnet_b0_sens")% | FN #R(D, "fac_ablation_iub_100_efficientnet_b0_szfn") | #R(D, "fac_ablation_iub_100_efficientnet_b0_cp")],
        [#R(D, "fac_ablation_iub_100_vit_small_dinov2_sens")% | FN #R(D, "fac_ablation_iub_100_vit_small_dinov2_szfn") | #R(D, "fac_ablation_iub_100_vit_small_dinov2_cp")],
      [010: Unsharp (`U`)], [#R(D, "fac_ablation_iub_010_pass")% (#R(D, "fac_ablation_iub_010_pos_n"))],
        [#R(D, "fac_ablation_iub_010_resnet50_sens")% | FN #R(D, "fac_ablation_iub_010_resnet50_szfn") | #R(D, "fac_ablation_iub_010_resnet50_cp")],
        [#R(D, "fac_ablation_iub_010_convnext_small_sens")% | FN #R(D, "fac_ablation_iub_010_convnext_small_szfn") | #R(D, "fac_ablation_iub_010_convnext_small_cp")],
        [#R(D, "fac_ablation_iub_010_efficientnet_b0_sens")% | FN #R(D, "fac_ablation_iub_010_efficientnet_b0_szfn") | #R(D, "fac_ablation_iub_010_efficientnet_b0_cp")],
        [#R(D, "fac_ablation_iub_010_vit_small_dinov2_sens")% | FN #R(D, "fac_ablation_iub_010_vit_small_dinov2_szfn") | #R(D, "fac_ablation_iub_010_vit_small_dinov2_cp")],
      [001: Blue Gain (`B`)], [#R(D, "fac_ablation_iub_001_pass")% (#R(D, "fac_ablation_iub_001_pos_n"))],
        [#R(D, "fac_ablation_iub_001_resnet50_sens")% | FN #R(D, "fac_ablation_iub_001_resnet50_szfn") | #R(D, "fac_ablation_iub_001_resnet50_cp")],
        [#R(D, "fac_ablation_iub_001_convnext_small_sens")% | FN #R(D, "fac_ablation_iub_001_convnext_small_szfn") | #R(D, "fac_ablation_iub_001_convnext_small_cp")],
        [#R(D, "fac_ablation_iub_001_efficientnet_b0_sens")% | FN #R(D, "fac_ablation_iub_001_efficientnet_b0_szfn") | #R(D, "fac_ablation_iub_001_efficientnet_b0_cp")],
        [#R(D, "fac_ablation_iub_001_vit_small_dinov2_sens")% | FN #R(D, "fac_ablation_iub_001_vit_small_dinov2_szfn") | #R(D, "fac_ablation_iub_001_vit_small_dinov2_cp")],
      [110: `I+U`], [#R(D, "fac_ablation_iub_110_pass")% (#R(D, "fac_ablation_iub_110_pos_n"))],
        [#R(D, "fac_ablation_iub_110_resnet50_sens")% | FN #R(D, "fac_ablation_iub_110_resnet50_szfn") | #R(D, "fac_ablation_iub_110_resnet50_cp")],
        [#R(D, "fac_ablation_iub_110_convnext_small_sens")% | FN #R(D, "fac_ablation_iub_110_convnext_small_szfn") | #R(D, "fac_ablation_iub_110_convnext_small_cp")],
        [#R(D, "fac_ablation_iub_110_efficientnet_b0_sens")% | FN #R(D, "fac_ablation_iub_110_efficientnet_b0_szfn") | #R(D, "fac_ablation_iub_110_efficientnet_b0_cp")],
        [#R(D, "fac_ablation_iub_110_vit_small_dinov2_sens")% | FN #R(D, "fac_ablation_iub_110_vit_small_dinov2_szfn") | #R(D, "fac_ablation_iub_110_vit_small_dinov2_cp")],
      [101: `I+B`], [#R(D, "fac_ablation_iub_101_pass")% (#R(D, "fac_ablation_iub_101_pos_n"))],
        [#R(D, "fac_ablation_iub_101_resnet50_sens")% | FN #R(D, "fac_ablation_iub_101_resnet50_szfn") | #R(D, "fac_ablation_iub_101_resnet50_cp")],
        [#R(D, "fac_ablation_iub_101_convnext_small_sens")% | FN #R(D, "fac_ablation_iub_101_convnext_small_szfn") | #R(D, "fac_ablation_iub_101_convnext_small_cp")],
        [#R(D, "fac_ablation_iub_101_efficientnet_b0_sens")% | FN #R(D, "fac_ablation_iub_101_efficientnet_b0_szfn") | #R(D, "fac_ablation_iub_101_efficientnet_b0_cp")],
        [#R(D, "fac_ablation_iub_101_vit_small_dinov2_sens")% | FN #R(D, "fac_ablation_iub_101_vit_small_dinov2_szfn") | #R(D, "fac_ablation_iub_101_vit_small_dinov2_cp")],
      [011: `U+B`], [#R(D, "fac_ablation_iub_011_pass")% (#R(D, "fac_ablation_iub_011_pos_n"))],
        [#R(D, "fac_ablation_iub_011_resnet50_sens")% | FN #R(D, "fac_ablation_iub_011_resnet50_szfn") | #R(D, "fac_ablation_iub_011_resnet50_cp")],
        [#R(D, "fac_ablation_iub_011_convnext_small_sens")% | FN #R(D, "fac_ablation_iub_011_convnext_small_szfn") | #R(D, "fac_ablation_iub_011_convnext_small_cp")],
        [#R(D, "fac_ablation_iub_011_efficientnet_b0_sens")% | FN #R(D, "fac_ablation_iub_011_efficientnet_b0_szfn") | #R(D, "fac_ablation_iub_011_efficientnet_b0_cp")],
        [#R(D, "fac_ablation_iub_011_vit_small_dinov2_sens")% | FN #R(D, "fac_ablation_iub_011_vit_small_dinov2_szfn") | #R(D, "fac_ablation_iub_011_vit_small_dinov2_cp")],
      [*111: Full (`I+U+B`)*], [#R(D, "fac_mitigation_tears_plus_linear_comp_pass")% (#R(D, "fac_mitigation_tears_plus_linear_comp_pos_n"))],
        [#R(D, "fac_mitigation_tears_plus_linear_comp_resnet50_sens")% | FN #R(D, "fac_mitigation_tears_plus_linear_comp_resnet50_szfn") | #R(D, "fac_mitigation_tears_plus_linear_comp_resnet50_cp")],
        [#R(D, "fac_mitigation_tears_plus_linear_comp_convnext_small_sens")% | FN #R(D, "fac_mitigation_tears_plus_linear_comp_convnext_small_szfn") | #R(D, "fac_mitigation_tears_plus_linear_comp_convnext_small_cp")],
        [#R(D, "fac_mitigation_tears_plus_linear_comp_efficientnet_b0_sens")% | FN #R(D, "fac_mitigation_tears_plus_linear_comp_efficientnet_b0_szfn") | #R(D, "fac_mitigation_tears_plus_linear_comp_efficientnet_b0_cp")],
        [#R(D, "fac_mitigation_tears_plus_linear_comp_vit_small_dinov2_sens")% | FN #R(D, "fac_mitigation_tears_plus_linear_comp_vit_small_dinov2_szfn") | #R(D, "fac_mitigation_tears_plus_linear_comp_vit_small_dinov2_cp")],
      [Clean + Unsharp Ctrl], [#R(D, "fac_clean_unsharp_control_pass")% (#R(D, "fac_clean_unsharp_control_pos_n"))],
        [#R(D, "fac_clean_unsharp_control_resnet50_sens")% | FN #R(D, "fac_clean_unsharp_control_resnet50_szfn") | #R(D, "fac_clean_unsharp_control_resnet50_cp")],
        [#R(D, "fac_clean_unsharp_control_convnext_small_sens")% | FN #R(D, "fac_clean_unsharp_control_convnext_small_szfn") | #R(D, "fac_clean_unsharp_control_convnext_small_cp")],
        [#R(D, "fac_clean_unsharp_control_efficientnet_b0_sens")% | FN #R(D, "fac_clean_unsharp_control_efficientnet_b0_szfn") | #R(D, "fac_clean_unsharp_control_efficientnet_b0_cp")],
        [#R(D, "fac_clean_unsharp_control_vit_small_dinov2_sens")% | FN #R(D, "fac_clean_unsharp_control_vit_small_dinov2_szfn") | #R(D, "fac_clean_unsharp_control_vit_small_dinov2_cp")],
    )
  },
  caption: [Complete 2#super[3] factorial mitigation ablation (`I` straylight inversion, `U` unsharp masking, `B` conditional blue gain) and clean-image unsharp control. Each model cell reports `Full-cohort Sens | RIQS-passing FNs | CP-SAT min abstention %`.],
) <table_factorial>
]

#figure(
  image("figures/fig4_capacity_triage_frontier.png", width: 96%),
  caption: [(A) All-4-model monotone-`RIQS` CP-SAT feasibility matrix across prespecified `5%–30%` and exploratory `40%*` overread caps (verified by exhaustive prefix enumeration). (B) Ungated clinic-mix sensitivity versus mild-composite degraded share $alpha$ among referable-DR images with illustrative `10%–30%` prevalence band and exact tipping points $alpha^*$.],
) <fig_triage>

= Discussion and Clinical Implications

Across all #R(D, "n_total") `Messidor-2` eye images and #R(D, "n_unique_exams") unique bilateral patient exams, sub-catastrophic anterior-segment optical degradations induced substantial sensitivity loss even on photographs passing automated sharpness-contrast gating. First, quality gates calibrated on clean images exhibit a spatial-frequency mismatch: gross vascular visibility persists while #R(D, "mild_pass_icdr2_rng") of mild-elderly `RIQS`-passing flips (#R(D, "mild_full_icdr2_rng") of full-cohort flips) occur in moderate NPDR (`ICDR 2`) eyes near clean decision thresholds, consistent with—though because our data comprise image-level grades and classifier scores, not directly establishing—loss of subtle high-frequency lesion cues even while severe-or-worse DR remains largely detected. Second, quality-pass rate alone cannot measure screening safety: decomposing the mitigation bundle demonstrates how expanding acceptance simultaneously cuts total missed cases and improves accuracy on previously passing eyes yet increases absolute accepted-pool false negatives under frozen thresholds. Third, when moderate anterior-segment optics are prevalent, monotone-`RIQS` abstention alone cannot restore `85.0%` sensitivity within realistic `5%–20%` primary-care overread budgets.

Clinically, the AUROC gains from simulated tear-film restoration motivate prospective evaluation of pre-capture blink standardization or preservative-free artificial tears in older diabetic screening clinics—incorporating an explicit post-instillation wait window because artificial tears transiently blur optics and lower contrast sensitivity immediately after drop instillation @zhang2013. Likewise, image-restoration preprocessing should never be inserted blindly upstream of a locked diagnostic model without paired threshold recalibration and false-negative auditing.

Five boundaries govern interpretation: (1) optical degradations are synthetic relative linear-RGB simulations rather than paired patient photography with measured C-Quant straylight, tear breakup time, or LOCS grading; (2) evaluated models are open research checkpoints rather than locked FDA-authorized commercial devices; (3) `RIQS` is an open heuristic metric rather than a learned RIQA network @fu2019 or masked clinician reading (our 100-image blinded clinician packet remains ungraded offline); (4) `DINOv2-ViT-Small` missed the prespecified `0.94` clean AUROC gate (`0.936`) and its self-supervised pretraining cannot be audited for indirect exposure; and (5) Lean 4 / FormalGen proofs cover idealized algebraic bounds rather than neural weights or clinical efficacy. Prospective paired clinical photography before and after tear stabilization or cataract extraction across both research and FDA-authorized systems is the essential next step.

= Appendix A: Governance, Formal Verification, and Reproducibility Inventory
#set text(size: 7.4pt)
#set par(justify: false, leading: 0.42em)
- *Protocol Governance & Disclosed Deviations:* Historical v1.0.0 protocol (SHA-256 prefix #raw(R(D, "protocol_sha16"))) and results (`523dff81…`) are preserved immutable. Dated amendment `protocol_amendment_v1_1.json` (SHA-256 prefix #raw(R(D, "amendment_sha16"))) records: (`DEV-01`) failed original `0.94` clean AUROC criterion on `DINOv2` (`0.9356`), (`DEV-02`) exploratory `40%` capacity cap, (`DEV-03`) full disclosure and 2#super[3] ablation of conditional blue gain (`B`), and (`DEV-04`) live parsed Lean 4 / FormalGen verification.
- *Lean 4.33.1 Library (`SilentZoneRetinalAI`, #R(D, "lean_theorems") theorems; zero `sorry`; axioms strictly `{propext, Classical.choice, Quot.sound}`):* `straylight_michelson_exact`, `straylight_strict_contrast_drop`, `straylight_contrast_factor_bound`, `linear_straylight_inversion_exact`, `cascade_mtf_monotone`, `marechal_tear_anisotropy`, `silent_zone_existence`, `mixture_sensitivity_drop_exact`, `fda_sensitivity_breach_iff`, `overread_capacity_ceiling`, `capacity_triage_impossible`, `required_overread_capacity_bound` (strict `S_over > S_sil` condition), `integer_fda_sensitivity_iff`, `integer_fda_specificity_iff`.
- *Unmodified Upstream FormalGen Artifact:* Commit #raw(R(D, "fg_commit")), clean tree, `status: passed`, `accepted: true`, #R(D, "fg_theorems") theorems, #R(D, "fg_decls") audited declarations, proof-artifact SHA-256 prefix #raw(R(D, "fg_digest16")), standard axioms only.
- *Dataset, Toolchain & Archive:* Messidor-2 images kindly provided by the Messidor program partners (LaTIM laboratory / ADCIS; https://www.adcis.net/en/third-party/messidor/), accessed via `sngsfydy/Messidor2` (`rev 9eb332df`). PyTorch #R(D, "torch_ver"), `timm` #R(D, "timm_ver"), OR-Tools #R(D, "ortools_ver"). Full code, all 17 raw score archives, Lean proofs, sanitized FormalGen replay files, and verifier script: `https://github.com/hamiltoneyeinc/silent-zone-retinal-ai` (`v1.1.0`) and Zenodo (#raw("https://doi.org/" + R(D, "zenodo_v1_1_doi"))\; concept DOI `10.5281/zenodo.25076752`; v1.0.0 `10.5281/zenodo.25076753`). Patent Pending (U.S. Provisional App. No. `64/217,178`, filed Dec 10, 2026); Academic & Non-Commercial Research License (no commercial or patent license granted). TRIPOD+AI checklist included in the *NEJM AI* Supplementary Appendix.

#bibliography("references.bib", style: "american-medical-association")
