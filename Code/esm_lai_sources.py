# Shared access layer for the two ESM-simulated LAI products used in this
# investigation, both pulled from the CMIP6 "land-hist" experiment (LS3MIP /
# Land Surface, Snow and Soil Moisture MIP): an offline run of the model's
# land component alone, forced by the same prescribed, near-observed GSWP3
# atmospheric forcing every model in this experiment shares - the one CMIP6
# experiment class where a given simulated year is actually meant to
# correspond to that real calendar year's weather (unlike a free-running
# "historical"/"ssp245" experiment, whose years are not synchronized to
# reality). This is why these two models were picked: not the single most
# "famous" CMIP6 models in the abstract, but the two most widely used,
# well-documented ESMs that (a) ran land-hist and (b) publish "lai" (Lmon)
# output openly on ESGF, so the comparison is reproducible from a public link.
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ESM_DIR = Path(__file__).resolve().parent.parent / "data" / "esm_lai" / "raw"

ESM_SOURCES = {
    "CESM2": {
        "file": ESM_DIR / "lai_Lmon_CESM2_land-hist_r1i1p1f1_gn_185001-201512.nc",
        "institution": "NCAR (USA)",
        "land_component": "CLM5 (Community Land Model v5)",
        "resolution": "~0.94 deg lat x 1.25 deg lon (~100 km)",
        "coverage": "1850-01 to 2015-12 (monthly)",
        "data_link": "https://esgf-node.ornl.gov/thredds/fileServer/css03_data/CMIP6/LS3MIP/NCAR/CESM2/"
                     "land-hist/r1i1p1f1/Lmon/lai/gn/v20190401/"
                     "lai_Lmon_CESM2_land-hist_r1i1p1f1_gn_185001-201512.nc",
        "derivation": "CLM5's prognostic phenology/carbon-allocation scheme, run offline forced by "
                      "GSWP3-based reconstructed meteorology (not satellite-retrieved; a physically "
                      "modeled quantity).",
    },
    "IPSL-CM6A-LR": {
        "file": ESM_DIR / "lai_Lmon_IPSL-CM6A-LR_land-hist_r1i1p1f1_gr_185001-201412.nc",
        "institution": "IPSL (France)",
        "land_component": "ORCHIDEE",
        "resolution": "~1.27 deg lat x 2.5 deg lon (~140 km)",
        "coverage": "1850-01 to 2014-12 (monthly)",
        "data_link": "https://esgf-node.ornl.gov/thredds/fileServer/css03_data/CMIP6/LS3MIP/IPSL/"
                     "IPSL-CM6A-LR/land-hist/r1i1p1f1/Lmon/lai/gr/v20190708/"
                     "lai_Lmon_IPSL-CM6A-LR_land-hist_r1i1p1f1_gr_185001-201412.nc",
        "derivation": "ORCHIDEE's dynamic vegetation/phenology module, run offline forced by the same "
                      "GSWP3-based meteorology protocol as CESM2's land-hist run.",
    },
}

_cache = {}


def get_monthly_series(model_name, lat, lon, start=None, end=None):
    """Nearest-neighbor-matched monthly LAI series for one ESM, plus the
    actual matched grid-cell lat/lon (always report what was actually used,
    since it snaps to a coarse grid)."""
    if model_name not in _cache:
        _cache[model_name] = xr.open_dataset(ESM_SOURCES[model_name]["file"])
    ds = _cache[model_name]

    lon_0_360 = lon % 360
    point = ds["lai"].sel(lat=lat, lon=lon_0_360, method="nearest")
    matched_lat, matched_lon = float(point["lat"].values), float(point["lon"].values)
    matched_lon_signed = matched_lon - 360 if matched_lon > 180 else matched_lon

    series = point.to_series()
    series.index = pd.PeriodIndex([pd.Period(str(t)[:7], freq="M") for t in series.index], name="date")
    series = series.groupby(level=0).mean()
    series.index = series.index.to_timestamp()
    if start is not None or end is not None:
        series = series.loc[start:end]
    return series, matched_lat, matched_lon_signed


def model_coverage_end(model_name):
    """Last calendar year with a full 12 months of data."""
    if model_name not in _cache:
        _cache[model_name] = xr.open_dataset(ESM_SOURCES[model_name]["file"])
    last_time = pd.Timestamp(str(_cache[model_name].time.values[-1])[:10])
    return last_time.year if last_time.month == 12 else last_time.year - 1
