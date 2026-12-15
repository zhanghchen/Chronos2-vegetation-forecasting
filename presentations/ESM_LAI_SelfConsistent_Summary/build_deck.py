# -*- coding: utf-8 -*-
"""Short summary deck for the self-consistent ESM-LAI re-evaluation: each
forecast is now scored against that same data source's own ground truth
(not always against HiQ-LAI), across 7 pixels spanning different plant
functional types. Results first, open question (spatial-resolution
confound) on the last slide.

Reads outputs/esm_lai_comparison/esm_selfconsistent_metrics.csv and the
7 per-pixel figures already built by Code/build_esm_selfconsistent_figure.py.
Run: /home/deh25003/miniconda3/bin/python3 build_deck.py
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
FIG_DIR = ESM_OUT / "selfconsistent_figures"

metrics = pd.read_csv(ESM_OUT / "esm_selfconsistent_metrics.csv")
summary = metrics.groupby(["site", "lai_source"]).agg(MSE=("MSE", "mean"), R2=("R2", "mean")).reset_index()

SITES = ["low_amplitude", "high_amplitude_deciduous", "evergreen",
         "px004_trees_ne", "px005_trees_bd", "px011_grass_man", "px050_shrubs_ne"]
SOURCES = ["HiQ-LAI", "CESM2", "IPSL-CM6A-LR"]


def get(site, source, col):
    r = summary[(summary.site == site) & (summary.lai_source == source)]
    return float(r[col].values[0]) if len(r) else float("nan")


# ============================================================ deck styling (matches
# presentations/ESM_LAI_Investigation/build_deck.py)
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

# table-cell best/second-best highlight colors (match outputs/esm_lai_comparison/
# ESM_LAI_SelfConsistent_Report.pdf and selfconsistent_results_table.tex)
RED = RGBColor(0xC0, 0x39, 0x2B)
TBLUE = RGBColor(0x2E, 0x5E, 0xAA)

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


def add_eyebrow(slide, text, color=ACCENT):
    add_text(slide, MARGIN, Inches(0.42), Inches(12), Inches(0.32), [(text, 13, color, True, False)])


def add_title(slide, title, eyebrow=None, eyebrow_color=ACCENT):
    if eyebrow:
        add_eyebrow(slide, eyebrow, eyebrow_color)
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


def set_cell(cell, text, size=11.5, color=INK, bold=False, align=PP_ALIGN.CENTER, fill=None):
    cell.text = text
    p = cell.text_frame.paragraphs[0]
    p.alignment = align
    r = p.runs[0] if p.runs else p.add_run()
    r.font.size = Pt(size); r.font.color.rgb = color; r.font.bold = bold; r.font.name = FONT
    cell.margin_top = Pt(3); cell.margin_bottom = Pt(3)
    if fill is not None:
        cell.fill.solid(); cell.fill.fore_color.rgb = fill


# ============================================================ SLIDE 1: TITLE
s = add_slide(); set_bg(s)
add_rect(s, 0, 0, SLIDE_W, Inches(1.15), ACCENT)
add_text(s, MARGIN, Inches(0.26), Inches(12.2), Inches(0.65),
         [("Self-Consistent Re-Evaluation of ESM-Simulated LAI", 22, WHITE, True, False)])
page_num(s, 1)
top, h = content_box()
add_bullets(s, MARGIN, top + Inches(0.1), Inches(11.8), Inches(2.6), [
    "I went back and re-examined the ESM-LAI comparison: each forecast is now scored against that same "
    "data source's own ground truth, rather than always against HiQ-LAI, and the test set is expanded "
    "from 3 to 7 pixels spanning different plant functional types.",
    "This produced a different conclusion than the earlier comparison.",
], size=16.5, space_after=14)
add_takeaway(s, "Results first (next 3 slides); the open question this raises is on the last slide.")


# ============================================================ SLIDE 2: WHAT CHANGED
s = add_slide(); set_bg(s)
add_title(s, "What Changed in This Re-Evaluation", eyebrow="METHODOLOGY")
page_num(s, 2)
top, h = content_box()
add_bullets(s, MARGIN, top, Inches(11.8), Inches(4.3), [
    "Each LAI source is now scored against ITS OWN ground truth: HiQ-LAI context vs. real observed "
    "HiQ-LAI; CESM2 context vs. CESM2's own matched-grid-cell value; IPSL-CM6A-LR context vs. its own "
    "matched-grid-cell value.",
    "Real gridMET climate covariates are used throughout, unchanged - only the LAI source changes.",
    "Extended from this project's original 3 pixels to 7 (4 added from the already-vetted, PFT-diverse "
    "70-pixel pool), to check whether the conclusion holds up at more points.",
    "Zero-shot Chronos-2, fixed 12-year rolling context window (same design as this project's existing "
    "LOYO-CV protocol). Held-out years capped by each ESM's coverage: 2012-2015 (CESM2), 2012-2014 "
    "(IPSL-CM6A-LR, whose land-hist run stops at 2014-12).",
], size=15.5, space_after=12)
add_takeaway(s, "Same pixels, same window design, same metrics as this project's existing LOYO-CV work - only the scoring target and pixel count differ.")


# ============================================================ SLIDE 3: RESULTS TABLE
s = add_slide(); set_bg(s)
add_title(s, "Self-Consistent Results, by Pixel", eyebrow="RESULTS")
page_num(s, 3)
top, h = content_box()
add_text(s, MARGIN, top, Inches(11.8), Inches(0.4),
         [("Mean over available held-out folds. Best R² per pixel in red, second-best in blue. "
           "MSE is not comparable across sources (different targets).", 12, MUTED, False, True)])

tbl_top = top + Inches(0.55)
tbl_w = SLIDE_W - 2 * MARGIN
tbl_h = Inches(4.3)
n_rows = 2 + len(SITES) + 1
n_cols = 1 + 2 * len(SOURCES)
tbl = s.shapes.add_table(n_rows, n_cols, MARGIN, tbl_top, tbl_w, tbl_h).table
weights = [0.205] + [0.1325] * 6
for c, wgt in enumerate(weights):
    tbl.columns[c].width = Emu(int(tbl_w * wgt))

# row 0: pixel (merged down 2) + 3 merged group headers
tbl.cell(0, 0).merge(tbl.cell(1, 0))
set_cell(tbl.cell(0, 0), "Pixel", size=12, color=WHITE, bold=True, align=PP_ALIGN.LEFT, fill=ACCENT)
for gi, src in enumerate(SOURCES):
    c0 = 1 + 2 * gi
    tbl.cell(0, c0).merge(tbl.cell(0, c0 + 1))
    set_cell(tbl.cell(0, c0), src, size=12.5, color=WHITE, bold=True, fill=ACCENT)
    set_cell(tbl.cell(1, c0), "MSE", size=11, color=WHITE, bold=True, fill=ACCENT)
    set_cell(tbl.cell(1, c0 + 1), "R²", size=11, color=WHITE, bold=True, fill=ACCENT)

best_count = {s_: 0 for s_ in SOURCES}
for ri, site in enumerate(SITES):
    row = ri + 2
    r2s = {s_: get(site, s_, "R2") for s_ in SOURCES}
    ranked = sorted(r2s, key=lambda s_: r2s[s_], reverse=True)
    best_src, second_src = ranked[0], ranked[1]
    best_count[best_src] += 1
    band = WHITE if ri % 2 == 0 else RGBColor(0xF5, 0xF6, 0xF1)
    set_cell(tbl.cell(row, 0), site, size=11, bold=True, align=PP_ALIGN.LEFT, fill=band)
    for gi, src in enumerate(SOURCES):
        c0 = 1 + 2 * gi
        mse = get(site, src, "MSE")
        r2 = r2s[src]
        color = RED if src == best_src else (TBLUE if src == second_src else INK)
        set_cell(tbl.cell(row, c0), f"{mse:.3f}", size=11, fill=band)
        set_cell(tbl.cell(row, c0 + 1), f"{r2:.3f}", size=11, color=color,
                  bold=(color != INK), fill=band)

row = len(SITES) + 2
set_cell(tbl.cell(row, 0), "Best (1st) count", size=11, bold=True, align=PP_ALIGN.LEFT, fill=RGBColor(0xEC, 0xEE, 0xE9))
for gi, src in enumerate(SOURCES):
    c0 = 1 + 2 * gi
    tbl.cell(row, c0).merge(tbl.cell(row, c0 + 1))
    set_cell(tbl.cell(row, c0), str(best_count[src]), size=12, color=RED, bold=True, fill=RGBColor(0xEC, 0xEE, 0xE9))

add_takeaway(s, "At 6 of 7 pixels, at least one ESM source matches or beats HiQ-LAI; IPSL-CM6A-LR is best at 5 of 7 (counts: HiQ-LAI=2, CESM2=0, IPSL-CM6A-LR=5).")


# ============================================================ SLIDE 4: FIGURE - evergreen
s = add_slide(); set_bg(s)
add_title(s, "evergreen: IPSL-CM6A-LR Handles the 2012 Drought Fold Correctly", eyebrow="RESULTS — EXAMPLE 1")
page_num(s, 4)
top, h = content_box()
add_picture_fit(s, FIG_DIR / "evergreen_selfconsistent.png", MARGIN, top, SLIDE_W - 2 * MARGIN, h - Inches(0.1))
add_takeaway(s, "HiQ-LAI's own 2012 fold is a severe failure (R²=-13.97); against its own ground truth, IPSL-CM6A-LR context reaches R²=0.878 "
                "overall, including 2012 - this means the model extrapolates IPSL's own simulated trajectory correctly, not that IPSL's "
                "2012 LAI matches what actually happened that year.")


# ============================================================ SLIDE 5: FIGURE - px050_shrubs_ne (exception)
s = add_slide(); set_bg(s)
add_title(s, "px050_shrubs_ne: The One Consistent Exception", eyebrow="RESULTS — EXAMPLE 2")
page_num(s, 5)
top, h = content_box()
add_picture_fit(s, FIG_DIR / "px050_shrubs_ne_selfconsistent.png", MARGIN, top, SLIDE_W - 2 * MARGIN, h - Inches(0.1))
add_takeaway(s, "Both ESM sources score poorly here even against their own ground truth (CESM2 R²=-0.018, IPSL-CM6A-LR R²=-0.551), while "
                "HiQ-LAI stays strong (R²=0.787) - both ESMs' own simulated LAI at this cell is itself erratic (jumps between ~0 and ~1).",
             label="NOTE", tint=WARN_TINT, dark=RGBColor(0x7A, 0x42, 0x12), bar=WARN)


# ============================================================ SLIDE 6: OPEN QUESTION
s = add_slide(); set_bg(s)
add_rect(s, 0, 0, SLIDE_W, Inches(1.15), WARN)
add_text(s, MARGIN, Inches(0.26), Inches(12.2), Inches(0.65),
         [("Open Question: Is This an ESM Advantage, or a Resolution Artifact?", 21, WHITE, True, False)])
page_num(s, 6)
top, h = content_box(has_takeaway=False)
add_bullets(s, MARGIN, top + Inches(0.15), Inches(11.8), Inches(3.0), [
    "HiQ-LAI is on a ~1/24° (~4-5 km) grid, while CESM2 is ~100 km and IPSL-CM6A-LR is ~140 km - roughly "
    "20-30x coarser. IPSL, the coarser of the two, also scores best.",
    "So I'm not sure whether the improvement reflects a genuine advantage in ESM-simulated LAI, or whether "
    "it's largely a resolution artifact: a coarse grid cell spatially averages out a lot of local "
    "variability, producing a smoother time series that is inherently easier for the model to extrapolate "
    "- regardless of whether it better represents reality.",
], size=17, space_after=16, bullet_color=WARN)
add_rect(s, MARGIN, top + Inches(3.35), SLIDE_W - 2 * MARGIN, Inches(1.5), WARN_TINT)
add_rect(s, MARGIN, top + Inches(3.35), Inches(0.12), Inches(1.5), WARN)
add_text(s, MARGIN + Inches(0.35), top + Inches(3.35), SLIDE_W - 2 * MARGIN - Inches(0.6), Inches(1.5),
         [("Possible test: aggregate HiQ-LAI up to each ESM's resolution as a control, so \"forecastability\" "
           "is compared at matched spatial scales rather than confounded with resolution.", 14.5,
           RGBColor(0x7A, 0x42, 0x12), False, False)], anchor=MSO_ANCHOR.MIDDLE)

out_path = HERE / "ESM_LAI_SelfConsistent_Summary.pptx"
prs.save(str(out_path))
print("Saved:", out_path)
print("Slides:", len(prs.slides._sldIdLst))
