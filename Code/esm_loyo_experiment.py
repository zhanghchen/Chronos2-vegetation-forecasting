# Repeats this project's existing fixed-12-year-rolling-window forecasting
# design (see loyo_cv_chronos2.py), but swaps WHICH SERIES supplies the
# historical LAI context: real HiQ-LAI (the current baseline) vs. each of
# the two ESM land-hist LAI products (esm_lai_sources.py). Climate
# covariates are always the real gridMET series (per the project's actual
# request: only the LAI source changes, not the weather).
#
# Everything here runs at MONTHLY resolution (not HiQ's native 8-day), for
# two reasons: (1) the ESM products are monthly-native, and resampling HiQ
# down to monthly rather than the ESM up to 8-day avoids inventing
# sub-monthly ESM values that were never simulated; (2) it keeps the
# baseline and the two ESM runs on an identical per-step grid, so any
# difference in forecast accuracy is attributable to the LAI source, not a
# change in time-step granularity.
#
# Feasible test years are capped by each ESM's coverage (CESM2 land-hist
# ends 2015-12, IPSL-CM6A-LR land-hist ends 2014-12) - this project's usual
# 2012-2022 LOYO-CV span is not available here; see esm_lai_sources.py.
# Evaluation ground truth is always the REAL observed HiQ-LAI for the held-
# out year, never the ESM's own value for that year (the ESM is only used
# to build the training-window context, per this project's design).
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

OUTPUT_DIR = cp.OUTPUTS_ROOT / "esm_lai_comparison"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def monthly_climate_and_truth(site):
    df = cp.load_site_df(site)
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
        raise ValueError(f"Missing ESM LAI months in context window {window_start_year}-{test_year - 1}")

    input_dict = {
        "target": ctx_lai.to_numpy(dtype="float32"),
        "past_covariates": {c: monthly_climate.loc[ctx_years, c].to_numpy(dtype="float32") for c in cp.FEATURE_COLS},
        "future_covariates": {c: monthly_climate.loc[test_years_mask, c].to_numpy(dtype="float32")
                               for c in cp.FEATURE_COLS},
    }
    ground_truth = monthly_climate.loc[test_years_mask, "LAI"].to_numpy(dtype="float32")
    return input_dict, len(ground_truth), ground_truth


def main():
    pipeline = rc2.get_pipeline("cuda" if torch.cuda.is_available() else "cpu")
    rows = []

    for site in cp.SITES:
        monthly_climate, lat, lon = monthly_climate_and_truth(site)
        hiq_lai_monthly = monthly_climate["LAI"]

        esm_series = {}
        for model in esm.ESM_SOURCES:
            series, m_lat, m_lon = esm.get_monthly_series(model, lat, lon)
            esm_series[model] = series

        for test_year in ALL_TEST_YEARS:
            window_start = test_year - WINDOW_YEARS
            for source in LAI_SOURCES:
                if source != "HiQ-LAI" and test_year not in TEST_YEARS[source]:
                    continue
                lai_series = hiq_lai_monthly if source == "HiQ-LAI" else esm_series[source]
                try:
                    input_dict, pred_len, ground_truth = build_input(
                        monthly_climate, lai_series, test_year, window_start
                    )
                except ValueError as e:
                    print(f"[skip] {site}/{test_year}/{source}: {e}")
                    continue

                t0 = time.time()
                pred = rc2.predict_with_pipeline(pipeline, input_dict, pred_len)
                elapsed = time.time() - t0

                m = cp.compute_metrics(ground_truth, pred)
                m.update(site=site, lai_source=source, test_year=test_year,
                         window_start=window_start, n_context=len(input_dict["target"]),
                         n_test=pred_len, elapsed_sec=round(elapsed, 1))
                rows.append(m)
                print(f"[{site}/{test_year}/{source}] RMSE={m['RMSE']:.4f} R2={m['R2']:.4f} ({elapsed:.1f}s)")

    result = pd.DataFrame(rows)
    out_path = OUTPUT_DIR / "esm_loyo_results.csv"
    result.to_csv(out_path, index=False)
    print(f"\nSaved {len(result)} rows to {out_path}")


if __name__ == "__main__":
    main()
