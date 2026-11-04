# -*- coding: utf-8 -*-
"""
STEP 35 - Figure 1, the study area, redrawn in the same cartographic style as
every other map in the paper.

The submitted Fig. 1 was a separate ArcGIS export in its own style: different
colours, different type sizes, its own frame, and "Hydrographic network" where
the other maps now say "Hydrography". This rebuilds it from the same toolkit, so
the whole figure set reads as one system.

Layout follows the original: two locator insets on the left, the district map on
the right, with the 110 sampling points.

Country outline  : Natural Earth 1:50m admin-0 (public domain)
Rivers, places   : OpenStreetMap contributors, ODbL

Outputs FINAL/figures/Figure_01_study_area_arcgis.png / .pdf
"""
import json
import os

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle
from shapely.geometry import LineString, box

import carto_arcgis as C

CACHE = os.path.join(C.GIS, "_osm_cache")
SCALE = 1.15                      # 4.8 pt -> 5.5 pt
PT_FACE = "#FFE04D"               # sample points, as on the submitted figure
PT_EDGE = "#33322B"


def wide_rivers():
    """Named main stems over the basin, for the regional inset."""
    with open(os.path.join(CACHE, "wide_rivers.json"), encoding="utf-8") as f:
        js = json.load(f)
    rows = []
    for e in js["elements"]:
        g = e.get("geometry")
        if not g or len(g) < 2:
            continue
        rows.append({"name": (e.get("tags") or {}).get("name", ""),
                     "geometry": LineString([(p["lon"], p["lat"]) for p in g])})
    return gpd.GeoDataFrame(rows, crs="EPSG:4326")


def main():
    v = C.load_vectors()
    bnd = v["bnd"]
    pts = pd.read_csv(os.path.join(C.RES, "01_analysis_ready_dataset.csv"))

    world = gpd.read_file(os.path.join(CACHE, "ne_countries.geojson"))
    # Natural Earth carries Western Sahara as a separate polygon; the locator
    # shows the national territory as one shape, as the submitted figure did
    maroc = world[world["ADMIN"].str.contains("Morocco|Western Sahara",
                                              case=False, na=False)].dissolve()
    voisins = world[world["ADMIN"].str.contains(
        "Algeria|Mauritania|Spain|Portugal", case=False, na=False)]
    riv = wide_rivers()
    bnd_wgs = bnd.to_crs(4326)

    fig = plt.figure(figsize=(6.6, 3.28))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 2.72],
                          height_ratios=[1, 1],
                          left=0.008, right=0.992, top=0.988, bottom=0.012,
                          wspace=0.06, hspace=0.09)

    # ---------------------------------------------------------- inset: Morocco
    ax0 = fig.add_subplot(gs[0, 0])
    voisins.plot(ax=ax0, facecolor="#EFEFEC", edgecolor="#B4B4AE", lw=0.35)
    maroc.plot(ax=ax0, facecolor="#DCE6D5", edgecolor="#5A5A52", lw=0.55)
    b = bnd_wgs.total_bounds
    ax0.add_patch(Rectangle((b[0] - 0.6, b[1] - 0.5), b[2] - b[0] + 1.2,
                            b[3] - b[1] + 1.0, facecolor="none",
                            edgecolor="#D32F2F", lw=1.0, zorder=6))
    ax0.set_xlim(-13.5, -0.8)
    ax0.set_ylim(27.4, 36.2)
    ax0.set_aspect("equal")
    ax0.text(0.5, 0.955, "Morocco", transform=ax0.transAxes, ha="center",
             va="top", fontsize=5.4 * SCALE, style="italic", color="#3A3A34")
    for sp in ax0.spines.values():
        sp.set_linewidth(0.6)
    ax0.set_xticks([]); ax0.set_yticks([])

    # ------------------------------------------------- inset: regional context
    ax1 = fig.add_subplot(gs[1, 0])
    maroc.plot(ax=ax1, facecolor="#F4F4F0", edgecolor="#9A9A93", lw=0.45)
    riv.plot(ax=ax1, color=C.RIVER_MAIN, lw=0.55, zorder=4)
    bnd_wgs.plot(ax=ax1, facecolor="#D32F2F", edgecolor="#8E1F1F", lw=0.4,
                 zorder=6)
    ax1.set_xlim(-9.1, -5.2)
    ax1.set_ylim(31.4, 34.0)
    ax1.set_aspect("equal")
    ax1.text(0.5, 0.955, "Oum Er'Rbia basin", transform=ax1.transAxes,
             ha="center", va="top", fontsize=5.4 * SCALE, style="italic",
             color="#3A3A34")
    for sp in ax1.spines.values():
        sp.set_linewidth(0.6)
    ax1.set_xticks([]); ax1.set_yticks([])

    # ------------------------------------------------------------- main map
    ax = fig.add_subplot(gs[:, 1])
    bnd.plot(ax=ax, facecolor="#F6F5F0", edgecolor="none", zorder=2)
    C.base_layers(ax, scale=SCALE)
    ax.scatter(pts.x_m, pts.y_m, s=5.5, facecolor=PT_FACE, edgecolor=PT_EDGE,
               lw=0.35, zorder=11)
    C.finish(ax, scale=SCALE)
    C.legend_card(ax, scale=SCALE, fs=4.8, width=1.02,
                  markers=[("o", PT_FACE, PT_EDGE, "Soil samples")])

    C.save(fig, "Figure_01_study_area_arcgis", dpi=600)


if __name__ == "__main__":
    main()
