# Redo of esm_loyo_experiment.py addressing Prof. Wang's methodological
# objection from the last meeting: when the model is FED an ESM's simulated
# LAI as historical context, its forecast should be scored against THAT
# SAME ESM's own simulated value for the held-out year - not against
# HiQ-LAI. (Comparing an ESM-context forecast to HiQ-LAI conflates two
# different questions: "does ESM-LAI make the model's forecast look more
# like reality" vs. "does the model correctly extrapolate within the data
# regime it was actually shown.") This script evaluates each LAI source
# against ITS OWN ground truth:
#   - HiQ-LAI context  -> scored against real observed HiQ-LAI for the held-out year
#   - CESM2 context    -> scored against CESM2's own matched-grid-cell value
#   - IPSL-CM6A-LR ctx -> scored against IPSL's own matched-grid-cell value
# Climate covariates are always the real gridMET series throughout (unchanged
# from esm_loyo_experiment.py).
#
# Also extends from this project's original 3 pixels to 7 (adds 4 more from
# the already-selected, already-quality-filtered 70-pixel pool in
# data/processed/sites_phenology/, chosen for PFT diversity), per the
# request to check whether the conclusion holds up at more points.
#
# Saves per-step predictions (not just aggregate metrics), so a downstream
# script can plot the full actual-vs-forecast timeline per source.
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

import common_pipeline as cp
import esm_lai_sources as esm
import run_chronos2 as rc2

WINDOW_YEARS = 12
TEST_YEARS = {"CESM2": [2012, 2013, 2014, 2015], "IPSL-CM6A-LR": [2012, 2013, 2014]}
ALL_TEST_YEARS = sorted(set(y for ys in TEST_YEARS.values() for y in ys))
LAI_SOURCES = ["HiQ-LAI"] + list(esm.ESM_SOURCES.keys())

PROJECT_DIR = Path(__file__).resolve().parent.parent
SITES_DIR_ORIG = PROJECT_DIR / "data" / "processed" / "sites"
SITES_DIR_PHENOLOGY = PROJECT_DIR / "data" / "processed" / "sites_phenology"

SITES = {
    "low_amplitude": SITES_DIR_ORIG,
    "high_amplitude_deciduous": SITES_DIR_ORIG,
    "evergreen": SITES_DIR_ORIG,
    # 4 additional pixels, PFT-diverse, from the project's already-vetted 70-pixel pool
    "px004_trees_ne": SITES_DIR_PHENOLOGY,
    "px005_trees_bd": SITES_DIR_PHENOLOGY,
    "px011_grass_man": SITES_DIR_PHENOLOGY,
    "px050_shrubs_ne": SITES_DIR_PHENOLOGY,
}

OUTPUT_DIR = cp.OUTPUTS_ROOT / "esm_lai_comparison"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def monthly_climate_and_truth(site, site_dir):
    df = pd.read_csv(site_dir / f"{site}.csv", parse_dates=["date"])
    df = df.set_index("date").sort_index()
    monthly = df[cp.FEATURE_COLS + ["LAI"]].resample("MS").mean()
    lat, lon = float(df["lat"].iloc[0]), float(df["lon"].iloc[0])
    return monthly, lat, lon


def build_input(monthly_climate, lai_series, test_year, window_start_year):
    years = monthly_climate.index.year
    ctx_years = (years >= window_start_year) & (years < test_year)
    test_years_mask = years == test_year

    ctx_lai = lai_series.reindex(monthly_climate.index[ctx_years])
    if ctx_lai.isna().any():
        raise ValueError(f"Missing LAI months in context window {window_start_year}-{test_year - 1}")

    input_dict = {
        "target": ctx_lai.to_numpy(dtype="float32"),
        "past_covariates": {c: monthly_climate.loc[ctx_years, c].to_numpy(dtype="float32") for c in cp.FEATURE_COLS},
        "future_covariates": {c: monthly_climate.loc[test_years_mask, c].to_numpy(dtype="float32")
                               for c in cp.FEATURE_COLS},
    }
    test_dates = monthly_climate.index[test_years_mask]
    return input_dict, len(test_dates), test_dates


def main():
    pipeline = rc2.get_pipeline("cuda" if torch.cuda.is_available() else "cpu")
    metric_rows = []
    pred_rows = []

    for site, site_dir in SITES.items():
        monthly_climate, lat, lon = monthly_climate_and_truth(site, site_dir)
        hiq_lai_monthly = monthly_climate["LAI"]

        source_series = {"HiQ-LAI": hiq_lai_monthly}
        for model in esm.ESM_SOURCES:
            series, m_lat, m_lon = esm.get_monthly_series(model, lat, lon)
            source_series[model] = series

        for test_year in ALL_TEST_YEARS:
            window_start = test_year - WINDOW_YEARS
            for source in LAI_SOURCES:
                if source != "HiQ-LAI" and test_year not in TEST_YEARS[source]:
                    continue
                lai_series = source_series[source]
                try:
                    input_dict, pred_len, test_dates = build_input(monthly_climate, lai_series, test_year, window_start)
                except ValueError as e:
                    print(f"[skip] {site}/{test_year}/{source}: {e}")
                    continue

                # Ground truth for THIS source's own value at the held-out dates (self-consistent scoring).
                own_truth = lai_series.reindex(test_dates)
                if own_truth.isna().any():
                    print(f"[skip] {site}/{test_year}/{source}: source has no own value for held-out year")
                    continue
                ground_truth = own_truth.to_numpy(dtype="float32")

                t0 = time.time()
                pred = rc2.predict_with_pipeline(pipeline, input_dict, pred_len)
                elapsed = time.time() - t0

                mse = float(np.mean((ground_truth - pred) ** 2))
                m = cp.compute_metrics(ground_truth, pred)
                m["MSE"] = mse
                m.update(site=site, lai_source=source, test_year=test_year,
                         window_start=window_start, n_context=len(input_dict["target"]),
                         n_test=pred_len, elapsed_sec=round(elapsed, 1))
                metric_rows.append(m)
                print(f"[{site}/{test_year}/{source}] MSE={mse:.4f} R2={m['R2']:.4f} ({elapsed:.1f}s)")

                for d, a, p in zip(test_dates, ground_truth, pred):
                    pred_rows.append({"site": site, "lai_source": source, "test_year": test_year,
                                       "date": d, "actual": a, "predicted": p})

    metrics_df = pd.DataFrame(metric_rows)
    metrics_path = OUTPUT_DIR / "esm_selfconsistent_metrics.csv"
    metrics_df.to_csv(metrics_path, index=False)
    print(f"\nSaved {len(metrics_df)} metric rows to {metrics_path}")

    preds_df = pd.DataFrame(pred_rows)
    preds_path = OUTPUT_DIR / "esm_selfconsistent_predictions.csv"
    preds_df.to_csv(preds_path, index=False)
    print(f"Saved {len(preds_df)} prediction rows to {preds_path}")


if __name__ == "__main__":
    main()
