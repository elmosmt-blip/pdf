#!/usr/bin/env python3
"""
SMTInsider Reel #23 — PCB Annular Ring Breakout, Drill Wander & Solder Mask Dam Failure
=======================================================================================
Cinema-Interactive v5.7 ULTRA-SMOOTH Vertical 9:16 Master (1080x1920 @ 30 fps, 290.50 s)
Standards & Physics: IPC-6012F Class 2/3 · IPC-2222 Levels A/B/C · IPC-7351B · LDI vs Film
Verified directly against: src/engine/calculators/ext_dfm_mask_ring.js

Architecture (ZERO hard cuts, ZERO overlapping text, 100% live physics-driven interactivity,
PLUS signature SMTInsider Golden Anamorphic Sonar Outro & major-9th crystalline chord!):
  - Act 1  (  0.00 -  29.80 s): Hook — Pixel-locked QFN macro + [CAD DRC: 0 ERRORS] vs [REAL FAB + REFLOW!]
                                toggle -> 4x SAC305 bridges + breakout vias + 2.2x loupe + DFM Hold meter!
  - Act 2A ( 29.80 -  67.80 s): Physics — Live PBR CNC Drill-Wander & Annular Ring Breakout Simulator
                                driven by TWO sliders: [DRILL WANDER 0->4.5 mil] & [PAD 16->22 mil + TEARDROP]!
  - Act 2B ( 67.80 -  97.00 s): Physics — Live 365 nm UV Photolithography & LPI Mask Color Simulator
                                ([GREEN 4.0] | [BLUE 5.0] | [BLACK 5.5] | [WHITE TiO2 7.0 mil])!
  - Act 3  ( 97.00 - 164.00 s): 3-Tab Real Failure-Analysis Lab Inspector: [1] 500x >110 deg Breakout
                                | [2] 300x Peeling Mask Sliver | [3] 200x Gang-Opened QFN Bridge!
  - Act 4A (164.00 - 229.50 s): Interactive 3-Step DFM Fix Workstation: [1] 10/22 mil Pad + Teardrops
                                | [2] LDI Laser (+/-1.0 mil) + 1.5 mil Exp -> 5.0 mil Dam | [3] IPC-6012F Matrix!
  - Act 4B (229.50 - 248.50 s): Pixel-Locked Real Hardware Split-Caliper (Bridged/Broken vs 5 mil Dams + Teardrops)
                                + live 2.2x optical magnifying loupe!
  - Act 5  (248.50 - 285.00 s): Aerospace Class 3 Hero PCB + Live Teardrop Signal Pulses + 4 Golden DFM Rules.
  - Outro  (285.00 - 290.50 s): 1.20 s Optical Focus-Rack Dissolve into Signature SMTInsider Golden Sonar Outro!
"""

import argparse
import json
import math
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dfm_vfx_sim as vfx

# ------------------------------------------------------------------------------
# CONFIGURATION & TIMELINE (TOTAL_DUR = 290.50 s / 8,715 frames @ 30 fps)
# ------------------------------------------------------------------------------
W, H = 1080, 1920
FPS = 30
T_OUTRO_START = 285.00
TOTAL_DUR = 290.50
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))
FFMPEG = "/tmp/c2v-bin/ffmpeg"

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
SCENE_DIR = os.path.join(BASE_DIR, "scenes")
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
BUILD_DIR = os.path.join(BASE_DIR, "build")
OUT_MP4   = os.path.join(BASE_DIR, "SMTInsider_DFM_Annular_Ring_Mask_Dam_9x16.mp4")

FONT_B = "/tmp/ttf/Inter-Bold.ttf"
FONT_M = "/tmp/ttf/Inter-Medium.ttf"
MONO_B = "/tmp/ttf/JetBrainsMono-Bold.ttf"
MONO_M = "/tmp/ttf/JetBrainsMono-Medium.ttf"

BG     = (7, 11, 18)
WHITE  = (244, 248, 255)
SLATE  = (170, 186, 208)
DIM    = (112, 128, 152)
GOLD   = (248, 196, 72)
AMBER  = (246, 158, 42)
CYAN   = (58, 214, 252)
GREEN  = (46, 234, 156)
RED    = (255, 76, 94)
VIOLET = (176, 96, 255)

# Act Boundaries (all transitions use 1.00 s optical focus-rack + dip-fade chrome!)
T_A1_END  = 29.80
T_A2A_END = 67.80
T_A2_END  = 97.00
T_A3_END  = 164.00
T_A4A_END = 229.50
T_A4_END  = 248.50
TRANS_DUR = 1.00

# Voiceover cues (exact audited durations: 28.20, 65.16, 65.46, 82.30, 34.95 s)
VO_CUES = [
    ("vo_01_hook.wav",    0.40),
    ("vo_02_physics.wav", 30.60),
    ("vo_03_trap.wav",    97.80),
    ("vo_04_fix.wav",    164.80),
    ("vo_05_rule.wav",   249.30),
]

# ------------------------------------------------------------------------------
# FONT CACHE & MATH HELPERS
# ------------------------------------------------------------------------------
_FONTS = {}
def F(path: str, size: int):
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else (hi if x > hi else x)


def lerp(a, b, u):
    return a + (b - a) * clamp(u, 0.0, 1.0)


def smoothstep(e0, e1, x):
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0))
    return u * u * (3.0 - 2.0 * u)


# ------------------------------------------------------------------------------
# SCENE PLATE LOADER
# ------------------------------------------------------------------------------
_PLATES = {}
def load_plate(name: str) -> Image.Image:
    if name in _PLATES:
        return _PLATES[name]
    im = Image.open(os.path.join(SCENE_DIR, name)).convert("RGB")
    iw, ih = im.size
    scale = max(W / iw, H / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    im = im.crop((x0, y0, x0 + W, y0 + H))
    _PLATES[name] = im
    return im


def plate_with_zoom(name: str, z: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    base = load_plate(name)
    if abs(z - 1.0) < 1e-4 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return base.copy()
    cw, ch = W / z, H / z
    cx = clamp(W * 0.5 + dx, cw * 0.5, W - cw * 0.5)
    cy = clamp(H * 0.5 + dy, ch * 0.5, H - ch * 0.5)
    return base.crop((int(cx - cw * 0.5), int(cy - ch * 0.5), int(cx + cw * 0.5), int(cy + ch * 0.5))).resize((W, H), Image.Resampling.BICUBIC)


def optical_focus_rack(im_a: Image.Image, im_b: Image.Image, u: float) -> Image.Image:
    u = smoothstep(0.0, 1.0, u)
    blur_amt = math.sin(math.pi * u) * 7.5
    if blur_amt > 0.6:
        wa, ha = W // 2, H // 2
        ba = im_a.resize((wa, ha), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_amt * 0.5)).resize((W, H), Image.Resampling.BILINEAR)
        bb = im_b.resize((wa, ha), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=blur_amt * 0.5)).resize((W, H), Image.Resampling.BILINEAR)
        return Image.blend(ba, bb, u)
    return Image.blend(im_a, im_b, u)


# ------------------------------------------------------------------------------
# FAST FROSTED GLASS, CURSOR & WIDGET HELPERS
# ------------------------------------------------------------------------------
def draw_glass(im: Image.Image, box, radius=20, tint=(9, 15, 25), alpha=0.82,
               border=(96, 128, 168), border_w=2) -> Image.Image:
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 + 4 or y1 <= y0 + 4:
        return im
    rw, rh = x1 - x0, y1 - y0
    crop = im.crop((x0, y0, x1, y1))
    blurred = crop.resize((max(2, rw // 2), max(2, rh // 2)), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=4.5)).resize((rw, rh), Image.Resampling.BILINEAR)
    t_arr = np.asarray(blurred, dtype=np.float32) * (1.0 - alpha) + np.array(tint, dtype=np.float32) * alpha
    glass_patch = Image.fromarray(np.clip(t_arr, 0, 255).astype(np.uint8))
    mask = Image.new("L", (rw, rh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, rw - 1, rh - 1), radius=radius, fill=255)
    out = im.copy()
    out.paste(glass_patch, (x0, y0), mask)
    if border_w > 0:
        ImageDraw.Draw(out).rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=radius, outline=border, width=border_w)
    return out


def draw_pill(draw, x, y, txt, bg, fg=(8, 12, 18), font=None, px=13, py=5, r=10):
    font = font or F(MONO_B, 18)
    bb = draw.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle((x, y, x + tw + 2 * px, y + th + 2 * py), radius=r, fill=bg)
    draw.text((x + px, y + py - bb[1]), txt, font=font, fill=fg)
    return x + tw + 2 * px


def draw_center(draw, cx, y, txt, font, fill=WHITE):
    bb = draw.textbbox((0, 0), txt, font=font)
    draw.text((cx - (bb[2] - bb[0]) // 2, y), txt, font=font, fill=fill)


def draw_cursor(draw, cx, cy, pressing=0.0, ripple=0.0):
    if ripple > 0.01:
        r = int(14 + 44 * ripple)
        c = (int(58 * (1 - ripple)), int(214 * (1 - ripple)), int(252 * (1 - ripple)))
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=c, width=3)
    sc = 1.0 - 0.14 * pressing
    pts = [
        (cx, cy),
        (cx, cy + 36 * sc),
        (cx + 9 * sc, cy + 27 * sc),
        (cx + 16 * sc, cy + 41 * sc),
        (cx + 22 * sc, cy + 38 * sc),
        (cx + 15 * sc, cy + 24 * sc),
        (cx + 27 * sc, cy + 24 * sc),
    ]
    draw.polygon([(p[0] + 2, p[1] + 3) for p in pts], fill=(0, 0, 0))
    draw.polygon(pts, fill=WHITE, outline=(12, 18, 28))


def draw_slider_widget(draw, x0, y0, x1, y1, label, val_str, u, col=CYAN, active=False):
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=(11, 18, 30), outline=col if active else (62, 86, 118), width=2)
    draw.text((x0 + 18, y0 + 10), label, font=F(MONO_B, 17), fill=SLATE)
    bb = draw.textbbox((0, 0), val_str, font=F(MONO_B, 19))
    draw.text((x1 - 18 - (bb[2] - bb[0]), y0 + 9), val_str, font=F(MONO_B, 19), fill=col)
    tx0, tx1, ty = x0 + 20, x1 - 20, y1 - 20
    draw.rounded_rectangle((tx0, ty - 5, tx1, ty + 5), radius=5, fill=(32, 46, 66))
    kx = int(lerp(tx0, tx1, clamp(u)))
    draw.rounded_rectangle((tx0, ty - 5, kx, ty + 5), radius=5, fill=col)
    r = 12 if active else 10
    draw.ellipse((kx - r, ty - r, kx + r, ty + r), fill=WHITE, outline=col, width=3)
    return kx, ty


# ------------------------------------------------------------------------------
# LIVE IPC-6012F FAB DFM AUDIT TELEMETRY SCORECARD (Bottom Strip y=1396..1698)
# ------------------------------------------------------------------------------
def draw_dfm_scorecard(im: Image.Image, box, fin_ar_mil: float, dam_mil: float, bridge_pct: int,
                       status_lbl: str, status_col) -> Image.Image:
    """
    Live real-time IPC-6012F / IPC-2222 DFM Engineering Audit Panel displaying:
      1. Finished Annular Ring bar (vs Class 3 >= +1.5/+2.0 mil & Breakout < 0 mil!)
      2. Residual Solder Mask Dam bar (vs LDI Green >= 4.0 mil / White >= 7.0 mil!)
      3. Reflow Solder Bridging Risk meter (65% FAIL -> 10% PASS!)
    """
    im = draw_glass(im, box, radius=18, tint=(8, 14, 24), alpha=0.88, border=status_col, border_w=2)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    draw_pill(d, x0 + 18, y0 + 14, "IPC-6012F FAB DFM AUDIT (ext_dfm_mask_ring.js)", bg=(18, 30, 48), fg=CYAN, font=F(MONO_B, 16), px=10, py=4)
    bb = d.textbbox((0, 0), status_lbl, font=F(MONO_B, 16))
    draw_pill(d, x1 - 18 - (bb[2] - bb[0]) - 20, y0 + 14, status_lbl, bg=status_col, fg=(8, 12, 18) if status_col != RED else WHITE, font=F(MONO_B, 16), px=10, py=4)

    rows = [
        ("FINISHED ANNULAR RING", f"{fin_ar_mil:+.2f} mil ({fin_ar_mil*25.4:+.0f} um)",
         clamp((fin_ar_mil + 2.0) / 5.0), GREEN if fin_ar_mil >= 1.0 else (AMBER if fin_ar_mil >= 0.0 else RED)),
        ("RESIDUAL MASK DAM WEB", f"{dam_mil:4.2f} mil ({dam_mil*25.4:3.0f} um)",
         clamp(dam_mil / 6.0), GREEN if dam_mil >= 4.0 else (AMBER if dam_mil >= 2.5 else RED)),
        ("QFN REFLOW BRIDGE RISK", f"{bridge_pct:2d}% ({'SAFE' if bridge_pct <= 15 else ('WARN' if bridge_pct < 50 else 'SHORT!')})",
         clamp(bridge_pct / 80.0), RED if bridge_pct >= 50 else (AMBER if bridge_pct >= 25 else GREEN)),
    ]
    for i, (lbl, val, u_b, col) in enumerate(rows):
        ry = y0 + 66 + i * 74
        d.text((x0 + 22, ry), lbl, font=F(MONO_B, 17), fill=SLATE)
        bbv = d.textbbox((0, 0), val, font=F(MONO_B, 18))
        d.text((x1 - 22 - (bbv[2] - bbv[0]), ry - 1), val, font=F(MONO_B, 18), fill=col)
        bx0, bx1, by0, by1 = x0 + 22, x1 - 22, ry + 30, ry + 50
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=8, fill=(20, 30, 46))
        fw = int((bx1 - bx0) * max(0.05, u_b))
        d.rounded_rectangle((bx0, by0, bx0 + fw, by1), radius=8, fill=col)
    return im


# ------------------------------------------------------------------------------
# UNIFIED HEADER, PROGRESS BAR & CAPTION CHROME (dip-fade + outro fade-out!)
# ------------------------------------------------------------------------------
def get_header_meta(t: float):
    if t < T_A1_END:
        return ("ACT 1 · DFM HOLD", "0 DRC IN CAD — 28% SHORT IN FAB?!", RED)
    elif t < T_A2A_END:
        return ("ACT 2 · DRILL", "CNC DRILL WANDER & BREAKOUT", GOLD)
    elif t < T_A2_END:
        return ("ACT 2 · UV LPI", "MASK COLOR CHANGES UV PHYSICS", VIOLET)
    elif t < T_A3_END:
        return ("ACT 3 · 3 TRAPS", "3 DEADLY FAB DFM TRAPS", AMBER)
    elif t < T_A4A_END:
        return ("ACT 4 · 3 FIXES", "TEARDROPS + LDI + GREEN LPI", CYAN)
    elif t < T_A4_END:
        return ("ACT 4 · PROOF", "REAL HARDWARE SPLIT-CALIPER", GREEN)
    else:
        return ("ACT 5 · RULES", "4 GOLDEN IPC-6012F DFM RULES", GOLD)


CAPTIONS = [
    # Act 1 (0 - 29.8 s)
    (  0.4,  6.2, "Your layout passed 100% DRC in CAD with zero errors..."),
    (  6.2, 12.6, "So why did 28% of your QFN pins short out in reflow?!"),
    ( 12.6, 20.5, "Real fab has +/-4 mil drill wander & fragile LPI mask dams!"),
    ( 20.5, 29.0, "Here is the IPC-6012F physics, 3 DFM traps, and the fix."),

    # Act 2A (29.8 - 67.8 s)
    ( 30.6, 38.5, "Annular Ring = (Pad Diameter - Drill Diameter) / 2."),
    ( 38.5, 47.0, "On a 10/16 mil via, CAD only gives a 3.0 mil copper ring!"),
    ( 47.0, 56.5, "4.5 mil CNC drill wander rips straight out (-1.5 mil FAIL)!"),
    ( 56.5, 67.0, "Grow pad to 22 mil + teardrops -> 0 deg breakout (Class 3)!"),

    # Act 2B (67.8 - 97.0 s)
    ( 68.5, 76.0, "Mask Dam = Pad Gap - 2 x Expansion. Color changes UV cure!"),
    ( 76.0, 82.5, "Green LPI cures straight down to 4.0 mil with LDI laser!"),
    ( 82.5, 89.0, "Black carbon absorbs UV -> base undercuts (< 5.5 mil fails)!"),
    ( 89.0, 96.2, "White TiO2 scatters UV like fog -> needs 7.0-8.0 mil dam!"),

    # Act 3 (97.0 - 164.0 s)
    ( 97.8, 109.5, "TRAP #1: Over 90 deg via breakout rips right at trace neck."),
    (109.5, 121.8, "Thermal cycling cracks the thin copper junction open!"),
    (122.4, 133.0, "TRAP #2: Slivered < 4 mil mask strips undercut in developer."),
    (133.0, 141.8, "Flaking slivers float onto gold pads -> cold open joints!"),
    (142.4, 153.0, "TRAP #3: 3.5 mil expansion on a 7 mil gap -> 0.0 mil dam!"),
    (153.0, 163.2, "Molten SAC305 pulls across -> 65% QFN solder bridging risk!"),

    # Act 4A (164.0 - 229.5 s)
    (164.8, 175.0, "FIX #1: Grow 10 mil via pad to 22 mil (23 mil for Class 3 PTH)."),
    (175.0, 185.0, "Add curved copper teardrops -> 0 deg breakout at 4.5 mil shift!"),
    (185.8, 196.5, "FIX #2: Switch Film (+/-2.5) -> LDI Laser (+/-1.0) & 1.5 mil exp!"),
    (196.5, 207.0, "Restores crisp 5.0 mil green dams -> bridging drops 65% -> 10%!"),
    (207.6, 218.5, "FIX #3: Use Green LPI on fine-pitch QFNs & drill-to-Cu >= 10 mil."),
    (218.5, 229.0, "Scale trace/space to Cu weight: 4 mil (1 oz), 6 (2 oz), 10 (3 oz)!"),

    # Act 4B (229.5 - 248.5 s)
    (230.0, 239.0, "Watch the Split-Caliper transform the exact same QFN board!"),
    (239.0, 248.0, "Bridged pins & broken rings -> 5 mil dams + teardrop vias!"),

    # Act 5 (248.5 - 284.5 s)
    (249.3, 258.5, "RULE 1: >= 4.5 mil AR (Class 2) or 6.0-6.5 mil + teardrops (Class 3)."),
    (258.5, 267.5, "RULE 2: Specify LDI (+/-1 mil) + 1.5 mil expansion -> 5 mil dam."),
    (267.5, 276.0, "RULE 3: Always pick Green LPI over Black/White on fine pitch!"),
    (276.0, 284.2, "RULE 4: Scale trace/space & drill clearances to copper weight!"),
]


def get_caption(t: float):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t < t1:
            a = smoothstep(t0, t0 + 0.25, t) * (1.0 - smoothstep(t1 - 0.25, t1, t))
            return txt, a
    return "", 0.0


def text_dip_alpha(t: float) -> float:
    a = 1.0
    for tb in (T_A1_END, T_A2A_END, T_A2_END, T_A3_END, T_A4A_END, T_A4_END):
        dist = abs(t - tb)
        if dist < 0.45:
            a = min(a, smoothstep(0.08, 0.45, dist))
    return a


def apply_chrome(im: Image.Image, t: float) -> Image.Image:
    # Cleanly dissolve global chrome away right before the full-screen Golden Anamorphic Sonar Outro!
    if t >= T_OUTRO_START + 0.80:
        return im
    chrome_alpha = 1.0 - smoothstep(T_OUTRO_START - 0.20, T_OUTRO_START + 0.80, t)
    orig = im if chrome_alpha < 0.999 else None

    im = draw_glass(im, (36, 36, W - 36, 188), radius=22, tint=(8, 13, 22), alpha=0.82, border=(72, 102, 142), border_w=2)
    d = ImageDraw.Draw(im)
    ta = text_dip_alpha(t)
    badge, title, bcol = get_header_meta(t)
    draw_pill(d, 56, 54, "SMTINSIDER · REEL #23", bg=(18, 30, 48), fg=CYAN, font=F(MONO_B, 17), px=12, py=5)
    bb = d.textbbox((0, 0), badge, font=F(MONO_B, 17))
    badge_x = W - 56 - (bb[2] - bb[0]) - 24
    fg_b = WHITE if bcol in (RED, VIOLET) else (8, 12, 18)
    bc_f = tuple(int(lerp(24, c, ta)) for c in bcol)
    draw_pill(d, badge_x, 54, badge, bg=bc_f, fg=fg_b, font=F(MONO_B, 17), px=12, py=5)
    t_col = tuple(int(lerp(18, c, ta)) for c in WHITE)
    d.text((56, 104), title, font=F(FONT_B, 34), fill=t_col)
    d.rounded_rectangle((56, 162, W - 56, 170), radius=4, fill=(24, 38, 56))
    pw_bar = int((W - 112) * clamp(t / T_OUTRO_START))
    if pw_bar > 6:
        d.rounded_rectangle((56, 162, 56 + pw_bar, 170), radius=4, fill=CYAN)

    cap_txt, ca = get_caption(t)
    im = draw_glass(im, (36, 1732, W - 36, 1864), radius=20, tint=(8, 13, 22), alpha=0.86, border=(68, 96, 134), border_w=2)
    if cap_txt and ca > 0.05:
        dc = ImageDraw.Draw(im)
        ccol = tuple(int(lerp(18, c, ca)) for c in WHITE)
        font_c = F(FONT_B, 27)
        words = cap_txt.split()
        lines, cur = [], ""
        for w in words:
            test = (cur + " " + w).strip()
            bb = dc.textbbox((0, 0), test, font=font_c)
            if bb[2] - bb[0] <= W - 136:
                cur = test
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        y_base = 1778 if len(lines) == 1 else 1756
        for i, ln in enumerate(lines[:2]):
            draw_center(dc, W // 2, y_base + i * 40, ln, font_c, fill=ccol)
    if orig is not None:
        return Image.blend(orig, im, chrome_alpha)
    return im


# ------------------------------------------------------------------------------
# INDIVIDUAL ACT CONTENT RENDERERS
# ------------------------------------------------------------------------------
def render_act1_content(t: float) -> Image.Image:
    """ACT 1 (0 - 29.8 s): Ideal CAD Gerber (0 DRC) vs [RUN REAL FAB + REFLOW!] Interactive Toggle."""
    tl = clamp(t, 0.0, T_A1_END)
    z = 1.0 + 0.03 * smoothstep(0.0, T_A1_END, tl)
    im_clean = plate_with_zoom("dfm_s4_fixed_qfn_macro.png", z=z)
    im_fail  = plate_with_zoom("dfm_s1_qfn_bridge_macro.png", z=z)

    fab_mode = (tl >= 11.2)
    im = vfx.apply_act1_cad_vs_fab_vfx(im_clean, im_fail, tl, fab_mode=fab_mode)

    # Interactive Toggle Bar (y=214..326)
    im = draw_glass(im, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.86, border=RED if fab_mode else GREEN, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 226), "INTERACTIVE CAD vs REAL MANUFACTURING SIMULATION:", font=F(MONO_B, 17), fill=SLATE)
    b1 = (60, 258, 524, 312)
    b2 = (556, 258, W - 60, 312)
    d.rounded_rectangle(b1, radius=12, fill=GREEN if not fab_mode else (18, 28, 42), outline=GREEN if not fab_mode else (54, 72, 98), width=2)
    draw_center(d, (b1[0] + b1[2]) // 2, 273, "CAD GERBER (0 DRC!)", F(MONO_B, 19), (8, 12, 18) if not fab_mode else SLATE)
    d.rounded_rectangle(b2, radius=12, fill=RED if fab_mode else (18, 28, 42), outline=RED if fab_mode else (54, 72, 98), width=2)
    draw_center(d, (b2[0] + b2[2]) // 2, 273, "RUN REAL FAB + REFLOW!", F(MONO_B, 19), WHITE if fab_mode else SLATE)

    # Live IPC-6012F DFM Audit Scorecard (y=1396..1698)
    tr = smoothstep(11.2, 12.4, tl)
    im = draw_dfm_scorecard(im, (40, 1396, W - 40, 1698),
                            fin_ar_mil=lerp(3.0, -1.5, tr),
                            dam_mil=lerp(5.0, 0.0, tr),
                            bridge_pct=int(lerp(10, 65, tr)),
                            status_lbl="FAB HOLD · 65% SHORT!" if fab_mode else "CAD DRC: 0 ERRORS",
                            status_col=RED if fab_mode else GREEN)

    # Animated Cursor gliding to click [RUN REAL FAB + REFLOW!] at t = 11.2 s!
    if 8.2 <= tl <= 14.8:
        cu = smoothstep(8.2, 10.8, tl)
        cx = int(lerp(290, 780, cu))
        cy = int(lerp(355, 286, cu))
        pr = 1.0 - abs(tl - 11.2) / 0.24 if abs(tl - 11.2) < 0.24 else 0.0
        rip = clamp((tl - 11.2) / 0.80) if 11.2 <= tl <= 12.0 else 0.0
        draw_cursor(ImageDraw.Draw(im), cx, cy, pressing=pr, ripple=rip)
    return im


def render_act2a_content(t: float) -> Image.Image:
    """ACT 2A (29.8 - 67.8 s): LIVE PBR CNC DRILL-WANDER & ANNULAR RING SIM driven by 2 SLIDERS!"""
    tl = clamp(t - T_A1_END, 0.0, T_A2A_END - T_A1_END)  # 0..38.0 s
    im = Image.new("RGB", (W, H), BG)

    # Slider 1 drags DRILL WANDER: 0.0 -> 4.5 mil across tl = 6..19 s (tears open copper ring to -1.5 mil FAIL!)
    u_w = smoothstep(6.0, 19.0, tl)
    wander = lerp(0.0, 4.5, u_w)
    # Slider 2 grows PAD DIAMETER: 16.0 -> 22.0 mil across tl = 23..33 s (+ Teardrop locks in at tl >= 31 s!)
    u_p = smoothstep(23.0, 33.0, tl)
    pad_m = lerp(16.0, 22.0, u_p)
    td_on = (tl >= 31.0)

    nom_ar = (pad_m - 10.0) * 0.5
    fin_ar = nom_ar - wander
    brk_deg = vfx.eval_breakout_deg(pad_m, 10.0, wander)

    # TOP DUAL-SLIDER DASHBOARD (y=210..438)
    im = draw_glass(im, (40, 210, W - 40, 438), radius=20, tint=(9, 15, 25), alpha=0.88, border=RED if brk_deg > 0 else GREEN, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "LIVE CNC DRILL-WANDER & IPC-6012F BREAKOUT ENGINE (10 mil DRILL):", font=F(MONO_B, 17), fill=GOLD)
    k1x, k1y = draw_slider_widget(d, 60, 256, W - 60, 334, "1. CNC DRILL WANDER (mil)", f"{wander:4.2f} mil ({wander*25.4:3.0f} um)", u_w, col=RED if brk_deg > 0 else CYAN, active=(5.5 <= tl <= 19.8))
    k2x, k2y = draw_slider_widget(d, 60, 346, W - 60, 424, "2. COPPER PAD DIA + TEARDROP", f"PAD {pad_m:4.1f} mil (AR {nom_ar:.1f} mil){' + TD' if td_on else ''}", u_p, col=GREEN if brk_deg == 0 and pad_m > 19 else GOLD, active=(22.5 <= tl <= 34.0))

    # LIVE PBR CNC DRILL & BREAKOUT VIEWPORT (y=456..1268)
    sim = vfx.render_cnc_drill_wander_sim(wander, pad_m, td_on, tl, box=(40, 456, W - 40, 1268))
    im.paste(sim, (40, 456))
    ImageDraw.Draw(im).rounded_rectangle((40, 456, W - 40, 1268), radius=18, outline=RED if brk_deg > 0 else GREEN, width=3)

    # LIVE TELEMETRY STRIP (y=1286..1382)
    im = draw_glass(im, (40, 1286, W - 40, 1382), radius=16, tint=(10, 16, 28), alpha=0.86, border=(72, 102, 142), border_w=2)
    d2 = ImageDraw.Draw(im)
    for idx, (lbl, val, col) in enumerate([
        ("NOMINAL AR", f"{nom_ar:4.1f} mil", CYAN),
        ("FINISHED AR", f"{fin_ar:+4.1f} mil", RED if fin_ar < 0 else GREEN),
        ("BREAKOUT ARC", f"{brk_deg:3.0f} deg", RED if brk_deg > 90 else (AMBER if brk_deg > 0 else GREEN)),
    ]):
        bx = 64 + idx * 324
        d2.text((bx, 1298), lbl, font=F(MONO_B, 16), fill=SLATE)
        d2.text((bx, 1324), val, font=F(MONO_B, 34), fill=col)

    # Bottom DFM Audit Scorecard (y=1396..1698)
    im = draw_dfm_scorecard(im, (40, 1396, W - 40, 1698), fin_ar, 5.0 if brk_deg == 0 else 2.5, 10 if brk_deg == 0 else 42,
                            "CLASS 3 PASS (0 deg)!" if (brk_deg == 0 and pad_m >= 21) else ("BREAKOUT FAIL!" if brk_deg > 0 else "TIGHT MARGIN"),
                            GREEN if (brk_deg == 0 and pad_m >= 21) else (RED if brk_deg > 0 else AMBER))

    # Animated Cursor visibly dragging Slider 1, then gliding down to drag Slider 2!
    if 4.8 <= tl <= 35.0:
        dc = ImageDraw.Draw(im)
        if tl < 20.0:
            cu = smoothstep(4.8, 6.0, tl)
            draw_cursor(dc, int(lerp(180, k1x, cu)), int(lerp(420, k1y, cu)), pressing=1.0 if tl >= 6.0 else 0.0)
        elif tl < 23.0:
            cu = smoothstep(20.0, 23.0, tl)
            draw_cursor(dc, int(lerp(k1x, k2x, cu)), int(lerp(k1y, k2y, cu)), pressing=0.0)
        else:
            draw_cursor(dc, k2x, k2y, pressing=1.0 if tl <= 33.0 else 0.0)
    return im


def render_act2b_content(t: float) -> Image.Image:
    """ACT 2B (67.8 - 97.0 s): LIVE 365 nm UV PHOTOLITHOGRAPHY & SOLDER MASK COLOR SCATTERING SIM!"""
    tl = clamp(t - T_A2A_END, 0.0, T_A2_END - T_A2A_END)  # 0..29.2 s
    im = Image.new("RGB", (W, H), BG)

    # Cursor steps through all 4 LPI Mask Colors synced to vo_02_physics.wav!
    # Green (0..8.5s) -> Blue (8.5..14.0s) -> Black Carbon (14.0..20.5s) -> White TiO2 (20.5..29.2s)!
    if tl < 8.5:
        c_idx = 0
    elif tl < 14.0:
        c_idx = 1
    elif tl < 20.5:
        c_idx = 2
    else:
        c_idx = 3

    # TOP INTERACTIVE COLOR SELECTOR BAR (y=210..438)
    im = draw_glass(im, (40, 210, W - 40, 438), radius=20, tint=(9, 15, 25), alpha=0.88, border=VIOLET, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "INTERACTIVE LPI SOLDER MASK COLOR UV SIMULATOR (4.0 mil TARGET DAM):", font=F(MONO_B, 17), fill=GOLD)
    d.text((62, 254), "Mask Dam = Pad Gap - 2 x Expansion  |  Pigment chemistry governs 365 nm UV cure!", font=F(FONT_B, 22), fill=WHITE)

    btns = [
        ("GREEN (4.0)", (34, 178, 98), (8, 12, 18)),
        ("BLUE (5.0)",  (52, 128, 245), WHITE),
        ("BLACK (5.5)", (66, 74, 88), WHITE),
        ("WHITE (7.0)", (234, 238, 246), (8, 12, 18)),
    ]
    bcx = []
    for idx, (lbl, bgc, fgc) in enumerate(btns):
        bx0 = 60 + idx * 242
        bx1 = bx0 + 230
        sel = (idx == c_idx)
        d.rounded_rectangle((bx0, 304, bx1, 366), radius=12, fill=bgc if sel else (18, 28, 42), outline=WHITE if sel else bgc, width=3 if sel else 2)
        draw_center(d, (bx0 + bx1) // 2, 324, lbl, F(MONO_B, 18), fgc if sel else SLATE)
        bcx.append((bx0 + bx1) // 2)

    notes = [
        "GREEN LPI: Highest UV photo-resolution -> 4.0 mil LDI dam cures straight!",
        "BLUE LPI: Mild UV absorption at base -> requires >= 5.0 mil dam (LDI)!",
        "BLACK LPI: Carbon blocks bottom UV -> uncured foot undercuts (< 5.5 mil fails)!",
        "WHITE TiO2 LPI: Titanium dioxide scatters UV like fog -> needs 7.0-8.0 mil!",
    ]
    d.text((62, 388), notes[c_idx], font=F(MONO_B, 17), fill=GREEN if c_idx == 0 else (AMBER if c_idx == 1 else RED))

    # LIVE 365 nm UV CROSS-SECTION VIEWPORT (y=456..1268)
    sim = vfx.render_uv_mask_color_sim(c_idx, tl, box=(40, 456, W - 40, 1268))
    im.paste(sim, (40, 456))
    ImageDraw.Draw(im).rounded_rectangle((40, 456, W - 40, 1268), radius=18, outline=GREEN if c_idx == 0 else RED, width=3)

    # Bottom DFM Scorecard tracking dam integrity across colors!
    eff_dam = [4.0, 3.3, 1.8, 0.4][c_idx]
    br_risk = [10, 32, 52, 65][c_idx]
    st_lbls = ["GREEN 4.0 mil: PASS!", "BLUE: NEEDS >= 5.0 mil", "BLACK: UNDERCUT FAIL!", "WHITE TiO2: WASHED OUT!"]
    im = draw_dfm_scorecard(im, (40, 1396, W - 40, 1698), 1.5, eff_dam, br_risk,
                            st_lbls[c_idx], GREEN if c_idx == 0 else (AMBER if c_idx == 1 else RED))

    # Cursor visibly clicking Blue (8.5s), Black (14.0s), White (20.5s)!
    dc = ImageDraw.Draw(im)
    for click_t, bi in [(8.5, 1), (14.0, 2), (20.5, 3)]:
        if click_t - 1.5 <= tl <= click_t + 1.1:
            cu = smoothstep(click_t - 1.5, click_t, tl)
            cx = int(lerp(bcx[bi - 1], bcx[bi], cu))
            cy = int(lerp(390, 336, cu))
            pr = 1.0 - abs(tl - click_t) / 0.22 if abs(tl - click_t) < 0.22 else 0.0
            rip = clamp((tl - click_t) / 0.70) if click_t <= tl <= click_t + 0.70 else 0.0
            draw_cursor(dc, cx, cy, pressing=pr, ripple=rip)
    return im


def render_act3_content(t: float) -> Image.Image:
    """ACT 3 (97.0 - 164.0 s): 3-Tab Real Failure-Analysis Microscope Inspector with 1.0 s optical focus-rack!"""
    tl = clamp(t - T_A2_END, 0.0, T_A3_END - T_A2_END)  # 0..67.0 s
    t_s1 = 25.2   # Trap 1 -> Trap 2 (synced to vo_03_trap.wav @ 24.4s!)
    t_s2 = 45.2   # Trap 2 -> Trap 3 (synced to vo_03_trap.wav @ 44.4s!)

    def _plate_trap(idx: int, loc_t: float) -> Image.Image:
        z = 1.0 + 0.03 * smoothstep(0.0, 22.0, loc_t)
        if idx == 0:
            return vfx.apply_act3_trap1_breakout_vfx(plate_with_zoom("dfm_s3_breakout_micro.png", z=z), loc_t)
        elif idx == 1:
            return vfx.apply_act3_trap2_sliver_vfx(plate_with_zoom("dfm_s3_mask_sliver_macro.png", z=z), loc_t)
        else:
            return vfx.apply_act3_trap3_bridge_vfx(plate_with_zoom("dfm_s3_qfn_reflow_bridge.png", z=z), loc_t)

    if tl < t_s1 - 0.5:
        im, active_tab = _plate_trap(0, tl), 0
    elif tl < t_s1 + 0.5:
        u = (tl - (t_s1 - 0.5)) / 1.0
        im = optical_focus_rack(_plate_trap(0, tl), _plate_trap(1, max(0.0, tl - t_s1)), u)
        active_tab = 0 if u < 0.5 else 1
    elif tl < t_s2 - 0.5:
        im, active_tab = _plate_trap(1, tl - t_s1), 1
    elif tl < t_s2 + 0.5:
        u = (tl - (t_s2 - 0.5)) / 1.0
        im = optical_focus_rack(_plate_trap(1, tl - t_s1), _plate_trap(2, max(0.0, tl - t_s2)), u)
        active_tab = 1 if u < 0.5 else 2
    else:
        im, active_tab = _plate_trap(2, tl - t_s2), 2

    # Interactive 3-Tab Trap Bar (y=214..326)
    im = draw_glass(im, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.86, border=AMBER, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 226), "MICROSCOPE FAILURE ANALYSIS INSPECTOR (CLICK TRAP):", font=F(MONO_B, 17), fill=GOLD)
    tabs = ["[1] >90 deg BREAKOUT", "[2] MASK SLIVER", "[3] SOLDER BRIDGE"]
    tab_cx = []
    for idx, txt in enumerate(tabs):
        bx0 = 60 + idx * 324
        bx1 = bx0 + 312
        sel = (idx == active_tab)
        d.rounded_rectangle((bx0, 258, bx1, 312), radius=12, fill=RED if sel else (18, 28, 42), outline=RED if sel else (54, 72, 98), width=2)
        draw_center(d, (bx0 + bx1) // 2, 274, txt, F(MONO_B, 18), WHITE if sel else SLATE)
        tab_cx.append((bx0 + bx1) // 2)

    cards = [
        ("TRAP #1 · >90 deg TANGENTIAL VIA BREAKOUT",
         "Drill wander rips past copper pad right at trace junction!",
         [("IPC CLASS 3 LIMIT", "0 deg BREAKOUT (>=2.0 mil EXT)", GOLD), ("ACTUAL FINISHED AR", "-1.50 mil (110 deg BREACH!)", RED), ("FIELD FAILURE", "THERMAL CYCLE CRACK OPEN", AMBER)]),
        ("TRAP #2 · PEELING SOLDER MASK SLIVERS",
         "Sliver < 4.0 mil undercuts in LPI developer & detaches!",
         [("RESIDUAL DAM", "3.0 mil BLUE/FILM (< 5.5 MIN)", RED), ("PROCESS DEFECT", "SLIVER FLAKES ONTO ENIG PAD", AMBER), ("REFLOW RESULT", "COLD SOLDER / OPEN JOINT!", RED)]),
        ("TRAP #3 · GANG-OPENED QFN SOLDER BRIDGE",
         "3.5 mil mask expansion wipes 7.0 mil gap down to 0.0 mil!",
         [("MASK DAM WEB", "0.0 mil (GANG-OPENED FR-4)", RED), ("PHYSICS", "MOLTEN SAC305 CAPILLARY PULL", AMBER), ("BRIDGING RISK", "65% SHORT-CIRCUIT FAIL!", RED)]),
    ][active_tab]

    im = draw_glass(im, (40, 1398, W - 40, 1698), radius=20, tint=(10, 14, 24), alpha=0.88, border=RED, border_w=2)
    d2 = ImageDraw.Draw(im)
    draw_pill(d2, 64, 1420, cards[0], bg=RED, fg=WHITE, font=F(MONO_B, 18), px=13, py=5)
    d2.text((64, 1468), cards[1], font=F(FONT_B, 26), fill=WHITE)
    for k, (ml, mv, mc) in enumerate(cards[2]):
        my = 1522 + k * 52
        d2.rounded_rectangle((64, my, W - 64, my + 42), radius=10, fill=(16, 24, 38), outline=(44, 62, 86), width=1)
        d2.text((84, my + 10), ml, font=F(MONO_B, 18), fill=SLATE)
        bb = d2.textbbox((0, 0), mv, font=F(MONO_B, 19))
        d2.text((W - 84 - (bb[2] - bb[0]), my + 9), mv, font=F(MONO_B, 19), fill=mc)

    dc = ImageDraw.Draw(im)
    for target_t, t_idx in [(t_s1 - 0.3, 1), (t_s2 - 0.3, 2)]:
        if target_t - 1.8 <= tl <= target_t + 1.3:
            cu = smoothstep(target_t - 1.8, target_t, tl)
            cx = int(lerp(tab_cx[t_idx - 1], tab_cx[t_idx], cu))
            cy = int(lerp(355, 286, cu))
            pr = 1.0 - abs(tl - target_t) / 0.22 if abs(tl - target_t) < 0.22 else 0.0
            rip = clamp((tl - target_t) / 0.70) if target_t <= tl <= target_t + 0.70 else 0.0
            draw_cursor(dc, cx, cy, pressing=pr, ripple=rip)
    return im


def render_act4a_content(t: float) -> Image.Image:
    """ACT 4A (164.0 - 229.5 s): 3-Step Interactive DFM Fix Workstation + Live Audit Scorecard!"""
    tl = clamp(t - T_A3_END, 0.0, T_A4A_END - T_A3_END)  # 0..65.5 s
    t_s1 = 21.5   # Step 1 -> Step 2 (LDI Laser Dam)
    t_s2 = 43.5   # Step 2 -> Step 3 (IPC-6012F Matrix)
    im = Image.new("RGB", (W, H), BG)

    def _sim_step(idx: int, loc_t: float) -> Image.Image:
        if idx == 0:
            return vfx.render_fix1_teardrop_pad_sim(smoothstep(3.0, 13.0, loc_t), loc_t, box=(40, 468, W - 40, 1268))
        elif idx == 1:
            return vfx.render_fix2_ldi_dam_sim(smoothstep(3.0, 13.5, loc_t), loc_t, box=(40, 468, W - 40, 1268))
        else:
            return vfx.render_fix3_dfm_matrix_sim(smoothstep(1.5, 13.0, loc_t), loc_t, box=(40, 468, W - 40, 1268))

    if tl < t_s1 - 0.45:
        panel, step_idx = _sim_step(0, tl), 0
    elif tl < t_s1 + 0.45:
        u = smoothstep(t_s1 - 0.45, t_s1 + 0.45, tl)
        panel = Image.blend(_sim_step(0, tl), _sim_step(1, max(0.0, tl - t_s1)), u)
        step_idx = 0 if u < 0.5 else 1
    elif tl < t_s2 - 0.45:
        panel, step_idx = _sim_step(1, tl - t_s1), 1
    elif tl < t_s2 + 0.45:
        u = smoothstep(t_s2 - 0.45, t_s2 + 0.45, tl)
        panel = Image.blend(_sim_step(1, tl - t_s1), _sim_step(2, max(0.0, tl - t_s2)), u)
        step_idx = 1 if u < 0.5 else 2
    else:
        panel, step_idx = _sim_step(2, tl - t_s2), 2

    # Interactive 3-Step Fix Header (y=210..448)
    im = draw_glass(im, (40, 210, W - 40, 448), radius=20, tint=(9, 15, 25), alpha=0.88, border=GREEN if step_idx >= 1 else CYAN, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "3-STEP IPC-6012F DFM UPGRADE WORKSTATION (LIVE PHYSICS):", font=F(MONO_B, 17), fill=CYAN)
    steps = ["[1] PAD + TEARDROP", "[2] LDI + 5 mil DAM", "[3] DFM RULE MATRIX"]
    st_cx = []
    for idx, txt in enumerate(steps):
        bx0 = 60 + idx * 324
        bx1 = bx0 + 312
        sel = (idx == step_idx)
        d.rounded_rectangle((bx0, 256, bx1, 310), radius=12, fill=GREEN if sel else (18, 28, 42), outline=GREEN if sel else (54, 72, 98), width=2)
        draw_center(d, (bx0 + bx1) // 2, 272, txt, F(MONO_B, 18), (8, 12, 18) if sel else SLATE)
        st_cx.append((bx0 + bx1) // 2)

    kx, ky = 540, 380
    if step_idx == 0:
        u1 = smoothstep(3.0, 13.0, tl)
        kx, ky = draw_slider_widget(d, 60, 330, W - 60, 428, "UPGRADE: 10/16 -> 10/22 mil VIA + TEARDROP",
                                    f"FINISHED AR: {lerp(-1.5, +1.5, u1):+.2f} mil ({'CLASS 3 PASS!' if u1 > 0.7 else 'BREAKOUT!'})", u1, col=GREEN if u1 > 0.7 else GOLD, active=(2.8 <= tl <= 13.6))
    elif step_idx == 1:
        u2 = smoothstep(3.0, 13.5, max(0.0, tl - t_s1))
        kx, ky = draw_slider_widget(d, 60, 330, W - 60, 428, "FILM -> LDI (+/-1.0) · EXP 3.5->1.5 mil",
                                    f"DAM: {lerp(0.0, 5.0, u2):.1f} mil  |  BRIDGE: {int(lerp(65, 10, u2))}%", u2, col=GREEN if u2 > 0.65 else VIOLET, active=(2.5 <= (tl - t_s1) <= 14.0))
    else:
        draw_pill(d, 64, 336, "ALL 7 IPC-6012F / IPC-2222 DFM CHECKS: 100% VERIFIED PASS!", bg=(14, 38, 28), fg=GREEN, font=F(MONO_B, 18), px=14, py=7)
        d.text((64, 388), "Green LPI (4 mil) · Cu-Scaled Trace/Space · Drill-to-Cu >= 10 mil · Class 3 Teardrops", font=F(MONO_B, 15), fill=GOLD)

    im.paste(panel, (40, 468))
    ImageDraw.Draw(im).rounded_rectangle((40, 468, W - 40, 1268), radius=18, outline=GREEN if step_idx >= 1 else CYAN, width=3)

    # Bottom Live DFM Audit Scorecard visibly converging from RED FAIL -> 100% EMERALD PASS!
    if step_idx == 0:
        u1 = smoothstep(3.0, 13.0, tl)
        im = draw_dfm_scorecard(im, (40, 1290, W - 40, 1698), lerp(-1.5, +1.5, u1), 0.0, 65,
                                "STEP 1: 0 deg BREAKOUT!" if u1 > 0.7 else "GROWING PAD + TEARDROP...", GREEN if u1 > 0.7 else AMBER)
    elif step_idx == 1:
        u2 = smoothstep(3.0, 13.5, max(0.0, tl - t_s1))
        im = draw_dfm_scorecard(im, (40, 1290, W - 40, 1698), 1.5, lerp(0.0, 5.0, u2), int(lerp(65, 10, u2)),
                                "STEP 2: 5.0 mil DAM PASS!" if u2 > 0.65 else "SCANNING LDI LASER...", GREEN if u2 > 0.65 else VIOLET)
    else:
        im = draw_dfm_scorecard(im, (40, 1290, W - 40, 1698), 2.0, 5.0, 10, "IPC-6012F CLASS 3: 100% PASS!", GREEN)

    dc = ImageDraw.Draw(im)
    if (2.5 <= tl <= 14.0) or (step_idx == 1 and 2.5 <= (tl - t_s1) <= 14.2):
        draw_cursor(dc, kx, ky, pressing=1.0)
    elif abs(tl - (t_s1 - 0.25)) < 1.3:
        cu = smoothstep(t_s1 - 1.55, t_s1 - 0.25, tl)
        draw_cursor(dc, int(lerp(st_cx[0], st_cx[1], cu)), int(lerp(340, 283, cu)),
                    pressing=1.0 if abs(tl - (t_s1 - 0.25)) < 0.2 else 0.0,
                    ripple=clamp((tl - (t_s1 - 0.25)) / 0.7) if tl >= t_s1 - 0.25 else 0.0)
    elif abs(tl - (t_s2 - 0.25)) < 1.3:
        cu = smoothstep(t_s2 - 1.55, t_s2 - 0.25, tl)
        draw_cursor(dc, int(lerp(st_cx[1], st_cx[2], cu)), int(lerp(340, 283, cu)),
                    pressing=1.0 if abs(tl - (t_s2 - 0.25)) < 0.2 else 0.0,
                    ripple=clamp((tl - (t_s2 - 0.25)) / 0.7) if tl >= t_s2 - 0.25 else 0.0)
    return im


def render_act4b_content(t: float) -> Image.Image:
    """ACT 4B (229.5 - 248.5 s): PIXEL-LOCKED HARDWARE SPLIT-CALIPER + LIVE 2.2x OPTICAL LOUPE!"""
    tl = clamp(t - T_A4A_END, 0.0, T_A4_END - T_A4A_END)  # 0..19.0 s
    bad_im  = load_plate("dfm_s1_qfn_bridge_macro.png").copy()
    good_im = load_plate("dfm_s4_fixed_qfn_macro.png").copy()

    # Smooth sweeping split-caliper: sweeps right -> left unveiling clean FIXED board across all 4 bridged QFN rows!
    u_sweep = smoothstep(1.5, 9.5, tl) - 0.14 * smoothstep(10.8, 13.8, tl) + 0.12 * smoothstep(14.5, 17.5, tl)
    split_x = int(lerp(W - 140, 140, clamp(u_sweep)))

    out = bad_im.copy()
    out.paste(good_im.crop((split_x, 0, W, H)), (split_x, 0))

    d = ImageDraw.Draw(out)
    d.line((split_x, 210, split_x, 1380), fill=CYAN, width=5)
    handle_y = 955
    d.rounded_rectangle((split_x - 54, handle_y - 24, split_x + 54, handle_y + 24), radius=14, fill=CYAN, outline=WHITE, width=3)
    draw_center(d, split_x, handle_y - 11, "< SLIDE >", F(MONO_B, 17), (8, 12, 18))

    if split_x > 260:
        draw_pill(d, 56, 350, "BEFORE: BRIDGES + BREAKOUT!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    if split_x < W - 300:
        aft_txt = "AFTER: 5 mil DAMS + TEARDROPS!"
        bba = d.textbbox((0, 0), aft_txt, font=F(MONO_B, 17))
        draw_pill(d, W - 56 - (bba[2] - bba[0]) - 24, 350, aft_txt, bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)

    out = draw_glass(out, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.86, border=GREEN, border_w=2)
    d2 = ImageDraw.Draw(out)
    d2.text((62, 226), "PIXEL-LOCKED HARDWARE REDESIGN PROOF (EXACT SAME QFN BOARD!):", font=F(MONO_B, 17), fill=CYAN)
    d2.text((62, 256), "4x QFN Bridges + Breakout Vias -> 5 mil Mask Dams + Class 3 Teardrops", font=F(FONT_B, 22), fill=WHITE)
    d2.text((62, 292), "Result: Zero Breakout (0 deg) + 5.0 mil Mask Web -> Bridging Risk 65% -> 10%!", font=F(MONO_B, 16), fill=GREEN)

    # Live 2.2x optical loupe zoomed squarely onto the pristine bottom-right QFN pins (previously bridged!)
    if tl > 8.8:
        out = vfx.draw_optical_loupe(out, 596, 1326, dst_cx=252, dst_cy=578, radius=146, mag=2.2,
                                     ring_col=GREEN, label="2.2x 5 mil DAMS · ZERO BRIDGE!")

    out = draw_dfm_scorecard(out, (40, 1396, W - 40, 1698),
                             lerp(-1.5, +1.5, clamp(u_sweep)),
                             lerp(0.0, 5.0, clamp(u_sweep)),
                             int(lerp(65, 10, clamp(u_sweep))),
                             "IPC-6012F CLASS 3: PASS!" if u_sweep > 0.65 else "SLIDING CALIPER...",
                             GREEN if u_sweep > 0.65 else AMBER)

    if 1.0 <= tl <= 14.8:
        draw_cursor(ImageDraw.Draw(out), split_x + 12, handle_y + 10, pressing=1.0 if 1.5 <= tl <= 13.8 else 0.0)
    return out


_OUTRO_GRID = None


def _render_act5_checklist(tl: float) -> Image.Image:
    """ACT 5 Checklist (248.5 - 285.0 s): Hero Class 3 PCB + Live Teardrop Pulses + 4 Golden DFM Rules."""
    z = 1.01 + 0.06 * smoothstep(0.0, 36.0, tl)
    im = plate_with_zoom("dfm_s5_hero_class3_pcb.png", z=z)
    im = vfx.apply_act5_hero_dfm_vfx(im, tl)

    im = draw_glass(im, (42, 222, W - 42, 816), radius=22, tint=(8, 13, 22), alpha=0.86, border=GOLD, border_w=2)
    d = ImageDraw.Draw(im)
    draw_pill(d, 68, 246, "4 GOLDEN IPC-6012F / IPC-2222 DFM RULES", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), px=14, py=6)

    rules = [
        (0.5,  "1. REAL ANNULAR RING + TEARDROPS", "Class 2 >= 4.5 mil AR; Class 3 >= 6.0-6.5 mil AR + copper teardrops."),
        (9.2,  "2. LDI LASER + 1.5 mil EXPANSION", "Specify LDI (+/-1.0 mil) to preserve a rock-solid 4.0-5.0 mil mask dam."),
        (18.2, "3. GREEN LPI ON FINE-PITCH IC",    "Green = 4.0 mil dam vs Black (5.5) & White TiO2 (7.0-8.0 mil)!"),
        (26.8, "4. SCALE TRACE & DRILL TO Cu OZ",  "1 oz: 4/4 mil · 2 oz: 6/6 · 3 oz: 10/10 mil · Drill-to-Cu >= 10 mil."),
    ]
    for i, (t_on, head, sub) in enumerate(rules):
        ry = 304 + i * 122
        lit = smoothstep(t_on, t_on + 0.6, tl)
        b_col = tuple(int(lerp(42, c, lit)) for c in GREEN) if lit > 0.1 else (42, 60, 84)
        d.rounded_rectangle((68, ry, W - 68, ry + 104), radius=14, fill=(14, 22, 36), outline=b_col, width=2)
        d.ellipse((86, ry + 26, 120, ry + 60), fill=GREEN if lit > 0.5 else (28, 42, 62))
        draw_center(d, 103, ry + 32, str(i + 1), F(MONO_B, 20), (8, 12, 18) if lit > 0.5 else SLATE)
        d.text((138, ry + 16), head, font=F(MONO_B, 22), fill=GOLD if lit > 0.5 else SLATE)
        d.text((138, ry + 54), sub, font=F(FONT_M, 18), fill=WHITE if lit > 0.5 else DIM)

    im = draw_glass(im, (68, 1598, W - 68, 1698), radius=18, tint=(8, 16, 24), alpha=0.84, border=GREEN, border_w=2)
    d2 = ImageDraw.Draw(im)
    draw_center(d2, W // 2, 1614, "IPC-6012F CLASS 3 · ZERO BREAKOUT · ZERO BRIDGING", F(MONO_B, 20), GREEN)
    draw_center(d2, W // 2, 1650, "Run live DFM audits in Module ext_dfm_mask_ring.js (Toolkit v10)", F(MONO_M, 17), SLATE)
    return im


def _render_signature_sonar_outro(t: float) -> Image.Image:
    """
    SIGNATURE SMTINSIDER GOLDEN ANAMORPHIC SONAR OUTRO (285.00 - 290.50 s)!
    Matches Reels #1-#22 brand identity 100%:
      - Dual expanding golden sonar rings + horizontal anamorphic lens flare + warm center glow
      - Centered SMTINSIDER (86 px gold), HARDWARE ENGINEERING PHYSICS (28 px white),
        and IPC-6012F · IPC-2222 · DFM AUDIT LAB (22 px slate), with silky fade-to-black tail.
    """
    global _OUTRO_GRID
    if _OUTRO_GRID is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt((xx - W * 0.5) ** 2 + (yy - H * 0.46) ** 2)
        flare_base = np.exp(-((yy - H * 0.46) / 6.0) ** 2) * np.exp(-((xx - W * 0.5) / 390.0) ** 2)
        glow_base = np.exp(-(r / 270.0) ** 2) * 0.45
        _OUTRO_GRID = (r, flare_base, glow_base)
    r, flare_base, glow_base = _OUTRO_GRID

    uo = clamp((t - T_OUTRO_START) / (TOTAL_DUR - T_OUTRO_START))
    fade_in  = smoothstep(0.0, 0.16, uo)
    fade_out = 1.0 - smoothstep(0.76, 1.0, uo)
    fade = fade_in * fade_out

    ring1 = np.exp(-((r - (70.0 + 520.0 * uo)) / 9.0) ** 2) * (1.0 - uo)
    ring2 = np.exp(-((r - (25.0 + 345.0 * uo)) / 6.5) ** 2) * (1.0 - uo * 0.80)
    flare = flare_base * (1.0 - 0.5 * uo)

    arr = np.empty((H, W, 3), dtype=np.float32)
    arr[:, :, 0] = BG[0] + 248.0 * (ring1 + 0.70 * ring2 + 0.85 * flare) + 84.0 * glow_base
    arr[:, :, 1] = BG[1] + 196.0 * (ring1 + 0.70 * ring2 + 0.70 * flare) + 64.0 * glow_base
    arr[:, :, 2] = BG[2] +  72.0 * (ring1 + 0.70 * ring2 + 0.35 * flare) + 32.0 * glow_base
    arr *= fade_out

    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    cw = tuple(int(v * fade) for v in WHITE)
    cg = tuple(int(v * fade) for v in GOLD)
    cs = tuple(int(v * fade) for v in SLATE)
    draw_center(d, W // 2, 810, "SMTINSIDER", F(FONT_B, 86), cg)
    draw_center(d, W // 2, 926, "HARDWARE ENGINEERING PHYSICS", F(MONO_B, 28), cw)
    draw_center(d, W // 2, 984, "IPC-6012F · IPC-2222 · DFM AUDIT LAB", F(MONO_M, 22), cs)
    return im


def render_act5_content(t: float) -> Image.Image:
    tl = clamp(t - T_A4_END, 0.0, TOTAL_DUR - T_A4_END)
    if t <= T_OUTRO_START:
        return _render_act5_checklist(tl)
    elif t >= T_OUTRO_START + 1.20:
        return _render_signature_sonar_outro(t)
    else:
        u = (t - T_OUTRO_START) / 1.20
        return optical_focus_rack(_render_act5_checklist(tl), _render_signature_sonar_outro(t), u)


# ------------------------------------------------------------------------------
# MASTER FRAME COMPOSER (Silky 1.0 s optical focus-rack across ALL boundaries!)
# ------------------------------------------------------------------------------
def render_frame(frame_idx: int) -> Image.Image:
    t = frame_idx / FPS
    half = TRANS_DUR * 0.5

    def _stage(ti: float) -> Image.Image:
        if ti < T_A1_END:   return render_act1_content(ti)
        if ti < T_A2A_END:  return render_act2a_content(ti)
        if ti < T_A2_END:   return render_act2b_content(ti)
        if ti < T_A3_END:   return render_act3_content(ti)
        if ti < T_A4A_END:  return render_act4a_content(ti)
        if ti < T_A4_END:   return render_act4b_content(ti)
        return render_act5_content(ti)

    im = None
    for tb in (T_A1_END, T_A2A_END, T_A2_END, T_A3_END, T_A4A_END, T_A4_END):
        if abs(t - tb) < half:
            u = (t - (tb - half)) / TRANS_DUR
            im = optical_focus_rack(_stage(tb - 0.01), _stage(tb + 0.01), u)
            break
    if im is None:
        im = _stage(t)

    im = apply_chrome(im, t)
    if t < 0.45:
        fade_in = smoothstep(0.0, 0.45, t)
        im = Image.fromarray((np.asarray(im, dtype=np.float32) * fade_in).astype(np.uint8))
    return im


# ------------------------------------------------------------------------------
# CINEMA BROADCAST AUDIO MIXER (VO + Sidechain Dark Lab Pad + Whooshes + Sonar!)
# ------------------------------------------------------------------------------
def build_audio_mix(out_wav: str):
    sr = 48000
    n_tot = int(round(TOTAL_DUR * sr))
    mix = np.zeros((n_tot, 2), dtype=np.float32)
    vo_env = np.zeros(n_tot, dtype=np.float32)

    for fname, t0 in VO_CUES:
        p = os.path.join(AUDIO_DIR, fname)
        with wave.open(p, "rb") as wf:
            in_sr = wf.getframerate()
            ch = wf.getnchannels()
            raw = wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            arr = arr.reshape(-1, ch).mean(axis=1)
        if in_sr != sr:
            new_n = int(round(len(arr) * sr / in_sr))
            arr = np.interp(np.linspace(0, len(arr) - 1, new_n), np.arange(len(arr)), arr).astype(np.float32)
        pk = float(np.max(np.abs(arr))) + 1e-6
        arr = arr * (0.78 / pk)
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(arr))
        ln = i1 - i0
        if ln > 0:
            mix[i0:i1, 0] += arr[:ln]
            mix[i0:i1, 1] += arr[:ln]
            vo_env[i0:i1] = np.maximum(vo_env[i0:i1], np.abs(arr[:ln]))

    # Sidechain-ducked dark studio harmonic pad (subtle minor->major lift in Act 4!)
    t_ax = np.arange(n_tot, dtype=np.float32) / sr
    u_maj = np.clip((t_ax - T_A3_END) / 2.5, 0.0, 1.0)
    f_3rd = 164.81 * (1.0 - u_maj) + 174.61 * u_maj
    pad = (0.45 * np.sin(2 * math.pi * 65.41 * t_ax)
           + 0.30 * np.sin(2 * math.pi * 98.00 * t_ax + 0.6)
           + 0.16 * np.sin(2 * math.pi * f_3rd * t_ax + 1.1)
           + 0.08 * np.sin(2 * math.pi * 196.00 * t_ax + 0.3 * np.sin(0.32 * t_ax)))
    step = 480
    env_ds = np.max(vo_env[: (n_tot // step) * step].reshape(-1, step), axis=1)
    ker = np.ones(25, dtype=np.float32) / 25.0
    env_sm = np.convolve(env_ds, ker, mode="same")
    env_full = np.interp(np.arange(n_tot), np.arange(len(env_sm)) * step, env_sm)
    duck = np.clip(1.0 - 1.65 * env_full, 0.28, 1.0)
    bed_fade = np.minimum(np.clip(t_ax / 1.5, 0.0, 1.0), np.clip((TOTAL_DUR - t_ax) / 2.2, 0.0, 1.0))
    bed = (pad * 0.060 * duck * bed_fade).astype(np.float32)
    mix[:, 0] += bed * 0.96
    mix[:, 1] += bed * 1.04

    rng = np.random.default_rng(2399)

    def add_sfx(t_s: float, kind: str):
        i0 = int(round(t_s * sr))
        if kind == "whoosh":
            dur = int(0.96 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            env = np.maximum(0.0, np.sin(np.pi * ts / 0.96)) ** 1.6
            sig = np.convolve(rng.normal(0.0, 1.0, dur), np.ones(52) / 52.0, mode="same").astype(np.float32) * env * 0.20
        elif kind == "click":
            dur = int(0.055 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            sig = (np.exp(-ts / 0.009) * (0.7 * np.sin(2 * math.pi * 1720 * ts) + 0.4 * np.sin(2 * math.pi * 3340 * ts)) * 0.16).astype(np.float32)
        elif kind == "snap":
            dur = int(0.36 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            sig = ((np.exp(-ts / 0.015) * rng.normal(0.0, 1.0, dur) * 0.42
                    + np.exp(-ts / 0.12) * np.sin(2 * math.pi * 62 * ts) * 0.78) * 0.24).astype(np.float32)
        elif kind == "sonar":
            dur = int(2.60 * sr)
            ts = np.arange(dur, dtype=np.float32) / sr
            sig = (np.exp(-ts / 0.85) * (0.55 * np.sin(2 * math.pi * 659.25 * ts)
                                         + 0.30 * np.sin(2 * math.pi * 987.77 * ts)
                                         + 0.25 * np.sin(2 * math.pi * 1318.51 * ts)) * 0.20).astype(np.float32)
        else:
            return
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            mix[i0:i1, 0] += sig[:i1 - i0]
            mix[i0:i1, 1] += sig[:i1 - i0]

    for wt in [T_A1_END - 0.5, T_A2A_END - 0.5, T_A2_END - 0.5, T_A3_END - 0.5, T_A4A_END - 0.5, T_A4_END - 0.5, T_OUTRO_START - 0.2]:
        add_sfx(wt, "whoosh")
    add_sfx(11.2, "snap")
    for ct in [76.3, 81.8, 88.3, 121.9, 141.9, 185.2, 207.2]:
        add_sfx(ct, "click")
    add_sfx(T_OUTRO_START + 0.35, "sonar")

    pk = float(np.max(np.abs(mix))) + 1e-6
    if pk > 0.90:
        mix *= (0.90 / pk)
    pcm = np.clip(mix * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {out_wav}")


def _render_frame_bytes(fi: int) -> bytes:
    return render_frame(fi).tobytes()


def render_previews():
    os.makedirs(BUILD_DIR, exist_ok=True)
    # 14 frames spanning EVERY stage + transition + Golden Sonar Outro!
    times = [4.0, 15.0, 49.0, 64.5, 71.0, 93.0, 108.0, 130.0, 152.0, 198.0, 222.0, 240.0, 278.0, 287.4]
    thumbs = []
    for ts in times:
        f_im = render_frame(int(round(ts * FPS)))
        thumbs.append((ts, f_im.resize((360, 640), Image.Resampling.LANCZOS)))

    s1 = Image.new("RGB", (360 * 4, 640 * 2), (6, 9, 15))
    for i, (ts, th) in enumerate(thumbs[:8]):
        s1.paste(th, ((i % 4) * 360, (i // 4) * 640))
    p1 = os.path.join(BASE_DIR, "preview_sheet_1.jpg")
    s1.save(p1, quality=90)

    s2 = Image.new("RGB", (360 * 3, 640 * 2), (6, 9, 15))
    for i, (ts, th) in enumerate(thumbs[8:]):
        s2.paste(th, ((i % 3) * 360, (i // 3) * 640))
    p2 = os.path.join(BASE_DIR, "preview_sheet_2.jpg")
    s2.save(p2, quality=90)
    print(f"[PREVIEW] Saved {p1} and {p2}")


def render_full_mp4():
    os.makedirs(BUILD_DIR, exist_ok=True)
    raw_wav  = os.path.join(BUILD_DIR, "mix_raw.wav")
    norm_wav = os.path.join(BUILD_DIR, "mix_norm.wav")
    build_audio_mix(raw_wav)

    # 2-pass EBU R128 broadcast loudness normalization (-14.0 LUFS, -2.0 dBTP + alimiter)
    p1 = subprocess.run([
        FFMPEG, "-hide_banner", "-y", "-i", raw_wav,
        "-af", "loudnorm=I=-14.0:TP=-2.0:LRA=7.0:print_format=json", "-f", "null", "-"
    ], capture_output=True, text=True, check=True)
    j = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S).group(0))
    af = (f"loudnorm=I=-14.0:TP=-2.0:LRA=7.0:linear=true"
          f":measured_I={j['input_i']}:measured_LRA={j['input_lra']}"
          f":measured_TP={j['input_tp']}:measured_thresh={j['input_thresh']}"
          f":offset={j['target_offset']},alimiter=limit=0.79:attack=0.5:release=50:level=disabled")
    subprocess.run([
        FFMPEG, "-y", "-hide_banner", "-loglevel", "warning",
        "-i", raw_wav, "-af", af, "-ar", "48000", "-ac", "2", norm_wav
    ], check=True)

    # Stream ordered RGB24 frames via 2-worker Pool into ffmpeg H.264 High (CRF 23 -> ~80-88 MiB, <100 MB Drive cap!)
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", norm_wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-level:v", "4.2", "-r", str(FPS),
        "-c:a", "aac", "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    n_workers = max(2, min(4, os.cpu_count() or 2))
    print(f"[RENDER] Starting {TOTAL_FRAMES} frames ({TOTAL_DUR:.2f}s) with {n_workers} worker(s)...", flush=True)
    with mp.Pool(processes=n_workers) as pool:
        for fi, raw in enumerate(pool.imap(_render_frame_bytes, range(TOTAL_FRAMES), chunksize=12)):
            proc.stdin.write(raw)
            if fi % 600 == 0 or fi == TOTAL_FRAMES - 1:
                el = time.time() - t0
                fps_r = (fi + 1) / max(0.01, el)
                eta = (TOTAL_FRAMES - fi - 1) / max(0.01, fps_r)
                print(f"[RENDER] {fi + 1:4d}/{TOTAL_FRAMES} ({100*(fi+1)/TOTAL_FRAMES:5.1f}%) · {fps_r:5.1f} fps · ETA {eta:5.0f}s", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {rc}")
    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] Rendered {OUT_MP4} ({sz_mb:.2f} MiB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 14-frame visual QA contact sheets")
    args = ap.parse_args()
    if args.preview:
        render_previews()
    else:
        render_full_mp4()
