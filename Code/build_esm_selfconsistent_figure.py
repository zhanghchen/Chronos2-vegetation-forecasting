# Builds, per pixel, a 3-row-stacked (HiQ-LAI / CESM2 / IPSL-CM6A-LR),
# shared-time-axis figure: each row's own full actual trajectory (continuous
# line, that source's native coverage) with the model's forecasted segments
# for every held-out year overlaid directly on top of it. Each source is
# scored against ITS OWN actual value (see esm_selfconsistent_experiment.py)
# - the metric annotated on each row is for that row's own data, never a
# cross-source comparison.
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import esm_lai_sources as esm

PROJECT_DIR = Path(__file__).resolve().parent.parent
SITES_DIR_ORIG = PROJECT_DIR / "data" / "processed" / "sites"
SITES_DIR_PHENOLOGY = PROJECT_DIR / "data" / "processed" / "sites_phenology"
OUT_DIR = PROJECT_DIR / "outputs" / "esm_lai_comparison" / "selfconsistent_figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SITES = {
    "low_amplitude": SITES_DIR_ORIG, "high_amplitude_deciduous": SITES_DIR_ORIG, "evergreen": SITES_DIR_ORIG,
    "px004_trees_ne": SITES_DIR_PHENOLOGY, "px005_trees_bd": SITES_DIR_PHENOLOGY,
    "px011_grass_man": SITES_DIR_PHENOLOGY, "px050_shrubs_ne": SITES_DIR_PHENOLOGY,
}
SOURCES = ["HiQ-LAI", "CESM2", "IPSL-CM6A-LR"]
SOURCE_COLORS = {"HiQ-LAI": "#1b5e20", "CESM2": "#b23a1f", "IPSL-CM6A-LR": "#2a5ea8"}
COVERAGE_END = {"HiQ-LAI": "2022-12-31", "CESM2": "2015-12-31", "IPSL-CM6A-LR": "2014-12-31"}

metrics = pd.read_csv(PROJECT_DIR / "outputs" / "esm_lai_comparison" / "esm_selfconsistent_metrics.csv")
preds = pd.read_csv(PROJECT_DIR / "outputs" / "esm_lai_comparison" / "esm_selfconsistent_predictions.csv",
                     parse_dates=["date"])


def hiq_monthly_for(site, site_dir):
    df = pd.read_csv(site_dir / f"{site}.csv", parse_dates=["date"]).set_index("date").sort_index()
    lat, lon = float(df["lat"].iloc[0]), float(df["lon"].iloc[0])
    return df["LAI"].resample("MS").mean(), lat, lon


def main():
    for site, site_dir in SITES.items():
        hiq_series, lat, lon = hiq_monthly_for(site, site_dir)
        series_by_source = {"HiQ-LAI": hiq_series}
        coords_by_source = {"HiQ-LAI": (lat, lon)}
        for model in esm.ESM_SOURCES:
            s, mlat, mlon = esm.get_monthly_series(model, lat, lon)
            series_by_source[model] = s
            coords_by_source[model] = (mlat, mlon)

        fig, axes = plt.subplots(3, 1, figsize=(13, 9), sharex=True)
        for ax, source in zip(axes, SOURCES):
            full_series = series_by_source[source].loc["2000-01-01":COVERAGE_END[source]]
            ax.plot(full_series.index, full_series.values, color=SOURCE_COLORS[source], lw=1.1, alpha=0.55,
                    label=f"{source} actual")

            sub_metrics = metrics[(metrics["site"] == site) & (metrics["lai_source"] == source)]
            sub_preds = preds[(preds["site"] == site) & (preds["lai_source"] == source)]
            for test_year in sorted(sub_preds["test_year"].unique()):
                seg = sub_preds[sub_preds["test_year"] == test_year].sort_values("date")
                ax.plot(seg["date"], seg["predicted"], color="black", lw=1.8, ls="--")
            mse_mean = sub_metrics["MSE"].mean()
            r2_mean = sub_metrics["R2"].mean()
            n = len(sub_metrics)
            clat, clon = coords_by_source[source]
            ax.set_ylabel(source, fontsize=10)
            ax.set_title(f"{source}  (lat={clat:.3f}, lon={clon:.3f})  |  mean MSE={mse_mean:.4f}, mean R²={r2_mean:.3f} "
                         f"(n={n} folds, own ground truth)", fontsize=10, loc="left")
            ax.legend(loc="upper left", fontsize=8, handles=[
                plt.Line2D([0], [0], color=SOURCE_COLORS[source], alpha=0.55, label=f"{source} actual"),
                plt.Line2D([0], [0], color="black", ls="--", label="Chronos-2 forecast (held-out folds)"),
            ])

        axes[-1].set_xlabel("Date")
        fig.suptitle(f"{site}\neach row uses that source's own matched grid cell (lat/lon per row, not identical across rows) "
                     f"and is scored against its own ground truth", fontsize=11)
        fig.tight_layout(rect=[0, 0, 1, 0.92])
        out_path = OUT_DIR / f"{site}_selfconsistent.png"
        fig.savefig(out_path, dpi=150)
        plt.close(fig)
        print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
