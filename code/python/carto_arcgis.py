# -*- coding: utf-8 -*-
"""
Shared cartography toolkit - ArcGIS layout of the originally submitted figures.

Every map figure in the paper is drawn through these helpers so that the frame,
graticule, legend card, river network, north arrow and scale bar are identical
across figures. The legend is a compact card in the upper-left corner: a symbol
block (cities / hydrographic network / district) followed either by a class list
or by a small vertical colour ramp.

Used by:
    22_figure_fertility_classes_arcgis.py   (classified maps)
    23_figures_maps_arcgis.py               (continuous, uncertainty, AOA, design)
"""
import os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle, Polygon as MplPoly
import matplotlib.patheffects as pe
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
import geopandas as gpd
from shapely.geometry import box, Point
from shapely.ops import linemerge, unary_union

# --------------------------------------------------------------------- paths
REPO = Path(__file__).resolve().parents[2]
ARCHIVE_ROOT = Path(os.environ.get(
    "BENIMOUSSA_ARTICLE_ROOT", REPO.parent / "04_Companion_Raster_Archive"))
BASE = ARCHIVE_ROOT / "outputs_fast"
FINAL = BASE / "FINAL"
MAPS = FINAL / "maps"
FIG = REPO / "outputs" / "figures"
RES = REPO / "data" / "soil"
GIS = REPO / "data" / "spatial" / "basemap"
SHP = REPO / "data" / "spatial" / "Beni_Moussa.shp"

DST_EPSG = 26191                       # Merchich / Nord Maroc

# --------------------------------------------------------------- map framing
# Matched to the submitted figure: the printed graticule labels sit in the same
# relative positions, but the panel keeps a true 1:1 aspect ratio.
X0, X1 = 344500.0, 410000.0
Y0, Y1 = 172000.0, 215600.0
XTICKS = [359800, 379800, 399800]
YTICKS = [179900, 199900]
PANEL = ["(a)", "(b)", "(c)", "(d)"]

# ------------------------------------------------------------------- palette
# class colours sampled pixel-by-pixel from the submitted figure's legend
CLS_NAME = ["Very low", "Low", "Medium", "High"]
CLS_COL = ["#1B6F1A", "#ACC81B", "#FEC219", "#FE3B1A"]
GREY_OUT = "#C9C9C9"

# continuous ramp built from the same four colours, so the stretched maps and
# the classified maps read as one system
CMAP_FERT = LinearSegmentedColormap.from_list("fert", CLS_COL)
# a deliberately different ramp for quantities that are not nutrient content
CMAP_UNC = LinearSegmentedColormap.from_list(
    "unc", ["#F3F0F7", "#C6C0DD", "#8C79BE", "#5B3794", "#2E1259"])

RIVER_MAIN = "#3C90CE"
RIVER_MINOR = "#79B4DE"
RIVER_LABEL = "#2277BE"
INK = "#000000"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.linewidth": 0.7, "axes.edgecolor": INK,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.04,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


# ------------------------------------------------------------------ raster IO
def reproject_display(path, maxpx=2400, resampling=Resampling.nearest):
    """Reproject a raster to DST_EPSG and downsample it for display."""
    with rasterio.open(path) as src:
        tr, w, h = calculate_default_transform(
            src.crs, f"EPSG:{DST_EPSG}", src.width, src.height, *src.bounds)
        if w > maxpx:
            sc = maxpx / w
            w, h = int(w * sc), max(1, int(h * sc))
            tr = rasterio.Affine(tr.a / sc, tr.b, tr.c, tr.d, tr.e / sc, tr.f)
        dst = np.full((h, w), np.nan, np.float32)
        reproject(rasterio.band(src, 1), dst,
                  src_transform=src.transform, src_crs=src.crs,
                  dst_transform=tr, dst_crs=f"EPSG:{DST_EPSG}",
                  resampling=resampling, src_nodata=np.nan, dst_nodata=np.nan)
    left, top = tr.c, tr.f
    return dst, (left, left + tr.a * w, top + tr.e * h, top)


def stretch(arr, lo=2.0, hi=98.0):
    """Percentile stretch limits, ignoring NaN. ArcGIS's default display rule."""
    v = arr[np.isfinite(arr)]
    return float(np.percentile(v, lo)), float(np.percentile(v, hi))


def nice_ticks(vmin, vmax, n=4):
    """Round tick values spanning the stretch, for the legend ramp."""
    raw = np.linspace(vmin, vmax, n)
    span = vmax - vmin
    step = 10 ** np.floor(np.log10(span / n)) if span > 0 else 1
    return [round(v / step) * step for v in raw]


# ------------------------------------------------------------- vector layers
_CACHE = {}


def load_vectors():
    """District boundary, clipped hydrography and labelled settlements."""
    if _CACHE:
        return _CACHE
    bnd = gpd.read_file(SHP).to_crs(DST_EPSG)
    hyd = gpd.read_file(os.path.join(GIS, "hydro_network.gpkg"))
    pls = gpd.read_file(os.path.join(GIS, "settlements.gpkg"))
    frame = gpd.GeoDataFrame(geometry=[box(X0, Y0, X1, Y1)], crs=DST_EPSG)
    hyd = gpd.clip(hyd, frame)
    _CACHE.update(bnd=bnd,
                  net=hyd[(~hyd.is_main) & (hyd.waterway != "canal")],
                  main=hyd[hyd.is_main],
                  cities=pls[pls.label != ""].copy())
    return _CACHE


# ------------------------------------------------------------- map furniture
def graticule(ax, fs=5.0, scale=1.0):
    ax.set_xticks(XTICKS)
    ax.set_yticks(YTICKS)
    ax.set_xticklabels([f"{v:.0f}" for v in XTICKS], fontsize=fs * scale)
    ax.set_yticklabels([f"{v:.0f}" for v in YTICKS], fontsize=fs * scale, rotation=90,
                       va="center")
    ax.tick_params(axis="both", which="both", direction="out",
                   length=2.0, width=0.6, pad=1.4,
                   top=True, bottom=True, left=True, right=True,
                   labeltop=True, labelbottom=True,
                   labelleft=True, labelright=True)
    for v in XTICKS:
        ax.axvline(v, color="#B9B9B9", lw=0.28, zorder=1.5)
    for v in YTICKS:
        ax.axhline(v, color="#B9B9B9", lw=0.28, zorder=1.5)


def scale_bar(ax, loc=(0.048, 0.055), length_km=10, n_seg=2, scale=1.0):
    """Black-and-white bar reading 0 / 5 / 10 Km, as on the submitted figure."""
    L = length_km * 1000.0
    bx = X0 + loc[0] * (X1 - X0)
    by = Y0 + loc[1] * (Y1 - Y0)
    hgt = 0.020 * (Y1 - Y0)
    seg = L / n_seg
    for i in range(n_seg):
        ax.add_patch(Rectangle((bx + i * seg, by), seg, hgt,
                               facecolor=INK if i % 2 == 0 else "white",
                               edgecolor=INK, lw=0.55, zorder=14))
    for frac, lab in [(0.0, "0"), (0.5, f"{length_km // 2}"), (1.0, f"{length_km}")]:
        ax.text(bx + frac * L, by - hgt * 0.45, lab, ha="center", va="top",
                fontsize=5.6 * scale, color=INK, zorder=14)
    ax.text(bx + L * 1.06, by + hgt * 0.5, "Km", ha="left", va="center",
            fontsize=5.8 * scale, color=INK, zorder=14)


def north_arrow(ax, loc=(0.965, 0.90), scale=1.0):
    cx = X0 + loc[0] * (X1 - X0)
    cy = Y0 + loc[1] * (Y1 - Y0)
    s = 0.075 * (Y1 - Y0)
    w = s * 0.20
    ax.add_patch(MplPoly([[cx, cy + s], [cx - w, cy - s * 0.55],
                          [cx, cy - s * 0.18], [cx + w, cy - s * 0.55]],
                         closed=True, facecolor=INK, edgecolor=INK,
                         lw=0.4, zorder=14))
    ax.text(cx, cy + s * 1.12, "N", ha="center", va="bottom", fontsize=6.2 * scale,
            color=INK, zorder=14)


def label_along(ax, geom, anchor, text, fontsize=6.6, offset=(0, 700)):
    """Place a river label on the line, rotated to the local tangent."""
    line = geom if geom.geom_type == "LineString" else linemerge(unary_union(geom))
    if line.geom_type == "MultiLineString":
        line = max(line.geoms, key=lambda g: g.length)
    d = line.project(Point(anchor))
    d = min(max(d, line.length * 0.02), line.length * 0.98)
    p0 = line.interpolate(max(d - line.length * 0.03, 0))
    p1 = line.interpolate(min(d + line.length * 0.03, line.length))
    p = line.interpolate(d)
    ang = np.degrees(np.arctan2(p1.y - p0.y, p1.x - p0.x))
    ang = ang - 180 if ang > 90 else (ang + 180 if ang < -90 else ang)
    ax.text(p.x + offset[0], p.y + offset[1], text, rotation=ang,
            rotation_mode="anchor", ha="center", va="bottom",
            fontsize=fontsize, style="italic", fontweight="bold",
            color=RIVER_LABEL, zorder=12,
            path_effects=[pe.withStroke(linewidth=1.6, foreground="white")])


RIVER_ANCHORS = [("Oum Er'Rbia River", (392000, 203500)),
                 ("Derna River", (405000, 207300)),
                 ("Day River", (398500, 196600))]


def base_layers(ax, cities=True, scale=1.0):
    """Hydrography, district outline and labelled settlements."""
    v = load_vectors()
    v["net"].plot(ax=ax, color=RIVER_MINOR, lw=0.32, zorder=8)
    v["main"].plot(ax=ax, color=RIVER_MAIN, lw=1.05, zorder=9)
    v["bnd"].boundary.plot(ax=ax, color=INK, lw=0.7, zorder=10)
    if cities:
        c = v["cities"]
        ax.scatter(c.geometry.x, c.geometry.y, s=3.2, color=INK, zorder=11)
        for _, r in c.iterrows():
            dy = 620 if r.label == "Fkih Ben Salah" else 780
            ax.text(r.geometry.x, r.geometry.y + dy, r.label, ha="center",
                    va="bottom", fontsize=5.4 * scale, color=INK, zorder=12,
                    path_effects=[pe.withStroke(linewidth=1.5, foreground="white")])
    for stem, anchor in RIVER_ANCHORS:
        g = v["main"][v["main"].stem == stem]
        if len(g):
            label_along(ax, unary_union(g.geometry.values), anchor, stem,
                        fontsize=6.6 * scale)


def finish(ax, panel=None, scale=1.0):
    """Frame, graticule and the fixed furniture. Call after all layers."""
    ax.set_xlim(X0, X1)
    ax.set_ylim(Y0, Y1)
    ax.set_aspect("equal")
    graticule(ax, scale=scale)
    scale_bar(ax, scale=scale)
    north_arrow(ax, scale=scale)
    if panel:
        ax.text(0.978, 0.035, panel, transform=ax.transAxes, ha="right",
                va="bottom", fontsize=7.4 * scale, fontweight="bold", color=INK,
                zorder=16,
                path_effects=[pe.withStroke(linewidth=2.0, foreground="white")])


# ------------------------------------------------------------- legend card
# Card geometry is specified in INCHES, not in axes fractions, so the card keeps
# the same physical size (and the same relation to the point sizes of its text)
# whether it sits in a narrow three-panel strip or a full-width single panel.
# Tuned against the submitted figure: its card is 23 % of the panel width and
# 41 % of its height. Do not enlarge these - the card is meant to read as a
# small inset, never as a second panel.
PAD = 0.050          # inner padding
ROW = 0.128          # row pitch
CARD_W = 0.95        # default card width
SW, SH = 0.170, 0.082        # class swatch
SYM_CX = 0.105       # symbol column centre, from card left
LABEL_DX = 0.330     # label column left, from card left
HEAD_H = 0.076       # "Legend" title row
TITLE_H = 0.142      # symbology header row
BAR_W, BAR_H = 0.195, 0.360  # colour ramp
BAR_GAP_T, BAR_GAP_B = 0.092, 0.036
TICK_LEN, TICK_DX = 0.042, 0.072


def _axes_inches(ax):
    """Size of the *drawn* axes in inches, after the equal-aspect shrink."""
    fw, fh = ax.figure.get_size_inches()
    pos = ax.get_position()
    wbox, hbox = pos.width * fw, pos.height * fh
    ratio = (X1 - X0) / (Y1 - Y0)
    if wbox / hbox > ratio:
        return hbox * ratio, hbox
    return wbox, wbox / ratio


def legend_card(ax, header=None, *, classes=None, ramp=None, extra=(),
                symbols=True, markers=(), width=CARD_W, ncol=1, fs=4.8,
                scale=1.0, x=0.022, y_top=0.975):
    """
    ArcGIS-style legend card drawn in the upper-left corner.

    header  : title above the symbology, e.g. "N (mg kg-1)"
    classes : [(colour, label), ...] drawn as swatch rows
    ramp    : dict(cmap=, vmin=, vmax=, ticks=[...], fmt=callable, mark=value)
    extra   : [(colour, label), ...] appended after the symbology
    symbols : include the Cities / Hydrographic network / Beni Moussa block
    ncol    : column count for `classes` (use 2 for long class lists)
    width   : card width in inches
    """
    AW, AH = _axes_inches(ax)
    fx = lambda v: v * scale / AW       # inches -> x axes-fraction
    fy = lambda v: v * scale / AH       # inches -> y axes-fraction

    n_sym = (3 if symbols else 0) + len(markers)
    n_cls = int(np.ceil(len(classes) / ncol)) if classes else 0
    h_in = (2 * PAD + (HEAD_H if symbols else 0) + n_sym * ROW
            + (TITLE_H if header else 0) + n_cls * ROW
            + ((BAR_GAP_T + BAR_H + BAR_GAP_B) if ramp else 0)
            + len(extra) * ROW)

    ax.add_patch(Rectangle((x, y_top - fy(h_in)), fx(width), fy(h_in),
                           transform=ax.transAxes, facecolor="white",
                           edgecolor=INK, lw=0.55, zorder=15))
    yy = y_top - fy(PAD)

    def swatch(cx_in, cy, colour, edge="#4D4D4D", lw=0.3):
        ax.add_patch(Rectangle((x + fx(cx_in - SW / 2), cy - fy(SH / 2)),
                               fx(SW), fy(SH), transform=ax.transAxes,
                               facecolor=colour, edgecolor=edge, lw=lw,
                               zorder=16))

    if symbols:
        yy -= fy(HEAD_H)
        ax.text(x + fx(PAD), yy, "Legend", transform=ax.transAxes, fontsize=5.9 * scale,
                fontweight="bold", va="center", ha="left", zorder=16)
        yy -= fy(ROW)
        ax.plot([x + fx(SYM_CX)], [yy], marker="o", ms=1.6, color=INK,
                transform=ax.transAxes, zorder=16, clip_on=False)
        ax.text(x + fx(LABEL_DX), yy, "Cities", transform=ax.transAxes,
                fontsize=fs, va="center", zorder=16)
        yy -= fy(ROW)
        ax.plot([x + fx(SYM_CX - SW / 2), x + fx(SYM_CX + SW / 2)], [yy, yy],
                color=RIVER_MAIN, lw=0.7, transform=ax.transAxes, zorder=16,
                clip_on=False)
        ax.text(x + fx(LABEL_DX), yy, "Hydrography", transform=ax.transAxes,
                fontsize=fs, va="center", zorder=16)
        for mk, fc, ec, lab in markers:
            yy -= fy(ROW)
            ax.plot([x + fx(SYM_CX)], [yy], marker=mk, ms=2.6 * scale,
                    markerfacecolor=fc, markeredgecolor=ec, markeredgewidth=0.4,
                    linestyle="none", transform=ax.transAxes, zorder=16,
                    clip_on=False)
            ax.text(x + fx(LABEL_DX), yy, lab, transform=ax.transAxes,
                    fontsize=fs, va="center", zorder=16)
        yy -= fy(ROW)
        swatch(SYM_CX, yy, "white", edge=INK, lw=0.8)
        ax.text(x + fx(LABEL_DX), yy, "Beni Moussa", transform=ax.transAxes,
                fontsize=fs, va="center", zorder=16)

    if header:
        yy -= fy(TITLE_H)
        ax.text(x + fx(PAD), yy, header, transform=ax.transAxes, fontsize=5.6 * scale,
                fontweight="bold", va="center", zorder=16)

    if classes:
        col_w = (width - 2 * PAD) / ncol
        y_start = yy
        for i, (col, lab) in enumerate(classes):
            r, c = i % n_cls, i // n_cls
            cy = y_start - (r + 1) * fy(ROW)
            if ncol == 1:
                cx_in, lab_in = SYM_CX, LABEL_DX
            else:
                cx_in = PAD + c * col_w + SW / 2
                lab_in = PAD + c * col_w + SW + 0.055
            swatch(cx_in, cy, col)
            ax.text(x + fx(lab_in), cy, lab, transform=ax.transAxes,
                    fontsize=fs, va="center", zorder=16)
        yy = y_start - n_cls * fy(ROW)

    if ramp:
        bx, by = x + fx(PAD + 0.02), yy - fy(BAR_GAP_T + BAR_H)
        cax = ax.inset_axes([bx, by, fx(BAR_W), fy(BAR_H)],
                            transform=ax.transAxes, zorder=17)
        grad = np.linspace(1, 0, 256).reshape(-1, 1)
        cax.imshow(grad, aspect="auto", cmap=ramp["cmap"],
                   extent=(0, 1, ramp["vmin"], ramp["vmax"]))
        cax.set_xticks([]); cax.set_yticks([])
        for sp in cax.spines.values():
            sp.set_linewidth(0.5); sp.set_color(INK)
        fmt = ramp.get("fmt", lambda v: f"{v:,.0f}")
        span = ramp["vmax"] - ramp["vmin"]
        for t in ramp["ticks"]:
            fr = (t - ramp["vmin"]) / span
            if not 0 <= fr <= 1:
                continue
            ty = by + fr * fy(BAR_H)
            ax.plot([bx + fx(BAR_W), bx + fx(BAR_W + TICK_LEN)], [ty, ty],
                    color=INK, lw=0.45, transform=ax.transAxes, zorder=17,
                    clip_on=False)
            ax.text(bx + fx(BAR_W + TICK_DX), ty, fmt(t),
                    transform=ax.transAxes, fontsize=fs, va="center", zorder=17)
        if ramp.get("mark") is not None:
            fr = (ramp["mark"] - ramp["vmin"]) / span
            if 0 <= fr <= 1:
                ax.plot([bx, bx + fx(BAR_W)], [by + fr * fy(BAR_H)] * 2,
                        color="#00E5FF", lw=1.0, transform=ax.transAxes,
                        zorder=18)
        yy = by - fy(BAR_GAP_B)

    for col, lab in extra:
        yy -= fy(ROW)
        swatch(SYM_CX, yy, col)
        ax.text(x + fx(LABEL_DX), yy, lab, transform=ax.transAxes, fontsize=fs,
                va="center", zorder=16)


def note(ax, text, fs=4.8):
    """Small caption note in the lower-right corner, clear of the scale bar."""
    ax.text(0.978, 0.030, text, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=fs, color=INK, zorder=16,
            path_effects=[pe.withStroke(linewidth=2.0, foreground="white")])


def save(fig, stem, dpi=450):
    fig.savefig(os.path.join(FIG, stem + ".png"), dpi=dpi)
    fig.savefig(os.path.join(FIG, stem + ".pdf"))
    plt.close(fig)
    print("  wrote", stem + ".png/.pdf")
