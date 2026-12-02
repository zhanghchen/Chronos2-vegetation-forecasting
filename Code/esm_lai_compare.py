# Compares HiQ-LAI (satellite-derived, observed) against two widely-used
# ESM land-hist LAI products (CESM2/CLM5 and IPSL-CM6A-LR/ORCHIDEE; see
# esm_lai_sources.py for why these two and why "land-hist" specifically) at
# the project's 3 pixels. Produces one lat/lon-labeled figure and one
# quantitative summary table per metric; draws no conclusion in the script
# itself - that's left to the reader of the numbers.
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import esm_lai_sources as esm

PROJECT_DIR = Path(__file__).resolve().parent.parent
SITES_DIR = PROJECT_DIR / "data" / "processed" / "sites"
OUT_DIR = PROJECT_DIR / "outputs" / "esm_lai_comparison"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SITES = ["low_amplitude", "high_amplitude_deciduous", "evergreen"]
MODELS = ["CESM2", "IPSL-CM6A-LR"]
MODEL_COLORS = {"CESM2": "#b23a1f", "IPSL-CM6A-LR": "#2a5ea8"}
OVERLAP_START, OVERLAP_END = "2000-01-01", "2014-12-31"  # common coverage of both ESMs


def load_hiq_monthly(site):
    df = pd.read_csv(SITES_DIR / f"{site}.csv", parse_dates=["date"])
    df = df.set_index("date").sort_index()
    monthly = df["LAI"].resample("MS").mean()
    lat, lon = float(df["lat"].iloc[0]), float(df["lon"].iloc[0])
    return monthly, lat, lon


def residual_noise_fraction(s):
    clim = s.groupby(s.index.month).transform("mean")
    resid = s - clim
    std = s.std()
    return resid.std() / std if std > 1e-6 else float("nan")


def main():
    summary_rows = []
    fig, axes = plt.subplots(len(SITES), 1, figsize=(12, 11), sharex=True)

    for ax, site in zip(axes, SITES):
        hiq_monthly, hiq_lat, hiq_lon = load_hiq_monthly(site)
        hiq_monthly = hiq_monthly.loc[OVERLAP_START:OVERLAP_END]
        l_hiq, = ax.plot(hiq_monthly.index, hiq_monthly.values, color="#1b5e20", lw=1.4, label="HiQ-LAI (observed)")
        lines = [l_hiq]
        ax2 = ax.twinx()
        title_parts = [f"{site}  |  HiQ-LAI pixel ({hiq_lat:.3f}N, {hiq_lon:.3f}E)"]

        for model in MODELS:
            series, m_lat, m_lon = esm.get_monthly_series(model, hiq_lat, hiq_lon, OVERLAP_START, OVERLAP_END)
            both = pd.DataFrame({"hiq": hiq_monthly, "esm": series}).dropna()
            corr = both["hiq"].corr(both["esm"]) if len(both) > 2 else float("nan")
            annual = both.resample("YS").mean()
            annual_anom_corr = (annual["hiq"] - annual["hiq"].mean()).corr(annual["esm"] - annual["esm"].mean()) \
                if len(annual) > 2 else float("nan")
            dist_km = np.sqrt(((m_lat - hiq_lat) * 111.0) ** 2 +
                               ((m_lon - hiq_lon) * 111.0 * np.cos(np.radians(hiq_lat))) ** 2)

            summary_rows.append({
                "site": site, "esm_model": model, "hiq_lat": hiq_lat, "hiq_lon": hiq_lon,
                "esm_matched_lat": round(m_lat, 3), "esm_matched_lon": round(m_lon, 3),
                "esm_cell_distance_km": round(dist_km, 1), "n_months_overlap": len(both),
                "monthly_corr": round(corr, 3), "annual_mean_anomaly_corr": round(annual_anom_corr, 3),
                "hiq_mean": round(both["hiq"].mean(), 3), "esm_mean": round(both["esm"].mean(), 3),
                "hiq_std": round(both["hiq"].std(), 3), "esm_std": round(both["esm"].std(), 3),
                "hiq_relative_noise_fraction": round(residual_noise_fraction(both["hiq"]), 3),
                "esm_relative_noise_fraction": round(residual_noise_fraction(both["esm"]), 3)
                if both["esm"].std() > 1e-6 else float("nan"),
            })

            l, = ax2.plot(series.index, series.values, color=MODEL_COLORS[model], lw=1.2, ls="--",
                           label=f"{model} (ESM-simulated)")
            lines.append(l)
            title_parts.append(f"{model} cell ({m_lat:.2f}N, {m_lon:.2f}E, ~{dist_km:.0f} km away)")

        ax.set_ylabel("HiQ-LAI", color="#1b5e20")
        ax2.set_ylabel("ESM LAI")
        ax.set_title("  vs.  ".join(title_parts), fontsize=9)
        ax.legend(handles=lines, loc="upper left", fontsize=8)
        ax.axvspan(pd.Timestamp("2012-01-01"), pd.Timestamp("2012-12-31"), color="grey", alpha=0.15)

    axes[-1].set_xlabel("Date (shaded band = 2012, the LOYO-CV drought year already flagged for `evergreen`)")
    fig.suptitle("HiQ-LAI (observed) vs. two ESM land-hist LAI products, 2000-2014 common overlap, all 3 pixels",
                 fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(OUT_DIR / "hiq_vs_esm_lai_comparison.png", dpi=150)
    print(f"Saved figure to {OUT_DIR / 'hiq_vs_esm_lai_comparison.png'}")

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(OUT_DIR / "hiq_vs_esm_lai_summary.csv", index=False)
    print("\n" + summary.to_string(index=False))
    print(f"\nSaved summary to {OUT_DIR / 'hiq_vs_esm_lai_summary.csv'}")


if __name__ == "__main__":
    main()
