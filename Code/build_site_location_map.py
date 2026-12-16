# Plots the 3 example pixels (evergreen, high_amplitude_deciduous,
# low_amplitude) on a CONUS map, for citing their approximate location -
# AND, since HiQ-LAI/CESM2/IPSL-CM6A-LR are on three different native
# grids, marks each data source's own actual matched grid-cell center
# per site (nearest-neighbor snap, via Code/esm_lai_sources.py), not a
# single shared coordinate. The three sources are NOT at identical
# lat/lon - the inset panels below show how far apart they actually are.
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "Code"))
from esm_lai_sources import get_monthly_series  # noqa: E402

OUT_PNG = PROJECT_DIR / "outputs" / "esm_lai_comparison" / "example_sites_map.png"

SITES = [
    ("evergreen", -82.43, 30.53, "Needleleaf evergreen forest", "#2F6F5E"),
    ("high_amplitude_deciduous", -84.48, 36.23, "Broadleaf deciduous forest", "#B5651D"),
    ("low_amplitude", -117.56, 37.53, "Natural grassland (Great Basin desert)", "#3A6EA5"),
]

SOURCE_STYLE = {
    "HiQ-LAI": dict(marker="o", color="#1C2119", label="HiQ-LAI (~1/24°, exact pixel)"),
    "CESM2": dict(marker="s", color="#C0392B", label="CESM2 (~100 km, nearest grid cell)"),
    "IPSL-CM6A-LR": dict(marker="^", color="#2E5EAA", label="IPSL-CM6A-LR (~140 km, nearest grid cell)"),
}


def km_dist(lat0, lon0, lat1, lon1):
    dlat_km = (lat1 - lat0) * 111.0
    dlon_km = (lon1 - lon0) * 111.0 * math.cos(math.radians(lat0))
    return math.hypot(dlat_km, dlon_km)


# gather each source's actual matched coordinate per site
points = {}  # site -> {"HiQ-LAI": (lat, lon), "CESM2": (lat, lon), ...}
for name, lon, lat, _, _ in SITES:
    pts = {"HiQ-LAI": (lat, lon)}
    for model in ["CESM2", "IPSL-CM6A-LR"]:
        _, mlat, mlon = get_monthly_series(model, lat, lon)
        pts[model] = (mlat, mlon)
    points[name] = pts

fig = plt.figure(figsize=(11.5, 9.2))
gs = fig.add_gridspec(2, 3, height_ratios=[1.35, 1], hspace=0.32, wspace=0.28)

# ---------------- top: CONUS overview ----------------
ax = fig.add_subplot(gs[0, :], projection=ccrs.PlateCarree())
ax.set_extent([-125, -66, 24, 50], crs=ccrs.PlateCarree())
ax.add_feature(cfeature.LAND.with_scale("50m"), facecolor="#F2F1EC")
ax.add_feature(cfeature.OCEAN.with_scale("50m"), facecolor="#E3EAF0")
ax.add_feature(cfeature.LAKES.with_scale("50m"), facecolor="#E3EAF0", edgecolor="#A9B3A0", linewidth=0.5)
ax.add_feature(cfeature.STATES.with_scale("50m"), edgecolor="#9AA296", linewidth=0.6)
ax.add_feature(cfeature.COASTLINE.with_scale("50m"), edgecolor="#6E7568", linewidth=0.8)
ax.add_feature(cfeature.BORDERS.with_scale("50m"), edgecolor="#6E7568", linewidth=0.8)

for i, (name, lon, lat, label, color) in enumerate(SITES, start=1):
    ax.plot(lon, lat, marker="o", markersize=12, color=color, markeredgecolor="white",
             markeredgewidth=1.5, transform=ccrs.PlateCarree(), zorder=5)
    ax.annotate(
        f"{i}  {name}\n({lat:.2f}°N, {abs(lon):.2f}°W)\n{label}",
        xy=(lon, lat), xytext=(10, 10), textcoords="offset points",
        fontsize=9.5, color="#1C2119",
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=color, lw=1.1, alpha=0.95),
        transform=ccrs.PlateCarree(), zorder=6,
    )
ax.set_title("Example Pixel Locations (CONUS overview - HiQ-LAI pixel shown; see zoom-ins below for per-source offsets)",
             fontsize=12.5, fontweight="bold", color="#1C2119", pad=10)

# ---------------- bottom: per-site zoom-in, showing each source's actual matched point ----------------
for i, (name, lon, lat, label, _color) in enumerate(SITES):
    ax = fig.add_subplot(gs[1, i])
    pts = points[name]
    lats = [p[0] for p in pts.values()]
    lons = [p[1] for p in pts.values()]
    span = max(max(lats) - min(lats), max(lons) - min(lons), 0.35) * 1.9
    clat, clon = sum(lats) / 3, sum(lons) / 3
    ax.set_xlim(clon - span, clon + span)
    ax.set_ylim(clat - span, clat + span)
    ax.set_aspect(1 / math.cos(math.radians(clat)))
    ax.grid(True, color="#DEE2D6", linewidth=0.6, zorder=0)

    for src, (plat, plon) in pts.items():
        st = SOURCE_STYLE[src]
        ax.scatter(plon, plat, marker=st["marker"], s=170, color=st["color"],
                    edgecolor="white", linewidth=1.3, zorder=5)
        if src != "HiQ-LAI":
            d = km_dist(lat, lon, plat, plon)
            ax.annotate(f"{d:.0f} km", xy=(plon, plat), xytext=(7, -4), textcoords="offset points",
                        fontsize=8.5, color=st["color"], fontweight="bold")

    ax.set_title(f"{i + 1}. {name}", fontsize=11.5, fontweight="bold", color="#1C2119")
    ax.set_xlabel("lon (°)", fontsize=8.5)
    if i == 0:
        ax.set_ylabel("lat (°)", fontsize=8.5)
    ax.tick_params(labelsize=8)

handles = [plt.Line2D([0], [0], marker=st["marker"], color="w", markerfacecolor=st["color"],
                       markeredgecolor="white", markersize=11, label=st["label"])
           for st in SOURCE_STYLE.values()]
fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=10.5, frameon=False,
           bbox_to_anchor=(0.5, -0.015))

fig.suptitle("", fontsize=1)  # keep layout stable
fig.savefig(OUT_PNG, dpi=160, bbox_inches="tight")
print(f"Saved {OUT_PNG}")
for name, _, _, _, _ in SITES:
    print(name, {k: (round(v[0], 3), round(v[1], 3)) for k, v in points[name].items()})
