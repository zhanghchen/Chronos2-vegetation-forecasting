# Builds the per-site, per-fold R2 comparison figure (HiQ-LAI baseline vs.
# each ESM-context run) from esm_loyo_experiment.py's output, for use in the
# slide deck. Neutral presentation - grouped bars, no annotation claiming a
# winner.
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULTS_CSV = PROJECT_DIR / "outputs" / "esm_lai_comparison" / "esm_loyo_results.csv"
OUT_DIR = PROJECT_DIR / "presentations" / "ESM_LAI_Investigation" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SOURCE_COLORS = {"HiQ-LAI": "#1b5e20", "CESM2": "#b23a1f", "IPSL-CM6A-LR": "#2a5ea8"}
SITES = ["low_amplitude", "high_amplitude_deciduous", "evergreen"]


PANEL_YLIM = {"low_amplitude": (-3.2, 1.3), "high_amplitude_deciduous": (0.0, 1.1), "evergreen": (-3.2, 1.3)}


def main():
    df = pd.read_csv(RESULTS_CSV)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
    for ax, site in zip(axes, SITES):
        sub = df[df["site"] == site]
        years = sorted(sub["test_year"].unique())
        sources = ["HiQ-LAI", "CESM2", "IPSL-CM6A-LR"]
        x = np.arange(len(years))
        width = 0.26
        ylo, yhi = PANEL_YLIM[site]
        for i, source in enumerate(sources):
            vals = [sub[(sub["test_year"] == y) & (sub["lai_source"] == source)]["R2"].values for y in years]
            vals = [v[0] if len(v) else np.nan for v in vals]
            bars = ax.bar(x + (i - 1) * width, np.clip(vals, ylo, yhi), width, label=source,
                           color=SOURCE_COLORS[source])
            # Label any bar clipped by the panel's y-range with its real value, so nothing is hidden.
            for xi, v in zip(x + (i - 1) * width, vals):
                if not np.isnan(v) and (v < ylo or v > yhi):
                    y_label = ylo + 0.08 if v < ylo else yhi - 0.12
                    va = "bottom" if v < ylo else "top"
                    ax.text(xi, y_label, f"{v:.1f}", ha="center", va=va, fontsize=7.5, rotation=90, color="white")
        ax.axhline(0, color="grey", lw=0.8)
        ax.set_ylim(ylo, yhi)
        ax.set_xticks(x); ax.set_xticklabels(years)
        ax.set_title(site, fontsize=11)
        ax.set_xlabel("Held-out test year")
    axes[0].set_ylabel("R² (monthly forecast vs. real observed HiQ-LAI)")
    axes[0].legend(loc="lower left", fontsize=9)
    fig.suptitle("Zero-shot Chronos-2 forecast accuracy, by LAI source used for historical context\n"
                 "(axes clipped per panel for readability; true value labeled in white where a bar is clipped)",
                 fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(OUT_DIR / "esm_loyo_r2_by_fold.png", dpi=150)
    print(f"Saved {OUT_DIR / 'esm_loyo_r2_by_fold.png'}")

    # Mean AND median per site/source for the deck table - mean alone is dominated by the
    # single extreme evergreen/2012 fold, so report both rather than picking the flattering one.
    summary = df.groupby(["site", "lai_source"])["R2"].agg(["mean", "median", "count"]).reset_index()
    summary.to_csv(OUT_DIR.parent / "esm_loyo_mean_r2_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
