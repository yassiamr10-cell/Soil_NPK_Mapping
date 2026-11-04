"""Create the documented 10-m agricultural-eligibility mask used for R4.

The supplied BM_landmask.tif carries ESA WorldCover-coded band 4.  We retain
tree cover (10: documented orchards), grassland (30: forage/alfalfa), and
cropland (40), and exclude shrubland, built-up land, bare/sparsely vegetated
land, water and wetland classes.  The output is aligned exactly to the
Sentinel-2 mapping grid and includes an area summary.
"""
from pathlib import Path
import os
import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling

ROOT = Path(os.environ.get("BENIMOUSSA_ARTICLE_ROOT", r"D:\Doctorat\article1"))
SRC = ROOT / "gee_v2" / "BM_landmask.tif"
TEMPLATE = ROOT / "covariates_clipped" / "B2_2024_11.tif"
OUT = ROOT / "outputs_fast" / "FINAL" / "data" / "ESA_WorldCover_agricultural_eligibility_10m.tif"
SUMMARY = ROOT / "outputs_fast" / "FINAL" / "results" / "03_landcover_eligibility_summary.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)

with rasterio.open(SRC) as s, rasterio.open(TEMPLATE) as t:
    lc = np.full((t.height, t.width), 0, np.float32)
    reproject(
        source=rasterio.band(s, 4), destination=lc,
        src_transform=s.transform, src_crs=s.crs,
        dst_transform=t.transform, dst_crs=t.crs,
        resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=0,
    )
    eligible = np.isin(lc, [10, 30, 40]).astype(np.uint8)
    profile = t.profile.copy()
    profile.update(dtype="uint8", count=1, nodata=0, compress="deflate")
    with rasterio.open(OUT, "w", **profile) as d:
        d.write(eligible, 1)
        d.set_band_description(1, "ESA WorldCover agricultural eligibility: tree cover, grassland, cropland")
    # Geographic grid: calculate the same local pixel area convention used by maps.
    lat = (t.bounds.bottom + t.bounds.top) / 2
    px_ha = (t.res[0] * 111320 * np.cos(np.radians(lat))) * (t.res[1] * 110574) / 1e4

classes = {10: "Tree cover (retained for orchards)", 20: "Shrubland", 30: "Grassland (retained for forage)",
           40: "Cropland", 50: "Built-up", 60: "Bare / sparse vegetation", 80: "Permanent water", 90: "Herbaceous wetland"}
rows = []
for code, label in classes.items():
    n = int((lc == code).sum())
    rows.append({"worldcover_code": code, "class": label, "pixels": n, "area_ha": n * px_ha,
                 "eligible_for_mapping": code in (10, 30, 40)})
rows += [
    {"worldcover_code": "all", "class": "District valid mapping grid", "pixels": int((lc > 0).sum()),
     "area_ha": int((lc > 0).sum()) * px_ha, "eligible_for_mapping": False},
    {"worldcover_code": "eligible", "class": "Agricultural eligibility mask", "pixels": int(eligible.sum()),
     "area_ha": int(eligible.sum()) * px_ha, "eligible_for_mapping": True},
]
pd.DataFrame(rows).to_csv(SUMMARY, index=False)
print(OUT)
print(SUMMARY)
