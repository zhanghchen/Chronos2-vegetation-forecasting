# Builds a standalone PDF report of the self-consistent ESM-LAI
# re-evaluation (results + analysis), including a rendered version of the
# LaTeX-formatted results table (outputs/esm_lai_comparison/
# selfconsistent_results_table.tex is the authoritative, compilable LaTeX
# source for that table - this PDF renders the same numbers/colors via
# matplotlib, since no LaTeX engine is available on this host to compile
# the .tex directly).
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

# Nimbus Roman is the URW metric-compatible clone of Times New Roman bundled
# with matplotlib's font set; matplotlib falls through to it when "Times New
# Roman" itself isn't installed on the host.
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "Nimbus Roman", "DejaVu Serif"]

PROJECT_DIR = Path(__file__).resolve().parent.parent
ESM_OUT = PROJECT_DIR / "outputs" / "esm_lai_comparison"
FIG_DIR = ESM_OUT / "selfconsistent_figures"
OUT_PDF = ESM_OUT / "ESM_LAI_SelfConsistent_Report.pdf"

metrics = pd.read_csv(ESM_OUT / "esm_selfconsistent_metrics.csv")
summary = metrics.groupby(["site", "lai_source"]).agg(MSE=("MSE", "mean"), R2=("R2", "mean")).reset_index()

SITES = ["low_amplitude", "high_amplitude_deciduous", "evergreen",
         "px004_trees_ne", "px005_trees_bd", "px011_grass_man", "px050_shrubs_ne"]
SOURCES = ["HiQ-LAI", "CESM2", "IPSL-CM6A-LR"]

RED = "#C0392B"
BLUE = "#2E5EAA"
INK = "#1C2119"


def get(site, source, col):
    r = summary[(summary.site == site) & (summary.lai_source == source)]
    return float(r[col].values[0]) if len(r) else float("nan")


def _text_width_axes(fig, ax, s, size, bold):
    # Measures the actual rendered width of s (in axes-fraction units) via a
    # throwaway text artist, so wrapping matches this font's real metrics
    # instead of guessing from a fixed character count.
    renderer = fig.canvas.get_renderer()
    t = ax.text(0, 0, s, fontsize=size, fontweight="bold" if bold else "normal", transform=ax.transAxes)
    bbox = t.get_window_extent(renderer=renderer)
    t.remove()
    inv = ax.transAxes.inverted()
    x0, _ = inv.transform((bbox.x0, bbox.y0))
    x1, _ = inv.transform((bbox.x1, bbox.y1))
    return x1 - x0


def wrap_text(ax, x, y, text, size=11, color=INK, right=0.93, line_h=0.030, bold=False, align="left"):
    fig = ax.figure
    max_w = right - x
    lines = []
    for para in text.split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if cur and _text_width_axes(fig, ax, trial, size, bold) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = trial
        lines.append(cur)
    for i, line in enumerate(lines):
        ax.text(x, y - i * line_h, line, fontsize=size, color=color, fontweight="bold" if bold else "normal",
                ha=align, va="top", transform=ax.transAxes)
    return y - len(lines) * line_h


with PdfPages(OUT_PDF) as pdf:
    # ---------------- PAGE 1: title + methodology ----------------
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.text(0.5, 0.94, "ESM-Simulated LAI as Historical Context:", fontsize=19, fontweight="bold",
            ha="center", color=INK, transform=ax.transAxes)
    ax.text(0.5, 0.905, "Self-Consistent Re-Evaluation", fontsize=19, fontweight="bold",
            ha="center", color=INK, transform=ax.transAxes)
    ax.text(0.5, 0.87, "Chronos-2 vegetation LAI forecasting project", fontsize=12, color="#5C6355",
            ha="center", transform=ax.transAxes)

    y = 0.80
    y = wrap_text(ax, 0.07, y, "Background", size=13, bold=True, color=RED)
    y -= 0.012
    y = wrap_text(ax, 0.07, y,
        "Prof. Wang suggested that HiQ-LAI's data quality may explain weak inter-annual-variability "
        "forecasting in high-volatility periods (e.g. the evergreen/2012 drought fold already documented "
        "in this project). Two earlier experiments imported ESM-simulated LAI (CESM2/CLM5, "
        "IPSL-CM6A-LR/ORCHIDEE, both CMIP6 land-hist) as an alternative historical-context source. The "
        "first rerun scored every forecast against real observed HiQ-LAI regardless of context source. "
        "At the last meeting, Prof. Wang raised a methodological objection: a forecast built from ESM "
        "context should be scored against that SAME ESM's own simulated value for the held-out year, not "
        "against HiQ-LAI - conflating the two is comparing different questions.")
    y -= 0.025
    y = wrap_text(ax, 0.07, y, "What changed in this re-evaluation", size=13, bold=True, color=RED)
    y -= 0.012
    y = wrap_text(ax, 0.07, y,
        "- Each LAI source is now scored against ITS OWN ground truth: HiQ-LAI context vs. real observed "
        "HiQ-LAI; CESM2 context vs. CESM2's own matched-grid-cell value; IPSL-CM6A-LR context vs. its own "
        "matched-grid-cell value.\n"
        "- Real gridMET climate covariates are used throughout, unchanged (only the LAI source changes).\n"
        "- Extended from this project's original 3 pixels to 7 (4 added from the already-vetted, "
        "PFT-diverse 70-pixel pool), to check whether the conclusion holds up at more points.\n"
        "- Zero-shot Chronos-2, fixed 12-year rolling context window (same design as this project's "
        "existing LOYO-CV protocol). Held-out years capped by each ESM's coverage: 2012-2015 (CESM2), "
        "2012-2014 (IPSL-CM6A-LR, whose land-hist run stops at 2014-12).")
    ax.text(0.5, 0.04, "Page 1 of 11  |  page 2: results table, pages 3-9: per-pixel figures, pages 10-11: analysis",
            fontsize=9, color="#8B9382", ha="center", transform=ax.transAxes)
    pdf.savefig(fig); plt.close(fig)

    # ---------------- PAGE 2: results table ----------------
    fig = plt.figure(figsize=(11, 8.5))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.text(0.5, 0.95, "Table 1. Self-Consistent Re-Evaluation Results", fontsize=15, fontweight="bold",
            ha="center", color=INK, transform=ax.transAxes)
    ax.text(0.5, 0.915,
            "Zero-shot Chronos-2, mean over available held-out folds. Best R² per pixel in red, "
            "second-best in blue. MSE not cross-source comparable (see page 1).",
            fontsize=9.5, ha="center", color="#5C6355", transform=ax.transAxes)

    col_x = {"pixel": 0.045, "HiQ-LAI_MSE": 0.345, "HiQ-LAI_R2": 0.440,
             "CESM2_MSE": 0.565, "CESM2_R2": 0.660,
             "IPSL-CM6A-LR_MSE": 0.790, "IPSL-CM6A-LR_R2": 0.900}
    top = 0.78
    row_h = 0.085

    # group headers
    ax.text((col_x["HiQ-LAI_MSE"] + col_x["HiQ-LAI_R2"]) / 2 + 0.01, top + 0.045, "HiQ-LAI", fontsize=11.5,
            fontweight="bold", ha="center", transform=ax.transAxes)
    ax.text((col_x["CESM2_MSE"] + col_x["CESM2_R2"]) / 2 + 0.01, top + 0.045, "CESM2", fontsize=11.5,
            fontweight="bold", ha="center", transform=ax.transAxes)
    ax.text((col_x["IPSL-CM6A-LR_MSE"] + col_x["IPSL-CM6A-LR_R2"]) / 2 + 0.01, top + 0.045, "IPSL-CM6A-LR",
            fontsize=11.5, fontweight="bold", ha="center", transform=ax.transAxes)
    for src, x0, x1 in [("HiQ-LAI", col_x["HiQ-LAI_MSE"] - 0.02, col_x["HiQ-LAI_R2"] + 0.04),
                        ("CESM2", col_x["CESM2_MSE"] - 0.02, col_x["CESM2_R2"] + 0.04),
                        ("IPSL-CM6A-LR", col_x["IPSL-CM6A-LR_MSE"] - 0.02, col_x["IPSL-CM6A-LR_R2"] + 0.04)]:
        ax.plot([x0, x1], [top + 0.03, top + 0.03], color=INK, lw=1.0, transform=ax.transAxes)

    for key in ["HiQ-LAI_MSE", "CESM2_MSE", "IPSL-CM6A-LR_MSE"]:
        ax.text(col_x[key], top + 0.005, "MSE", fontsize=10, fontweight="bold", ha="center", transform=ax.transAxes)
    for key in ["HiQ-LAI_R2", "CESM2_R2", "IPSL-CM6A-LR_R2"]:
        ax.text(col_x[key], top + 0.005, "R²", fontsize=10, fontweight="bold", ha="center", transform=ax.transAxes)
    ax.plot([0.03, 0.96], [top - 0.015, top - 0.015], color=INK, lw=1.3, transform=ax.transAxes)

    best_count = {s: 0 for s in SOURCES}
    y = top - 0.015
    for i, site in enumerate(SITES):
        y -= row_h
        r2s = {s: get(site, s, "R2") for s in SOURCES}
        ranked = sorted(r2s, key=lambda s: r2s[s], reverse=True)
        best_src, second_src = ranked[0], ranked[1]
        best_count[best_src] += 1
        ax.text(col_x["pixel"], y, site, fontsize=9.8, ha="left", va="center",
                transform=ax.transAxes)
        for src in SOURCES:
            mse = get(site, src, "MSE")
            r2 = r2s[src]
            color = RED if src == best_src else (BLUE if src == second_src else INK)
            ax.text(col_x[f"{src}_MSE"], y, f"{mse:.3f}", fontsize=9.8, ha="center", va="center",
                    color=INK, transform=ax.transAxes)
            ax.text(col_x[f"{src}_R2"], y, f"{r2:.3f}", fontsize=9.8, ha="center", va="center",
                    color=color, fontweight=("bold" if color != INK else "normal"), transform=ax.transAxes)
        if i < len(SITES) - 1:
            ax.plot([0.03, 0.96], [y - row_h / 2, y - row_h / 2], color="#DEE2D6", lw=0.6, transform=ax.transAxes)

    y -= row_h
    ax.plot([0.03, 0.96], [y + row_h / 2, y + row_h / 2], color=INK, lw=1.0, transform=ax.transAxes)
    ax.text(col_x["pixel"], y, "Best (1st) count", fontsize=9.8, fontweight="bold", ha="left", va="center",
            transform=ax.transAxes)
    for src in SOURCES:
        color = RED
        ax.text((col_x[f"{src}_MSE"] + col_x[f"{src}_R2"]) / 2 + 0.01, y, str(best_count[src]), fontsize=10.5,
                fontweight="bold", ha="center", va="center", color=color, transform=ax.transAxes)
    ax.plot([0.03, 0.96], [y - row_h / 2, y - row_h / 2], color=INK, lw=1.3, transform=ax.transAxes)

    ax.text(0.5, 0.05, "Page 2 of 11  |  LaTeX source: outputs/esm_lai_comparison/selfconsistent_results_table.tex",
            fontsize=8.5, color="#8B9382", ha="center", transform=ax.transAxes)
    pdf.savefig(fig); plt.close(fig)

    # ---------------- PAGES 3-9: per-pixel result figures ----------------
    for i, site in enumerate(SITES):
        fig_path = FIG_DIR / f"{site}_selfconsistent.png"
        img = plt.imread(fig_path)
        fig = plt.figure(figsize=(11, 8.5))
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
        ax.text(0.5, 0.965, f"Figure {i + 1}. {site} — self-consistent forecast vs. own ground truth",
                fontsize=13, fontweight="bold", ha="center", color=INK, transform=ax.transAxes)
        img_ax = fig.add_axes([0.03, 0.05, 0.94, 0.88])
        img_ax.imshow(img)
        img_ax.axis("off")
        r2_bits = ", ".join(f"{src} R²={get(site, src, 'R2'):.3f}" for src in SOURCES)
        ax.text(0.5, 0.025, r2_bits, fontsize=9, color="#5C6355", ha="center", transform=ax.transAxes)
        ax.text(0.5, 0.012, f"Page {3 + i} of 11", fontsize=8.5, color="#8B9382", ha="center",
                transform=ax.transAxes)
        pdf.savefig(fig); plt.close(fig)

    # ---------------- PAGE 10: analysis / findings ----------------
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.text(0.5, 0.95, "Analysis", fontsize=17, fontweight="bold", ha="center", color=INK, transform=ax.transAxes)

    y = 0.88
    y = wrap_text(ax, 0.07, y, "The conclusion changes under self-consistent scoring", size=13, bold=True, color=RED)
    y -= 0.012
    y = wrap_text(ax, 0.07, y,
        "At 6 of the 7 pixels tested, at least one ESM source's self-consistent R² is comparable to or "
        "higher than HiQ-LAI's (IPSL-CM6A-LR is the best-scoring source at 5 of 7 pixels). This is a "
        "materially different picture from the earlier cross-comparison against HiQ-LAI alone, which found "
        "ESM context underperforming on most folds. The two experiments are not contradictory: they answer "
        "different questions (can the model extrapolate within the data regime it was shown, vs. does "
        "that extrapolation end up closer to reality).")
    y -= 0.025
    y = wrap_text(ax, 0.07, y, "The one consistent exception: px050_shrubs_ne", size=13, bold=True, color=RED)
    y -= 0.012
    y = wrap_text(ax, 0.07, y,
        "Both ESM sources score poorly here even against their own ground truth (CESM2 R²=-0.018, "
        "IPSL-CM6A-LR R²=-0.551), while HiQ-LAI remains strong (R²=0.787). The accompanying figure "
        "(outputs/esm_lai_comparison/selfconsistent_figures/px050_shrubs_ne_selfconsistent.png) shows why: "
        "both ESMs' own simulated LAI at this arid/shrub grid cell is itself erratic (sharp jumps between "
        "~0 and ~1 with no stable seasonal shape), so the model cannot learn a reliable pattern to "
        "extrapolate, regardless of which year it is asked to forecast. This is a property of the ESM's own "
        "simulated vegetation dynamics at this location, not an artifact of how the comparison was framed.")
    y -= 0.025
    y = wrap_text(ax, 0.07, y, "evergreen/2012 revisited", size=13, bold=True, color=RED)
    y -= 0.012
    y = wrap_text(ax, 0.07, y,
        "Against its own ground truth, IPSL-CM6A-LR context achieves R²=0.878 at evergreen overall - "
        "its best result of any pixel - including the 2012 fold specifically. HiQ-LAI's own 2012 fold "
        "remains a severe failure (R²=-13.97, dominating its -2.925 mean despite a +0.706 median across "
        "the other 3 folds). This does not mean IPSL-CM6A-LR's 2012 LAI matches what actually happened in "
        "2012 (that was the first experiment's question); it means the model extrapolates IPSL-CM6A-LR's "
        "own simulated trajectory correctly.")

    ax.text(0.5, 0.04, "Page 10 of 11", fontsize=9, color="#8B9382", ha="center", transform=ax.transAxes)
    pdf.savefig(fig); plt.close(fig)

    # ---------------- PAGE 11: caveat ----------------
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.text(0.5, 0.95, "Analysis (continued)", fontsize=17, fontweight="bold", ha="center", color=INK, transform=ax.transAxes)

    y = 0.88
    y = wrap_text(ax, 0.07, y, "Caveat on interpreting a high self-consistent R²", size=13, bold=True, color=RED)
    y -= 0.012
    y = wrap_text(ax, 0.07, y,
        "A high score here measures forecastability of a given source's own simulated dynamics, not "
        "closeness to real-world outcomes. A very low-variance or near-degenerate series (e.g. CESM2's "
        "near-zero LAI at low_amplitude) can score well simply because there is little to get wrong - this "
        "is flagged, not a claim that CESM2 is a better real-world predictor there. For the same reason, a "
        "low self-consistent score at px050_shrubs_ne does not mean the model failed - it means that "
        "source's own simulated dynamics were themselves hard to forecast at that location. Self-consistent "
        "R² should be read alongside the data-quality comparison (page 2 of ESM_LAI_Investigation.pptx) "
        "and the per-pixel timeline figures, not in isolation.")

    ax.text(0.5, 0.04, "Page 11 of 11", fontsize=9, color="#8B9382", ha="center", transform=ax.transAxes)
    pdf.savefig(fig); plt.close(fig)

print(f"Saved {OUT_PDF}")
