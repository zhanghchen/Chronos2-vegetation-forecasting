# Plots the 3 example pixels (evergreen, high_amplitude_deciduous,
# low_amplitude) on a CONUS map, for citing their approximate location.
# Coordinates match Code/build_paper_latex_figures.py's PIXEL_COORDS.
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_PNG = PROJECT_DIR / "outputs" / "esm_lai_comparison" / "example_sites_map.png"

SITES = [
    ("evergreen", -82.43, 30.53, "Needleleaf evergreen forest", "#2F6F5E"),
    ("high_amplitude_deciduous", -84.48, 36.23, "Broadleaf deciduous forest", "#B5651D"),
    ("low_amplitude", -117.56, 37.53, "Natural grassland (Great Basin desert)", "#3A6EA5"),
]

fig = plt.figure(figsize=(10, 6.2))
ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
ax.set_extent([-125, -66, 24, 50], crs=ccrs.PlateCarree())
ax.add_feature(cfeature.LAND.with_scale("50m"), facecolor="#F2F1EC")
ax.add_feature(cfeature.OCEAN.with_scale("50m"), facecolor="#E3EAF0")
ax.add_feature(cfeature.LAKES.with_scale("50m"), facecolor="#E3EAF0", edgecolor="#A9B3A0", linewidth=0.5)
ax.add_feature(cfeature.STATES.with_scale("50m"), edgecolor="#9AA296", linewidth=0.6)
ax.add_feature(cfeature.COASTLINE.with_scale("50m"), edgecolor="#6E7568", linewidth=0.8)
ax.add_feature(cfeature.BORDERS.with_scale("50m"), edgecolor="#6E7568", linewidth=0.8)

for name, lon, lat, label, color in SITES:
    ax.plot(lon, lat, marker="o", markersize=11, color=color, markeredgecolor="white",
            markeredgewidth=1.5, transform=ccrs.PlateCarree(), zorder=5)
    ax.annotate(
        f"{name}\n({lat:.2f}°N, {abs(lon):.2f}°W)\n{label}",
        xy=(lon, lat), xytext=(10, 10), textcoords="offset points",
        fontsize=9.5, color="#1C2119",
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=color, lw=1.1, alpha=0.95),
        transform=ccrs.PlateCarree(), zorder=6,
    )

ax.set_title("Example Pixel Locations (CONUS)", fontsize=14, fontweight="bold", color="#1C2119", pad=12)
fig.tight_layout()
fig.savefig(OUT_PNG, dpi=160, bbox_inches="tight")
print(f"Saved {OUT_PNG}")
