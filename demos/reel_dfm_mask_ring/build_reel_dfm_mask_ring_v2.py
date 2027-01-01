#!/usr/bin/env python3
"""
SMTInsider Reel #23 v2 — PCB Annular Ring Breakout, CNC Drill Wander & Solder Mask Dam (IPC-6012F)
==================================================================================================
Cinema-Interactive v6.0 Real-Lab Edition (100% Photorealistic — ZERO 2D Cartoons, ZERO Hard Cuts!)
  - 3:15.50 tight high-density pace (195.50 s · 5,865 frames @ 30 fps · 1080x1920 full-bleed 9:16)
  - 100% Real-Lab Optical Plates:
      * Act 1  (  0.00 -  24.40 s): Pixel-locked QFN macro [CAD GERBER (0 DRC!)] vs [REAL FAB + REFLOW!]
      * Act 2A ( 24.40 -  56.50 s): 500x Real Optical Metallography dual-slider Drill-Wander & 26 mil Pad morph
      * Act 2B ( 56.50 -  81.80 s): 400x Real IPC-TM-650 Polished Vertical Cross-Section UV LPI Green vs White TiO2
      * Act 3  ( 81.80 - 119.00 s): 3-Tab Real Lab Forensic Inspector (500x Breakout | 300x Sliver | 200x QFN Bridge)
      * Act 4A (119.00 - 157.40 s): 3-Step Real-Hardware ECO Surgery (ECO #1 26 mil | ECO #2 LDI | Rev B Green LPI)
      * Act 4B (157.40 - 168.40 s): Pixel-Locked Real Hardware QFN Split-Caliper (< SLIDE >) + 2.2x Optical Loupe
      * Act 5  (168.40 - 189.80 s): Aerospace Class 3 Hero PCB + Bookmark IPC-6012F Cheatsheet + CASE-23 CTA
      * Outro  (189.80 - 195.50 s): 1.20 s Optical Dissolve into Signature SMTInsider Golden Sonar Outro
  - Verified physics 1:1 against src/engine/calculators/ext_dfm_mask_ring.js (CASE-23 green PASS!)
"""

import argparse
import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, "audio_v2")
BUILD_DIR = os.path.join(BASE_DIR, "build_v2")
OUT_MP4   = os.path.join(BASE_DIR, "SMTInsider_DFM_Annular_Ring_Mask_Dam_v2_9x16.mp4")
FFMPEG    = "/tmp/c2v-bin/ffmpeg"

sys.path.insert(0, BASE_DIR)
import dfm_v2_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
SR  = 48000

# Exact timeline locked to voice-00 audio_v2 phrase boundaries!
#   vo_01_hook.wav    (23.09 s): start   0.40 ->  23.49 s  (Reveal click at 10.10 s)
#   vo_02_physics.wav (55.79 s): start  25.00 ->  80.79 s  (Act 2A -> 2B pause at +31.50 s -> abs 56.50 s)
#   vo_03_traps.wav   (35.55 s): start  82.40 -> 117.95 s  (Tab 2 at +13.00 s -> 95.40 s, Tab 3 at +22.60 s -> 105.00 s)
#   vo_04_fix.wav     (47.67 s): start 119.60 -> 167.27 s  (ECO #1 119.6s | ECO #2 137.6s | Rev B 150.0s | Caliper 157.4s)
#   vo_05_rule.wav    (19.93 s): start 169.00 -> 188.93 s
SHOTS = [
    (  0.00,  24.40, "ACT 1 · FAB HOLD",   "0 DRC IN CAD — 28% SHORT IN FAB?!", vfx.RED,    "dolly_dive"),
    ( 24.40,  56.50, "ACT 2 · 500x DRILL", "CNC DRILL WANDER & BREAKOUT",       vfx.GOLD,   "pull_glide"),
    ( 56.50,  81.80, "ACT 2 · 400x UV",    "LPI COLOR CHANGES UV PHYSICS",      vfx.VIOLET, "focus_zoom"),
    ( 81.80, 119.00, "ACT 3 · 3 TRAPS",    "3 DEADLY FAB DFM TRAPS",            vfx.RED,    "dolly_dive"),
    (119.00, 157.40, "ACT 4 · 3 ECOs",     "26 mil PAD + LDI + GREEN LPI",      vfx.GREEN,  "pull_glide"),
    (157.40, 168.40, "ACT 4 · PROOF",      "REAL HARDWARE SPLIT-CALIPER",       vfx.CYAN,   "focus_zoom"),
    (168.40, 189.80, "ACT 5 · CHEATSHEET", "IPC-6012F CLASS 3 DFM RULES",       vfx.GOLD,   "tilt_bloom"),
]
T_OUTRO_START = 189.80
TOTAL_DUR     = 195.50
N_FRAMES      = int(round(TOTAL_DUR * FPS))
TRANS_HALF    = 0.48
OUTRO_HALF    = 0.60

AUDIO_CUES = [
    ("vo_01_hook.wav",    0.40),
    ("vo_02_physics.wav", 25.00),
    ("vo_03_traps.wav",   82.40),
    ("vo_04_fix.wav",    119.60),
    ("vo_05_rule.wav",   169.00),
]

CAPTIONS = [
    (  0.40,   9.60, "0 DRC in CAD — yet 28% of QFN boards short in reflow!"),
    ( 10.10,  17.80, "4.5 mil CNC wander rips right through 10/16 mil vias!"),
    ( 17.80,  23.60, "White mask on Film collapses to 2 mil -> 4x bridges!"),

    ( 25.00,  37.60, "500x: 10/16 mil gives 3.0 mil AR (-3.5 mil Class 3 FAIL)!"),
    ( 38.00,  47.20, "+4.5 mil wander -> 131 deg breakout right at trace neck!"),
    ( 47.40,  56.30, "Grow pad to 26 mil + teardrops -> 8.0 mil AR (0 deg PASS)!"),

    ( 56.60,  64.60, "400x IPC-TM-650 slice: Mask Dam = Gap - 2 x Expansion!"),
    ( 64.80,  71.40, "Green LPI cures straight under 365 nm UV -> 4.0 mil wall!"),
    ( 71.60,  81.00, "White TiO2 scatters UV sideways -> base collapses (<7 mil)!"),

    ( 82.40,  95.00, "TRAP #1 (500x): Breakout at neck cracks under thermal cycle!"),
    ( 95.30, 104.60, "TRAP #2 (300x): <4 mil mask sliver peels onto ENIG pads!"),
    (104.90, 118.20, "TRAP #3 (200x): 2 mil web washes out -> SAC305 bridges!"),

    (119.60, 137.00, "ECO #1: 26 mil pad + teardrop -> 8.0 mil AR PASS (still 47% short)!"),
    (137.40, 149.60, "ECO #2: LDI laser + 1.5 mil exp -> 5.0 mil (White still FAIL)!"),
    (149.90, 157.20, "REV B: Green LPI + 10 mil gap + 4% 0402 -> 7.0 mil PASS!"),

    (157.60, 167.60, "7.0 mil dams · Bridging 47%->10% · Tombstone 20%->3%!"),

    (169.00, 179.20, "26 mil Class 3 pads · LDI 1.5 mil · Green LPI · <=5% pads!"),
    (179.20, 189.20, "Audit your PCB in Toolkit 3D v10.0 — CASE-23!"),
]


# ==============================================================================
# UI PRIMITIVES (GLASS CARDS, CURSOR, SLIDERS, IPC-6012F DFM SCORECARD)
# ==============================================================================
def draw_glass_card(im: Image.Image, box, outline=(56, 78, 108), fill=(9, 15, 25), alpha=0.86, radius=18, width=2):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    patch = im.crop((x0, y0, x1, y1))
    solid = Image.new("RGB", (x1 - x0, y1 - y0), fill)
    blended = Image.blend(patch, solid, alpha)
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), radius=radius, fill=255)
    im.paste(blended, (x0, y0), mask)
    ImageDraw.Draw(im).rounded_rectangle((x0, y0, x1, y1), radius=radius, outline=outline, width=width)


def draw_cursor(im: Image.Image, cx: float, cy: float, clicking: float = 0.0):
    d = ImageDraw.Draw(im)
    x, y = int(round(cx)), int(round(cy))
    if clicking > 0.02:
        r = int(12 + 28 * (1.0 - clicking))
        d.ellipse((x - r, y - r, x + r, y + r), outline=vfx.CYAN, width=3)
    pts = [(x, y), (x, y + 32), (x + 9, y + 25), (x + 16, y + 37), (x + 22, y + 34), (x + 15, y + 22), (x + 25, y + 21)]
    d.polygon([(px + 2, py + 3) for px, py in pts], fill=(4, 8, 14))
    d.polygon(pts, fill=vfx.WHITE, outline=(12, 18, 28))


def draw_slider_row(draw, x0, y, w, label, val_txt, u, col):
    draw.text((x0, y), label, font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    bv = draw.textbbox((0, 0), val_txt, font=vfx.F(vfx.MONO_B, 17))
    draw.text((x0 + w - (bv[2] - bv[0]), y - 1), val_txt, font=vfx.F(vfx.MONO_B, 17), fill=col)
    ty = y + 31
    draw.rounded_rectangle((x0, ty, x0 + w, ty + 12), radius=6, fill=(22, 34, 50))
    kx = int(x0 + w * vfx.clamp(u))
    draw.rounded_rectangle((x0, ty, max(x0 + 10, kx), ty + 12), radius=6, fill=col)
    draw.ellipse((kx - 11, ty - 5, kx + 11, ty + 17), fill=vfx.WHITE, outline=col, width=3)
    return kx, ty + 6


def draw_dfm_scorecard(im: Image.Image, phys: dict, box=(40, 1304, W - 40, 1618), badge_txt=None):
    x0, y0, x1, y1 = box
    rim = vfx.GREEN if phys["all_pass"] else (vfx.RED if (not phys["ar_pass"] or not phys["mask_pass"]) else vfx.AMBER)
    draw_glass_card(im, box, outline=rim, fill=(8, 14, 24), alpha=0.91, radius=18, width=2)
    d = ImageDraw.Draw(im)

    d.text((x0 + 24, y0 + 18), "IPC-6012F FAB DFM AUDIT (CASE-23 · ext_dfm_mask_ring.js)",
           font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
    btxt = badge_txt or ("CLASS 3: PASS!" if phys["all_pass"] else ("FAB HOLD: FAIL!" if not phys["mask_pass"] else "AR FAIL!"))
    bb = d.textbbox((0, 0), btxt, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, x1 - 24 - (bb[2] - bb[0]) - 22, y0 + 13, btxt, bg=rim,
                      fg=vfx.WHITE if rim == vfx.RED else (8, 12, 18), font=vfx.F(vfx.MONO_B, 15), px=11, py=4)

    rows = [
        ("NOMINAL ANNULAR RING (MIN 6.5 mil CLASS 3)",
         f"{phys['nominal_ar']:.2f} mil ({phys['ar_margin']:+.2f} mil)",
         vfx.clamp(phys["nominal_ar"] / 9.5),
         vfx.GREEN if phys["ar_pass"] else vfx.RED),
        (f"SOLDER MASK WEB ({phys['mask_color'].upper()} / {phys['imaging'].upper()} MIN {phys['min_dam']:.1f} mil)",
         f"{phys['mask_web']:.2f} mil ({phys['web_margin']:+.2f} mil)",
         vfx.clamp(phys["mask_web"] / 8.5),
         vfx.GREEN if phys["mask_pass"] else vfx.RED),
        ("QFN BRIDGING & 0402 TOMBSTONE RISK",
         f"Bridge {phys['bridge_pct']:.0f}%  |  Tombstone {phys['tombstone_pct']:.0f}%",
         vfx.clamp(phys["bridge_pct"] / 65.0),
         vfx.GREEN if phys["bridge_pct"] <= 15.0 else (vfx.AMBER if phys["bridge_pct"] <= 30.0 else vfx.RED)),
    ]
    bw = (x1 - x0) - 48
    for i, (lbl, val, frac, col) in enumerate(rows):
        ry = y0 + 68 + i * 78
        d.text((x0 + 24, ry), lbl, font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
        bv = d.textbbox((0, 0), val, font=vfx.F(vfx.MONO_B, 17))
        d.text((x1 - 24 - (bv[2] - bv[0]), ry - 1), val, font=vfx.F(vfx.MONO_B, 17), fill=col)
        by = ry + 32
        d.rounded_rectangle((x0 + 24, by, x0 + 24 + bw, by + 16), radius=8, fill=(20, 30, 44))
        fw = max(16, int(bw * vfx.clamp(frac, 0.04, 1.0)))
        d.rounded_rectangle((x0 + 24, by, x0 + 24 + fw, by + 16), radius=8, fill=col)


def _zoom_pan(im: Image.Image, scale: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    if abs(scale - 1.0) < 1e-4 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return im.copy()
    nw, nh = int(round(W * scale)), int(round(H * scale))
    r = im.resize((nw, nh), Image.Resampling.BILINEAR)
    x0 = max(0, min(nw - W, int(round((nw - W) * 0.5 + dx))))
    y0 = max(0, min(nh - H, int(round((nh - H) * 0.5 + dy))))
    return r.crop((x0, y0, x0 + W, y0 + H))


def _render_act3_tab(tab_idx: int, t: float, tl: float) -> Image.Image:
    names = ["dfm_s3_breakout_micro.png", "dfm_s3_mask_sliver_macro.png", "dfm_s3_qfn_reflow_bridge.png"]
    im = _zoom_pan(vfx.load_full_9x16(names[tab_idx]), scale=1.015 + 0.015 * math.sin(tl * 0.25))
    return vfx.apply_act3_forensic_vfx(im, tab_idx, t)


# ==============================================================================
# SCENE RENDERERS (7 REAL-LAB SHOTS + GOLDEN ANAMORPHIC SONAR OUTRO)
# ==============================================================================
def render_shot_world(shot_idx: int, t: float) -> Image.Image:
    t0, t1, _, _, _, _ = SHOTS[shot_idx]
    tl = max(0.0, t - t0)
    dur = max(0.1, t1 - t0)

    # ------------------------------------------------------------------
    # SHOT 0 — ACT 1: PIXEL-LOCKED QFN MACRO [CAD DRC] vs [REAL FAB!]
    # ------------------------------------------------------------------
    if shot_idx == 0:
        click_t = 10.10
        fab_on = tl >= click_t
        rev_u = vfx.smoothstep(click_t, click_t + 0.65, tl)
        sc = 1.0 + 0.025 * (tl / dur)
        # Subtle punch-shake on Real Fab reveal + cold-open warning flash in first 1.2s
        sh_u = max(0.0, 1.0 - abs(tl - (click_t + 0.22)) / 0.34)
        dx = 6.0 * math.sin(tl * 55.0) * sh_u
        clean_p = _zoom_pan(vfx.load_full_9x16("dfm_s4_fixed_qfn_macro.png"), scale=sc, dx=dx)
        bad_p   = _zoom_pan(vfx.load_full_9x16("dfm_s1_qfn_bridge_macro.png"), scale=sc, dx=dx)
        # Cold-open physical failure flash (0.0 - 1.4 s) -> clean CAD view -> Real Fab reveal!
        cold_flash = max(0.0, 1.0 - vfx.smoothstep(0.65, 1.45, tl))
        eff_rev = max(rev_u, cold_flash * 0.85)
        im = vfx.apply_act1_qfn_vfx(clean_p, bad_p, t, eff_rev)

        draw_glass_card(im, (40, 198, W - 40, 328), outline=vfx.RED if fab_on else vfx.CYAN, alpha=0.89, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 212), "INTERACTIVE CAD vs REAL MANUFACTURING SIMULATION:", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        b1 = (64, 250, 520, 306)
        b2 = (540, 250, W - 64, 306)
        d.rounded_rectangle(b1, radius=10, fill=vfx.GREEN if not fab_on else (18, 28, 42),
                            outline=vfx.GREEN if not fab_on else (52, 68, 92), width=2)
        d.rounded_rectangle(b2, radius=10, fill=vfx.RED if fab_on else (18, 28, 42),
                            outline=vfx.RED if fab_on else (52, 68, 92), width=2)
        fb = vfx.F(vfx.MONO_B, 17)
        s1, s2 = "CAD GERBER (0 DRC!)", "RUN REAL FAB + REFLOW!"
        bb1, bb2 = d.textbbox((0, 0), s1, font=fb), d.textbbox((0, 0), s2, font=fb)
        d.text(((b1[0] + b1[2] - (bb1[2] - bb1[0])) // 2, 267), s1, font=fb, fill=(8, 12, 18) if not fab_on else vfx.SLATE)
        d.text(((b2[0] + b2[2] - (bb2[2] - bb2[0])) // 2, 267), s2, font=fb, fill=vfx.WHITE if fab_on else vfx.SLATE)

        phys = vfx.eval_dfm_physics() if fab_on else vfx.eval_dfm_physics(
            pad_mils=26.0, wander_mils=0.0, mask_color="Green", imaging="LDI", exp_mils=1.5, gap_mils=10.0, imbalance_pct=4.0
        )
        draw_dfm_scorecard(im, phys, badge_txt="FAB HOLD: 28% SHORT!" if fab_on else "CAD DRC: 0 ERRORS")

        if 8.5 <= tl <= 12.2:
            cu = vfx.smoothstep(8.5, click_t, tl)
            clk = max(0.0, 1.0 - abs(tl - click_t) / 0.25) if tl >= click_t - 0.1 else 0.0
            draw_cursor(im, vfx.lerp(290, 770, cu), vfx.lerp(560, 278, cu), clk)
        return im

    # ------------------------------------------------------------------
    # SHOT 1 — ACT 2A: 500x REAL OPTICAL METALLOGRAPHY DRILL-WANDER SIM!
    # ------------------------------------------------------------------
    if shot_idx == 1:
        im = Image.new("RGB", (W, H), (8, 13, 21))
        # Exact VO timing inside vo_02_physics.wav (starts t=25.00 -> tl=0.60):
        #   tl 0..13.2: 10/16 mil centered (wander=0, AR=3.0 mil)
        #   tl 13.2..20.5: Slider 1 sweeps wander 0.0 -> 4.5 mil (131 deg real 500x breakout!)
        #   tl 23.2..29.6: Slider 2 sweeps pad 16.0 -> 26.0 mil + teardrop (8.0 mil AR, 0 deg PASS!)
        wander = vfx.lerp(0.0, 4.5, vfx.smoothstep(13.2, 20.4, tl))
        pad_d  = vfx.lerp(16.0, 26.0, vfx.smoothstep(23.2, 29.6, tl))
        phys = vfx.eval_dfm_physics(pad_mils=pad_d, wander_mils=wander, mask_color="White", imaging="Film", exp_mils=3.0, gap_mils=8.0)
        st_col = vfx.GREEN if phys["ar_pass"] else (vfx.RED if phys["breakout_deg"] > 5.0 else vfx.AMBER)

        draw_glass_card(im, (40, 198, W - 40, 416), outline=st_col, alpha=0.92, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 214), "500x OPTICAL METALLOGRAPHY DRILL-WANDER ENGINE (10 mil PTH):",
               font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
        k1x, k1y = draw_slider_row(d, 64, 252, W - 128, "1. CNC DRILL WANDER (+/- mil)",
                                   f"{wander:.2f} mil  ({wander * 25.4:.0f} um)", wander / 4.5,
                                   vfx.RED if wander > 2.5 and not phys["ar_pass"] else vfx.GOLD)
        td_txt = " + TEARDROP" if pad_d > 21.5 else ""
        k2x, k2y = draw_slider_row(d, 64, 330, W - 128, "2. COPPER PAD DIA + TEARDROP",
                                   f"{pad_d:.1f} mil  (AR {phys['nominal_ar']:.1f} mil){td_txt}",
                                   (pad_d - 16.0) / 10.0, vfx.GREEN if phys["ar_pass"] else vfx.AMBER)

        vp = vfx.render_act2a_metallography_sim(wander, pad_d, t, box=(40, 444, W - 40, 1272))
        im.paste(vp, (40, 444))
        ImageDraw.Draw(im).rounded_rectangle((40, 444, W - 40, 1272), radius=14, outline=st_col, width=3)

        b_txt = "CLASS 3 AR: PASS!" if phys["ar_pass"] else (f"{phys['breakout_deg']:.0f} deg BREAKOUT!" if phys["breakout_deg"] > 5 else "AR -3.5 mil FAIL!")
        draw_dfm_scorecard(im, phys, badge_txt=b_txt)

        if 12.2 <= tl <= 21.6:
            draw_cursor(im, k1x, k1y + 6, 0.45 if 13.2 <= tl <= 20.4 else 0.0)
        elif 22.2 <= tl <= 30.8:
            draw_cursor(im, k2x, k2y + 6, 0.45 if 23.2 <= tl <= 29.6 else 0.0)
        return im

    # ------------------------------------------------------------------
    # SHOT 2 — ACT 2B: 400x REAL IPC-TM-650 UV LPI POLISHED CROSS-SECTION!
    # ------------------------------------------------------------------
    if shot_idx == 2:
        im = Image.new("RGB", (W, H), (8, 13, 21))
        # Switch Green LPI -> White TiO2 right at abs 71.70 -> tl = 15.20 s!
        click_t = 15.20
        white_u = vfx.smoothstep(click_t, click_t + 1.10, tl)
        is_white = tl >= click_t
        phys = vfx.eval_dfm_physics(
            pad_mils=26.0, wander_mils=4.5,
            mask_color="White" if is_white else "Green",
            imaging="LDI", exp_mils=1.5, gap_mils=8.0, imbalance_pct=4.0,
        )
        st_col = vfx.RED if is_white else vfx.GREEN

        draw_glass_card(im, (40, 198, W - 40, 416), outline=st_col, alpha=0.92, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 214), "400x IPC-TM-650 LPI SOLDER MASK 365 nm UV PHYSICS:", font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
        d.text((64, 246), "Dam = Gap - 2 x Exp  |  Pigment chemistry sets minimum cured dam!",
               font=vfx.F(vfx.FONT_M, 20), fill=vfx.WHITE)

        b1 = (64, 294, 520, 354)
        b2 = (540, 294, W - 64, 354)
        d.rounded_rectangle(b1, radius=10, fill=vfx.GREEN if not is_white else (18, 28, 42),
                            outline=vfx.GREEN if not is_white else (52, 68, 92), width=2)
        d.rounded_rectangle(b2, radius=10, fill=vfx.RED if is_white else (18, 28, 42),
                            outline=vfx.RED if is_white else (52, 68, 92), width=2)
        fb = vfx.F(vfx.MONO_B, 17)
        s1, s2 = "GREEN LPI (4.0 mil FLOOR)", "WHITE TiO2 (7.0-8.0 mil!)"
        bb1, bb2 = d.textbbox((0, 0), s1, font=fb), d.textbbox((0, 0), s2, font=fb)
        d.text(((b1[0] + b1[2] - (bb1[2] - bb1[0])) // 2, 314), s1, font=fb, fill=(8, 12, 18) if not is_white else vfx.SLATE)
        d.text(((b2[0] + b2[2] - (bb2[2] - bb2[0])) // 2, 314), s2, font=fb, fill=vfx.WHITE if is_white else vfx.SLATE)
        d.text((64, 372),
               f"5.0 mil DAM TEST: GREEN (+1.0 mil PASS) vs WHITE TiO2 (-2.0 mil UNDERCUT FAIL!)",
               font=vfx.F(vfx.MONO_B, 15), fill=st_col)

        vp = vfx.render_act2b_uv_xsection_sim(white_u, t, box=(40, 444, W - 40, 1272))
        im.paste(vp, (40, 444))
        ImageDraw.Draw(im).rounded_rectangle((40, 444, W - 40, 1272), radius=14, outline=st_col, width=3)

        draw_dfm_scorecard(im, phys, badge_txt="WHITE TiO2: WASHED OUT!" if is_white else "GREEN LPI: 5.0 mil PASS")

        if 13.8 <= tl <= 17.2:
            cu = vfx.smoothstep(13.8, click_t, tl)
            draw_cursor(im, vfx.lerp(290, 770, cu), vfx.lerp(560, 324, cu), max(0.0, 1.0 - abs(tl - click_t) / 0.25))
        return im

    # ------------------------------------------------------------------
    # SHOT 3 — ACT 3: 3-TAB REAL LAB FORENSIC INSPECTOR (500x / 300x / 200x)
    # ------------------------------------------------------------------
    if shot_idx == 3:
        sw1, sw2 = 13.60, 23.20
        half = 0.36
        if abs(tl - sw1) < half:
            u = vfx.smoothstep(sw1 - half, sw1 + half, tl)
            im = Image.blend(_render_act3_tab(0, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))),
                             _render_act3_tab(1, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))), u)
            tab_idx = 0 if u < 0.5 else 1
        elif abs(tl - sw2) < half:
            u = vfx.smoothstep(sw2 - half, sw2 + half, tl)
            im = Image.blend(_render_act3_tab(1, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))),
                             _render_act3_tab(2, t, tl).filter(ImageFilter.GaussianBlur(3.5 * math.sin(u * math.pi))), u)
            tab_idx = 1 if u < 0.5 else 2
        else:
            tab_idx = 0 if tl < sw1 else (1 if tl < sw2 else 2)
            im = _render_act3_tab(tab_idx, t, tl)

        draw_glass_card(im, (40, 198, W - 40, 326), outline=vfx.RED, alpha=0.89, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 212), "FAILURE ANALYSIS MICROSCOPE TURRET (500x -> 300x -> 200x):",
               font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        tabs = ["[1] 500x BREAKOUT", "[2] 300x MASK SLIVER", "[3] 200x QFN BRIDGE"]
        tw = (W - 156) // 3
        for i, lbl in enumerate(tabs):
            bx0 = 64 + i * (tw + 14)
            act = (i == tab_idx)
            d.rounded_rectangle((bx0, 250, bx0 + tw, 306), radius=10, fill=vfx.RED if act else (18, 28, 42),
                                outline=vfx.RED if act else (52, 68, 92), width=2)
            ft = vfx.F(vfx.MONO_B, 16)
            bb = d.textbbox((0, 0), lbl, font=ft)
            d.text((bx0 + (tw - (bb[2] - bb[0])) // 2, 267), lbl, font=ft, fill=vfx.WHITE if act else vfx.SLATE)

        cards = [
            ("TRAP #1 · 500x TANGENTIAL VIA BREAKOUT", "Drill wander tears right across the copper trace junction!",
             [("IPC-6012F CLASS 3", "0 deg BREAKOUT (>=6.5 mil NOMINAL AR)", vfx.RED),
              ("ACTUAL AS-BUILT", "3.0 mil AR -> 131 deg BREAKOUT (-3.5 mil)", vfx.AMBER),
              ("FIELD SYMPTOM", "INTERMITTENT BARREL CRACK IN THERMAL CYCLE", vfx.GOLD)]),
            ("TRAP #2 · 300x PEELING SOLDER MASK SLIVER", "Sub-4 mil undercut mask lifts in developer & flakes off!",
             [("RESIDUAL DAM WEB", "2.0 mil WHITE/FILM (FLOOR 8.0 mil)", vfx.RED),
              ("PROCESS DEFECT", "SLIVER DETACHES ONTO ADJACENT ENIG PADS", vfx.AMBER),
              ("FIELD SYMPTOM", "NON-WETTING COLD SOLDER / OPEN QFN JOINT", vfx.GOLD)]),
            ("TRAP #3 · 200x GANG-OPENED QFN SOLDER BRIDGE", "3.0 mil photo-film expansion wipes out an 8 mil gap!",
             [("REMAINING WEB", "8 - 2x3 = 2.0 mil -> WASHES OUT TO 0 mil", vfx.RED),
              ("REFLOW PHYSICS", "MOLTEN SAC305 CAPILLARY BRIDGE (47% RISK)", vfx.AMBER),
              ("FIELD SYMPTOM", "28% FIRST-PASS REFLOW SHORTS & FAB EQ HOLD", vfx.GOLD)]),
        ]
        title, sub, kvs = cards[tab_idx]
        draw_glass_card(im, (40, 1326, W - 40, 1618), outline=vfx.RED, fill=(8, 14, 24), alpha=0.92, radius=18)
        d = ImageDraw.Draw(im)
        d.text((66, 1344), title, font=vfx.F(vfx.MONO_B, 18), fill=vfx.RED)
        d.text((66, 1378), sub, font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        for i, (k, v, col) in enumerate(kvs):
            ry = 1430 + i * 56
            d.rounded_rectangle((64, ry, W - 64, ry + 46), radius=10, fill=(14, 22, 34), outline=(36, 52, 74), width=1)
            d.text((82, ry + 13), k, font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
            bv = d.textbbox((0, 0), v, font=vfx.F(vfx.MONO_B, 15))
            d.text((W - 82 - (bv[2] - bv[0]), ry + 13), v, font=vfx.F(vfx.MONO_B, 15), fill=col)
        return im

    # ------------------------------------------------------------------
    # SHOT 4 — ACT 4A: 3-STEP REAL-HARDWARE ECO SURGERY WORKSTATION!
    # ------------------------------------------------------------------
    if shot_idx == 4:
        im = Image.new("RGB", (W, H), (8, 13, 21))
        # Exact VO timing (shot starts 119.00, vo_04_fix starts 119.60):
        #   ECO #1 (Step 0): tl  0.00 -> 18.60 s (abs 119.0 -> 137.6 s)
        #   ECO #2 (Step 1): tl 18.60 -> 31.00 s (abs 137.6 -> 150.0 s)
        #   Rev B  (Step 2): tl 31.00 -> 38.40 s (abs 150.0 -> 157.4 s)
        s1_t, s2_t = 18.60, 31.00
        if tl < s1_t:
            step_idx = 0
            step_u = vfx.smoothstep(3.0, 9.5, tl)
            phys = vfx.eval_dfm_physics(pad_mils=vfx.lerp(16.0, 26.0, step_u), wander_mils=4.5,
                                        mask_color="White", imaging="Film", exp_mils=3.0, gap_mils=8.0, imbalance_pct=24.0)
            st_col = vfx.AMBER
            badge = "ECO #1: AR PASS · MASK FAIL!"
        elif tl < s2_t:
            step_idx = 1
            step_u = vfx.smoothstep(s1_t + 0.6, s1_t + 6.0, tl)
            phys = vfx.eval_dfm_physics(pad_mils=26.0, wander_mils=4.5,
                                        mask_color="White", imaging="LDI",
                                        exp_mils=vfx.lerp(3.0, 1.5, step_u), gap_mils=8.0, imbalance_pct=24.0)
            st_col = vfx.AMBER
            badge = "ECO #2: 5.0 mil · WHITE FAIL!"
        else:
            step_idx = 2
            step_u = vfx.smoothstep(s2_t + 0.4, s2_t + 3.6, tl)
            phys = vfx.eval_dfm_physics(pad_mils=26.0, wander_mils=4.5,
                                        mask_color="Green", imaging="LDI",
                                        exp_mils=1.5, gap_mils=vfx.lerp(8.0, 10.0, step_u),
                                        imbalance_pct=vfx.lerp(24.0, 4.0, step_u))
            st_col = vfx.GREEN
            badge = "REV B: CLASS 3 PASS!"

        draw_glass_card(im, (40, 198, W - 40, 416), outline=st_col, alpha=0.92, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 212), "3-STEP VERIFIED ECO WORKSTATION (SYNCED TO TOOLKIT CASE-23):",
               font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)

        stabs = ["[1] PAD 26 mil + TD", "[2] LDI + 1.5 mil", "[3] GREEN LPI + 4%"]
        tw = (W - 156) // 3
        for i, lbl in enumerate(stabs):
            bx0 = 64 + i * (tw + 14)
            act = (i == step_idx)
            done = (i < step_idx)
            fill_c = (vfx.GREEN if step_idx == 2 else vfx.AMBER) if act else ((16, 42, 32) if done else (18, 28, 42))
            out_c  = (vfx.GREEN if step_idx == 2 else vfx.AMBER) if act else (vfx.GREEN if done else (52, 68, 92))
            fg_c   = (8, 12, 18) if act else (vfx.GREEN if done else vfx.SLATE)
            d.rounded_rectangle((bx0, 250, bx0 + tw, 306), radius=10, fill=fill_c, outline=out_c, width=2)
            ft = vfx.F(vfx.MONO_B, 15)
            bb = d.textbbox((0, 0), lbl, font=ft)
            d.text((bx0 + (tw - (bb[2] - bb[0])) // 2, 268), lbl, font=ft, fill=fg_c)

        sub_lines = [
            "ECO #1: Pad 16->26 mil + teardrops -> 8.0 mil AR (0 deg), yet 2.0 mil dam still bridges!",
            "ECO #2: Film->LDI (+/-1.0) + 1.5 mil exp -> 5.0 mil dam, but White TiO2 needs 7.0 mil!",
            "REV B: Green LPI (4.0 floor) + 10 mil gap + 4% 0402 -> 7.0 mil dams -> 100% PASS!",
        ]
        d.text((64, 326), sub_lines[step_idx], font=vfx.F(vfx.FONT_M, 19), fill=vfx.WHITE)
        d.text((64, 368),
               f"LIVE SOLVER: AR {phys['nominal_ar']:.1f} mil ({phys['ar_margin']:+.1f})  |  DAM {phys['mask_web']:.1f} mil ({phys['web_margin']:+.1f})  |  BRIDGE {phys['bridge_pct']:.0f}%",
               font=vfx.F(vfx.MONO_B, 15), fill=st_col)

        vp = vfx.render_act4a_eco_viewport(step_idx, step_u, t, box=(40, 444, W - 40, 1272))
        im.paste(vp, (40, 444))
        ImageDraw.Draw(im).rounded_rectangle((40, 444, W - 40, 1272), radius=14, outline=st_col, width=3)

        draw_dfm_scorecard(im, phys, badge_txt=badge)

        # Cursor clicking Step 2 & Step 3 tabs right on the spoken beat!
        for sw_t, tx_idx in ((s1_t, 1), (s2_t, 2)):
            if sw_t - 1.2 <= tl <= sw_t + 1.0:
                bx = 64 + tx_idx * (tw + 14) + tw // 2
                cu = vfx.smoothstep(sw_t - 1.2, sw_t, tl)
                draw_cursor(im, vfx.lerp(bx - 180, bx, cu), vfx.lerp(470, 278, cu),
                            max(0.0, 1.0 - abs(tl - sw_t) / 0.25))
        return im

    # ------------------------------------------------------------------
    # SHOT 5 — ACT 4B: PIXEL-LOCKED REAL HARDWARE QFN SPLIT-CALIPER!
    # ------------------------------------------------------------------
    if shot_idx == 5:
        # Smooth caliper sweep across the real QFN package (right -> left revealing full Rev B!)
        slide_u = vfx.lerp(0.84, 0.16, vfx.smoothstep(0.6, dur - 1.4, tl))
        im = vfx.render_split_caliper_qfn(slide_u, t)

        draw_glass_card(im, (40, 198, W - 40, 326), outline=vfx.GREEN, alpha=0.90, radius=16)
        d = ImageDraw.Draw(im)
        d.text((64, 212), "PIXEL-LOCKED REAL HARDWARE REDESIGN PROOF (EXACT SAME QFN):",
               font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)
        d.text((64, 248), "4x QFN Bridges & Breakout Vias -> 7.0 mil Dams + 26 mil Class 3 AR!",
               font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        d.text((64, 286), "Bridging: 47% -> 10% (-37 pts)   |   0402 Tombstone: 20% -> 3% (PASS!)",
               font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)

        phys_ok = vfx.eval_dfm_physics(pad_mils=26.0, wander_mils=4.5, mask_color="Green", imaging="LDI",
                                       exp_mils=1.5, gap_mils=10.0, imbalance_pct=4.0)
        draw_dfm_scorecard(im, phys_ok, badge_txt="VERIFIED REV B: PASS!")
        return im

    # ------------------------------------------------------------------
    # SHOT 6 — ACT 5: AEROSPACE CLASS 3 HERO + BOOKMARK CHEATSHEET TABLE
    # ------------------------------------------------------------------
    base = _zoom_pan(vfx.load_full_9x16("dfm_s5_hero_class3_pcb.png"), scale=1.01 + 0.03 * (tl / dur))
    im = ImageEnhance.Brightness(base).enhance(0.84)

    # Bookmark Cheatsheet Table (Pause & Screenshot Trigger — Cinema v6.0 Standard!)
    draw_glass_card(im, (40, 222, W - 40, 1218), outline=vfx.GOLD, fill=(8, 14, 24), alpha=0.90, radius=20, width=2)
    d = ImageDraw.Draw(im)
    vfx.draw_pill_vfx(d, 68, 246, "SAVE & BOOKMARK · IPC-6012F / IPC-2222 DFM CHEATSHEET",
                      bg=(42, 32, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 16))
    d.text((68, 298), "PARAMETER", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    d.text((412, 298), "SAFE TARGET (PASS)", font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)
    d.text((734, 298), "DANGER ZONE", font=vfx.F(vfx.MONO_B, 16), fill=vfx.RED)
    d.line((64, 330, W - 64, 330), fill=(52, 72, 98), width=2)

    rows = [
        ("1. Class 3 PTH Pad",   ">=26 mil + Teardrop", "16 mil (131 deg)"),
        ("2. Mask Imaging",      "LDI (+/-1.0 mil)",    "Film (+/-2.5 mil)"),
        ("3. Mask Expansion",    "1.5 mil (38 um)",     ">=3.0 mil (gang)"),
        ("4. Fine-Pitch Mask",   "Green LPI (>=4 mil)", "White (<7-8 mil)"),
        ("5. QFN Dam Web",       "5.0-7.0 mil solid",   "<3.5 mil peels!"),
        ("6. 0402 Pad Balance",  "<=5% thermal delta",  ">20% tombstone"),
        ("7. Trace / Space",     "4/4 (1oz) · 6/6 (2oz)", "Under-etched"),
    ]
    for i, (prm, safe, bad) in enumerate(rows):
        vis = vfx.smoothstep(i * 0.45, i * 0.45 + 0.55, tl)
        if vis <= 0.02:
            continue
        ry = 348 + i * 116
        d.rounded_rectangle((64, ry, W - 64, ry + 96), radius=12, fill=(13, 21, 34), outline=(42, 60, 86), width=1)
        d.text((84, ry + 32), prm, font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        d.text((412, ry + 34), safe, font=vfx.F(vfx.MONO_B, 17), fill=vfx.GREEN)
        d.text((734, ry + 34), bad, font=vfx.F(vfx.MONO_B, 17), fill=vfx.RED)

    # Bottom Toolkit v10.0 Case-23 CTA Card
    draw_glass_card(im, (40, 1272, W - 40, 1598), outline=vfx.CYAN, fill=(8, 15, 26), alpha=0.92, radius=20, width=2)
    d = ImageDraw.Draw(im)
    vfx.draw_pill_vfx(d, 68, 1300, "INTERACTIVE LAB · RUN YOUR OWN BOARD",
                      bg=(8, 34, 46), fg=vfx.CYAN, outline=vfx.CYAN, font=vfx.F(vfx.MONO_B, 16))
    d.text((68, 1356), "PCB Engineering Toolkit 3D v10.0", font=vfx.F(vfx.FONT_B, 34), fill=vfx.WHITE)
    d.text((68, 1408), "CASE-23 · Solder Mask & Annular Ring DFM (ext_dfm_mask_ring.js)",
           font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    d.text((68, 1452), "Test Rev A -> ECO #1 -> ECO #2 -> Rev B & compare A/B Diff live!",
           font=vfx.F(vfx.FONT_M, 22), fill=vfx.SLATE)
    vfx.draw_pill_vfx(d, 68, 1516, "CLASS 3 AR: 8.0 mil PASS", bg=(10, 40, 26), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 16))
    vfx.draw_pill_vfx(d, 410, 1516, "GREEN DAM: 7.0 mil PASS", bg=(10, 40, 26), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 16))
    vfx.draw_pill_vfx(d, 742, 1516, "?case=23", bg=(38, 28, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 16))
    return im


# ==============================================================================
# OPTICAL FOCUS-RACK TRANSITIONS + GLOBAL CHROME + GOLDEN ANAMORPHIC SONAR OUTRO
# ==============================================================================
def blend_transition_optical(im_a: Image.Image, im_b: Image.Image, u: float, style: str = "pull_glide") -> Image.Image:
    u = vfx.clamp(u)
    s = u * u * (3.0 - 2.0 * u)
    blur = 7.5 * math.sin(s * math.pi)
    if style == "dolly_dive":
        a = _zoom_pan(im_a, scale=1.0 + 0.06 * s)
        b = _zoom_pan(im_b, scale=1.06 - 0.06 * s)
    elif style == "focus_zoom":
        a = _zoom_pan(im_a, scale=1.0 + 0.04 * s)
        b = _zoom_pan(im_b, scale=1.04 - 0.04 * s)
    else:
        a = _zoom_pan(im_a, scale=1.02 + 0.02 * s, dx=-28 * s)
        b = _zoom_pan(im_b, scale=1.04 - 0.02 * s, dx=28 * (1.0 - s))
    if blur > 0.35:
        a = a.filter(ImageFilter.GaussianBlur(blur))
        b = b.filter(ImageFilter.GaussianBlur(blur))
    return Image.blend(a, b, s)


def render_outro_sonar(t: float) -> Image.Image:
    """Signature SMTInsider Golden Anamorphic Sonar Outro (100% locked brand standard)."""
    tl = max(0.0, t - T_OUTRO_START)
    im = Image.new("RGB", (W, H), (6, 9, 15))
    cx, cy = W // 2, H // 2 - 40

    def _sonar(gd, s):
        for k in range(3):
            p = (tl * 0.42 + k * 0.33) % 1.0
            r = int((110 + 360 * p) * s)
            fade = (1.0 - p) ** 1.4
            col = tuple(int(c * fade) for c in vfx.GOLD)
            gd.ellipse((int(cx * s) - r, int(cy * s) - r, int(cx * s) + r, int(cy * s) + r),
                       outline=col, width=max(2, int(6 * s)))
        # Anamorphic horizontal golden flare
        fw = int(420 * s * (0.8 + 0.2 * math.sin(tl * 2.2)))
        gd.line((int(cx * s) - fw, int(cy * s), int(cx * s) + fw, int(cy * s)), fill=vfx.GOLD, width=max(2, int(5 * s)))

    im = vfx.add_glow_layer(im, _sonar, blur_r=16.0, gain=0.95)
    d = ImageDraw.Draw(im)
    r0 = 225
    d.ellipse((cx - r0, cy - r0, cx + r0, cy + r0), outline=vfx.GOLD, width=3)

    f_logo = vfx.F(vfx.FONT_B, 74)
    f_sub  = vfx.F(vfx.MONO_B, 22)
    f_tag  = vfx.F(vfx.MONO_M, 18)
    for txt, font, y_off, col in [
        ("SMTINSIDER", f_logo, -46, vfx.WHITE),
        ("HARDWARE ENGINEERING PHYSICS", f_sub, 42, vfx.GOLD),
        ("IPC-6012F · IPC-2222 · CASE-23 DFM LAB", f_tag, 86, vfx.SLATE),
    ]:
        bb = d.textbbox((0, 0), txt, font=font)
        d.text((cx - (bb[2] - bb[0]) // 2, cy + y_off), txt, font=font, fill=col)

    # Gentle fade-to-black in final 0.55 s
    if TOTAL_DUR - t < 0.55:
        u_out = vfx.clamp((TOTAL_DUR - t) / 0.55)
        im = Image.blend(Image.new("RGB", (W, H), (4, 6, 10)), im, u_out)
    return im


def composite_chrome(world: Image.Image, t: float, shot_idx: int, alpha_chrome: float = 1.0) -> Image.Image:
    im = world.copy()
    if alpha_chrome <= 0.02:
        return im

    _, _, act_lbl, title, act_col, _ = SHOTS[shot_idx]
    # Smooth dip-fade across shot boundary so header text NEVER double-exposes
    hdr_a = alpha_chrome
    for i in range(len(SHOTS) - 1):
        dt = abs(t - SHOTS[i][1])
        if dt < 0.42:
            hdr_a *= vfx.clamp(dt / 0.42)

    draw_glass_card(im, (40, 34, W - 40, 158), outline=(44, 62, 86), fill=(8, 13, 22),
                    alpha=0.88 * alpha_chrome, radius=18, width=2)
    d = ImageDraw.Draw(im)

    def _f(col):
        return tuple(int(c * hdr_a + 10 * (1.0 - hdr_a)) for c in col)

    d.text((66, 48), "SMTINSIDER · REEL #23 v2 (REAL-LAB)", font=vfx.F(vfx.MONO_B, 15), fill=_f(vfx.CYAN))
    bb_a = d.textbbox((0, 0), act_lbl, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, W - 66 - (bb_a[2] - bb_a[0]) - 22, 43, act_lbl,
                      bg=_f(act_col), fg=(8, 12, 18), font=vfx.F(vfx.MONO_B, 15), px=11, py=4)
    d.text((66, 82), title, font=vfx.F(vfx.FONT_B, 34), fill=_f(vfx.WHITE))

    # Progress rail with act ticks
    py = 138
    d.rounded_rectangle((40, py, W - 40, py + 8), radius=4, fill=(24, 34, 50))
    pw = max(10, int((W - 80) * vfx.clamp(t / T_OUTRO_START)))
    d.rounded_rectangle((40, py, 40 + pw, py + 8), radius=4, fill=_f(vfx.CYAN))
    for st0, _, _, _, _, _ in SHOTS[1:]:
        tx = int(40 + (W - 80) * (st0 / T_OUTRO_START))
        d.line((tx, py - 2, tx, py + 10), fill=(8, 12, 20), width=3)

    # Bottom caption pill (y=1676..1808 — clear of native browser player scrubber bar!)
    cap = None
    cap_vis = 1.0
    for c0, c1, txt in CAPTIONS:
        if c0 <= t <= c1:
            cap = txt
            cap_vis = min(vfx.clamp((t - c0) / 0.18), vfx.clamp((c1 - t) / 0.18)) * alpha_chrome
            break
    if cap and cap_vis > 0.05:
        draw_glass_card(im, (40, 1672, W - 40, 1802), outline=vfx.CYAN if cap_vis > 0.5 else (32, 48, 66),
                        fill=(8, 13, 22), alpha=0.89 * cap_vis, radius=18, width=2)
        d2 = ImageDraw.Draw(im)
        fc = vfx.F(vfx.FONT_B, 29)
        bb = d2.textbbox((0, 0), cap, font=fc)
        if bb[2] - bb[0] > W - 128:
            fc = vfx.F(vfx.FONT_B, 25)
            bb = d2.textbbox((0, 0), cap, font=fc)
        col_t = tuple(int(v * cap_vis + 8 * (1.0 - cap_vis)) for v in vfx.WHITE)
        d2.text(((W - (bb[2] - bb[0])) // 2, 1720), cap, font=fc, fill=col_t)
    return im


def render_frame_at(t: float) -> Image.Image:
    if t >= T_OUTRO_START + OUTRO_HALF:
        return render_outro_sonar(t)
    if t >= T_OUTRO_START - OUTRO_HALF:
        u = (t - (T_OUTRO_START - OUTRO_HALF)) / (2.0 * OUTRO_HALF)
        a = composite_chrome(render_shot_world(len(SHOTS) - 1, t), t, len(SHOTS) - 1, alpha_chrome=1.0 - u)
        b = render_outro_sonar(t)
        return blend_transition_optical(a, b, u, style="focus_zoom")

    shot_idx = len(SHOTS) - 1
    for i, (s0, s1, *_) in enumerate(SHOTS):
        if s0 <= t < s1:
            shot_idx = i
            break

    world = None
    for i in range(len(SHOTS) - 1):
        cut = SHOTS[i][1]
        if abs(t - cut) < TRANS_HALF:
            u = (t - (cut - TRANS_HALF)) / (2.0 * TRANS_HALF)
            world = blend_transition_optical(render_shot_world(i, t), render_shot_world(i + 1, t), u, style=SHOTS[i + 1][5])
            shot_idx = i if u < 0.5 else i + 1
            break
    if world is None:
        world = render_shot_world(shot_idx, t)

    im = composite_chrome(world, t, shot_idx, alpha_chrome=1.0)
    if t < 0.65:
        im = Image.blend(Image.new("RGB", (W, H), (6, 9, 14)), im, vfx.smoothstep(0.0, 0.65, t))
    return im


# ==============================================================================
# CINEMA SOUND DESIGN MIXER (-14.0 LUFS, TP <= -1.5 dBFS, ZERO AAC OVERSHOOT)
# ==============================================================================
def _read_wav_mono(path: str) -> np.ndarray:
    tmp = os.path.join(BUILD_DIR, f"rs_{os.path.basename(path)}")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", tmp], check=True)
    with wave.open(tmp, "rb") as wf:
        return np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0


def build_audio_master() -> str:
    os.makedirs(BUILD_DIR, exist_ok=True)
    n_tot = int(round(TOTAL_DUR * SR))
    t_arr = np.arange(n_tot, dtype=np.float32) / SR

    vo = np.zeros(n_tot, dtype=np.float32)
    for fn, st in AUDIO_CUES:
        seg = _read_wav_mono(os.path.join(AUDIO_DIR, fn))
        i0 = int(round(st * SR))
        i1 = min(n_tot, i0 + len(seg))
        vo[i0:i1] += seg[:i1 - i0]

    win = int(0.18 * SR)
    env = np.sqrt(np.convolve(vo * vo, np.ones(win, dtype=np.float32) / win, mode="same"))
    duck = 1.0 - 0.55 * np.clip(env / 0.08, 0.0, 1.0)

    # Dark cleanroom harmonic synth bed (D-minor / add9)
    bed_l = (0.040 * np.sin(2 * np.pi * 73.42 * t_arr) +
             0.020 * np.sin(2 * np.pi * 110.0 * t_arr + 0.3) +
             0.013 * np.sin(2 * np.pi * 146.83 * t_arr) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.12 * t_arr)) +
             0.008 * np.sin(2 * np.pi * 220.0 * t_arr + 0.9)) * duck
    bed_r = (0.040 * np.sin(2 * np.pi * 73.42 * t_arr + 0.15) +
             0.020 * np.sin(2 * np.pi * 110.0 * t_arr + 0.8) +
             0.013 * np.sin(2 * np.pi * 146.83 * t_arr + 0.5) * (0.6 + 0.4 * np.cos(2 * np.pi * 0.12 * t_arr)) +
             0.008 * np.sin(2 * np.pi * 220.0 * t_arr + 1.4)) * duck
    fade = np.clip(t_arr / 1.2, 0.0, 1.0) * np.clip((TOTAL_DUR - t_arr) / 2.2, 0.0, 1.0)
    bed_l *= fade
    bed_r *= fade

    sfx_l = np.zeros(n_tot, dtype=np.float32)
    sfx_r = np.zeros(n_tot, dtype=np.float32)
    rng = np.random.default_rng(2302)

    def add_whoosh(tc: float, dur: float = 0.85, amp: float = 0.11):
        i0, i1 = max(0, int((tc - dur * 0.5) * SR)), min(n_tot, int((tc + dur * 0.5) * SR))
        n = i1 - i0
        if n <= 10:
            return
        u = np.linspace(0, 1, n, dtype=np.float32)
        nz = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(24, dtype=np.float32) / 24.0, mode="same")
        w = np.maximum(0.0, np.sin(u * np.pi)) ** 1.8 * amp
        sfx_l[i0:i1] += nz * w * (0.85 + 0.15 * u)
        sfx_r[i0:i1] += nz * w * (1.0 - 0.15 * u)

    def add_sub_hit(tc: float, amp: float = 0.22):
        i0, i1 = max(0, int(tc * SR)), min(n_tot, int((tc + 0.55) * SR))
        n = i1 - i0
        if n <= 10:
            return
        tt = np.arange(n, dtype=np.float32) / SR
        ph = 2 * np.pi * np.cumsum(115.0 * np.exp(-tt * 6.5) + 38.0) / SR
        sig = np.sin(ph) * np.exp(-tt * 6.8) * amp
        sfx_l[i0:i1] += sig
        sfx_r[i0:i1] += sig

    def add_turret_click(tc: float, amp: float = 0.14):
        i0, i1 = max(0, int(tc * SR)), min(n_tot, int((tc + 0.08) * SR))
        n = i1 - i0
        if n <= 10:
            return
        tt = np.arange(n, dtype=np.float32) / SR
        sig = (np.sin(2 * np.pi * 1650 * tt) + 0.5 * np.sin(2 * np.pi * 3100 * tt)) * np.exp(-tt * 65.0) * amp
        sfx_l[i0:i1] += sig
        sfx_r[i0:i1] += sig

    for i in range(len(SHOTS) - 1):
        add_whoosh(SHOTS[i][1], 0.90, 0.11)
    add_whoosh(T_OUTRO_START, 1.15, 0.12)

    # Physical impacts & microscope turret clicks
    for tc in (10.12, 41.0, 71.75, 150.10, 157.45):
        add_sub_hit(tc, 0.22)
    for tc in (82.0, 95.40, 105.00, 137.60, 150.00):
        add_turret_click(tc, 0.14)

    # Golden Anamorphic Sonar major-9th crystalline chord at T_OUTRO_START
    i0 = int(T_OUTRO_START * SR)
    to = np.arange(n_tot - i0, dtype=np.float32) / SR
    chord = np.zeros_like(to)
    for freq, g in [(293.66, 0.10), (369.99, 0.08), (440.00, 0.08), (554.37, 0.06), (659.25, 0.05)]:
        chord += g * np.sin(2 * np.pi * freq * to) * np.exp(-to * 0.72) * (1.0 - np.exp(-to * 18.0))
    sfx_l[i0:] += chord
    sfx_r[i0:] += chord * 0.96

    stereo = np.stack([
        np.clip(vo * 0.92 + bed_l + sfx_l, -0.95, 0.95),
        np.clip(vo * 0.92 + bed_r + sfx_r, -0.95, 0.95),
    ], axis=-1)
    raw_wav = os.path.join(BUILD_DIR, "mix_raw.wav")
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((stereo * 32767.0).astype(np.int16).tobytes())
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {raw_wav}", flush=True)
    return raw_wav


def _render_worker(idx: int) -> bytes:
    return render_frame_at(idx / FPS).tobytes()


def run_preview():
    times = [
        4.0,   16.0,   # Act 1 CAD vs Real Fab + 2.2x SAC305 Bridge Loupe
        30.0,  45.0,   # Act 2A 500x Centered 16 mil vs 131 deg Breakout!
        54.5,  62.0,   # Act 2A 500x 26 mil + Teardrop PASS vs Act 2B 400x Green LPI UV!
        77.0,  89.0,   # Act 2B 400x White TiO2 Undercut Collapse vs Act 3 Tab 1 500x Breakout!
        100.0, 111.0,  # Act 3 Tab 2 300x Sliver vs Tab 3 200x Bridge
        130.0, 144.0,  # Act 4A ECO #1 (500x Teardrop) vs ECO #2 (300x LDI Laser Scan)
        154.5, 163.0,  # Act 4A Rev B (7 mil Green LPI PASS!) vs Act 4B Split-Caliper
        180.0, 192.5,  # Act 5 Bookmark Cheatsheet + Golden Anamorphic Sonar Outro
    ]
    ims = [render_frame_at(ts).resize((540, 960), Image.Resampling.LANCZOS) for ts in times]
    for s_idx, sl in enumerate((ims[:8], ims[8:])):
        sheet = Image.new("RGB", (540 * 4 + 30, 960 * 2 + 10), (10, 14, 22))
        for i, im in enumerate(sl):
            r, c = divmod(i, 4)
            sheet.paste(im, (c * 550, r * 970))
        out_p = os.path.join(BASE_DIR, f"preview_sheet_v2_{s_idx + 1}.jpg")
        sheet.save(out_p, quality=92)
    print(f"[PREVIEW] Saved preview_sheet_v2_1.jpg & preview_sheet_v2_2.jpg ({len(times)} frames)")


def run_full_render():
    t_start = time.time()
    os.makedirs(BUILD_DIR, exist_ok=True)
    raw_wav = build_audio_master()

    norm_wav = os.path.join(BUILD_DIR, "mix_norm.wav")
    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", raw_wav,
        "-af", "loudnorm=I=-14.0:TP=-1.8:LRA=4.0,alimiter=limit=0.79:attack=0.5:release=50:level=disabled",
        "-ar", str(SR), "-ac", "2", norm_wav,
    ], check=True)

    n_workers = max(2, min(4, os.cpu_count() or 2))
    print(f"[RENDER] Starting {N_FRAMES} frames ({TOTAL_DUR:.2f}s) with {n_workers} worker(s)...", flush=True)

    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", norm_wav,
        "-c:v", "libx264", "-profile:v", "high", "-crf", "16", "-preset", "medium",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-aac_coder", "twoloop",
        "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        "-shortest", OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_r0 = time.time()
    with mp.Pool(processes=n_workers) as pool:
        for i, frame_bytes in enumerate(pool.imap(_render_worker, range(N_FRAMES), chunksize=8), 1):
            proc.stdin.write(frame_bytes)
            if i == 1 or i % 600 == 0 or i == N_FRAMES:
                el = max(0.01, time.time() - t_r0)
                fps_cur = i / el
                eta = (N_FRAMES - i) / max(0.1, fps_cur)
                print(f"[RENDER] {i:5d}/{N_FRAMES} ({100.0 * i / N_FRAMES:5.1f}%) · {fps_cur:5.1f} fps · ETA {eta:5.0f}s", flush=True)
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] Rendered {OUT_MP4} ({sz_mb:.2f} MiB) in {time.time() - t_start:.1f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    elif args.render:
        run_full_render()
    else:
        run_preview()
