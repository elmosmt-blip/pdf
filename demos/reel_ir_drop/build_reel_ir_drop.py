#!/usr/bin/env python3
"""
SMTInsider Reel #24 — "Swiss-Cheese" Power Plane DC IR Drop, BGA Anti-Pad Necking & Via Crowding
=================================================================================================
Cinema-Interactive v5.7 ULTRA-SMOOTH Vertical 9:16 Master (1080x1920 @ 30 fps, 328.00 s)
Physics Verified 100% against: src/engine/calculators/ext_ir_planar_mag.js
  - Maxwell-Garnett Perforated Sheet Resistance & BGA Anti-Pad Constriction (0.80 mm pitch)
  - 25 um Plated PTH Power Via Current Crowding (2.2x nearest-via load hogging)
  - Staggered Oval Anti-Pads + Parallel 2 oz Planes + Differential Kelvin Remote Sense
  - Mandatory 1.20 s Optical Dissolve into Signature SMTInsider Golden Anamorphic Sonar Outro!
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
import ir_vfx_sim as vfx

# ------------------------------------------------------------------------------
# CONFIGURATION & TIMELINE (TOTAL_DUR = 328.00 s / 9,840 frames @ 30 fps)
# ------------------------------------------------------------------------------
W, H = 1080, 1920
FPS = 30
T_OUTRO_START = 322.50
TOTAL_DUR = 328.00
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))
FFMPEG = "/tmp/c2v-bin/ffmpeg"

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
SCENE_DIR = os.path.join(BASE_DIR, "scenes")
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
BUILD_DIR = os.path.join(BASE_DIR, "build")
OUT_MP4   = os.path.join(BASE_DIR, "SMTInsider_Power_Plane_IR_Drop_Swiss_Cheese_9x16.mp4")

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

# Exact Act Boundaries locked to audited voice-00 stems (314.00 s total VO)
T_A1_END  = 36.80
T_A2A_END = 96.80
T_A2_END  = 120.50
T_A3_END  = 194.50
T_A4A_END = 260.00
T_A4_END  = 280.30
TRANS_DUR = 1.00

VO_CUES = [
    ("vo_01_hook.wav",    0.40),
    ("vo_02_physics.wav", 37.60),
    ("vo_03_trap.wav",    121.30),
    ("vo_04_fix.wav",     195.30),
    ("vo_05_rule.wav",    281.10),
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
# SCENE PLATE LOADER & OPTICAL FOCUS-RACK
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
# FROSTED GLASS, CURSOR & WIDGET HELPERS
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
    bb = draw.textbbox((0, 0), val_str, font=F(MONO_B, 18))
    draw.text((x1 - 18 - (bb[2] - bb[0]), y0 + 9), val_str, font=F(MONO_B, 18), fill=col)
    tx0, tx1, ty = x0 + 20, x1 - 20, y1 - 20
    draw.rounded_rectangle((tx0, ty - 5, tx1, ty + 5), radius=5, fill=(32, 46, 66))
    kx = int(lerp(tx0, tx1, clamp(u)))
    draw.rounded_rectangle((tx0, ty - 5, kx, ty + 5), radius=5, fill=col)
    r = 12 if active else 10
    draw.ellipse((kx - r, ty - r, kx + r, ty + r), fill=WHITE, outline=col, width=3)
    return kx, ty


# ------------------------------------------------------------------------------
# LIVE PDN DC IR-DROP & THERMAL TELEMETRY SCORECARD (Bottom Strip y=1396..1698)
# ------------------------------------------------------------------------------
def draw_pdn_scorecard(im: Image.Image, box, ir_drop_mv: float, v_die: float,
                       web_j: float, peak_via_a: float, status_lbl: str, status_col) -> Image.Image:
    im = draw_glass(im, box, radius=18, tint=(8, 14, 24), alpha=0.88, border=status_col, border_w=2)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    draw_pill(d, x0 + 18, y0 + 14, "PDN DC IR-DROP AUDIT (ext_ir_planar_mag.js)", bg=(18, 30, 48), fg=CYAN, font=F(MONO_B, 16), px=10, py=4)
    bb = d.textbbox((0, 0), status_lbl, font=F(MONO_B, 16))
    draw_pill(d, x1 - 18 - (bb[2] - bb[0]) - 20, y0 + 14, status_lbl, bg=status_col,
              fg=WHITE if status_col == RED else (8, 12, 18), font=F(MONO_B, 16), px=10, py=4)

    rows = [
        ("TOTAL IR DROP (BUDGET <= 30 mV)", f"{ir_drop_mv:5.1f} mV (V_DIE {v_die:.3f} V)",
         clamp(ir_drop_mv / 120.0), GREEN if ir_drop_mv <= 30.0 else (AMBER if ir_drop_mv <= 60.0 else RED)),
        ("WEB CURRENT DENSITY (J_MAX)", f"{web_j:5.1f} A/mm2 ({'SAFE' if web_j <= 65 else ('HOT' if web_j <= 180 else 'BURN!')})",
         clamp(web_j / 350.0), GREEN if web_j <= 65.0 else (AMBER if web_j <= 180.0 else RED)),
        ("PEAK CROWDED POWER VIA", f"{peak_via_a:4.2f} A/via (LIMIT <= 3.0 A)",
         clamp(peak_via_a / 12.0), GREEN if peak_via_a <= 3.0 else (AMBER if peak_via_a <= 6.5 else RED)),
    ]
    for i, (lbl, val, u_b, col) in enumerate(rows):
        ry = y0 + 66 + i * 74
        d.text((x0 + 22, ry), lbl, font=F(MONO_B, 16), fill=SLATE)
        bbv = d.textbbox((0, 0), val, font=F(MONO_B, 17))
        d.text((x1 - 22 - (bbv[2] - bbv[0]), ry - 1), val, font=F(MONO_B, 17), fill=col)
        bx0, bx1, by0, by1 = x0 + 22, x1 - 22, ry + 30, ry + 50
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=8, fill=(20, 30, 46))
        fw = int((bx1 - bx0) * max(0.05, u_b))
        d.rounded_rectangle((bx0, by0, bx0 + fw, by1), radius=8, fill=col)
    return im


# ------------------------------------------------------------------------------
# UNIFIED HEADER, PROGRESS BAR & CAPTION CHROME
# ------------------------------------------------------------------------------
def get_header_meta(t: float):
    if t < T_A1_END:
        return ("ACT 1 · BROWNOUT", "2 oz PLANE — WHY 142 C HOTSPOT?!", RED)
    elif t < T_A2A_END:
        return ("ACT 2 · SWISS-CHEESE", "ANTI-PAD NECKING & 25x PENALTY", GOLD)
    elif t < T_A2_END:
        return ("ACT 2 · VIA ARRAY", "2.2x POWER VIA CURRENT CROWDING", AMBER)
    elif t < T_A3_END:
        return ("ACT 3 · 3 TRAPS", "3 DEADLY HIGH-CURRENT PDN TRAPS", RED)
    elif t < T_A4A_END:
        return ("ACT 4 · 3 FIXES", "SHRINK ANTI-PAD + 2x2 oz + KELVIN", CYAN)
    elif t < T_A4_END:
        return ("ACT 4 · PROOF", "REAL HARDWARE FLIR SPLIT-CALIPER", GREEN)
    else:
        return ("ACT 5 · RULES", "4 GOLDEN POWER-PLANE IR RULES", GOLD)


CAPTIONS = [
    # Act 1 (0 - 36.8 s)
    (  0.4,  8.5, "Your 1.0 V, 40 A FPGA sits on a thick 2 oz copper plane..."),
    (  8.5, 17.2, "So why did it brown out & burn a 142 C BGA hotspot?!"),
    ( 17.2, 26.8, "Every via punches an anti-pad -> solid Cu turns to Swiss cheese!"),
    ( 26.8, 35.8, "Watch the X-ray cutaway, 3 IR traps, and the 3-step fix."),

    # Act 2A (36.8 - 96.8 s)
    ( 37.6, 47.0, "Solid 2 oz Cu @ 55 C = 0.282 mOhm/sq -> only 19.2 mV drop!"),
    ( 47.0, 59.5, "Grow BGA anti-pad 0.35 -> 0.68 mm: web shrinks to 0.12 mm!"),
    ( 59.5, 73.5, "7.04x Swiss-Cheese Penalty! Drop hits 75 mV (0.925 V brownout)!"),
    ( 73.5, 86.0, "Push anti-pad to 0.77 mm -> holes MERGE into a 0.03 mm sliver!"),
    ( 86.0, 96.4, "25.0x penalty -> 227 mV crash & 718 A/mm2 copper burnout!"),

    # Act 2B (96.8 - 120.5 s)
    ( 97.2, 108.5, "Power vias do NOT share evenly: nearest 8 vias hog 2.2x load!"),
    (108.5, 119.5, "11.0 A down one 25 um barrel chars FR-4 & cracks the knee!"),

    # Act 3 (120.5 - 194.5 s)
    (121.3, 134.0, "TRAP #1: Outer BGA via row acts like a dam -> 142 C crescent!"),
    (134.0, 146.8, "All 40 A squeeze at the entry edge while the die center starves."),
    (147.2, 159.5, "TRAP #2: 0.75 mm anti-pads merge & slice copper into dead islands!"),
    (159.5, 170.2, "Detoured current dumps 9.08 W of Joule heat into the FR-4 core."),
    (170.6, 182.5, "TRAP #3: Only 8 power vias force 11 A peak into one 25 um barrel!"),
    (182.5, 193.8, "I^2R heat delaminates resin & fractures the inner plane knee!"),

    # Act 4A (194.5 - 260.0 s)
    (195.3, 208.5, "FIX #1: Shrink BGA anti-pad 0.68 -> 0.48 mm (web triples -> 0.32 mm)!"),
    (208.5, 221.8, "Penalty drops 7.04x -> 2.46x, cutting IR drop to 35.8 mV!"),
    (222.2, 233.0, "FIX #2: Add 2nd parallel 2 oz plane + staggered oval anti-pads!"),
    (233.0, 242.5, "Drop falls inside spec: 20.9 mV · J drops 192 -> 36 A/mm2!"),
    (242.8, 251.5, "FIX #3: Scale to 32 stitched power vias + Kelvin remote sense!"),
    (251.5, 259.6, "Peak via 11 -> 2.68 A · Drop 16.4 mV · Heat 9.08 -> 0.66 W!"),

    # Act 4B (260.0 - 280.3 s)
    (260.4, 270.0, "Slide the Split-Caliper across the exact same FPGA board!"),
    (270.0, 279.5, "142 C hotspot vanishes -> cool 44 C plane locked at 0.984 V!"),

    # Act 5 (280.3 - 322.0 s)
    (281.1, 292.0, "RULE 1: Keep >= 0.25-0.32 mm solid copper web between anti-pads."),
    (292.0, 302.0, "RULE 2: Budget Swiss-Cheese R, never solid Cu; parallel 2 oz > 30 A."),
    (302.0, 312.5, "RULE 3: Use staggered power vias keeping peak crowded I < 3 A/via."),
    (312.5, 322.0, "RULE 4: Route diff Kelvin V_SENSE right to the center BGA balls!"),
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
    if t >= T_OUTRO_START + 0.80:
        return im
    chrome_alpha = 1.0 - smoothstep(T_OUTRO_START - 0.20, T_OUTRO_START + 0.80, t)
    orig = im if chrome_alpha < 0.999 else None

    im = draw_glass(im, (36, 36, W - 36, 188), radius=22, tint=(8, 13, 22), alpha=0.82, border=(72, 102, 142), border_w=2)
    d = ImageDraw.Draw(im)
    ta = text_dip_alpha(t)
    badge, title, bcol = get_header_meta(t)
    draw_pill(d, 56, 54, "SMTINSIDER · REEL #24", bg=(18, 30, 48), fg=CYAN, font=F(MONO_B, 17), px=12, py=5)
    bb = d.textbbox((0, 0), badge, font=F(MONO_B, 17))
    badge_x = W - 56 - (bb[2] - bb[0]) - 24
    fg_b = WHITE if bcol in (RED, VIOLET) else (8, 12, 18)
    bc_f = tuple(int(lerp(24, c, ta)) for c in bcol)
    draw_pill(d, badge_x, 54, badge, bg=bc_f, fg=fg_b, font=F(MONO_B, 17), px=12, py=5)
    t_col = tuple(int(lerp(18, c, ta)) for c in WHITE)
    d.text((56, 104), title, font=F(FONT_B, 33), fill=t_col)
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
    """ACT 1 (0 - 36.8 s): Visible FPGA Macro (Paper Calc 19.2 mV) vs [X-RAY + FLIR SWISS-CHEESE!] Toggle."""
    tl = clamp(t, 0.0, T_A1_END)
    z = 1.0 + 0.03 * smoothstep(0.0, T_A1_END, tl)
    base_im = plate_with_zoom("ir_s1_bga_hotspot_macro.png", z=z)

    xray_on = (tl >= 17.4)
    rev_u = smoothstep(17.4, 18.8, tl)
    im = vfx.apply_act1_xray_vfx(base_im, tl, xray_mode=xray_on, reveal_u=rev_u)

    # Interactive Toggle Bar (y=214..326)
    im = draw_glass(im, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.86, border=RED if xray_on else GREEN, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 226), "INTERACTIVE POWER-PLANE INSPECTION MODE (1.0 V · 40 A):", font=F(MONO_B, 17), fill=SLATE)
    b1 = (60, 258, 524, 312)
    b2 = (556, 258, W - 60, 312)
    d.rounded_rectangle(b1, radius=12, fill=GREEN if not xray_on else (18, 28, 42), outline=GREEN if not xray_on else (54, 72, 98), width=2)
    draw_center(d, (b1[0] + b1[2]) // 2, 273, "VISIBLE MACRO (PAPER CALC)", F(MONO_B, 18), (8, 12, 18) if not xray_on else SLATE)
    d.rounded_rectangle(b2, radius=12, fill=RED if xray_on else (18, 28, 42), outline=RED if xray_on else (54, 72, 98), width=2)
    draw_center(d, (b2[0] + b2[2]) // 2, 273, "X-RAY + FLIR SWISS-CHEESE!", F(MONO_B, 18), WHITE if xray_on else SLATE)

    # Live PDN Scorecard (y=1396..1698)
    im = draw_pdn_scorecard(im, (40, 1396, W - 40, 1698),
                            ir_drop_mv=lerp(19.2, 75.0, rev_u),
                            v_die=lerp(0.981, 0.925, rev_u),
                            web_j=lerp(65.7, 191.6, rev_u),
                            peak_via_a=lerp(3.45, 11.0, rev_u),
                            status_lbl="7.04x PENALTY · BROWNOUT!" if xray_on else "SOLID PLANE: 1.9% PASS",
                            status_col=RED if xray_on else GREEN)

    if 14.5 <= tl <= 20.5:
        cu = smoothstep(14.5, 17.0, tl)
        cx = int(lerp(300, 780, cu))
        cy = int(lerp(355, 286, cu))
        pr = 1.0 - abs(tl - 17.4) / 0.24 if abs(tl - 17.4) < 0.24 else 0.0
        rip = clamp((tl - 17.4) / 0.80) if 17.4 <= tl <= 18.2 else 0.0
        draw_cursor(ImageDraw.Draw(im), cx, cy, pressing=pr, ripple=rip)
    return im


def render_act2a_content(t: float) -> Image.Image:
    """ACT 2A (36.8 - 96.8 s): LIVE PBR MAXWELL-GARNETT SWISS-CHEESE PLANE SIM driven by 2 SLIDERS!"""
    tl = clamp(t - T_A1_END, 0.0, T_A2A_END - T_A1_END)  # 0..60.0 s
    im = Image.new("RGB", (W, H), BG)

    # Anti-pad sweeps smoothly 0.35 -> 0.68 mm (tl=11..30s -> 7.04x!), holds briefly, then pushes 0.68 -> 0.77 mm (tl=38..49s -> MERGED 25.0x!)
    ap_stage1 = lerp(0.35, 0.68, smoothstep(11.0, 30.0, tl))
    antipad = lerp(ap_stage1, 0.77, smoothstep(38.0, 49.0, tl))
    u_ap = clamp((antipad - 0.35) / (0.77 - 0.35))
    phys = vfx.eval_pdn_physics(antipad_mm=antipad, parallel_planes=1.0, via_count=8)

    # TOP DUAL-SLIDER DASHBOARD (y=210..438)
    st_col = RED if phys["web_merged"] else (AMBER if phys["ir_drop_mv"] > 30.0 else GREEN)
    im = draw_glass(im, (40, 210, W - 40, 438), radius=20, tint=(9, 15, 25), alpha=0.88, border=st_col, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "LIVE MAXWELL-GARNETT SWISS-CHEESE ENGINE (0.80 mm BGA PITCH):", font=F(MONO_B, 17), fill=GOLD)
    k1x, k1y = draw_slider_widget(d, 60, 256, W - 60, 334, "1. BGA ANTI-PAD DIAMETER",
                                  f"D = {antipad:.2f} mm (WEB {phys['web_mm']:.2f} mm)", u_ap,
                                  col=st_col, active=(10.5 <= tl <= 50.0))
    draw_slider_widget(d, 60, 346, W - 60, 424, "2. SWISS-CHEESE R PENALTY",
                       f"{phys['penalty']:.2f}x SOLID Cu ({'MERGED!' if phys['web_merged'] else 'CONSTRICTED'})",
                       clamp((phys["penalty"] - 1.0) / 24.0), col=RED if phys["penalty"] >= 5.0 else GOLD, active=False)

    # LIVE 2D PBR SWISS-CHEESE VIEWPORT (y=456..1268)
    sim = vfx.render_swisscheese_plane_sim(antipad, 1.0, tl, box=(40, 456, W - 40, 1268))
    im.paste(sim, (40, 456))
    ImageDraw.Draw(im).rounded_rectangle((40, 456, W - 40, 1268), radius=18, outline=st_col, width=3)

    # LIVE TELEMETRY STRIP (y=1286..1382)
    im = draw_glass(im, (40, 1286, W - 40, 1382), radius=16, tint=(10, 16, 28), alpha=0.86, border=(72, 102, 142), border_w=2)
    d2 = ImageDraw.Draw(im)
    for idx, (lbl, val, col) in enumerate([
        ("COPPER WEB", f"{phys['web_mm']:.2f} mm", RED if phys["web_mm"] < 0.15 else GREEN),
        ("R PENALTY", f"{phys['penalty']:.1f}x", RED if phys["penalty"] >= 6.0 else AMBER),
        ("JOULE HEAT", f"{phys['joule_w']:.2f} W", RED if phys["joule_w"] >= 3.0 else CYAN),
    ]):
        bx = 64 + idx * 324
        d2.text((bx, 1298), lbl, font=F(MONO_B, 16), fill=SLATE)
        d2.text((bx, 1324), val, font=F(MONO_B, 34), fill=col)

    im = draw_pdn_scorecard(im, (40, 1396, W - 40, 1698),
                            phys["ir_drop_mv"], phys["v_die"], phys["web_j"], phys["peak_via_a"],
                            "25x MERGED CRASH!" if phys["web_merged"] else ("7x SWISS-CHEESE FAIL!" if phys["ir_drop_mv"] > 30 else "SAFE WEB: PASS"),
                            st_col)

    if 9.5 <= tl <= 51.0:
        cu = smoothstep(9.5, 11.0, tl)
        draw_cursor(ImageDraw.Draw(im), int(lerp(200, k1x, cu)), int(lerp(395, k1y, cu)),
                    pressing=1.0 if (11.0 <= tl <= 30.0 or 38.0 <= tl <= 49.0) else 0.0)
    return im


def render_act2b_content(t: float) -> Image.Image:
    """ACT 2B (96.8 - 120.5 s): LIVE 3D BGA POWER VIA ARRAY CURRENT-CROWDING SIMULATOR!"""
    tl = clamp(t - T_A2A_END, 0.0, T_A2_END - T_A2A_END)  # 0..23.7 s
    im = Image.new("RGB", (W, H), BG)

    # Stay on blazing 8 VIAS (11.0 A peak!) while narrator describes crowding, then preview 16 -> 32 VIAS!
    v_idx = 0 if tl < 14.5 else (1 if tl < 19.0 else 2)
    via_cnt = [8, 16, 32][v_idx]
    phys = vfx.eval_pdn_physics(antipad_mm=0.48 if v_idx == 2 else 0.68,
                                parallel_planes=2.0 if v_idx == 2 else 1.0,
                                via_count=via_cnt)
    st_col = RED if v_idx == 0 else (AMBER if v_idx == 1 else GREEN)

    im = draw_glass(im, (40, 210, W - 40, 438), radius=20, tint=(9, 15, 25), alpha=0.88, border=st_col, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "LIVE BGA POWER VIA ARRAY CROWDING ENGINE (40 A · 25 um BARRELS):", font=F(MONO_B, 17), fill=GOLD)
    d.text((62, 254), "Current NEVER divides equally: entry vias hog up to 2.2x average load!", font=F(FONT_B, 22), fill=WHITE)

    btns = [
        ("8 VIAS (11.0 A!)", RED),
        ("16 VIAS (5.4 A)",  AMBER),
        ("32 VIAS (2.7 A!)", GREEN),
    ]
    bcx = []
    for idx, (lbl, col) in enumerate(btns):
        bx0 = 60 + idx * 324
        bx1 = bx0 + 312
        sel = (idx == v_idx)
        d.rounded_rectangle((bx0, 304, bx1, 366), radius=12, fill=col if sel else (18, 28, 42), outline=WHITE if sel else col, width=3 if sel else 2)
        draw_center(d, (bx0 + bx1) // 2, 324, lbl, F(MONO_B, 18), (WHITE if col == RED else (8, 12, 18)) if sel else SLATE)
        bcx.append((bx0 + bx1) // 2)

    notes = [
        "8 VIAS: Nearest via carries 11.0 A -> FR-4 resin chars & barrel knee cracks!",
        "16 VIAS: Entry crowding drops to 5.4 A/via -> still exceeds 3 A reliability cap!",
        "32 STITCHED VIAS: Peak drops to 2.68 A/via (1.25 A avg) -> rock-solid Class A!",
    ]
    d.text((62, 388), notes[v_idx], font=F(MONO_B, 17), fill=st_col)

    sim = vfx.render_via_crowding_sim(v_idx, tl, box=(40, 456, W - 40, 1268))
    im.paste(sim, (40, 456))
    ImageDraw.Draw(im).rounded_rectangle((40, 456, W - 40, 1268), radius=18, outline=st_col, width=3)

    im = draw_pdn_scorecard(im, (40, 1396, W - 40, 1698),
                            phys["ir_drop_mv"], phys["v_die"], phys["web_j"], phys["peak_via_a"],
                            "11 A BARREL OVERLOAD!" if v_idx == 0 else ("WARM: >3 A/VIA" if v_idx == 1 else "32 VIAS: 2.68 A PASS!"),
                            st_col)

    dc = ImageDraw.Draw(im)
    for click_t, bi in [(14.5, 1), (19.0, 2)]:
        if click_t - 1.5 <= tl <= click_t + 1.1:
            cu = smoothstep(click_t - 1.5, click_t, tl)
            draw_cursor(dc, int(lerp(bcx[bi - 1], bcx[bi], cu)), int(lerp(390, 336, cu)),
                        pressing=1.0 if abs(tl - click_t) < 0.22 else 0.0,
                        ripple=clamp((tl - click_t) / 0.70) if click_t <= tl <= click_t + 0.70 else 0.0)
    return im


def render_act3_content(t: float) -> Image.Image:
    """ACT 3 (120.5 - 194.5 s): 3-Tab Real Failure-Analysis Lab Inspector with 1.0 s optical focus-rack!"""
    tl = clamp(t - T_A2_END, 0.0, T_A3_END - T_A2_END)  # 0..74.0 s
    t_s1 = 26.3   # Trap 1 -> Trap 2 (synced to vo_03_trap.wav @ 25.5 s!)
    t_s2 = 49.5   # Trap 2 -> Trap 3 (synced to vo_03_trap.wav @ 48.7 s!)

    def _plate_trap(idx: int, loc_t: float) -> Image.Image:
        z = 1.0 + 0.03 * smoothstep(0.0, 24.0, loc_t)
        if idx == 0:
            return vfx.apply_act3_trap1_flir_vfx(plate_with_zoom("ir_s3_flir_bga_thermogram.png", z=z), loc_t)
        elif idx == 1:
            return vfx.apply_act3_trap2_plane_vfx(plate_with_zoom("ir_s3_swisscheese_plane_micro.png", z=z), loc_t)
        else:
            return vfx.apply_act3_trap3_via_vfx(plate_with_zoom("ir_s3_burned_via_xsection.png", z=z), loc_t)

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

    im = draw_glass(im, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.86, border=AMBER, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 226), "FAILURE ANALYSIS LAB INSPECTOR (FLIR + 500x METALLOGRAPHY):", font=F(MONO_B, 17), fill=GOLD)
    tabs = ["[1] 142 C FLIR CRESCENT", "[2] 500x MERGED WEB", "[3] 400x CRACKED VIA"]
    tab_cx = []
    for idx, txt in enumerate(tabs):
        bx0 = 60 + idx * 324
        bx1 = bx0 + 312
        sel = (idx == active_tab)
        d.rounded_rectangle((bx0, 258, bx1, 312), radius=12, fill=RED if sel else (18, 28, 42), outline=RED if sel else (54, 72, 98), width=2)
        draw_center(d, (bx0 + bx1) // 2, 274, txt, F(MONO_B, 17), WHITE if sel else SLATE)
        tab_cx.append((bx0 + bx1) // 2)

    cards = [
        ("TRAP #1 · BGA ENTRY THERMAL CRESCENT (FLIR)",
         "First row of BGA vias dams 40 A into a blazing 142 C strip!",
         [("PEAK ENTRY TEMP", "142 C (OUTER LIGAMENT ROW)", RED), ("DIE CENTER RAIL", "0.925 V (-75 mV BROWNOUT!)", AMBER), ("ROOT CAUSE", "0.68 mm ANTI-PADS @ 0.80 PITCH", GOLD)]),
        ("TRAP #2 · MERGED ANTI-PAD COPPER ISLANDS (500x)",
         "0.75-0.77 mm anti-pads slice 2 oz Cu into dead islands!",
         [("SWISS-CHEESE R", "7.04x -> 25.0x PENALTY!", RED), ("LOCAL JOULE HEAT", "9.08 W INTO FR-4 CORE!", AMBER), ("WEB DENSITY J", "192 -> 718 A/mm2 TARNISH!", RED)]),
        ("TRAP #3 · CURRENT-CROWDED POWER VIAS (400x)",
         "Only 8 power vias force 11.0 A peak down one 25 um barrel!",
         [("CROWDING FACTOR", "2.20x AVG (11.0 A vs 5.0 A)", RED), ("LAMINATE DAMAGE", "CHARRED FR-4 + KNEE CRACK!", AMBER), ("FIELD SYMPTOM", "RANDOM RESETS UNDER BOOST!", RED)]),
    ][active_tab]

    im = draw_glass(im, (40, 1398, W - 40, 1698), radius=20, tint=(10, 14, 24), alpha=0.88, border=RED, border_w=2)
    d2 = ImageDraw.Draw(im)
    draw_pill(d2, 64, 1420, cards[0], bg=RED, fg=WHITE, font=F(MONO_B, 18), px=13, py=5)
    d2.text((64, 1468), cards[1], font=F(FONT_B, 25), fill=WHITE)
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
            draw_cursor(dc, int(lerp(tab_cx[t_idx - 1], tab_cx[t_idx], cu)), int(lerp(355, 286, cu)),
                        pressing=1.0 if abs(tl - target_t) < 0.22 else 0.0,
                        ripple=clamp((tl - target_t) / 0.70) if target_t <= tl <= target_t + 0.70 else 0.0)
    return im


def render_act4a_content(t: float) -> Image.Image:
    """ACT 4A (194.5 - 260.0 s): 3-Step Interactive PDN IR-Drop Fix Workstation!"""
    tl = clamp(t - T_A3_END, 0.0, T_A4A_END - T_A3_END)  # 0..65.5 s
    t_s1 = 27.2   # Step 1 -> Step 2 (synced to vo_04_fix.wav @ 26.5 s!)
    t_s2 = 47.6   # Step 2 -> Step 3 (synced to vo_04_fix.wav @ 46.9 s!)
    im = Image.new("RGB", (W, H), BG)

    def _sim_step(idx: int, loc_t: float) -> Image.Image:
        if idx == 0:
            return vfx.render_fix1_antipad_sim(smoothstep(3.0, 16.0, loc_t), loc_t, box=(40, 468, W - 40, 1268))
        elif idx == 1:
            return vfx.render_fix2_oval_planes_sim(smoothstep(2.5, 13.5, loc_t), loc_t, box=(40, 468, W - 40, 1268))
        else:
            return vfx.render_fix3_kelvin_vias_sim(smoothstep(2.0, 12.0, loc_t), loc_t, box=(40, 468, W - 40, 1268))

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

    im = draw_glass(im, (40, 210, W - 40, 448), radius=20, tint=(9, 15, 25), alpha=0.88, border=GREEN if step_idx >= 1 else CYAN, border_w=2)
    d = ImageDraw.Draw(im)
    d.text((62, 224), "3-STEP PDN IR-DROP ENGINEERING FIX WORKSTATION (LIVE PHYSICS):", font=F(MONO_B, 17), fill=CYAN)
    steps = ["[1] 0.48 mm ANTI-PAD", "[2] OVAL + 2x2 oz", "[3] 32 VIAS + KELVIN"]
    st_cx = []
    for idx, txt in enumerate(steps):
        bx0 = 60 + idx * 324
        bx1 = bx0 + 312
        sel = (idx == step_idx)
        d.rounded_rectangle((bx0, 256, bx1, 310), radius=12, fill=GREEN if sel else (18, 28, 42), outline=GREEN if sel else (54, 72, 98), width=2)
        draw_center(d, (bx0 + bx1) // 2, 272, txt, F(MONO_B, 17), (8, 12, 18) if sel else SLATE)
        st_cx.append((bx0 + bx1) // 2)

    kx, ky = 540, 380
    if step_idx == 0:
        u1 = smoothstep(3.0, 16.0, tl)
        ap = lerp(0.68, 0.48, u1)
        kx, ky = draw_slider_widget(d, 60, 330, W - 60, 428, "SHRINK ANTI-PAD: 0.68 -> 0.48 mm",
                                    f"WEB {0.80 - ap:.2f} mm · PENALTY {lerp(7.04, 2.46, u1):.2f}x", u1,
                                    col=GREEN if u1 > 0.7 else GOLD, active=(2.8 <= tl <= 16.5))
    elif step_idx == 1:
        u2 = smoothstep(2.5, 13.5, max(0.0, tl - t_s1))
        kx, ky = draw_slider_widget(d, 60, 330, W - 60, 428, "OVAL ANTI-PADS + 2x 2 oz PLANES",
                                    f"DROP {lerp(35.8, 20.9, u2):.1f} mV · J {lerp(71.8, 35.9, u2):.0f} A/mm2", u2,
                                    col=GREEN if u2 > 0.6 else CYAN, active=(2.2 <= (tl - t_s1) <= 14.0))
    else:
        u3 = smoothstep(2.0, 12.0, max(0.0, tl - t_s2))
        kx, ky = draw_slider_widget(d, 60, 330, W - 60, 428, "STITCHED VIAS (8->32) + KELVIN SENSE",
                                    f"DROP {lerp(20.9, 16.4, u3):.1f} mV · PEAK {lerp(7.87, 2.68, u3):.2f} A/via", u3,
                                    col=GREEN, active=(1.8 <= (tl - t_s2) <= 12.5))

    im.paste(panel, (40, 468))
    ImageDraw.Draw(im).rounded_rectangle((40, 468, W - 40, 1268), radius=18, outline=GREEN if step_idx >= 1 else CYAN, width=3)

    if step_idx == 0:
        u1 = smoothstep(3.0, 16.0, tl)
        im = draw_pdn_scorecard(im, (40, 1290, W - 40, 1698), lerp(75.0, 35.8, u1), lerp(0.925, 0.964, u1),
                                lerp(191.6, 71.8, u1), lerp(11.0, 9.06, u1),
                                "STEP 1: PENALTY 2.46x!" if u1 > 0.7 else "SHRINKING ANTI-PADS...", GREEN if u1 > 0.7 else AMBER)
    elif step_idx == 1:
        u2 = smoothstep(2.5, 13.5, max(0.0, tl - t_s1))
        im = draw_pdn_scorecard(im, (40, 1290, W - 40, 1698), lerp(35.8, 20.9, u2), lerp(0.964, 0.979, u2),
                                lerp(71.8, 35.9, u2), lerp(9.06, 7.87, u2),
                                "STEP 2: 20.9 mV IN SPEC!" if u2 > 0.6 else "ADDING 2nd 2 oz PLANE...", GREEN if u2 > 0.6 else CYAN)
    else:
        u3 = smoothstep(2.0, 12.0, max(0.0, tl - t_s2))
        im = draw_pdn_scorecard(im, (40, 1290, W - 40, 1698), lerp(20.9, 16.4, u3), lerp(0.979, 0.984, u3),
                                35.9, lerp(7.87, 2.68, u3), "ALL 3 STEPS: 16.4 mV PASS!", GREEN)

    dc = ImageDraw.Draw(im)
    if (2.5 <= tl <= 16.8) or (step_idx == 1 and 2.2 <= (tl - t_s1) <= 14.2) or (step_idx == 2 and 1.8 <= (tl - t_s2) <= 12.8):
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
    """ACT 4B (260.0 - 280.3 s): PIXEL-LOCKED REAL HARDWARE FLIR SPLIT-CALIPER + 2.2x STITCHED-VIA LOUPE!"""
    tl = clamp(t - T_A4A_END, 0.0, T_A4_END - T_A4A_END)  # 0..20.3 s
    # Left side = real failed board + glowing 142 C FLIR hotspot crescent on throat!
    bad_im  = vfx.apply_act1_xray_vfx(load_plate("ir_s1_bga_hotspot_macro.png"), tl, xray_mode=True, reveal_u=0.88)
    # Right side = pixel-locked FIXED board (spotless blue mask + 32 gleaming stitched golden vias)!
    good_im = load_plate("ir_s4_fixed_bga_macro.png").copy()

    # Smooth sweeping split-caliper unveiling the clean 32-via redesigned board!
    u_sweep = smoothstep(1.5, 9.8, tl) - 0.14 * smoothstep(11.2, 14.5, tl) + 0.14 * smoothstep(15.2, 18.8, tl)
    split_x = int(lerp(W - 140, 140, clamp(u_sweep)))

    out = bad_im.copy()
    out.paste(good_im.crop((split_x, 0, W, H)), (split_x, 0))

    d = ImageDraw.Draw(out)
    d.line((split_x, 210, split_x, 1380), fill=CYAN, width=5)
    handle_y = 955
    d.rounded_rectangle((split_x - 54, handle_y - 24, split_x + 54, handle_y + 24), radius=14, fill=CYAN, outline=WHITE, width=3)
    draw_center(d, split_x, handle_y - 11, "< SLIDE >", F(MONO_B, 17), (8, 12, 18))

    if split_x > 260:
        draw_pill(d, 56, 350, "BEFORE: 142 C · 75 mV FAIL!", bg=RED, fg=WHITE, font=F(MONO_B, 17), px=12, py=5)
    if split_x < W - 300:
        aft_txt = "AFTER: 44 C · 32 VIAS · 0.984 V!"
        bba = d.textbbox((0, 0), aft_txt, font=F(MONO_B, 17))
        draw_pill(d, W - 56 - (bba[2] - bba[0]) - 24, 350, aft_txt, bg=GREEN, fg=(8, 12, 18), font=F(MONO_B, 17), px=12, py=5)

    out = draw_glass(out, (40, 214, W - 40, 326), radius=18, tint=(9, 15, 25), alpha=0.86, border=GREEN, border_w=2)
    d2 = ImageDraw.Draw(out)
    d2.text((62, 226), "PIXEL-LOCKED HARDWARE REDESIGN PROOF (EXACT SAME FPGA BOARD!):", font=F(MONO_B, 17), fill=CYAN)
    d2.text((62, 256), "142 C Swiss-Cheese Hotspot -> 0.48 mm Webs + 2x2 oz + 32 Stitched Vias", font=F(FONT_B, 21), fill=WHITE)
    d2.text((62, 292), "Result: IR Drop 75 -> 16.4 mV (-78%) · Peak Via 11 -> 2.68 A · 44 C!", font=F(MONO_B, 16), fill=GREEN)

    # Live 2.2x optical loupe zooming squarely onto the gleaming double-row 32 golden stitched power vias!
    if tl > 9.0:
        out = vfx.draw_optical_loupe(out, 610, 594, dst_cx=816, dst_cy=1075, radius=146, mag=2.2,
                                     ring_col=GREEN, label="2.2x 32 STITCHED VIAS!")

    out = draw_pdn_scorecard(out, (40, 1396, W - 40, 1698),
                             lerp(75.0, 16.4, clamp(u_sweep)),
                             lerp(0.925, 0.984, clamp(u_sweep)),
                             lerp(191.6, 35.9, clamp(u_sweep)),
                             lerp(11.0, 2.68, clamp(u_sweep)),
                             "44 C · 0.984 V PASS!" if u_sweep > 0.65 else "SLIDING CALIPER...",
                             GREEN if u_sweep > 0.65 else AMBER)

    if 1.0 <= tl <= 15.5:
        draw_cursor(ImageDraw.Draw(out), split_x + 12, handle_y + 10, pressing=1.0 if 1.5 <= tl <= 14.5 else 0.0)
    return out


_OUTRO_GRID = None


def _render_act5_checklist(tl: float) -> Image.Image:
    """ACT 5 Checklist (280.3 - 322.5 s): Hero Server PDN PCB + 4 Golden Power-Plane Rules."""
    z = 1.01 + 0.06 * smoothstep(0.0, 42.0, tl)
    im = plate_with_zoom("ir_s5_hero_pdn_pcb.png", z=z)
    im = vfx.apply_act5_hero_pdn_vfx(im, tl)

    im = draw_glass(im, (42, 222, W - 42, 816), radius=22, tint=(8, 13, 22), alpha=0.86, border=GOLD, border_w=2)
    d = ImageDraw.Draw(im)
    draw_pill(d, 68, 246, "4 GOLDEN POWER-PLANE IR-DROP RULES", bg=GOLD, fg=(8, 12, 18), font=F(MONO_B, 18), px=14, py=6)

    rules = [
        (0.5,  "1. PROTECT >= 0.25-0.32 mm COPPER WEB", "Size BGA anti-pads tightly (0.48 mm @ 0.80 pitch); never let holes merge!"),
        (11.0, "2. BUDGET SWISS-CHEESE R, NOT SOLID Cu", "Perforated planes add 2.5-7x R; parallel 2 oz planes whenever I > 30 A."),
        (21.5, "3. KEEP PEAK CROWDED VIA < 3.0 A",       "Entry vias hog 2.2x average load -> deploy staggered 32+ power via arrays."),
        (31.5, "4. ROUTE DIFF KELVIN V_SENSE TO CENTER",  "Sense directly from center BGA balls to cancel bus IR drop cleanly."),
    ]
    for i, (t_on, head, sub) in enumerate(rules):
        ry = 304 + i * 122
        lit = smoothstep(t_on, t_on + 0.6, tl)
        b_col = tuple(int(lerp(42, c, lit)) for c in GREEN) if lit > 0.1 else (42, 60, 84)
        d.rounded_rectangle((68, ry, W - 68, ry + 104), radius=14, fill=(14, 22, 36), outline=b_col, width=2)
        d.ellipse((86, ry + 26, 120, ry + 60), fill=GREEN if lit > 0.5 else (28, 42, 62))
        draw_center(d, 103, ry + 32, str(i + 1), F(MONO_B, 20), (8, 12, 18) if lit > 0.5 else SLATE)
        d.text((138, ry + 16), head, font=F(MONO_B, 21), fill=GOLD if lit > 0.5 else SLATE)
        d.text((138, ry + 54), sub, font=F(FONT_M, 18), fill=WHITE if lit > 0.5 else DIM)

    im = draw_glass(im, (68, 1598, W - 68, 1698), radius=18, tint=(8, 16, 24), alpha=0.84, border=GREEN, border_w=2)
    d2 = ImageDraw.Draw(im)
    draw_center(d2, W // 2, 1614, "COOL 44 C PDN · 16.4 mV DROP · 0.984 V LOCKED", F(MONO_B, 20), GREEN)
    draw_center(d2, W // 2, 1650, "Run live IR audits in Module ext_ir_planar_mag.js (Toolkit v10)", F(MONO_M, 17), SLATE)
    return im


def _render_signature_sonar_outro(t: float) -> Image.Image:
    """SIGNATURE SMTINSIDER GOLDEN ANAMORPHIC SONAR OUTRO (322.50 - 328.00 s)!"""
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
    draw_center(d, W // 2, 984, "PDN IR DROP · MAXWELL-GARNETT LAB", F(MONO_M, 22), cs)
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

    rng = np.random.default_rng(2499)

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
    add_sfx(17.4, "snap")
    for ct in [111.3, 115.8, 146.5, 169.7, 221.4, 241.8]:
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
    times = [6.0, 23.0, 68.0, 90.0, 104.0, 118.0, 134.0, 158.0, 180.0, 232.0, 255.0, 272.0, 315.0, 324.8]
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

    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", norm_wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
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
