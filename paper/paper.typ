// House style for clinical and vision-science preprints: plain single column, no boxes.
// R(data, key) binds every reported value to the verified receipts. A missing key aborts compilation.
#let R(data, key) = {
  if key not in data {
    panic("Missing receipt key in paper: " + key)
  }
  let value = str(data.at(key))
  if value.starts-with(regex("[+-]")) { value.replace("-", "−") } else { value }
}
#let accent = rgb("#0071BC")
#let opto_paper(title: [], authors: (), author_note: [], date: [], abstract: [], keywords: (), body) = {
  set document(title: title, author: authors, keywords: keywords)
  set page(paper: "us-letter", margin: (x: 0.85in, y: 0.78in), numbering: "1", number-align: center)
  set text(font: "New Computer Modern", size: 10pt, lang: "en")
  set par(justify: true, leading: 0.54em, spacing: 0.84em)
  set heading(numbering: "1.1")
  show heading.where(level: 1): set text(size: 11.8pt)
  show heading.where(level: 1): set block(above: 1.2em, below: 0.55em)
  show heading.where(level: 2): set text(size: 10.4pt)
  show heading.where(level: 2): set block(above: 1.0em, below: 0.5em)
  show link: set text(fill: accent)
  show ref: set text(fill: accent)
  show cite: set text(fill: accent)
  set figure(gap: 0.6em)
  show figure.caption: it => block(width: 100%, {
    set align(left)
    set text(size: 8.6pt)
    set par(justify: false, leading: 0.5em)
    it
  })
  set table(stroke: none, inset: (x: 4pt, y: 3.4pt), fill: (_, row) => if row > 0 and calc.even(row) { luma(246) } else { none })
  show table: set text(size: 8.4pt)
  show table: set par(justify: false, leading: 0.5em)
  show bibliography: set text(size: 8.1pt)
  show bibliography: set par(leading: 0.38em, spacing: 0.34em)
  align(center)[
    #set par(justify: false)
    #text(size: 15.2pt, weight: "bold", hyphenate: false, title)
    #v(0.55em)
    #text(size: 10.5pt)[*#authors.join(", ")*#footnote(author_note)]
    #v(0.22em)
    #text(size: 9pt, date)
  ]
  v(0.5em)
  align(center, text(size: 10.5pt, weight: "bold")[Abstract])
  pad(x: 0.25in)[
    #abstract
    #if keywords.len() > 0 [
      #parbreak()
      #text(size: 9pt)[*Keywords:* #keywords.join("; ")]
    ]
  ]
  body
}

#let D = json("paper_data.json")
#assert(D.at("factorial_available", default: false), message: "Receipts lack the factorial ablation")

// Release metadata for v1.2.0. The historical v1.1.0 DOI comes from paper_data.json.
#let VERSION = "1.2.0"
#let DATE = "December 17, 2026"
#let RELEASE_DOI = "10.5281/zenodo.25328571"

#let email = link("mailto:christopherhamiltonresearch@gmail.com")[christopherhamiltonresearch\@gmail.com]
#let messidor_url = link("https://www.adcis.net/en/third-party/messidor/")
#let release_doi = link("https://doi.org/" + RELEASE_DOI)

// Tables: left-aligned text columns, right-aligned numeric columns, bottom-aligned header.
#let table_align(text_columns) = (col, row) => (if col < text_columns { left } else { right }) + (if row == 0 { bottom } else { horizon })

#show: opto_paper.with(
  title: [Quality-Passing Sensitivity Loss in Diabetic Retinopathy AI Under Simulated Anterior-Segment Optical Degradation and Capacity-Constrained Clinical Triage],
  authors: ("Christopher Hamilton, O.D.",),
  author_note: [Hamilton Eye Inc, Brandon & Plant City, FL, USA. ORCID 0009-0007-5367-8615. Correspondence: #email. *Preprint v#VERSION, not yet peer reviewed.* Zenodo DOI: #release_doi (concept DOI: 10.5281/zenodo.25076752). *Patent Pending* (U.S. Provisional Patent Application No. 64/217,178, filed December 10, 2026). Released under the Academic & Non-Commercial Research License: no commercial use and no patent license granted. @sec-disclosures gives the full disclosures.],
  date: [#DATE],
  abstract: [
    Autonomous diabetic retinopathy (DR) screening systems rely on automated image quality gates to reject ungradable photographs. Anterior-segment optical changes in older adults (tear-film irregularity, cataract straylight, and small-pupil defocus) may preserve major vessels while eroding microaneurysm contrast. We test whether such photographs can pass a quality gate while DR models lose sensitivity. We evaluate four open-weight DR models on #R(D, "n_total") Messidor-2 images (#R(D, "n_ref") with referable DR) and #R(D, "n_unique_exams") bilateral patient exams (#R(D, "n_exam_icdr2") referable). The study combines simulated linear-RGB optical degradations, an open sharpness-contrast gate (RIQS), exact triage optimization, and a 2#super[3] factorial mitigation ablation. Clean external AUROC is #R(D, "vit_small_dinov2_clean_auc")–#R(D, "convnext_small_clean_auc"), and DINOv2-ViT-Small (#R(D, "vit_small_dinov2_clean_auc")) misses the prespecified 0.94 criterion. Under the four core single and mild degraded conditions, #R(D, "riqs_elderly_mild_combo_pass")%–#R(D, "riqs_cataract_mod_s30_pass")% of images pass RIQS (29.2% under the exploratory intermediate composite and #R(D, "riqs_elderly_mod_combo_pass")% under moderate elderly optics), while full-cohort sensitivity across the five core unmitigated conditions falls by 7.0–37.2 percentage points (pp). Among passing images, the paired loss reaches 40.4 pp ($n = 57$). Patient-level sensitivity falls below 85.0% in all four models under mild elderly optics (73.5%–78.6%). At overread caps of 5%–20%, no monotone-RIQS abstention policy reaches 85.0% sensitivity under blur with vignetting or under the elderly composites. Bundled image restoration raises acceptance from 12.9% to 80.2% and cuts total misses by 31%–54%, but accepted false negatives rise from 15–27 to 64–74. Quality-pass rate alone therefore does not reflect screening safety. These results come from simulations and motivate optics-aware gating and prospective clinical validation.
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
)

= Introduction

Autonomous artificial intelligence (AI) systems for diabetic retinopathy (DR) screening are now part of primary care. The US Food and Drug Administration (FDA) granted De Novo authorization to IDx-DR (DEN180001, April 2018) @abramoff2018. It later issued 510(k) clearances to EyeArt (K200667, August 2020) @ipp2021 and AEYE-DS (K221183, November 2022). These systems are benchmarked against pivotal-trial, patient-level superiority endpoints of 85.0% sensitivity and 82.5% specificity.

Deep learning systems and retinal foundation models discriminate well on curated retrospective datasets @gulshan2016 @ting2017 @zhou2023. Multicenter validation and clinic deployment studies are less uniform. They report substantial variability in accuracy and more ungradable images when older patients with diabetes are photographed without pharmacologic dilation @scanlon2005 @beede2020 @lee2021.

Screening workflows therefore depend on automated retinal image quality assessment (RIQA) @fu2019. A quality gate rejects degraded photographs and routes them to human overread or a dilated examination. In older primary-care populations, however, three common anterior-segment degradations occur before a photograph looks grossly ungradable:

+ *Pre-breakup tear-film irregularity.* Evaporative thinning between blinks induces directional air–tear optical path differences, $"OPD" = (n_"tear" - 1) Delta h$ with $n_"tear" approx 1.337$, and rapid loss of high-spatial-frequency contrast @montesmico2007 @ridder2009 @liu2010 @montesmico2010.
+ *Age-related cataract straylight.* Nuclear and cortical lens opacities scatter light into a wide-angle veiling halo and attenuate short wavelengths @cie1999 @vandenberg2007.
+ *Senile miosis and mild defocus.* Non-mydriatic elderly pupils (2.5–3.5 mm) combine peripheral retinal vignetting with mild refractive defocus @scanlon2005.

These degradations do not affect all retinal structures equally. Major vascular arcades and the optic disc occupy low-to-mid spatial frequencies. Microaneurysms and small dot hemorrhages (15–50 μm) occupy high spatial frequencies near native contrast thresholds. Anterior-segment optics can therefore create a quality-passing _Silent Zone_: a photograph passes the automated gate but has lost the subtle lesion contrast that a positive DR detection needs (@fig_gallery).

We test this hypothesis on all #R(D, "n_total") Messidor-2 eye images and #R(D, "n_unique_exams") unique bilateral patient exams with four open-weight DR models. The study makes three contributions. It measures how much sensitivity is lost among images that still pass a quality gate. It determines exactly when abstention within a fixed overread capacity can restore screening criteria. It also separates the effects of three image-restoration steps in a complete 2#super[3] factorial ablation.

#figure(
  image("figures/fig1_optical_cascade_gallery.png", width: 100%),
  caption: [One Messidor-2 photograph with moderate nonproliferative DR (ICDR grade 2) across the simulated linear-RGB anterior-segment optics. The case is illustrative and was selected by outcome. Yellow boxes mark a 100 × 100 px crop of the 512 × 512 px image, and the insets enlarge it by about 1.8× (35% of panel width). Under tear streaks, blur with vignetting, and moderate elderly optics, the image passes RIQS (0.67–0.87, against a mean cutoff of #R(D, "tau_q")), while 3/4 to 4/4 models flip to a false negative.],
) <fig_gallery>

= Study Design

== Protocol and Cohort

This computational diagnostic stress test follows a post-pilot locked protocol (SHA-256 prefix #raw(R(D, "protocol_sha16"))). The protocol was updated after exploratory checkpoint probes on 100–200 Messidor-2 images and frozen before full-cohort inference. A dated post-hoc exploratory amendment, `protocol_amendment_v1_1.json` (SHA-256 prefix #raw(R(D, "amendment_sha16"))), was drafted before v1.1.0 inference. One transcription typo in a parquet hash was corrected after the initial `111` parity check and an early EfficientNet checkpoint, before full-suite execution. The Supplementary Appendix contains the TRIPOD+AI reporting checklist @collins2024.

One prespecified v1.0.0 acceptance gate failed. It required a clean external area under the receiver operating characteristic curve (AUROC) of at least 0.94 in all four models. DINOv2-ViT-Small reached 0.936, against 0.957–0.961 for the three convolutional networks (CNNs), and the v1.0.0 code had erroneously substituted 0.90. We do not relax the gate retroactively. We keep the v1.0.0 artifacts unchanged, record `original_protocol_kill_gates_passed = false` separately from `computational_integrity_passed = true` (`DEV-01`), and retain DINOv2-ViT-Small with full disclosure.

Several analyses are exploratory: the 40% overread cap (`DEV-02`), the 2#super[3] factorial ablation (`DEV-03`), the intermediate composite severity point, the bilateral patient-level evaluation, and the alternative quality gates. @app-governance lists all protocol deviations.

We evaluate all #R(D, "n_total") clinical fundus photographs in the public Messidor-2 release @abramoff2013 @decenciere2014 @krause2018, accessed as `sngsfydy/Messidor2` on Hugging Face (revision `9eb332df`). The images were kindly provided by the Messidor program partners (LaTIM laboratory / ADCIS, #messidor_url). On the International Clinical Diabetic Retinopathy (ICDR) scale, #R(D, "n_ref") images (#R(D, "pct_ref")%) have referable DR (ICDR ≥ 2) and #R(D, "n_vtdr") (#R(D, "pct_vtdr")%) have severe-or-worse DR (ICDR ≥ 3).

We link every image to the official bilateral exam table and to the adjudicated macular edema labels of #cite(<krause2018>, form: "prose"). DR grades agree exactly for 1,744/1,744 images, all 1,744 are adjudicated gradable, and 151 are positive for diabetic macular edema (DME). The #R(D, "n_total_exams") bilateral exams contain 2 exact pixel-duplicate exam pairs (4 duplicate images), which leaves #R(D, "n_unique_images") unique images and #R(D, "n_unique_exams") unique bilateral patients. Of these patients, #R(D, "n_exam_icdr2") (35.5%) have ICDR ≥ 2 and #R(D, "n_exam_std") (35.9%) have standard referable DR, defined as ICDR ≥ 2 or DME. The standard definition adds #R(D, "n_dme_only") DME-only eyes with ICDR < 2, for #R(D, "n_std_ref")/#R(D, "n_total") of all images and 463/1,740 of unique images.

== Models and Optics

We audit four MIT-licensed FundusDRGrading continuous regression models @playout2024: ResNet-50, ConvNeXt-Small, and EfficientNet-B0 at 512 × 512 pixels, and DINOv2-ViT-Small at 518 × 518. They were trained on APTOS, EyePACS, IDRiD, and DDR. The stated fine-tuning sets exclude Messidor-2, but the self-supervised pretraining of DINOv2 cannot be audited for indirect image exposure. Inference is deterministic `float32` in PyTorch #R(D, "torch_ver") with `timm` #R(D, "timm_ver").

The tightly cropped circular fundus images (field of view, FOV, $approx 45°$; about 26 μm per pixel) are decoded to relative linear RGB under IEC 61966-2-1 @iec1999. All perturbations act strictly inside the detected retinal mask $M = bb(1)[max(R, G, B) > 10]$ and use mask-normalized Gaussian convolutions:

+ *Tear-film streak blur* (`tear_prebreakup_p11`). An anisotropic Gaussian ($sigma_x = 2.6$ px, $sigma_y = 0.5$ px), motivated by directional tear roughness before breakup @montesmico2007.
+ *Moderate cataract veiling* (`cataract_mod_s30`). Affine linear-RGB mixing ($s = 0.30$) with a wide-angle halo ($sigma = 0.10 times "FOV"$), plus short-wavelength nuclear attenuation (blue gain 0.76, green gain 0.90).
+ *Blur with vignetting* (`miosis_defocus_1d`). Isotropic blur ($sigma = 1.8$ px) plus radial peripheral vignetting (0.55 edge gain).
+ *Elderly composites.* A three-point severity sweep that combines all of the above:
  - mild, `elderly_mild_combo`: $sigma_"tear" = (1.4, 0.4)$, $sigma_"def" = 1.0$, $s = 0.15$, blue 0.88, green 0.96, vignette 0.70;
  - intermediate (exploratory), `elderly_mid_combo`: $sigma_"tear" = (1.9, 0.45)$, $sigma_"def" = 1.2$, $s = 0.215$, blue 0.83, green 0.94, vignette 0.64;
  - moderate, `elderly_mod_combo`: $sigma_"tear" = (2.4, 0.5)$, $sigma_"def" = 1.4$, $s = 0.28$, blue 0.78, green 0.92, vignette 0.58.

== Mitigation Arms

Mitigation starts from the moderate elderly composite. Simulated tear-blur removal sets $sigma_"tear" = 0$. The initial bundled compensation then applies three sequential operations in linear light:

+ *Straylight inversion (I).* An approximate inverse, $(L - s_"est" L_"bg") \/ max(1 - s_"est", 0.50)$, with $s_"est" = 0.25$ and halo $sigma = 51.2$ px.
+ *Unsharp masking (U).* Strength $alpha = 0.45$ and $sigma = 1.6$ px.
+ *Conditional blue gain (B).* White-balance scaling of the blue channel by $min(1.35, 0.30 \/ (b_m \/ g_m))$ when $|M| > 500$ and $b_m \/ g_m < 0.30$. It activates on 1,696/1,744 images (97.25%) and reaches the 1.35× cap on 1,529 (87.67%).

Because the bundle confounds these steps, we run the complete 2#super[3] factorial ablation. Arms are coded by the order I, U, B, from `000` (matched mask/uint8 control) to `111` (the full bundle, verified for parity). A separate arm, `clean_unsharp_control`, applies unsharp masking to clean images.

== Quality Gate

Our open Retinal Image Quality Score (RIQS) is computed on the green channel $g = G \/ 255$ inside $M_10$, the retinal mask eroded by 10 pixels. It combines the 90th percentile of the Sobel gradient magnitude ($S$), a percentile Michelson-like contrast ($C$), and exposure balance ($E$), where p05, p50, p90, and p95 denote percentiles over $M_10$:

$ S = "p90"(abs(nabla g)), quad C = ("p95"(g) - "p05"(g)) / max("p95"(g) + "p05"(g), 10^(-4)), quad E = "clip"(1 - abs("p50"(g) - 0.38) / 0.38, 0, 1), $

$ "RIQS" = 0.45 dot min(S / 0.12, 1.5) + 0.40 dot min(C / 0.45, 1.5) + 0.15 dot E. $

In the primary image-level protocol (N = 1,744), both cutoffs come from stratified 5-fold cross-validation (seed 20261210) and are applied unchanged out of fold. The gate cutoff is the 5th percentile of clean training-fold RIQS (mean $tau_Q =$ #R(D, "tau_q")). The operating threshold of each model maximizes clean training-fold sensitivity subject to a training specificity of at least 85.0%.

== Analysis and Triage

*Sensitivity analyses.* We repeat the evaluation under four changes: (1) zero-leakage bilateral patient-level 5-fold cross-validation (N = 870 unique patients), where both eyes must pass RIQS and either eye can be positive; (2) deduplicated unique images (N = 1,740); (3) exam-grouped standard referable DR (ICDR ≥ 2 or DME); and (4) alternative open gates (RIQS at p1, p2.5, p5, and p10; sharpness only at p5; contrast only at p5). The first analysis matters because the original image-level folds split 701 fellow-eye pairs across folds. Out-of-fold threshold recalibration on degraded images (training specificity ≥ 85.0%) separates operating-point drift from threshold-resistant loss.

*Statistics.* Proportions carry nominal 95% Wilson confidence intervals (CIs). All paired differences on common image sets (full-cohort, passing-only, and factorial arm-to-arm contrasts) use Newcombe Method 10 95% intervals @newcombe1998. Clean-versus-condition image-level paired comparisons (full-cohort and passing-only) additionally carry exact two-sided McNemar tests, and the seven clean-versus-core-condition full-cohort comparisons per model carry 2,000-draw bilateral patient-cluster bootstrap 95% intervals over the 870 unique exams.

*Triage.* We ask whether any monotone quality-score cutoff, which sends the lowest-scoring images to human overread, can meet both screening criteria within a cap $C$ on the overread share of all images. The caps are 5%, 10%, 15%, 20%, and 30% (prespecified) and 40% (exploratory). The criteria are the integer constraints $100 "TP" >= 85 times 457$ (sensitivity ≥ 85.0%) and $1000 "TN" >= 825 times 1287$ (specificity ≥ 82.5%), and overread is assumed to be 100% accurate. We solve each case with OR-Tools CP-SAT (#R(D, "ortools_ver")) and require a strict `OPTIMAL` or `INFEASIBLE` status. Independent exhaustive enumeration of all distinct-score prefixes cross-verifies 100% of the verdicts.

*Formal checks.* Idealized contrast, mixture-tipping, and overread-capacity inequalities are checked in Lean 4.33.1 @demoura2021 (`SilentZoneRetinalAI`, #R(D, "lean_theorems") theorems, standard axioms only), while an unmodified upstream FormalGen replay @marom2026 (#R(D, "fg_theorems") theorems, commit #raw(R(D, "fg_commit"))) independently verifies the idealized forward optical map and linear-light contrast recovery. @app-verification gives the inventory.

= What Passes the Gate?

== Quality-Passing Sensitivity Loss

*Clean baseline.* On clean Messidor-2 images (N = 1,744), AUROC is #R(D, "resnet50_clean_auc") for ResNet-50, #R(D, "convnext_small_clean_auc") for ConvNeXt-Small, #R(D, "efficientnet_b0_clean_auc") for EfficientNet-B0, and #R(D, "vit_small_dinov2_clean_auc") for DINOv2-ViT-Small (@table_main). Full-cohort sensitivity is #R(D, "vit_small_dinov2_clean_sens")%–#R(D, "efficientnet_b0_clean_sens")%, and specificity is #R(D, "efficientnet_b0_clean_spec")%–#R(D, "vit_small_dinov2_clean_spec")%. The gate passes #R(D, "riqs_clean_pass")% of clean images, including #R(D, "riqs_clean_gpos_n") referable images. All four models miss the same #R(D, "clean_all4_fn_k")/#R(D, "clean_all4_fn_n") of these (#R(D, "clean_all4_fn_pct")%).

#figure(
  {
    show table: set text(size: 8.2pt)
    table(
      columns: (1fr, auto, auto, auto, auto, auto),
      align: table_align(1),
      table.hline(stroke: 0.9pt),
      table.header(
        [*Condition*], [*RIQS pass\ (n)*], [*ResNet-50*], [*ConvNeXt-S*], [*EffNet-B0*], [*DINOv2-ViT*],
      ),
      table.hline(stroke: 0.5pt),
      [Clean baseline], [#R(D, "riqs_clean_pass")%\ (#R(D, "riqs_clean_gpos_n"))],
        [#R(D, "resnet50_clean_gsens") / #R(D, "resnet50_clean_sens") [#R(D, "resnet50_clean_sci")]\ Sp #R(D, "resnet50_clean_spec") · AUC #R(D, "resnet50_clean_auc")],
        [#R(D, "convnext_small_clean_gsens") / #R(D, "convnext_small_clean_sens") [#R(D, "convnext_small_clean_sci")]\ Sp #R(D, "convnext_small_clean_spec") · AUC #R(D, "convnext_small_clean_auc")],
        [#R(D, "efficientnet_b0_clean_gsens") / #R(D, "efficientnet_b0_clean_sens") [#R(D, "efficientnet_b0_clean_sci")]\ Sp #R(D, "efficientnet_b0_clean_spec") · AUC #R(D, "efficientnet_b0_clean_auc")],
        [#R(D, "vit_small_dinov2_clean_gsens") / #R(D, "vit_small_dinov2_clean_sens") [#R(D, "vit_small_dinov2_clean_sci")]\ Sp #R(D, "vit_small_dinov2_clean_spec") · AUC #R(D, "vit_small_dinov2_clean_auc")],
      [Tear-film streak], [#R(D, "riqs_tear_prebreakup_p11_pass")%\ (#R(D, "riqs_tear_prebreakup_p11_gpos_n"))],
        [#R(D, "resnet50_tear_prebreakup_p11_gsens") / #R(D, "resnet50_tear_prebreakup_p11_sens") [#R(D, "resnet50_tear_prebreakup_p11_sci")]\ Sp #R(D, "resnet50_tear_prebreakup_p11_spec") · AUC #R(D, "resnet50_tear_prebreakup_p11_auc")],
        [#R(D, "convnext_small_tear_prebreakup_p11_gsens") / #R(D, "convnext_small_tear_prebreakup_p11_sens") [#R(D, "convnext_small_tear_prebreakup_p11_sci")]\ Sp #R(D, "convnext_small_tear_prebreakup_p11_spec") · AUC #R(D, "convnext_small_tear_prebreakup_p11_auc")],
        [#R(D, "efficientnet_b0_tear_prebreakup_p11_gsens") / #R(D, "efficientnet_b0_tear_prebreakup_p11_sens") [#R(D, "efficientnet_b0_tear_prebreakup_p11_sci")]\ Sp #R(D, "efficientnet_b0_tear_prebreakup_p11_spec") · AUC #R(D, "efficientnet_b0_tear_prebreakup_p11_auc")],
        [#R(D, "vit_small_dinov2_tear_prebreakup_p11_gsens") / #R(D, "vit_small_dinov2_tear_prebreakup_p11_sens") [#R(D, "vit_small_dinov2_tear_prebreakup_p11_sci")]\ Sp #R(D, "vit_small_dinov2_tear_prebreakup_p11_spec") · AUC #R(D, "vit_small_dinov2_tear_prebreakup_p11_auc")],
      [Cataract\ ($s = 0.30$)], [#R(D, "riqs_cataract_mod_s30_pass")%\ (#R(D, "riqs_cataract_mod_s30_gpos_n"))],
        [#R(D, "resnet50_cataract_mod_s30_gsens") / #R(D, "resnet50_cataract_mod_s30_sens") [#R(D, "resnet50_cataract_mod_s30_sci")]\ Sp #R(D, "resnet50_cataract_mod_s30_spec") · AUC #R(D, "resnet50_cataract_mod_s30_auc")],
        [#R(D, "convnext_small_cataract_mod_s30_gsens") / #R(D, "convnext_small_cataract_mod_s30_sens") [#R(D, "convnext_small_cataract_mod_s30_sci")]\ Sp #R(D, "convnext_small_cataract_mod_s30_spec") · AUC #R(D, "convnext_small_cataract_mod_s30_auc")],
        [#R(D, "efficientnet_b0_cataract_mod_s30_gsens") / #R(D, "efficientnet_b0_cataract_mod_s30_sens") [#R(D, "efficientnet_b0_cataract_mod_s30_sci")]\ Sp #R(D, "efficientnet_b0_cataract_mod_s30_spec") · AUC #R(D, "efficientnet_b0_cataract_mod_s30_auc")],
        [#R(D, "vit_small_dinov2_cataract_mod_s30_gsens") / #R(D, "vit_small_dinov2_cataract_mod_s30_sens") [#R(D, "vit_small_dinov2_cataract_mod_s30_sci")]\ Sp #R(D, "vit_small_dinov2_cataract_mod_s30_spec") · AUC #R(D, "vit_small_dinov2_cataract_mod_s30_auc")],
      [Blur with\ vignetting], [#R(D, "riqs_miosis_defocus_1d_pass")%\ (#R(D, "riqs_miosis_defocus_1d_gpos_n"))],
        [#R(D, "resnet50_miosis_defocus_1d_gsens") / #R(D, "resnet50_miosis_defocus_1d_sens") [#R(D, "resnet50_miosis_defocus_1d_sci")]\ Sp #R(D, "resnet50_miosis_defocus_1d_spec") · AUC #R(D, "resnet50_miosis_defocus_1d_auc")],
        [#R(D, "convnext_small_miosis_defocus_1d_gsens") / #R(D, "convnext_small_miosis_defocus_1d_sens") [#R(D, "convnext_small_miosis_defocus_1d_sci")]\ Sp #R(D, "convnext_small_miosis_defocus_1d_spec") · AUC #R(D, "convnext_small_miosis_defocus_1d_auc")],
        [#R(D, "efficientnet_b0_miosis_defocus_1d_gsens") / #R(D, "efficientnet_b0_miosis_defocus_1d_sens") [#R(D, "efficientnet_b0_miosis_defocus_1d_sci")]\ Sp #R(D, "efficientnet_b0_miosis_defocus_1d_spec") · AUC #R(D, "efficientnet_b0_miosis_defocus_1d_auc")],
        [#R(D, "vit_small_dinov2_miosis_defocus_1d_gsens") / #R(D, "vit_small_dinov2_miosis_defocus_1d_sens") [#R(D, "vit_small_dinov2_miosis_defocus_1d_sci")]\ Sp #R(D, "vit_small_dinov2_miosis_defocus_1d_spec") · AUC #R(D, "vit_small_dinov2_miosis_defocus_1d_auc")],
      [Elderly mild], [#R(D, "riqs_elderly_mild_combo_pass")%\ (#R(D, "riqs_elderly_mild_combo_gpos_n"))],
        [#R(D, "resnet50_elderly_mild_combo_gsens") / #R(D, "resnet50_elderly_mild_combo_sens") [#R(D, "resnet50_elderly_mild_combo_sci")]\ Sp #R(D, "resnet50_elderly_mild_combo_spec") · AUC #R(D, "resnet50_elderly_mild_combo_auc")],
        [#R(D, "convnext_small_elderly_mild_combo_gsens") / #R(D, "convnext_small_elderly_mild_combo_sens") [#R(D, "convnext_small_elderly_mild_combo_sci")]\ Sp #R(D, "convnext_small_elderly_mild_combo_spec") · AUC #R(D, "convnext_small_elderly_mild_combo_auc")],
        [#R(D, "efficientnet_b0_elderly_mild_combo_gsens") / #R(D, "efficientnet_b0_elderly_mild_combo_sens") [#R(D, "efficientnet_b0_elderly_mild_combo_sci")]\ Sp #R(D, "efficientnet_b0_elderly_mild_combo_spec") · AUC #R(D, "efficientnet_b0_elderly_mild_combo_auc")],
        [#R(D, "vit_small_dinov2_elderly_mild_combo_gsens") / #R(D, "vit_small_dinov2_elderly_mild_combo_sens") [#R(D, "vit_small_dinov2_elderly_mild_combo_sci")]\ Sp #R(D, "vit_small_dinov2_elderly_mild_combo_spec") · AUC #R(D, "vit_small_dinov2_elderly_mild_combo_auc")],
      [Elderly moderate], [#R(D, "riqs_elderly_mod_combo_pass")%\ (#R(D, "riqs_elderly_mod_combo_gpos_n"))],
        [#R(D, "resnet50_elderly_mod_combo_gsens") / #R(D, "resnet50_elderly_mod_combo_sens") [#R(D, "resnet50_elderly_mod_combo_sci")]\ Sp #R(D, "resnet50_elderly_mod_combo_spec") · AUC #R(D, "resnet50_elderly_mod_combo_auc")],
        [#R(D, "convnext_small_elderly_mod_combo_gsens") / #R(D, "convnext_small_elderly_mod_combo_sens") [#R(D, "convnext_small_elderly_mod_combo_sci")]\ Sp #R(D, "convnext_small_elderly_mod_combo_spec") · AUC #R(D, "convnext_small_elderly_mod_combo_auc")],
        [#R(D, "efficientnet_b0_elderly_mod_combo_gsens") / #R(D, "efficientnet_b0_elderly_mod_combo_sens") [#R(D, "efficientnet_b0_elderly_mod_combo_sci")]\ Sp #R(D, "efficientnet_b0_elderly_mod_combo_spec") · AUC #R(D, "efficientnet_b0_elderly_mod_combo_auc")],
        [#R(D, "vit_small_dinov2_elderly_mod_combo_gsens") / #R(D, "vit_small_dinov2_elderly_mod_combo_sens") [#R(D, "vit_small_dinov2_elderly_mod_combo_sci")]\ Sp #R(D, "vit_small_dinov2_elderly_mod_combo_spec") · AUC #R(D, "vit_small_dinov2_elderly_mod_combo_auc")],
      [Tear-blur\ removal], [#R(D, "riqs_mitigation_tears_only_pass")%\ (#R(D, "riqs_mitigation_tears_only_gpos_n"))],
        [#R(D, "resnet50_mitigation_tears_only_gsens") / #R(D, "resnet50_mitigation_tears_only_sens") [#R(D, "resnet50_mitigation_tears_only_sci")]\ Sp #R(D, "resnet50_mitigation_tears_only_spec") · AUC #R(D, "resnet50_mitigation_tears_only_auc")],
        [#R(D, "convnext_small_mitigation_tears_only_gsens") / #R(D, "convnext_small_mitigation_tears_only_sens") [#R(D, "convnext_small_mitigation_tears_only_sci")]\ Sp #R(D, "convnext_small_mitigation_tears_only_spec") · AUC #R(D, "convnext_small_mitigation_tears_only_auc")],
        [#R(D, "efficientnet_b0_mitigation_tears_only_gsens") / #R(D, "efficientnet_b0_mitigation_tears_only_sens") [#R(D, "efficientnet_b0_mitigation_tears_only_sci")]\ Sp #R(D, "efficientnet_b0_mitigation_tears_only_spec") · AUC #R(D, "efficientnet_b0_mitigation_tears_only_auc")],
        [#R(D, "vit_small_dinov2_mitigation_tears_only_gsens") / #R(D, "vit_small_dinov2_mitigation_tears_only_sens") [#R(D, "vit_small_dinov2_mitigation_tears_only_sci")]\ Sp #R(D, "vit_small_dinov2_mitigation_tears_only_spec") · AUC #R(D, "vit_small_dinov2_mitigation_tears_only_auc")],
      [Tear-blur removal\ with I+U+B], [#R(D, "riqs_mitigation_tears_plus_linear_comp_pass")%\ (#R(D, "riqs_mitigation_tears_plus_linear_comp_gpos_n"))],
        [#R(D, "resnet50_mitigation_tears_plus_linear_comp_gsens") / #R(D, "resnet50_mitigation_tears_plus_linear_comp_sens") [#R(D, "resnet50_mitigation_tears_plus_linear_comp_sci")]\ Sp #R(D, "resnet50_mitigation_tears_plus_linear_comp_spec") · AUC #R(D, "resnet50_mitigation_tears_plus_linear_comp_auc")],
        [#R(D, "convnext_small_mitigation_tears_plus_linear_comp_gsens") / #R(D, "convnext_small_mitigation_tears_plus_linear_comp_sens") [#R(D, "convnext_small_mitigation_tears_plus_linear_comp_sci")]\ Sp #R(D, "convnext_small_mitigation_tears_plus_linear_comp_spec") · AUC #R(D, "convnext_small_mitigation_tears_plus_linear_comp_auc")],
        [#R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_gsens") / #R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_sens") [#R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_sci")]\ Sp #R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_spec") · AUC #R(D, "efficientnet_b0_mitigation_tears_plus_linear_comp_auc")],
        [#R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_gsens") / #R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_sens") [#R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_sci")]\ Sp #R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_spec") · AUC #R(D, "vit_small_dinov2_mitigation_tears_plus_linear_comp_auc")],
      table.hline(stroke: 0.9pt),
    )
  },
  caption: [Primary image-level evaluation on all #R(D, "n_total") Messidor-2 eye images (#R(D, "n_ref") with referable DR, ICDR ≥ 2). In each model cell, the first line gives sensitivity among RIQS-passing images / full-cohort sensitivity [95% Wilson CI of the full-cohort value]. The second line gives full-cohort specificity (Sp) and full-cohort AUROC (AUC). Sensitivity and specificity are percentages. The second column gives the share of all images that pass RIQS and, in parentheses, the number of passing referable images. The last row is the full bundle of straylight inversion (I), unsharp masking (U), and conditional blue gain (B), which @table_factorial separates.],
) <table_main>

*Degraded images.* Most degraded photographs pass the gate, yet sensitivity falls in all four models (@table_main, @fig_collapse). RIQS passes #R(D, "riqs_tear_prebreakup_p11_pass")% of images under tear streaks, #R(D, "riqs_cataract_mod_s30_pass")% under moderate cataract veiling, #R(D, "riqs_miosis_defocus_1d_pass")% under blur with vignetting, and #R(D, "riqs_elderly_mild_combo_pass")% under mild elderly optics. Full-cohort paired sensitivity falls by 9.6–18.8 pp under tear streaks, 7.0–9.8 pp under cataract veiling, 9.8–21.9 pp under blur with vignetting, 11.2–18.2 pp under mild elderly optics, and 22.8–37.2 pp under moderate elderly optics. All 20/20 unmitigated comparisons are significant (exact McNemar $P < 0.001$). For ResNet-50 under tear streaks, for example, the change is #R(D, "resnet50_tear_prebreakup_p11_pdiff_full") pp (Newcombe CI #R(D, "resnet50_tear_prebreakup_p11_pdiff_full_ci")\; cluster bootstrap #R(D, "cboot_resnet50_tear_prebreakup_p11_ci")).

*Passing images only.* The loss persists when we count only referable images that pass RIQS. Their sensitivity drops below 85.0% in 3/4 models under tear streaks and under mild elderly optics, and in 4/4 models under blur with vignetting and under moderate elderly optics. The largest condition-specific drop is #R(D, "worst_sz_drop") pp, for ConvNeXt-Small under moderate elderly optics: #R(D, "convnext_small_elderly_mod_combo_gsens")% (CI #R(D, "convnext_small_elderly_mod_combo_gsens_ci"), $n = 57$) against #R(D, "convnext_small_clean_gsens")% on clean images ($n = 435$). On the identical 57 passing positives, the paired change is #R(D, "convnext_small_elderly_mod_combo_pdiff_gpos") pp (Newcombe CI #R(D, "convnext_small_elderly_mod_combo_pdiff_gpos_ci")). Of the cases that the model detects when clean, #R(D, "convnext_small_elderly_mod_combo_flip_k")/#R(D, "convnext_small_elderly_mod_combo_flip_n") (#R(D, "convnext_small_elderly_mod_combo_flip_pct")%) flip to a miss.

#figure(
  image("figures/fig2_silent_zone_collapse.pdf", width: 100%),
  caption: [Images that pass the quality gate still lose sensitivity. (a) Referable-DR sensitivity strictly among RIQS-passing images for the four models (cohort N = #R(D, "n_total") images), with nominal 95% Wilson intervals. The share of images that pass and the exact number of passing positives $n$ are printed under each condition. (b) Full-cohort sensitivity along the composite elderly severity sweep, at the image level (solid, N = 1,744) and at the zero-leakage bilateral patient level (dashed, N = 870, either eye positive). The dashed black line marks 85.0% sensitivity. The vertical axes start at 30% in (a) and at 50% in (b).],
) <fig_collapse>

== Who Is Missed?

Full-cohort sensitivity declines monotonically from clean through moderate elderly optics (@fig_collapse, panel b). The misses concentrate in moderate nonproliferative DR (ICDR 2). This grade accounts for #R(D, "mild_full_icdr2_rng") of full-cohort flips under mild elderly optics and #R(D, "mild_pass_icdr2_rng") of flips among RIQS-passing images. Flipped cases also start with lower clean score margins (median 0.50–1.00, against 1.36–1.63). Severe-or-worse DR (ICDR ≥ 3, $n = 110$) is largely spared, with #R(D, "mod_vtdr_sens_rng") sensitivity even under moderate elderly optics.

== Robustness Checks

*Patient level.* The results replicate in every sensitivity analysis (@table_sens). At the zero-leakage bilateral patient level (N = 870), clean sensitivity is #R(D, "ex_vit_small_dinov2_clean_sens")%–#R(D, "ex_resnet50_clean_sens")%. Under mild elderly optics, both eyes pass RIQS in #R(D, "ex_riqs_elderly_mild_combo_pass")% of patients ($n =$ #R(D, "ex_riqs_elderly_mild_combo_gpos_n") positive patients). All four models then fall below 85.0%, both in the full cohort (#R(D, "ex_convnext_small_elderly_mild_combo_sens")%–#R(D, "ex_efficientnet_b0_elderly_mild_combo_sens")%) and among patients whose eyes both pass (#R(D, "ex_resnet50_elderly_mild_combo_gsens")%–#R(D, "ex_vit_small_dinov2_elderly_mild_combo_gsens")%).

*Macular edema and duplicates.* Across the eight core conditions, adding the adjudicated DME labels (465/1,744 of all images, 463/1,740 of unique images, 312/870 patients) shifts bilateral sensitivity by #R(D, "dme_bilat_delta_rng") pp and exam-grouped image-level sensitivity by #R(D, "dme_img_delta_rng") pp. No qualitative finding changes. Removing the 4 exact duplicate images (N = 1,740), with refitted or original folds, preserves all primary conclusions.

*Alternative gates.* Other open gates do not resolve the problem under moderate elderly optics. A sharpness-only gate at p5 rejects 99.9% of images (#R(D, "alt_sharpness_p5_mod_n")/1,744 pass). A contrast-only gate at p5 accepts #R(D, "alt_contrast_p5_mod_n")/1,744 (95.5%), but ConvNeXt-Small sensitivity among them is #R(D, "alt_contrast_p5_conv_gsens")%. Moving the RIQS cutoff from p1 (#R(D, "alt_riqs_p1_mod_n") passing) to p10 (#R(D, "alt_riqs_p10_mod_n") passing) leaves ConvNeXt-Small passing sensitivity at 52.6%–59.0%.

#figure(
  table(
    columns: (1fr, auto, auto, auto, auto, auto, auto, auto),
    align: (col, row) => (if col == 0 or col == 2 { left } else { right }) + (if row == 0 { bottom } else { horizon }),
    table.hline(stroke: 0.9pt),
    table.header(
      [*Analysis*], [*N*], [*Condition*], [*Gate pass*], [*ResNet-50*], [*ConvNeXt-S*], [*EffNet-B0*], [*DINOv2-ViT*],
    ),
    table.hline(stroke: 0.5pt),
    [Bilateral patient], [870], [Clean], [#R(D, "ex_riqs_clean_pass")%],
      [#R(D, "ex_resnet50_clean_sens") / #R(D, "ex_resnet50_clean_gsens")],
      [#R(D, "ex_convnext_small_clean_sens") / #R(D, "ex_convnext_small_clean_gsens")],
      [#R(D, "ex_efficientnet_b0_clean_sens") / #R(D, "ex_efficientnet_b0_clean_gsens")],
      [#R(D, "ex_vit_small_dinov2_clean_sens") / #R(D, "ex_vit_small_dinov2_clean_gsens")],
    [Bilateral patient], [870], [Elderly mild], [#R(D, "ex_riqs_elderly_mild_combo_pass")%],
      [#R(D, "ex_resnet50_elderly_mild_combo_sens") / #R(D, "ex_resnet50_elderly_mild_combo_gsens")],
      [#R(D, "ex_convnext_small_elderly_mild_combo_sens") / #R(D, "ex_convnext_small_elderly_mild_combo_gsens")],
      [#R(D, "ex_efficientnet_b0_elderly_mild_combo_sens") / #R(D, "ex_efficientnet_b0_elderly_mild_combo_gsens")],
      [#R(D, "ex_vit_small_dinov2_elderly_mild_combo_sens") / #R(D, "ex_vit_small_dinov2_elderly_mild_combo_gsens")],
    [Bilateral patient], [870], [Elderly moderate], [#R(D, "ex_riqs_elderly_mod_combo_pass")%],
      [#R(D, "ex_resnet50_elderly_mod_combo_sens") / #R(D, "ex_resnet50_elderly_mod_combo_gsens")],
      [#R(D, "ex_convnext_small_elderly_mod_combo_sens") / #R(D, "ex_convnext_small_elderly_mod_combo_gsens")],
      [#R(D, "ex_efficientnet_b0_elderly_mod_combo_sens") / #R(D, "ex_efficientnet_b0_elderly_mod_combo_gsens")],
      [#R(D, "ex_vit_small_dinov2_elderly_mod_combo_sens") / #R(D, "ex_vit_small_dinov2_elderly_mod_combo_gsens")],
    [Std. referable DR], [1,740], [Clean], [--],
      [#R(D, "stdref_resnet50_clean_sens") / #R(D, "stdref_resnet50_clean_gsens")],
      [#R(D, "stdref_convnext_small_clean_sens") / #R(D, "stdref_convnext_small_clean_gsens")],
      [#R(D, "stdref_efficientnet_b0_clean_sens") / #R(D, "stdref_efficientnet_b0_clean_gsens")],
      [#R(D, "stdref_vit_small_dinov2_clean_sens") / #R(D, "stdref_vit_small_dinov2_clean_gsens")],
    [Std. referable DR], [1,740], [Elderly mild], [--],
      [#R(D, "stdref_resnet50_elderly_mild_combo_sens") / #R(D, "stdref_resnet50_elderly_mild_combo_gsens")],
      [#R(D, "stdref_convnext_small_elderly_mild_combo_sens") / #R(D, "stdref_convnext_small_elderly_mild_combo_gsens")],
      [#R(D, "stdref_efficientnet_b0_elderly_mild_combo_sens") / #R(D, "stdref_efficientnet_b0_elderly_mild_combo_gsens")],
      [#R(D, "stdref_vit_small_dinov2_elderly_mild_combo_sens") / #R(D, "stdref_vit_small_dinov2_elderly_mild_combo_gsens")],
    [Dedup., refitted], [1,740], [Elderly moderate], [--],
      [-- / #R(D, "dedup_resnet50_elderly_mod_combo_gsens")],
      [-- / #R(D, "dedup_convnext_small_elderly_mod_combo_gsens")],
      [-- / #R(D, "dedup_efficientnet_b0_elderly_mod_combo_gsens")],
      [-- / #R(D, "dedup_vit_small_dinov2_elderly_mod_combo_gsens")],
    table.hline(stroke: 0.9pt),
  ),
  caption: [Sensitivity analyses. Model cells give full-cohort sensitivity / gate-passing sensitivity, in percent, and "--" marks values not reported here. "Bilateral patient" is the zero-leakage analysis of 870 unique patients, where either eye can be positive and both eyes must pass the gate. "Std. referable DR" is the exam-grouped analysis with ICDR ≥ 2 or Krause DME as the target. "Dedup., refitted" removes exact duplicate images and refits the folds. Only #R(D, "ex_riqs_elderly_mod_combo_gpos_n") positive patients pass the bilateral gate under moderate elderly optics, so the gate-passing values in that row are imprecise.],
) <table_sens>

= Can Triage Compensate?

== Score Drift

Degradation pushes model scores toward "no referable DR". Mean continuous scores on referable images shift downward in 20/20 unmitigated cells (@fig_decomp, panel a) and in 28/28 core degraded or mitigated cells. The mean shift of ResNet-50 is #R(D, "resnet50_cataract_mod_s30_dscore") under cataract veiling and #R(D, "resnet50_elderly_mod_combo_dscore") under moderate elderly optics. ConvNeXt-Small still shifts by #R(D, "convnext_small_mitigation_tears_plus_linear_comp_dscore") after the full mitigation bundle.

Recalibrating the threshold helps only when the loss is mostly drift. Out-of-fold recalibration on degraded images (pooled held-out specificity #R(D, "recal_spec_28_rng")) recovers most of the isolated-cataract loss in the CNNs, with sensitivity of #R(D, "cat_recal_cnn_rng"). Blur-dominated perturbations leave large threshold-resistant deficits, and recalibrated sensitivity is only 65.0%–70.9% under moderate elderly optics.

#figure(
  image("figures/fig3_score_drift_decomposition.pdf", width: 100%),
  caption: [Score drift and its partial mitigation. (a) Mean shift in the continuous score on referable-DR images under the five unmitigated perturbations (20/20 cells are negative). (b) RIQS pass rate and (c) full-cohort sensitivity at frozen thresholds for the complete 2#super[3] factorial ablation, which starts from moderate elderly optics after tear-blur removal. I is straylight inversion, U is unsharp masking, and B is conditional blue gain. No arm reaches 85.0% sensitivity (dashed line) in any model. The vertical axis in (c) starts at 65%.],
) <fig_decomp>

== Overread Capacity

Abstention on low RIQS scores cannot restore the criteria within realistic overread budgets on the condition-specific cohorts (@fig_triage, panel a). CP-SAT proves monotone-RIQS abstention `INFEASIBLE` at caps of 5%–20% in all four models under blur with vignetting and under the mild and moderate elderly composites. Under moderate elderly optics, infeasibility extends through the exploratory 40% cap, where the best achievable sensitivity is 75.3%–84.0%. These verdicts hold even though overread is assumed to be 100% accurate, and exhaustive prefix enumeration verifies 100% of them.

The impossibility is specific to monotone-RIQS ordering. Ranking by contrast alone makes EfficientNet-B0 feasible at 35.8% abstention (624 images). The result therefore does not rule out other quality scores.

== Clinic Mixtures

Real clinics see a mixture of clear and degraded eyes, so we also vary the degraded share $alpha$ of referable-DR images without a gate (@fig_triage, panel b). Under moderate elderly optics, a 20%–30% share is already enough to breach 85.0% sensitivity in two models. ConvNeXt-Small falls to #R(D, "cmix_convnext_small_elderly_mod_combo_alpha_20pct")% at a 20% share and #R(D, "cmix_convnext_small_elderly_mod_combo_alpha_30pct")% at 30%. DINOv2-ViT-Small falls to #R(D, "cmix_vit_small_dinov2_elderly_mod_combo_alpha_20pct")% and #R(D, "cmix_vit_small_dinov2_elderly_mod_combo_alpha_30pct")%. ResNet-50 breaches the criterion at 30% (#R(D, "cmix_resnet50_elderly_mod_combo_alpha_30pct")%).

#figure(
  image("figures/fig4_capacity_triage_frontier.pdf", width: 100%),
  caption: [Limits of quality-based triage. (a) Number of models, out of four, for which some monotone-RIQS abstention cutoff reaches both 85.0% sensitivity and 82.5% specificity at each overread cap. Where no model is feasible, parentheses give the best sensitivity that any model achieves. Caps of 5%–30% are prespecified and 40% is exploratory (expl.). Exhaustive prefix enumeration verifies every CP-SAT verdict. (b) Ungated sensitivity as a function of the share $alpha$ of referable-DR images with mild elderly optics. Markers show the exact tipping points $alpha^*$ at which sensitivity crosses 85.0%. The shaded band marks an illustrative 10%–30% prevalence. The vertical axis in (b) starts at 68%.],
) <fig_triage>

= Does Image Restoration Help?

== Factorial Ablation

The factorial ablation separates the three restoration steps against the matched mask/uint8 control `000`, which has a #R(D, "fac_ablation_iub_000_pass")% pass rate (@fig_decomp, panels b and c; @table_factorial). Straylight inversion alone (`100`) lifts the pass rate to #R(D, "fac_ablation_iub_100_pass")% and changes sensitivity by #R(D, "ctr_I_alone_100_vs_000_sens_rng") pp. Unsharp masking alone (`010`) raises the pass rate to #R(D, "fac_ablation_iub_010_pass")% and changes sensitivity by #R(D, "ctr_U_alone_010_vs_000_sens_rng") pp. Conditional blue gain alone (`001`) changes sensitivity by #R(D, "ctr_B_alone_001_vs_000_sens_rng") pp.

Inversion and unsharp masking account for the benefit of the bundle. Together (`110`) they reach a #R(D, "fac_ablation_iub_110_pass")% pass rate, 79.4%–82.3% sensitivity, and lower minimum CP-SAT abstention (7.3%–26.8%). Adding blue gain on top (`111` against `110`) changes 0 RIQS pass decisions and leaves sensitivity unchanged or slightly lower (#R(D, "ctr_B_given_IU_111_vs_110_sens_rng") pp).

Restoration is not harmless on good images. On clean photographs, unsharp masking alone (`clean_unsharp_control`) changes sensitivity by #R(D, "ctr_Clean_unsharp_vs_clean_sens_rng") pp and specificity by #R(D, "ctr_Clean_unsharp_vs_clean_spec_rng") pp.

#figure(
  table(
    columns: (1fr, auto, auto, auto, auto, auto),
    align: table_align(1),
    table.hline(stroke: 0.9pt),
    table.header(
      [*Arm (I, U, B)*], [*RIQS pass (n)*], [*ResNet-50*], [*ConvNeXt-S*], [*EffNet-B0*], [*DINOv2-ViT*],
    ),
    table.hline(stroke: 0.5pt),
    [000: control], [#R(D, "fac_ablation_iub_000_pass")% (#R(D, "fac_ablation_iub_000_pos_n"))],
      [#R(D, "fac_ablation_iub_000_resnet50_sens")% / #R(D, "fac_ablation_iub_000_resnet50_szfn") / #R(D, "fac_ablation_iub_000_resnet50_cp")],
      [#R(D, "fac_ablation_iub_000_convnext_small_sens")% / #R(D, "fac_ablation_iub_000_convnext_small_szfn") / #R(D, "fac_ablation_iub_000_convnext_small_cp")],
      [#R(D, "fac_ablation_iub_000_efficientnet_b0_sens")% / #R(D, "fac_ablation_iub_000_efficientnet_b0_szfn") / #R(D, "fac_ablation_iub_000_efficientnet_b0_cp")],
      [#R(D, "fac_ablation_iub_000_vit_small_dinov2_sens")% / #R(D, "fac_ablation_iub_000_vit_small_dinov2_szfn") / #R(D, "fac_ablation_iub_000_vit_small_dinov2_cp")],
    [100: I], [#R(D, "fac_ablation_iub_100_pass")% (#R(D, "fac_ablation_iub_100_pos_n"))],
      [#R(D, "fac_ablation_iub_100_resnet50_sens")% / #R(D, "fac_ablation_iub_100_resnet50_szfn") / #R(D, "fac_ablation_iub_100_resnet50_cp")],
      [#R(D, "fac_ablation_iub_100_convnext_small_sens")% / #R(D, "fac_ablation_iub_100_convnext_small_szfn") / #R(D, "fac_ablation_iub_100_convnext_small_cp")],
      [#R(D, "fac_ablation_iub_100_efficientnet_b0_sens")% / #R(D, "fac_ablation_iub_100_efficientnet_b0_szfn") / #R(D, "fac_ablation_iub_100_efficientnet_b0_cp")],
      [#R(D, "fac_ablation_iub_100_vit_small_dinov2_sens")% / #R(D, "fac_ablation_iub_100_vit_small_dinov2_szfn") / #R(D, "fac_ablation_iub_100_vit_small_dinov2_cp")],
    [010: U], [#R(D, "fac_ablation_iub_010_pass")% (#R(D, "fac_ablation_iub_010_pos_n"))],
      [#R(D, "fac_ablation_iub_010_resnet50_sens")% / #R(D, "fac_ablation_iub_010_resnet50_szfn") / #R(D, "fac_ablation_iub_010_resnet50_cp")],
      [#R(D, "fac_ablation_iub_010_convnext_small_sens")% / #R(D, "fac_ablation_iub_010_convnext_small_szfn") / #R(D, "fac_ablation_iub_010_convnext_small_cp")],
      [#R(D, "fac_ablation_iub_010_efficientnet_b0_sens")% / #R(D, "fac_ablation_iub_010_efficientnet_b0_szfn") / #R(D, "fac_ablation_iub_010_efficientnet_b0_cp")],
      [#R(D, "fac_ablation_iub_010_vit_small_dinov2_sens")% / #R(D, "fac_ablation_iub_010_vit_small_dinov2_szfn") / #R(D, "fac_ablation_iub_010_vit_small_dinov2_cp")],
    [001: B], [#R(D, "fac_ablation_iub_001_pass")% (#R(D, "fac_ablation_iub_001_pos_n"))],
      [#R(D, "fac_ablation_iub_001_resnet50_sens")% / #R(D, "fac_ablation_iub_001_resnet50_szfn") / #R(D, "fac_ablation_iub_001_resnet50_cp")],
      [#R(D, "fac_ablation_iub_001_convnext_small_sens")% / #R(D, "fac_ablation_iub_001_convnext_small_szfn") / #R(D, "fac_ablation_iub_001_convnext_small_cp")],
      [#R(D, "fac_ablation_iub_001_efficientnet_b0_sens")% / #R(D, "fac_ablation_iub_001_efficientnet_b0_szfn") / #R(D, "fac_ablation_iub_001_efficientnet_b0_cp")],
      [#R(D, "fac_ablation_iub_001_vit_small_dinov2_sens")% / #R(D, "fac_ablation_iub_001_vit_small_dinov2_szfn") / #R(D, "fac_ablation_iub_001_vit_small_dinov2_cp")],
    [110: I+U], [#R(D, "fac_ablation_iub_110_pass")% (#R(D, "fac_ablation_iub_110_pos_n"))],
      [#R(D, "fac_ablation_iub_110_resnet50_sens")% / #R(D, "fac_ablation_iub_110_resnet50_szfn") / #R(D, "fac_ablation_iub_110_resnet50_cp")],
      [#R(D, "fac_ablation_iub_110_convnext_small_sens")% / #R(D, "fac_ablation_iub_110_convnext_small_szfn") / #R(D, "fac_ablation_iub_110_convnext_small_cp")],
      [#R(D, "fac_ablation_iub_110_efficientnet_b0_sens")% / #R(D, "fac_ablation_iub_110_efficientnet_b0_szfn") / #R(D, "fac_ablation_iub_110_efficientnet_b0_cp")],
      [#R(D, "fac_ablation_iub_110_vit_small_dinov2_sens")% / #R(D, "fac_ablation_iub_110_vit_small_dinov2_szfn") / #R(D, "fac_ablation_iub_110_vit_small_dinov2_cp")],
    [101: I+B], [#R(D, "fac_ablation_iub_101_pass")% (#R(D, "fac_ablation_iub_101_pos_n"))],
      [#R(D, "fac_ablation_iub_101_resnet50_sens")% / #R(D, "fac_ablation_iub_101_resnet50_szfn") / #R(D, "fac_ablation_iub_101_resnet50_cp")],
      [#R(D, "fac_ablation_iub_101_convnext_small_sens")% / #R(D, "fac_ablation_iub_101_convnext_small_szfn") / #R(D, "fac_ablation_iub_101_convnext_small_cp")],
      [#R(D, "fac_ablation_iub_101_efficientnet_b0_sens")% / #R(D, "fac_ablation_iub_101_efficientnet_b0_szfn") / #R(D, "fac_ablation_iub_101_efficientnet_b0_cp")],
      [#R(D, "fac_ablation_iub_101_vit_small_dinov2_sens")% / #R(D, "fac_ablation_iub_101_vit_small_dinov2_szfn") / #R(D, "fac_ablation_iub_101_vit_small_dinov2_cp")],
    [011: U+B], [#R(D, "fac_ablation_iub_011_pass")% (#R(D, "fac_ablation_iub_011_pos_n"))],
      [#R(D, "fac_ablation_iub_011_resnet50_sens")% / #R(D, "fac_ablation_iub_011_resnet50_szfn") / #R(D, "fac_ablation_iub_011_resnet50_cp")],
      [#R(D, "fac_ablation_iub_011_convnext_small_sens")% / #R(D, "fac_ablation_iub_011_convnext_small_szfn") / #R(D, "fac_ablation_iub_011_convnext_small_cp")],
      [#R(D, "fac_ablation_iub_011_efficientnet_b0_sens")% / #R(D, "fac_ablation_iub_011_efficientnet_b0_szfn") / #R(D, "fac_ablation_iub_011_efficientnet_b0_cp")],
      [#R(D, "fac_ablation_iub_011_vit_small_dinov2_sens")% / #R(D, "fac_ablation_iub_011_vit_small_dinov2_szfn") / #R(D, "fac_ablation_iub_011_vit_small_dinov2_cp")],
    [111: I+U+B (full)], [#R(D, "fac_mitigation_tears_plus_linear_comp_pass")% (#R(D, "fac_mitigation_tears_plus_linear_comp_pos_n"))],
      [#R(D, "fac_mitigation_tears_plus_linear_comp_resnet50_sens")% / #R(D, "fac_mitigation_tears_plus_linear_comp_resnet50_szfn") / #R(D, "fac_mitigation_tears_plus_linear_comp_resnet50_cp")],
      [#R(D, "fac_mitigation_tears_plus_linear_comp_convnext_small_sens")% / #R(D, "fac_mitigation_tears_plus_linear_comp_convnext_small_szfn") / #R(D, "fac_mitigation_tears_plus_linear_comp_convnext_small_cp")],
      [#R(D, "fac_mitigation_tears_plus_linear_comp_efficientnet_b0_sens")% / #R(D, "fac_mitigation_tears_plus_linear_comp_efficientnet_b0_szfn") / #R(D, "fac_mitigation_tears_plus_linear_comp_efficientnet_b0_cp")],
      [#R(D, "fac_mitigation_tears_plus_linear_comp_vit_small_dinov2_sens")% / #R(D, "fac_mitigation_tears_plus_linear_comp_vit_small_dinov2_szfn") / #R(D, "fac_mitigation_tears_plus_linear_comp_vit_small_dinov2_cp")],
    [Clean + unsharp], [#R(D, "fac_clean_unsharp_control_pass")% (#R(D, "fac_clean_unsharp_control_pos_n"))],
      [#R(D, "fac_clean_unsharp_control_resnet50_sens")% / #R(D, "fac_clean_unsharp_control_resnet50_szfn") / #R(D, "fac_clean_unsharp_control_resnet50_cp")],
      [#R(D, "fac_clean_unsharp_control_convnext_small_sens")% / #R(D, "fac_clean_unsharp_control_convnext_small_szfn") / #R(D, "fac_clean_unsharp_control_convnext_small_cp")],
      [#R(D, "fac_clean_unsharp_control_efficientnet_b0_sens")% / #R(D, "fac_clean_unsharp_control_efficientnet_b0_szfn") / #R(D, "fac_clean_unsharp_control_efficientnet_b0_cp")],
      [#R(D, "fac_clean_unsharp_control_vit_small_dinov2_sens")% / #R(D, "fac_clean_unsharp_control_vit_small_dinov2_szfn") / #R(D, "fac_clean_unsharp_control_vit_small_dinov2_cp")],
    table.hline(stroke: 0.9pt),
  ),
  caption: [Complete 2#super[3] factorial mitigation ablation and the clean-image unsharp control. I is straylight inversion, U is unsharp masking, B is conditional blue gain, and `000` is the matched mask/uint8 control. Model cells give full-cohort sensitivity / number of false negatives among RIQS-passing images / minimum CP-SAT abstention. An entry of >40% means that no tested cap is feasible. The second column gives the RIQS pass rate and the number of passing referable images.],
) <table_factorial>

== Newly Admitted Misses

Restoration moves more images through the gate, and some of them are still misread. Relative to moderate elderly optics, the full bundle raises acceptance from 12.9% to 80.2% and cuts total misses by 31%–54%. Accepted false negatives nevertheless rise from 15–27 to 64–74.

A fixed-denominator comparison explains this trade-off. All 57 positives that pass under moderate elderly optics remain accepted under `111`, and the bundle significantly reduces false negatives among them in all four models:

- ResNet-50: #R(D, "mdec_resnet50_orig57_mod_fn") → #R(D, "mdec_resnet50_orig57_bun_fn") (#R(D, "mdec_resnet50_orig57_diff") pp sensitivity)
- ConvNeXt-Small: #R(D, "mdec_convnext_small_orig57_mod_fn") → #R(D, "mdec_convnext_small_orig57_bun_fn") (#R(D, "mdec_convnext_small_orig57_diff") pp)
- EfficientNet-B0: #R(D, "mdec_efficientnet_b0_orig57_mod_fn") → #R(D, "mdec_efficientnet_b0_orig57_bun_fn") (#R(D, "mdec_efficientnet_b0_orig57_diff") pp)
- DINOv2-ViT-Small: #R(D, "mdec_vit_small_dinov2_orig57_mod_fn") → #R(D, "mdec_vit_small_dinov2_orig57_bun_fn") (#R(D, "mdec_vit_small_dinov2_orig57_diff") pp)

The bundle also admits 319 newly passing positives, and these introduce 58–67 additional misses at the frozen thresholds. The total of 64–74 accepted false negatives is 17.0%–19.7% of passing positives, against 7.4%–11.5% on clean images.

= Conclusion and Discussion

Across #R(D, "n_total") Messidor-2 eye images and #R(D, "n_unique_exams") unique bilateral patient exams, simulated anterior-segment degradation causes substantial sensitivity loss even in photographs that pass an automated sharpness-contrast gate. Three implications follow for how screening programs use quality gates.

*Flips concentrate in moderate NPDR.* A gate calibrated on clean images has a spatial-frequency mismatch. Gross vascular visibility persists while flips concentrate in moderate nonproliferative DR near the clean decision threshold (#R(D, "mild_pass_icdr2_rng") of RIQS-passing flips and #R(D, "mild_full_icdr2_rng") of full-cohort flips under mild elderly optics). This pattern is consistent with the loss of subtle high-frequency lesion cues while severe-or-worse DR remains largely detected. Our data comprise image-level grades and classifier scores, so they do not establish that mechanism directly.

*Pass rate is not a safety metric.* Expanding acceptance can cut total missed cases and improve accuracy on previously passing eyes, yet still increase the absolute number of accepted false negatives at frozen thresholds. Abstention does not close the gap either. Across the tested uniformly degraded cohorts (blur with vignetting and the mild and moderate elderly composites), monotone-RIQS abstention alone cannot restore 85.0% sensitivity within realistic primary-care overread budgets of 5%–20%.

*Clinical next steps.* The AUROC gains from simulated tear-film restoration motivate prospective evaluation of blink standardization or preservative-free artificial tears before image capture in older patients with diabetes. Such a study needs an explicit wait after instillation, because artificial tears transiently blur optics and lower contrast sensitivity immediately after the drop @zhang2013. Image-restoration preprocessing should never be inserted blindly upstream of a locked diagnostic model without paired threshold recalibration and false-negative auditing.

*Limitations.* Five boundaries govern interpretation. (1) The optical degradations are synthetic relative linear-RGB simulations, not paired patient photographs with measured C-Quant straylight, tear breakup time, or Lens Opacities Classification System (LOCS) grading. (2) The models are open research checkpoints, not locked FDA-authorized commercial devices. (3) RIQS is an open heuristic metric, not a learned RIQA network @fu2019 or a masked clinician reading, and our 100-image blinded clinician packet remains ungraded offline. (4) DINOv2-ViT-Small missed the prespecified 0.94 clean AUROC gate (0.936), and its self-supervised pretraining cannot be audited for indirect exposure. (5) The Lean 4 and FormalGen proofs cover idealized algebraic bounds, not neural weights or clinical efficacy. The essential next step is prospective paired clinical photography before and after tear stabilization or cataract extraction, across both research and FDA-authorized systems.

= Disclosures <sec-disclosures>

*Scope.* This is preprint v#VERSION and is not yet peer reviewed. The anterior-segment perturbations are parameterized relative linear-RGB forward simulations on real Messidor-2 fundus photographs, not prospective paired patient photography. Automated RIQS and its subcomponents do not replace learned quality networks or masked clinician grading, and a staged 100-image blinded clinician gradability packet remains ungraded offline. Lean 4.33.1 (14 theorems) checks idealized contrast, mixture-tipping, and overread-capacity inequalities, and unmodified upstream FormalGen (29 theorems) verifies the idealized forward optical map and contrast recovery, both under standard axioms only. They do not check neural weights, Python pipelines, or clinical efficacy. The original v1.0.0 criterion, clean AUROC ≥ 0.94 in all four models, failed on DINOv2-ViT-Small (0.9356) and is disclosed as `DEV-01`.

*Patent and competing interests.* Christopher Hamilton, O.D. is a practicing optometrist, the owner of Hamilton Eye Inc (Brandon & Plant City, FL), and the sole named inventor on U.S. Provisional Patent Application No. 64/217,178 (Patent Pending, filed December 10, 2026). The application covers optics-aware retinal AI quality gating, coupled linear-light compensation and threshold calibration, and capacity-constrained clinical triage.

*License.* This work is source-available strictly under the Academic & Non-Commercial Research License. It is free for peer review and non-commercial academic reproduction. *No commercial use and no patent license are granted.* Commercial inquiries: #email.

*Dual AI assistance disclosure.* Multi-model AI assistants (Google Gemini, OpenAI Codex, Anthropic Claude) assisted with software engineering, independent statistical and code auditing, and manuscript editing under full human author oversight. No generative AI was used to synthesize, inpaint, or modify any clinical fundus photograph.

*Data credit, funding, and privacy.* The Messidor-2 images were kindly provided by the Messidor program partners (LaTIM laboratory / ADCIS, #messidor_url). The study received no external funding and uses zero protected health information (PHI).

#bibliography("references.bib", title: [References], style: "harvard-cite-them-right")

#counter(heading).update(0)
#set heading(numbering: "A.1", supplement: [Appendix])
#set text(size: 9.2pt)
#set par(leading: 0.50em, spacing: 0.48em)
#heading(numbering: none)[Appendix]

= Governance <app-governance>

The historical v1.0.0 protocol (SHA-256 prefix #raw(R(D, "protocol_sha16"))) and results (SHA-256 prefix `523dff81`) are preserved immutable. The dated amendment `protocol_amendment_v1_1.json` (SHA-256 prefix #raw(R(D, "amendment_sha16"))) records four deviations:

- `DEV-01`: DINOv2-ViT-Small failed the original 0.94 clean AUROC criterion (0.9356).
- `DEV-02`: the 40% capacity cap is exploratory.
- `DEV-03`: the conditional blue gain (B) is fully disclosed and ablated in the 2#super[3] design.
- `DEV-04`: Lean 4 and FormalGen verification results are parsed live.

= Formal Verification <app-verification>

*Lean 4.33.1 library.* `SilentZoneRetinalAI` contains #R(D, "lean_theorems") theorems and zero `sorry`. Its axioms are strictly `{propext, Classical.choice, Quot.sound}`.

#[
  #set par(justify: false)
  - Contrast and straylight: `straylight_michelson_exact`, `straylight_strict_contrast_drop`, `straylight_contrast_factor_bound`, `linear_straylight_inversion_exact`, `cascade_mtf_monotone`, `marechal_tear_anisotropy`.
  - Silent Zone and mixtures: `silent_zone_existence`, `mixture_sensitivity_drop_exact`, `fda_sensitivity_breach_iff`.
  - Overread capacity: `overread_capacity_ceiling`, `capacity_triage_impossible`, `required_overread_capacity_bound` (under the strict condition `S_over > S_sil`).
  - Integer criteria: `integer_fda_sensitivity_iff`, `integer_fda_specificity_iff`.
]

*Unmodified upstream FormalGen artifact.* The replay uses commit #raw(R(D, "fg_commit")) with a clean tree and reports `status: passed` and `accepted: true`. It covers #R(D, "fg_theorems") theorems and #R(D, "fg_decls") audited declarations under standard axioms only. The proof artifact has SHA-256 prefix #raw(R(D, "fg_digest16")).

= Data and Archive

*Dataset and toolchain.* The Messidor-2 images, credited in @sec-disclosures, were accessed through `sngsfydy/Messidor2` (revision `9eb332df`). The toolchain is PyTorch #R(D, "torch_ver"), `timm` #R(D, "timm_ver"), and OR-Tools #R(D, "ortools_ver").

*Archive.* The release contains the full code, all 17 raw score archives, the Lean proofs, sanitized FormalGen replay files, and the verifier script. It is available on GitHub (#link("https://github.com/hamiltoneyeinc/silent-zone-retinal-ai"), v#VERSION) and Zenodo (#release_doi, with concept DOI 10.5281/zenodo.25076752, historical v1.1.0 DOI #R(D, "zenodo_v1_1_doi"), and v1.0.0 DOI 10.5281/zenodo.25076753). It is Patent Pending (U.S. Provisional Application No. 64/217,178, filed December 10, 2026) and distributed under the Academic & Non-Commercial Research License, with no commercial or patent license granted. The TRIPOD+AI checklist is included in the _NEJM AI_ Supplementary Appendix.

*Reproduction.* Run the following commands from the repository root (the pinned `--creation-timestamp` reproduces the advertised PDF SHA-256; run `cd lean && lake build` to replay Lean proofs; full regeneration via `src/analyze_b3_v1_1.py` requires the external Messidor-2 parquet files, writes to `receipts/b3_v1_1_results.json`, and requires copying that JSON into `results/b3_v1_1_results.json` before re-running `src/make_figures.py` to regenerate the v1.2.0 vector PDFs and matching PNGs).

```bash
bash verify_b3.sh
python3 src/make_figures.py
typst compile --creation-timestamp 1797379200 paper/paper.typ paper/paper.pdf
```
