#!/usr/bin/env python3
"""Generate the vector PDF versions of Figures 2, 3, and 4.

Every plotted value, denominator, and interval is read from results/b3_v1_1_results.json.
Figures are drawn at their placed width (6.80 in), so font sizes print at true size.
Figure 1 is clinical photography and is not generated here.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures"

results = json.loads((ROOT / "results" / "b3_v1_1_results.json").read_text(encoding="utf-8"))
primary = results["primary_image_level"]
patient = results["bilateral_exam_level"]["icdr_ge_2"]
factorial = results["factorial_mitigation_ablation"]
tipping = results["fda_mixture_tipping_points_pct"]
clinic_mix = results["clinic_mix_scenarios_pct"]

WIDTH = 6.80  # placed width in inches (letter page, 0.85 in side margins)

# Sensitivity criterion of the protocol. It is an input to the study rather than a result,
# and check_receipts() confirms that the stored tipping points were solved against it.
REFERENCE = 85.0

BLACK = "#000000"
GRID = "#5a6772"
BAR_GRAY = "#d5d9dd"
BAND_BLUE = "#dcebf7"
# 0/4 to 4/4 feasible models: light tints of Okabe-Ito vermillion through bluish green.
FEASIBLE_COLORS = ["#f2b79a", "#f8dcc4", "#f7f3dc", "#bfe3d4", "#7ccbb0"]

# (key, label, Okabe-Ito color, marker)
MODELS = [
    ("resnet50", "ResNet-50", "#0072B2", "o"),
    ("convnext_small", "ConvNeXt-Small", "#D55E00", "s"),
    ("efficientnet_b0", "EfficientNet-B0", "#009E73", "^"),
    ("vit_small_dinov2", "DINOv2-ViT-Small", "#CC79A7", "D"),
]
OFFSETS = [-0.24, -0.08, 0.08, 0.24]
BUNDLE = "mitigation_tears_plus_linear_comp"

DEGRADED = [
    ("tear_prebreakup_p11", "Tear-film\nstreak"),
    ("cataract_mod_s30", "Cataract\ns = 0.30"),
    ("miosis_defocus_1d", "Blur +\nvignetting"),
    ("elderly_mild_combo", "Elderly\nmild"),
    ("elderly_mod_combo", "Elderly\nmoderate"),
]
MITIGATED = [
    ("mitigation_tears_only", "Tear-blur\nremoval"),
    (BUNDLE, "Removal\n+ I+U+B"),
]
SWEEP = [
    ("clean", "Clean"),
    ("elderly_mild_combo", "Mild"),
    ("elderly_mid_combo", "Intermediate"),
    ("elderly_mod_combo", "Moderate"),
]
ARMS = [
    ("ablation_iub_000", "000\ncontrol"),
    ("ablation_iub_001", "001\nB"),
    ("ablation_iub_010", "010\nU"),
    ("ablation_iub_011", "011\nU+B"),
    ("ablation_iub_100", "100\nI"),
    ("ablation_iub_101", "101\nI+B"),
    ("ablation_iub_110", "110\nI+U"),
    (BUNDLE, "111\nI+U+B"),
]
TRIAGE_ROWS = [
    ("cataract_mod_s30", "Cataract (s = 0.30)"),
    ("tear_prebreakup_p11", "Tear-film streak"),
    ("miosis_defocus_1d", "Blur + vignetting"),
    ("elderly_mild_combo", "Elderly mild"),
    ("elderly_mod_combo", "Elderly moderate"),
    ("mitigation_tears_only", "Tear-blur removal"),
    (BUNDLE, "Removal + I+U+B"),
]

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans", "DejaVu Sans"],
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.titlepad": 5,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
    "text.color": BLACK,
    "axes.edgecolor": BLACK,
    "axes.labelcolor": BLACK,
    "xtick.color": BLACK,
    "ytick.color": BLACK,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})


def image_level(model, condition):
    return primary["models"][model]["conditions"][condition]


def patient_level(model, condition):
    return patient["models"][model]["conditions"][condition]


def full_sensitivity(model, condition):
    """Full-cohort image-level sensitivity (%) from exact counts."""
    cell = image_level(model, condition)["sens"]
    return 100.0 * cell["k"] / cell["n"]


def check_receipts():
    """Stop if the receipts and the study constants in this script disagree."""
    if not factorial["available"]:
        raise ValueError("The factorial ablation is missing from the results file")
    for model, label, _, _ in MODELS:
        alpha = tipping[model]["elderly_mild_combo"] / 100.0
        mixed = (1 - alpha) * full_sensitivity(model, "clean") + alpha * full_sensitivity(model, "elderly_mild_combo")
        if abs(mixed - REFERENCE) > 0.01:
            raise ValueError(f"{label}: stored tipping point gives {mixed:.3f}%, not {REFERENCE}%")
        for condition, _ in TRIAGE_ROWS:
            if not all(row["enumeration_verified"] for row in primary["cpsat_frontier"][model][condition]):
                raise ValueError(f"{label}/{condition}: a CP-SAT verdict lacks enumeration verification")


def add_axes_inches(fig, left, bottom, width, height):
    """Add axes at a position given in inches."""
    fig_w, fig_h = fig.get_size_inches()
    return fig.add_axes([left / fig_w, bottom / fig_h, width / fig_w, height / fig_h])


def add_grid(ax, axis="y"):
    ax.grid(axis=axis, linestyle="--", linewidth=0.5, color=GRID, alpha=0.35)


def add_reference(ax):
    ax.axhline(REFERENCE, linestyle="--", linewidth=1.0, color=BLACK, zorder=2)


def reference_handle():
    return Line2D([], [], linestyle="--", linewidth=1.0, color=BLACK, label=f"{REFERENCE:.1f}% reference")


def add_model_legend(fig, y):
    """Shared model legend, centered at height y (inches)."""
    handles = [
        Line2D([], [], linestyle="none", marker=marker, markersize=5.5, color=color, label=label)
        for _, label, color, marker in MODELS
    ]
    fig.legend(
        handles=handles + [reference_handle()], loc="center", bbox_to_anchor=(0.5, y / fig.get_size_inches()[1]),
        ncol=len(MODELS) + 1, frameon=False, handlelength=1.6, handletextpad=0.4, columnspacing=1.2, borderpad=0,
    )


def save(fig, name):
    """Write vector PDF (embedded in paper/paper.typ) and matching 300-DPI PNG."""
    OUT.mkdir(parents=True, exist_ok=True)
    pdf_path = OUT / f"{name}.pdf"
    png_path = OUT / f"{name}.png"
    fig.savefig(pdf_path, metadata={"CreationDate": None})
    fig.savefig(png_path, dpi=300)
    plt.close(fig)
    print(f"Generated {pdf_path.relative_to(ROOT)} and {png_path.relative_to(ROOT)}")


def fig2_silent_zone_collapse():
    fig = plt.figure(figsize=(WIDTH, 5.60))
    add_model_legend(fig, 5.48)

    # (a) Sensitivity among images that pass the gate, with Wilson intervals.
    conditions = [("clean", "Clean\nbaseline")] + DEGRADED + MITIGATED
    ax = add_axes_inches(fig, 0.60, 3.33, 6.12, 1.76)
    for (model, _, color, marker), offset in zip(MODELS, OFFSETS):
        cells = [image_level(model, condition)["gradable_sens"] for condition, _ in conditions]
        ax.errorbar(
            [i + offset for i in range(len(cells))],
            [c["pct"] for c in cells],
            yerr=[[c["pct"] - c["ci_lo"] for c in cells], [c["ci_hi"] - c["pct"] for c in cells]],
            fmt=marker, color=color, markersize=4.8, elinewidth=1.0, capsize=2.2, capthick=1.0, zorder=4,
        )
    add_reference(ax)
    labels = []
    for condition, label in conditions:
        gate = primary["gate_summary"][condition]
        labels.append(f"{label}\n{gate['pass_gate']['pct_1d']}% pass\nn = {gate['pass_gate_refdr']['k']}")
    ax.set_xticks(range(len(conditions)))
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_xlim(-0.5, len(conditions) - 0.5)
    ax.set_ylim(30, 102)
    ax.set_yticks([40, 60, 80, 100])
    ax.set_ylabel("Sensitivity (%)")
    ax.set_title("(a) Sensitivity among the n referable-DR images that pass RIQS (95% Wilson CI)")
    add_grid(ax)
    first_mitigated = len(conditions) - len(MITIGATED)
    ax.axvline(first_mitigated - 0.5, linewidth=0.6, color=BLACK, zorder=1)
    ax.text(first_mitigated + 0.5, 96.5, "Simulated mitigation", ha="center", va="center", fontsize=8.5)

    # (b) Full-cohort sensitivity along the composite severity sweep.
    ax = add_axes_inches(fig, 0.60, 0.48, 6.12, 1.82)
    positions = range(len(SWEEP))
    for model, _, color, marker in MODELS:
        ax.plot(positions, [image_level(model, c)["sens"]["pct"] for c, _ in SWEEP],
                color=color, marker=marker, markersize=5, linewidth=1.5, zorder=4)
        ax.plot(positions, [patient_level(model, c)["sens"]["pct"] for c, _ in SWEEP],
                color=color, marker=marker, markersize=4.5, markerfacecolor="white", linewidth=1.0,
                linestyle=(0, (4, 2)), zorder=3)
    add_reference(ax)
    ax.set_xticks(list(positions))
    ax.set_xticklabels([label for _, label in SWEEP])
    ax.set_xlim(-0.15, len(SWEEP) - 0.85)
    ax.set_ylim(50, 97)
    ax.set_yticks([50, 60, 70, 80, 90])
    ax.set_xlabel("Severity of the simulated elderly composite")
    ax.set_ylabel("Sensitivity (%)")
    ax.set_title("(b) Full-cohort sensitivity along the composite severity sweep")
    add_grid(ax)
    ax.legend(
        handles=[
            Line2D([], [], color=BLACK, marker="o", markersize=5, linewidth=1.5,
                   label=f"Image level (N = {primary['n_total']:,})"),
            Line2D([], [], color=BLACK, marker="o", markersize=4.5, markerfacecolor="white", linewidth=1.0,
                   linestyle=(0, (4, 2)), label=f"Patient level (N = {patient['n_exams']:,})"),
        ],
        loc="lower left", frameon=False, handlelength=2.8, borderaxespad=0.3,
    )
    save(fig, "fig2_silent_zone_collapse")


def fig3_score_drift_decomposition():
    fig = plt.figure(figsize=(WIDTH, 5.95))
    add_model_legend(fig, 5.83)

    # (a) Mean score shift on referable images.
    ax = add_axes_inches(fig, 0.60, 3.96, 6.12, 1.48)
    for (model, _, color, marker), offset in zip(MODELS, OFFSETS):
        x = [i + offset for i in range(len(DEGRADED))]
        shifts = [image_level(model, condition)["mean_score_shift_pos"] for condition, _ in DEGRADED]
        ax.vlines(x, 0, shifts, color=color, linewidth=1.4, zorder=3)
        ax.plot(x, shifts, linestyle="none", marker=marker, markersize=5.2, color=color, zorder=4)
    ax.axhline(0, linewidth=0.8, color=BLACK, zorder=2)
    ax.set_xticks(range(len(DEGRADED)))
    ax.set_xticklabels([label for _, label in DEGRADED])
    ax.set_xlim(-0.5, len(DEGRADED) - 0.5)
    ax.set_ylim(-0.95, 0.05)
    ax.set_yticks([-0.8, -0.6, -0.4, -0.2, 0.0])
    ax.set_ylabel("Mean score shift")
    ax.set_title("(a) Shift in mean referable-DR score, degraded minus clean")
    add_grid(ax)

    # (b) Gate pass rate and (c) sensitivity for the eight factorial arms.
    arms = [factorial["arms"][arm] for arm, _ in ARMS]
    ax = add_axes_inches(fig, 0.60, 2.46, 6.12, 0.80)
    ax.bar(range(len(arms)), [arm["riqs_pass_pct"] for arm in arms], 0.60, color=BAR_GRAY, edgecolor=BLACK,
           linewidth=0.6)
    for i, arm in enumerate(arms):
        ax.text(i, arm["riqs_pass_pct"] + 3, f"{arm['riqs_pass_1d']}%", ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks(range(len(arms)))
    ax.set_xticklabels([])
    ax.set_xlim(-0.5, len(arms) - 0.5)
    ax.set_ylim(0, 105)
    ax.set_yticks([0, 50, 100])
    ax.set_ylabel("Pass (%)")
    ax.set_title("(b) RIQS pass rate by mitigation arm")
    add_grid(ax)

    ax = add_axes_inches(fig, 0.60, 0.46, 6.12, 1.62)
    for (model, _, color, marker), offset in zip(MODELS, OFFSETS):
        ax.plot([i + offset for i in range(len(arms))], [arm["models"][model]["full_sens_pct"] for arm in arms],
                linestyle="none", marker=marker, markersize=5.2, color=color, zorder=4)
    add_reference(ax)
    ax.set_xticks(range(len(arms)))
    ax.set_xticklabels([label for _, label in ARMS])
    ax.set_xlim(-0.5, len(arms) - 0.5)
    ax.set_ylim(65, 88)
    ax.set_yticks([65, 70, 75, 80, 85])
    ax.set_ylabel("Sensitivity (%)")
    ax.set_title("(c) Full-cohort sensitivity by mitigation arm (I: inversion, U: unsharp, B: blue gain)")
    add_grid(ax)
    save(fig, "fig3_score_drift_decomposition")


def exact_sens_pct_from_receipt(pct_2d):
    """Recover exact 100 * tp / n_pos (%) from a 2-decimal receipt (unique since 100/n_pos >> 0.01)."""
    n_pos = image_level(MODELS[0][0], "clean")["sens"]["n"]
    tp = round(pct_2d * n_pos / 100.0)
    exact = 100.0 * tp / n_pos
    if abs(round(exact, 2) - pct_2d) > 0.011:
        raise ValueError(f"Receipt value {pct_2d}% is not a valid integer count over n_pos={n_pos}")
    return exact


def fig4_capacity_triage_frontier():
    fig = plt.figure(figsize=(WIDTH, 5.25))

    # (a) Number of models that meet both criteria at each overread cap.
    frontier = primary["cpsat_frontier"]
    caps = frontier[MODELS[0][0]][TRIAGE_ROWS[0][0]]
    ax = add_axes_inches(fig, 1.32, 3.04, 5.40, 1.96)
    for row, (condition, _) in enumerate(TRIAGE_ROWS):
        for col, cap in enumerate(caps):
            cells = [frontier[model][condition][col] for model, _, _, _ in MODELS]
            if any(cell["cap_frac"] != cap["cap_frac"] for cell in cells):
                raise ValueError(f"{condition}: overread caps are not aligned across models")
            feasible = sum(cell["feasible"] for cell in cells)
            text = f"{feasible}/{len(MODELS)}"
            if feasible == 0:
                best_max = max(exact_sens_pct_from_receipt(cell["max_achievable_sens_pct"]) for cell in cells)
                text += f" ({best_max:.1f}%)"
            ax.add_patch(Rectangle((col - 0.5, row - 0.5), 1, 1, facecolor=FEASIBLE_COLORS[feasible],
                                   edgecolor="white", linewidth=1.0))
            ax.text(col, row, text, ha="center", va="center", fontsize=8.5)
    for col, cap in enumerate(caps):
        if cap["exploratory_cap"]:
            ax.axvline(col - 0.5, linestyle="--", linewidth=1.0, color=BLACK, zorder=3)
    ax.set_xticks(range(len(caps)))
    ax.set_xticklabels([f"{100 * cap['cap_frac']:.0f}%" + (" (expl.)" if cap["exploratory_cap"] else "") for cap in caps])
    ax.set_yticks(range(len(TRIAGE_ROWS)))
    ax.set_yticklabels([label for _, label in TRIAGE_ROWS])
    ax.set_xlim(-0.5, len(caps) - 0.5)
    ax.set_ylim(len(TRIAGE_ROWS) - 0.5, -0.5)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xlabel("Overread capacity cap (% of all images)")
    ax.set_title(f"(a) Models out of {len(MODELS)} that a monotone-RIQS cutoff can bring to criterion")

    # (b) Ungated sensitivity as the degraded share of referable images grows.
    ax = add_axes_inches(fig, 0.60, 0.48, 6.12, 1.84)
    shares = [int(key.removeprefix("alpha_").removesuffix("pct")) for key in clinic_mix[MODELS[0][0]]["elderly_mild_combo"]]
    low, high = min(shares), max(shares)
    ax.axvspan(low, high, color=BAND_BLUE, linewidth=0, zorder=0)
    handles = []
    for model, label, color, marker in MODELS:
        s_clean = full_sensitivity(model, "clean")
        s_mild = full_sensitivity(model, "elderly_mild_combo")
        alpha_exact = 100.0 * (s_clean - REFERENCE) / (s_clean - s_mild)
        if abs(alpha_exact - tipping[model]["elderly_mild_combo"]) > 0.02:
            raise ValueError(f"{label}: exact tipping {alpha_exact:.4f}% disagrees with receipt")
        ax.plot([0, 100], [s_clean, s_mild],
                color=color, linewidth=1.5, zorder=3)
        ax.plot([alpha_exact], [REFERENCE], marker=marker, markersize=5.5, color=color, markeredgecolor=BLACK,
                markeredgewidth=0.6, zorder=5)
        handles.append(Line2D([], [], color=color, marker=marker, markersize=5.5, markeredgecolor=BLACK,
                              markeredgewidth=0.6, linewidth=1.5, label=f"{label} (α* ≈ {alpha_exact:.1f}%)"))
    add_reference(ax)
    handles += [reference_handle(), Patch(facecolor=BAND_BLUE, label=f"Illustrative {low}%–{high}% clinic mix")]
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_ylim(68, 95)
    ax.set_yticks([70, 75, 80, 85, 90, 95])
    ax.set_xlabel("Share α of referable-DR images with mild elderly optics (%)")
    ax.set_ylabel("Sensitivity (%)")
    ax.set_title("(b) Ungated sensitivity and tipping points α* under the mild composite")
    add_grid(ax, "both")
    ax.legend(handles=handles, loc="lower left", fontsize=8.5, frameon=True, facecolor="white", edgecolor="none",
              framealpha=1.0, handlelength=2.0, labelspacing=0.3, borderpad=0.3, borderaxespad=0.4)
    save(fig, "fig4_capacity_triage_frontier")


if __name__ == "__main__":
    check_receipts()
    fig2_silent_zone_collapse()
    fig3_score_drift_decomposition()
    fig4_capacity_triage_frontier()
