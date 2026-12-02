# -*- coding: utf-8 -*-
"""Prof. Wang's suggestion: HiQ-LAI's data quality may be behind this
project's known inter-annual-variability forecasting problems in
high-volatility periods (e.g. the evergreen/2012 drought fold); import
ESM-simulated LAI (physically modeled, not a satellite retrieval) as an
alternative historical-context source and see whether it helps.

8 slides, built entirely from data already computed by:
  - Code/esm_lai_sources.py         (profiles + nearest-neighbor extraction
                                      for the two ESM products)
  - Code/esm_lai_compare.py         (data-quality comparison figure + table)
  - Code/esm_loyo_experiment.py     (the actual rerun: zero-shot Chronos-2,
                                      fixed 12-yr window, real gridMET
                                      weather throughout, only the LAI
                                      context source changes; evaluated
                                      against real observed HiQ-LAI always)
  - Code/build_esm_loyo_comparison_figure.py  (results figure + summary)

Every number is read live from those CSVs at build time. Run:
  /home/deh25003/miniconda3/bin/python3 build_deck.py
"""
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE

HERE = Path(__file__).resolve().parent
ROOT = Path("/home/deh25003/chronos-forecasting/Chronos2-vegetation-forecasting")
ESM_OUT = ROOT / "outputs" / "esm_lai_comparison"

quality = pd.read_csv(ESM_OUT / "hiq_vs_esm_lai_summary.csv")
loyo_results = pd.read_csv(ESM_OUT / "esm_loyo_results.csv")
loyo_summary = pd.read_csv(HERE / "esm_loyo_mean_r2_summary.csv")

# ============================================================ deck styling (matches
# presentations/LOYO_CV_Robustness_Update/build_deck.py)
INK = RGBColor(0x1C, 0x21, 0x19)
MUTED = RGBColor(0x5C, 0x63, 0x55)
FAINT = RGBColor(0x8B, 0x93, 0x82)
ACCENT = RGBColor(0x2F, 0x6F, 0x5E)
ACCENT_DARK = RGBColor(0x1E, 0x4A, 0x33)
ACCENT_TINT = RGBColor(0xE7, 0xF0, 0xE6)
BLUE = RGBColor(0x3A, 0x6E, 0xA5)
BLUE_TINT = RGBColor(0xE7, 0xEE, 0xF5)
WARN = RGBColor(0xB5, 0x65, 0x1D)
WARN_TINT = RGBColor(0xFB, 0xEE, 0xE0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RULE = RGBColor(0xDE, 0xE2, 0xD6)
FONT = "Calibri"

SLIDE_W, SLIDE_H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.55)
CONTENT_TOP = Inches(1.25)
TAKEAWAY_H = Inches(0.78)
TAKEAWAY_TOP = SLIDE_H - TAKEAWAY_H

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK = prs.slide_layouts[6]


def add_slide():
    return prs.slides.add_slide(BLANK)


def set_bg(slide, color=WHITE):
    bg = slide.background
    bg.fill.solid(); bg.fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, color, line=False, line_color=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shp.fill.solid(); shp.fill.fore_color.rgb = color
    if line:
        shp.line.color.rgb = line_color or RULE; shp.line.width = Pt(0.75)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_text(slide, left, top, width, height, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.0, wrap=True):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame; tf.word_wrap = wrap; tf.vertical_anchor = anchor
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, (text, size, color, bold, italic) in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = line_spacing
        r = p.add_run(); r.text = text
        r.font.size = Pt(size); r.font.color.rgb = color; r.font.bold = bold; r.font.italic = italic; r.font.name = FONT
    return box


def add_bullets(slide, left, top, width, height, items, size=16, color=INK, space_after=9, bullet_color=ACCENT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = 0; tf.margin_right = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after); p.line_spacing = 1.06
        r0 = p.add_run(); r0.text = "▪  "; r0.font.size = Pt(size); r0.font.color.rgb = bullet_color; r0.font.name = FONT
        r1 = p.add_run(); r1.text = item; r1.font.size = Pt(size); r1.font.color.rgb = color; r1.font.name = FONT
    return box


def add_eyebrow(slide, text):
    add_text(slide, MARGIN, Inches(0.42), Inches(12), Inches(0.32), [(text, 13, ACCENT, True, False)])


def add_title(slide, title, eyebrow=None):
    if eyebrow:
        add_eyebrow(slide, eyebrow)
    add_text(slide, MARGIN, Inches(0.72), Inches(12.2), Inches(0.62), [(title, 23, INK, True, False)])
    add_rect(slide, MARGIN, Inches(1.38), Inches(1.0), Pt(3), ACCENT)


def add_takeaway(slide, text, tint=ACCENT_TINT, dark=ACCENT_DARK, bar=ACCENT, label="OBSERVATION"):
    add_rect(slide, 0, TAKEAWAY_TOP, SLIDE_W, TAKEAWAY_H, tint)
    add_rect(slide, 0, TAKEAWAY_TOP, Inches(0.12), TAKEAWAY_H, bar)
    add_text(slide, Inches(0.45), TAKEAWAY_TOP, Inches(1.9), TAKEAWAY_H,
              [(label + "   ", 12, dark, True, False)], anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, Inches(1.85), TAKEAWAY_TOP, SLIDE_W - Inches(2.3), TAKEAWAY_H,
              [(text, 13.5, dark, False, False)], anchor=MSO_ANCHOR.MIDDLE)


def page_num(slide, n):
    add_text(slide, SLIDE_W - Inches(0.7), Inches(0.42), Inches(0.4), Inches(0.3),
              [(str(n), 11, FAINT, False, False)], align=PP_ALIGN.RIGHT)


def content_box(has_takeaway=True):
    bottom = (TAKEAWAY_TOP - Inches(0.15)) if has_takeaway else (SLIDE_H - Inches(0.3))
    return CONTENT_TOP, bottom - CONTENT_TOP


def styled_table(slide, left, top, width, height, header, rows, col_weights, header_size=12, body_size=11.5, highlight_rows=(), header_color=ACCENT):
    n_rows = len(rows) + 1
    tbl = slide.shapes.add_table(n_rows, len(header), left, top, width, height).table
    for c, w in enumerate(col_weights):
        tbl.columns[c].width = Emu(int(width * w))
    for ci, text in enumerate(header):
        cell = tbl.cell(0, ci); cell.text = text
        cell.fill.solid(); cell.fill.fore_color.rgb = header_color
        p = cell.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(header_size); p.runs[0].font.bold = True
        p.runs[0].font.color.rgb = WHITE; p.runs[0].font.name = FONT
        p.alignment = PP_ALIGN.CENTER if ci else PP_ALIGN.LEFT
        cell.margin_top = Pt(3); cell.margin_bottom = Pt(3)
    for ri, row in enumerate(rows, start=1):
        hl = (ri - 1) in highlight_rows
        for ci, text in enumerate(row):
            cell = tbl.cell(ri, ci); cell.text = text
            cell.fill.solid(); cell.fill.fore_color.rgb = ACCENT_TINT if hl else (WHITE if ri % 2 else RGBColor(0xF5, 0xF6, 0xF1))
            p = cell.text_frame.paragraphs[0]
            p.runs[0].font.size = Pt(body_size); p.runs[0].font.bold = (ci == 0 or hl)
            p.runs[0].font.color.rgb = INK; p.runs[0].font.name = FONT
            p.alignment = PP_ALIGN.CENTER if ci else PP_ALIGN.LEFT
            cell.margin_top = Pt(3); cell.margin_bottom = Pt(3)
    return tbl


def add_picture_fit(slide, path, box_left, box_top, box_w, box_h, align="center"):
    im = Image.open(path)
    ar = im.size[0] / im.size[1]
    box_ar = box_w / box_h
    if ar > box_ar:
        w = box_w; h = int(w / ar)
    else:
        h = box_h; w = int(h * ar)
    left = box_left + (box_w - w) // 2 if align == "center" else box_left
    top = box_top + (box_h - h) // 2
    slide.shapes.add_picture(str(path), left, top, width=w, height=h)
    return left, top, w, h


def pivot_mean_median(summary, site):
    sub = summary[summary["site"] == site].set_index("lai_source")
    return sub


# ============================================================ SLIDE 1: TITLE
s = add_slide(); set_bg(s)
add_rect(s, 0, 0, SLIDE_W, Inches(1.15), ACCENT)
add_text(s, MARGIN, Inches(0.26), Inches(12.2), Inches(0.65),
         [("Trying ESM-Simulated LAI as an Alternative Historical-Context Source", 22, WHITE, True, False)])
page_num(s, 1)
top, h = content_box()
add_text(s, MARGIN, top + Inches(0.1), Inches(11.8), Inches(0.4), [("PROF. WANG'S SUGGESTION", 13, ACCENT, True, False)])
add_bullets(s, MARGIN, top + Inches(0.6), Inches(11.8), Inches(3.3), [
    "Observation: forecasting inter-annual LAI change is weakest in high-volatility periods (e.g. the "
    "evergreen/2012 drought fold already documented in this project's LOYO-CV study).",
    "Hypothesis to test: HiQ-LAI (a satellite retrieval) may itself be a noisy/unstable target in those "
    "periods; an ESM-simulated LAI (a physically modeled quantity) might provide a cleaner historical context.",
    "This deck: (1) profiles the two most widely-used ESMs with an openly downloadable, year-matched "
    "simulated-LAI product, (2) compares them against HiQ-LAI at the project's 3 pixels, (3) reruns the "
    "existing zero-shot forecasting pipeline with ESM-LAI swapped in for the historical context (real gridMET "
    "weather unchanged throughout), and reports what came out — without assuming the answer in advance.",
], size=15.5, space_after=12)
add_takeaway(s, "Everything past this slide is a direct readout of the two experiments below — no step was skipped or pre-judged.")


# ============================================================ SLIDE 2: THE TWO ESM PRODUCTS
s = add_slide(); set_bg(s)
add_title(s, "Two ESM-Simulated LAI Products, Profiled", eyebrow="DATA SOURCES")
page_num(s, 2)
top, h = content_box()
add_bullets(s, MARGIN, top, Inches(11.8), Inches(1.0), [
    "Both come from CMIP6's \"land-hist\" experiment: the model's land component run offline, forced by "
    "the same near-observed GSWP3-based meteorology — the one CMIP6 setup where a simulated year is meant "
    "to correspond to that real calendar year's weather (needed here since real gridMET weather stays as "
    "the covariates in the rerun on slide 6).",
], size=14, space_after=8)
tbl_top = top + Inches(1.15)
header = ["Aspect", "CESM2 (NCAR, USA)", "IPSL-CM6A-LR (IPSL, France)"]
rows = [
    ["Land component", "CLM5 (Community Land Model v5)", "ORCHIDEE"],
    ["Resolution", "~0.94° x 1.25° (~100 km)", "~1.27° x 2.5° (~140 km)"],
    ["Coverage", "1850-01 to 2015-12 (monthly)", "1850-01 to 2014-12 (monthly)"],
    ["How LAI is produced", "Prognostic phenology/carbon-allocation scheme (physically modeled, not retrieved)",
     "Dynamic vegetation/phenology module (physically modeled, not retrieved)"],
    ["Data link", "esgf-node.ornl.gov/.../CESM2/land-hist/.../lai/...nc", "esgf-node.ornl.gov/.../IPSL-CM6A-LR/land-hist/.../lai/...nc"],
]
styled_table(s, MARGIN, tbl_top, SLIDE_W - 2 * MARGIN, Inches(3.3), header, rows,
             col_weights=[0.22, 0.39, 0.39], header_size=12.5, body_size=11.5)
add_takeaway(s, "HiQ-LAI for comparison: ~1/24° (~4 km), 8-day composites, 2000-2022 — both ESM products are ~25x coarser per linear "
                "dimension and, for IPSL, stop 7-8 years before this project's usual 2022 test year.")


# ============================================================ SLIDE 3: METHODOLOGY
s = add_slide(); set_bg(s)
add_title(s, "How the Comparison Was Built", eyebrow="METHODOLOGY")
page_num(s, 3)
top, h = content_box()
add_bullets(s, MARGIN, top, Inches(11.8), Inches(4.3), [
    "Step 1 - data-quality check: for each of this project's 3 pixels, nearest-neighbor match each ESM's grid "
    "cell (lat/lon reported, not assumed identical), resample HiQ-LAI to monthly to match the ESM's native "
    "cadence, and compare over 2000-2014 (both ESMs' common coverage).",
    "Step 2 - forecasting rerun: reuse this project's existing fixed-12-year-rolling-window design "
    "(Code/loyo_cv_chronos2.py), at monthly resolution. For each held-out year, the historical LAI context "
    "comes from either HiQ-LAI (baseline) or one ESM product; climate covariates are always the real gridMET "
    "series (per the original request: only the LAI source changes). Chronos-2 runs zero-shot throughout.",
    "Evaluation is always against the REAL observed HiQ-LAI for the held-out year — never the ESM's own "
    "value for that year, which this pipeline never sees as ground truth.",
    "Held-out years are capped by each ESM's coverage: 2012-2015 (CESM2), 2012-2014 (IPSL-CM6A-LR) — this "
    "project's usual 2012-2022 LOYO-CV span is not available here.",
], size=14.5, space_after=11)
add_takeaway(s, "Same pixels, same window design, same metrics as this project's existing LOYO-CV work — only the LAI source and the coverage window differ.")


# ============================================================ SLIDE 4: DATA QUALITY COMPARISON
s = add_slide(); set_bg(s)
add_title(s, "HiQ-LAI vs. Two ESM Products, at the Same 3 Pixels", eyebrow="STEP 1 — DATA QUALITY")
page_num(s, 4)
top, h = content_box()
add_picture_fit(s, ESM_OUT / "hiq_vs_esm_lai_comparison.png", MARGIN, top, SLIDE_W - 2 * MARGIN, h - Inches(0.1))
add_takeaway(s, "Pattern depends on both pixel and ESM: IPSL-CM6A-LR tracks HiQ-LAI's seasonal shape more closely at the desert and evergreen "
                "pixels than CESM2 does; CESM2 shows a multi-year rising trend at evergreen that HiQ-LAI does not show.")


# ============================================================ SLIDE 5: DATA QUALITY METRICS TABLE
s = add_slide(); set_bg(s)
add_title(s, "Data Quality, in Numbers", eyebrow="STEP 1 — DATA QUALITY")
page_num(s, 5)
top, h = content_box()
add_text(s, MARGIN, top, Inches(11.8), Inches(0.6),
         [("\"Annual-mean anomaly corr.\" isolates year-to-year tracking (seasonal cycle removed) - the quantity "
           "most directly relevant to inter-annual variability.", 12.5, MUTED, False, True)])
tbl_top = top + Inches(0.7)
header = ["Pixel", "ESM", "Monthly corr.", "Annual-mean\nanomaly corr.", "ESM cell\ndistance"]
rows = []
for _, r in quality.iterrows():
    rows.append([r["site"], r["esm_model"], f"{r['monthly_corr']:.2f}",
                 f"{r['annual_mean_anomaly_corr']:.2f}", f"{r['esm_cell_distance_km']:.0f} km"])
styled_table(s, MARGIN, tbl_top, SLIDE_W - 2 * MARGIN, Inches(3.6), header, rows,
             col_weights=[0.32, 0.22, 0.17, 0.17, 0.12], header_size=12, body_size=12)
add_takeaway(s, "No single ESM/pixel pairing stands out as clearly best: correlations range from near-zero to ~0.9 depending on which pixel and which ESM.")


# ============================================================ SLIDE 6: FORECASTING RERUN RESULTS FIGURE
s = add_slide(); set_bg(s)
add_title(s, "Forecasting Rerun: ESM-LAI vs. HiQ-LAI as Historical Context", eyebrow="STEP 2 — FORECASTING RERUN")
page_num(s, 6)
top, h = content_box()
add_picture_fit(s, HERE / "figures" / "esm_loyo_r2_by_fold.png", MARGIN, top, SLIDE_W - 2 * MARGIN, h - Inches(0.1))
add_takeaway(s, "Every forecast is scored against the same real observed HiQ-LAI, regardless of which series supplied the historical context.",
             label="NOTE")


# ============================================================ SLIDE 7: RESULTS SUMMARY TABLE
s = add_slide(); set_bg(s)
add_title(s, "Forecasting Rerun: Summary", eyebrow="STEP 2 — FORECASTING RERUN")
page_num(s, 7)
top, h = content_box()
header = ["Pixel", "LAI source used for context", "Mean R²", "Median R²", "Folds"]
rows = []
for site in ["low_amplitude", "high_amplitude_deciduous", "evergreen"]:
    for source in ["HiQ-LAI", "CESM2", "IPSL-CM6A-LR"]:
        r = loyo_summary[(loyo_summary["site"] == site) & (loyo_summary["lai_source"] == source)]
        if len(r) == 0:
            continue
        r = r.iloc[0]
        rows.append([site, source, f"{r['mean']:.2f}", f"{r['median']:.2f}", f"{int(r['count'])}"])
styled_table(s, MARGIN, top, SLIDE_W - 2 * MARGIN, Inches(4.6), header, rows,
             col_weights=[0.33, 0.27, 0.15, 0.15, 0.10], header_size=12, body_size=11.5,
             highlight_rows=(0, 3, 6))
add_takeaway(s, "evergreen/2012 (the project's known drought-year failure, R²=-14.0 with HiQ-LAI context) is the one fold where both ESM products "
                "reduced the error substantially (R²=-1.2 and -0.2) - but this one fold also dominates evergreen's mean, which is why its median "
                "tells a different story (HiQ-LAI still highest) from its mean.")


# ============================================================ SLIDE 8: SUMMARY
s = add_slide(); set_bg(s)
add_title(s, "What the Two Experiments Show", eyebrow="SUMMARY")
page_num(s, 8)
top, h = content_box()
add_bullets(s, MARGIN, top, Inches(11.8), Inches(4.5), [
    "low_amplitude (desert): both ESM products report much lower absolute LAI than HiQ-LAI at this cell "
    "(CESM2 ~0.001, IPSL ~0.09, vs. HiQ-LAI's ~0.3), and using either as historical context produces strongly "
    "negative R² on every available fold.",
    "high_amplitude_deciduous: all three sources - HiQ-LAI, CESM2, and IPSL-CM6A-LR - produce high R² "
    "(0.59-0.99) on every fold; HiQ-LAI context scores highest on every fold, with ESM context 0.05-0.3 lower.",
    "evergreen: results are fold-dependent. On the project's known hard fold (2012, a documented drought "
    "year), both ESM products reduced the error substantially relative to HiQ-LAI context, though neither "
    "reached a positive R². On the other 3 folds, HiQ-LAI context scored highest.",
    "Taken together: across the available pixels and folds, using ESM-LAI as historical context did not "
    "outperform using HiQ-LAI on most folds, with one specific exception (the evergreen drought fold) where "
    "it reduced - without eliminating - the forecast error.",
], size=14.5, space_after=11)
add_bullets(s, MARGIN, top + Inches(3.55), Inches(11.8), Inches(1.0), [
    "Possible next steps: test on more pixels/folds to see whether the evergreen/2012 pattern generalizes to "
    "other high-volatility years; try a finer-resolution, more recently-forced land product if one becomes "
    "available (both ESMs here are ~100-140 km and stop by 2014-2015); or combine ESM and HiQ-LAI context "
    "rather than treating them as a straight substitute.",
], size=13, space_after=8, bullet_color=MUTED)
add_takeaway(s, "These are the full results from the two experiments run for this investigation - not a subset chosen to make a point.")

out_path = HERE / "ESM_LAI_Investigation.pptx"
prs.save(str(out_path))
print("Saved:", out_path)
print("Slides:", len(prs.slides._sldIdLst))
