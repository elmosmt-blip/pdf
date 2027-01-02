#!/usr/bin/env python3
"""
SMTInsider Reel #17 v2 — 1080 E-Glass Fiber Weave Intra-Pair Skew on PCIe Gen5 / PAM4
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 32 GT/s Eye & Scd21 Mode-Conversion Analyzer (ZERO 2D Cartoons Anywhere!).

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_fiber_weave/build_reel_fiber_weave_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_fiber_weave/build_reel_fiber_weave_v2.py --render
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
DEMOS_DIR = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
sys.path.insert(0, DEMOS_DIR)

import fw_v2_vfx_sim as vfx
from _cinema_v6_core import render_outro_sonar

W, H = 1080, 1920
FPS = 30
SR = 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes")
AUDIO_DIR = os.path.join(ROOT, "audio_v2")
BUILD_DIR = os.path.join(ROOT, "build_v2")
OUT_MP4 = os.path.join(ROOT, "SMTInsider_Fiber_Weave_Skew_PAM4_v2_9x16.mp4")

# =============================================================================
# 1. LOCKED TIMELINE (296.80 s = 8,904 frames @ 30 fps) — Synced to voice-00 WAVs
# =============================================================================
TOTAL_DUR = 296.80
OUTRO_START = 290.80
N_FRAMES = int(round(TOTAL_DUR * FPS))
TRANS_DUR = 0.72

T_ACT1_END = 38.40
T_ACT2A_END = 80.00
T_ACT2_END = 112.40
T_ACT3_END = 161.80
T_ACT4A_END = 231.90
T_ACT4_END = 246.10

T_TRAP_2 = 132.50
T_TRAP_3 = 151.00
T_ECO_1 = 169.40
T_ECO_2 = 195.60
T_REV_B = 214.40

SHOTS = [
    dict(id=0, t0=0.00,        t1=T_ACT1_END,  act_tag="ACT 1 · X-RAY FAIL",  title="0.000 mil MATCH — DEAD EYE!"),
    dict(id=1, t0=T_ACT1_END,  t1=T_ACT2A_END, act_tag="ACT 2 · 500x X-SEC",  title="GLASS Dk 6.1 vs RESIN Dk 3.1"),
    dict(id=2, t0=T_ACT2A_END, t1=T_ACT2_END,  act_tag="ACT 2 · 200x LOCK",   title="HALF-PITCH WEAVE RESONANCE"),
    dict(id=3, t0=T_ACT2_END,  t1=T_ACT3_END,  act_tag="ACT 3 · 3 TRAPS",     title="3 DEADLY FIBER-WEAVE TRAPS"),
    dict(id=4, t0=T_ACT3_END,  t1=T_ACT4A_END, act_tag="ACT 4 · 3 ECOs",      title="10 deg + 2-PLY SPREAD 1067"),
    dict(id=5, t0=T_ACT4A_END, t1=T_ACT4_END,  act_tag="ACT 4 · PROOF",       title="500x REAL X-SEC CALIPER"),
    dict(id=6, t0=T_ACT4_END,  t1=OUTRO_START, act_tag="ACT 5 · CHEATSHEET",  title="7 FIBER-WEAVE DESIGN RULES"),
]

VO_SCHEDULE = [
    (0.40,   "vo_01_hook.wav"),
    (39.00,  "vo_02_physics.wav"),
    (113.00, "vo_03_traps.wav"),
    (162.40, "vo_04_fix.wav"),
    (246.70, "vo_05_rule.wav"),
]

CAPTIONS = [
    (0.40,   16.30,  "0.000 mil CAD match — yet 32G PCIe Gen5 fails!"),
    (16.40,  29.40,  "Backlit X-ray: P rides glass, N rides resin (+123.5 ps)!"),
    (29.50,  38.20,  "Why 1080 E-glass shuts eyes & the 3-step fix!"),
    (39.00,  54.00,  "500x X-sec: E-glass Dk 6.1 vs epoxy resin Dk 3.1!"),
    (54.10,  66.90,  "v = c/sqrt(Dk): P slows on glass, N races on resin!"),
    (67.00,  79.80,  "dDk = 0.74 -> 15.44 ps/in skew & Scd21 mode spike!"),
    (80.10,  97.90,  "200x top: 10.0 mil pair = 0.47x of 21.3 mil yarn!"),
    (98.00,  112.20, "Half-pitch lock -> 123.5 ps (395% UI) eye collapse!"),
    (113.00, 132.40, "TRAP #1 (200x): Coarse 7628 glass -> 167.0 ps FAIL!"),
    (132.50, 150.90, "TRAP #2 (200x): Half-pitch lock -> 96% field DSE risk!"),
    (151.00, 161.60, "TRAP #3 (500x): Single-ply window aligns pure resin!"),
    (162.40, 195.50, "ECO #1: 2-ply 1080 @ 10 deg -> 6.72 ps (AMBER WARN)!"),
    (195.60, 214.30, "ECO #2: Spread 1067 @ 10 deg -> 1.43 ps (GREEN PASS)!"),
    (214.40, 231.70, "REV B: 2-ply 1067 @ 10 deg -> 0.97 ps (127x DROP)!"),
    (231.90, 245.90, "500x Caliper: 1080 lump (123.5 ps) -> 2x1067 (0.97 ps)!"),
    (246.70, 274.90, "Spread 1067/1078 · 2-ply · 10 deg zig-zag · <=4 ps!"),
    (275.00, 290.60, "Audit your exact weave in Toolkit 3D v10 — CASE-17!"),
]

# =============================================================================
# 2. PLATE CACHE
# =============================================================================
_PLATES = None

def get_plates():
    global _PLATES
    if _PLATES is None:
        files = {
            "s1_pcb":       "fw_s1_serdes_pcb.png",
            "s1_xray":      "fw_s1_serdes_xray_1080.png",
            "s2_xsec_1080": "fw_s2_xsec_1080_skew.png",
            "s2_xsec_1067": "fw_s2_xsec_1067_spread.png",
            "s3_7628":      "fw_s3_trap1_7628_macro.png",
            "s4_1080_top":  "fw_s4_weave_1080_top.png",
            "s4_1080_zz":   "fw_s4_weave_1080_zigzag.png",
            "s4_1067_zz":   "fw_s4_weave_1067_zigzag.png",
            "s5_hero":      "fw_s5_hero_ai_switch.png",
        }
        _PLATES = {k: Image.open(os.path.join(SCENES_DIR, fn)).convert("RGB") for k, fn in files.items()}
    return _PLATES


# =============================================================================
# 3. CHROME & SCORECARD PRIMITIVES (Exact Reel #21 v2 Proportions)
# =============================================================================

def draw_top_header(im, act_tag, title, progress):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 168), fill=(7, 11, 18))
    d.line((0, 168, W, 168), fill=(38, 56, 82), width=2)
    d.text((44, 24), "SMTINSIDER · REEL #17 (REAL-LAB)", font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    tb = d.textbbox((0, 0), act_tag, font=vfx.F(vfx.MONO_B, 16))
    tw = tb[2] - tb[0]
    vfx.draw_pill(d, W - 44 - tw - 24, 18, act_tag, bg=(18, 28, 44), fg=vfx.CYAN, outline=vfx.CYAN,
                  font=vfx.F(vfx.MONO_B, 15), pad_x=12, pad_y=5)
    f_sz = 38 if len(title) > 25 else 42
    d.text((44, 64), title, font=vfx.F(vfx.FONT_B, f_sz), fill=vfx.WHITE)
    bx0, bx1, by = 44, W - 44, 134
    d.rounded_rectangle((bx0, by, bx1, by + 10), radius=5, fill=(22, 32, 48))
    pw = int((bx1 - bx0) * vfx.clamp(progress, 0.0, 1.0))
    if pw > 8:
        d.rounded_rectangle((bx0, by, bx0 + pw, by + 10), radius=5, fill=vfx.CYAN)


def draw_caption_bar(im, t):
    txt = None
    for t0, t1, c in CAPTIONS:
        if t0 <= t <= t1:
            txt = c
            break
    if not txt:
        return
    d = ImageDraw.Draw(im)
    ft = vfx.F(vfx.FONT_B, 27)
    bb = d.textbbox((0, 0), txt, font=ft)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px0, py0, px1, py1 = 42, H - 144, W - 42, H - 48
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(7, 11, 18), outline=(58, 86, 122), width=2)
    d.text(((W - tw) // 2, py0 + (py1 - py0 - th) // 2 - 2), txt, font=ft, fill=vfx.WHITE)


def draw_case17_scorecard(im, y0, skew_ps, delta_dk, dse_pct, glass_lbl, status_label, status_col):
    d = ImageDraw.Draw(im)
    x0, x1, y1 = 42, W - 42, y0 + 298
    d.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=(9, 15, 25), outline=(48, 72, 102), width=2)
    d.text((x0 + 22, y0 + 18), "IPC-4101 FIBER-WEAVE AUDIT (CASE-17 · ext_fiber_weave.js)",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    sb = d.textbbox((0, 0), status_label, font=vfx.F(vfx.MONO_B, 15))
    sw = sb[2] - sb[0]
    bg_p = (8, 38, 24) if status_col == vfx.GREEN else ((46, 32, 8) if status_col == vfx.AMBER else (52, 10, 16))
    vfx.draw_pill(d, x1 - 22 - sw - 22, y0 + 12, status_label, bg=bg_p, fg=status_col,
                  outline=status_col, font=vfx.F(vfx.MONO_B, 15), pad_x=11, pad_y=4)

    # Bar 1: Intra-Pair Skew vs 4.0 ps PCIe Gen5 Target
    c1 = vfx.GREEN if skew_ps <= 4.0 else (vfx.AMBER if skew_ps <= 8.0 else vfx.RED)
    my = y0 + 66
    d.text((x0 + 22, my), "INTRA-PAIR SKEW (8 in · PCIe Gen5 <= 4.0 ps)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v1 = f"{skew_ps:.2f} ps ({skew_ps/31.25*100:.1f}% UI)" if skew_ps < 10 else f"{skew_ps:.1f} ps ({skew_ps/31.25*100:.0f}% UI)"
    vb1 = d.textbbox((0, 0), v1, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb1[2] - vb1[0]), my - 2), v1, font=vfx.F(vfx.MONO_B, 16), fill=c1)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    f1 = vfx.clamp(math.log1p(skew_ps) / math.log1p(170.0), 0.06, 1.0)
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * f1), my + 40), radius=6, fill=c1)
    lx = x0 + 22 + int((x1 - x0 - 44) * (math.log1p(4.0) / math.log1p(170.0)))
    d.line((lx, my + 22, lx, my + 44), fill=vfx.GOLD, width=3)

    # Bar 2: Effective Dielectric Delta (Glass vs Resin)
    c2 = vfx.GREEN if delta_dk <= 0.15 else (vfx.AMBER if delta_dk <= 0.55 else vfx.RED)
    my = y0 + 140
    d.text((x0 + 22, my), "EFFECTIVE DIELECTRIC DELTA (GLASS vs RESIN)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v2 = f"dDk {delta_dk:.3f} | {glass_lbl}"
    vb2 = d.textbbox((0, 0), v2, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb2[2] - vb2[0]), my - 2), v2, font=vfx.F(vfx.MONO_B, 16), fill=c2)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    f2 = vfx.clamp(delta_dk / 1.05, 0.06, 1.0)
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * f2), my + 40), radius=6, fill=c2)

    # Bar 3: Production DSE Link-Failure Risk
    c3 = vfx.GREEN if skew_ps <= 4.0 else (vfx.AMBER if skew_ps <= 8.0 else vfx.RED)
    my = y0 + 214
    d.text((x0 + 22, my), "PRODUCTION DSE LINK-FAIL RISK (32 GT/s)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v3 = f"{dse_pct:.0f}% DSE RISK | {'PASS' if skew_ps <= 4.0 else ('WARN >4ps' if skew_ps <= 8.0 else 'CRITICAL')}"
    vb3 = d.textbbox((0, 0), v3, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb3[2] - vb3[0]), my - 2), v3, font=vfx.F(vfx.MONO_B, 16), fill=c3)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    f3 = vfx.clamp(max(dse_pct / 100.0, 0.05 if skew_ps <= 4.0 else 0.20), 0.05, 1.0)
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * f3), my + 40), radius=6, fill=c3)


def draw_slider_row(d, x0, y, x1, label, val_text, frac, col):
    d.text((x0, y), label, font=vfx.F(vfx.MONO_B, 16), fill=vfx.WHITE)
    vb = d.textbbox((0, 0), val_text, font=vfx.F(vfx.MONO_B, 17))
    d.text((x1 - (vb[2] - vb[0]), y - 1), val_text, font=vfx.F(vfx.MONO_B, 17), fill=col)
    ty = y + 28
    d.rounded_rectangle((x0, ty, x1, ty + 10), radius=5, fill=(24, 34, 52))
    kx = x0 + int((x1 - x0) * vfx.clamp(frac, 0.0, 1.0))
    d.rounded_rectangle((x0, ty, max(x0 + 8, kx), ty + 10), radius=5, fill=col)
    d.ellipse((kx - 11, ty - 6, kx + 11, ty + 16), fill=vfx.WHITE, outline=col, width=3)


def draw_toggle_buttons(d, box, labels, active_idx, active_cols):
    x0, y0, x1, y1 = box
    n = len(labels)
    gap = 14
    bw = (x1 - x0 - gap * (n - 1)) // n
    ft = vfx.F(vfx.MONO_B, 17 if n == 2 else 15)
    for i, lbl in enumerate(labels):
        bx0 = x0 + i * (bw + gap)
        bx1 = bx0 + bw
        is_act = (i == active_idx)
        col = active_cols[i]
        fill = col if is_act else (16, 26, 40)
        fg = (8, 12, 18) if is_act else vfx.SLATE
        out = col if is_act else (44, 64, 92)
        d.rounded_rectangle((bx0, y0, bx1, y1), radius=10, fill=fill, outline=out, width=2)
        bb = d.textbbox((0, 0), lbl, font=ft)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((bx0 + (bw - tw) // 2, y0 + (y1 - y0 - th) // 2 - 1), lbl, font=ft, fill=fg)


# =============================================================================
# 4. SHOT RENDERERS (0..6)
# =============================================================================

def render_shot_0(tl, t):
    """Act 1: SerDes PCB -> Pixel-Locked Backlit X-Ray Reveal + Live 32 GT/s Eye."""
    pl = get_plates()
    im = Image.new("RGB", (W, H), vfx.BG)
    reveal = vfx.smoothstep(15.6, 17.6, tl)
    active = 1 if reveal > 0.35 else 0

    d = ImageDraw.Draw(im)
    px0, py0, px1, py1 = 42, 186, W - 42, 330
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    d.text((px0 + 22, py0 + 16), "INTERACTIVE SERDES BENCH (PCIe Gen5 · 32 GT/s · 8.0 in DIFF PAIR):",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    draw_toggle_buttons(
        d, (px0 + 22, py0 + 54, px1 - 22, py0 + 118),
        ["CAD MATCH (0.000 mil)", "BACKLIT X-RAY 1080"],
        active_idx=active, active_cols=[vfx.GREEN, vfx.RED],
    )

    vp = (42, 346, W - 42, 1440)
    bw, bh = vp[2] - vp[0], vp[3] - vp[1]
    zoom = 1.02 + 0.05 * vfx.smoothstep(0.0, T_ACT1_END, tl)
    c_pcb = vfx.fit_plate(pl["s1_pcb"], bw, bh, zoom=zoom)
    c_xr = vfx.fit_plate(pl["s1_xray"], bw, bh, zoom=zoom)
    blended = Image.blend(c_pcb, c_xr, reveal)
    vfx.paste_rounded(im, blended, vp, radius=16, border_col=vfx.RED if reveal > 0.4 else vfx.GREEN)

    vfx.draw_plate_badge(im, vp[0] + 16, vp[1] + 16,
                         "CAD: 0.000 mil SKEW · DRC PASS" if reveal < 0.4 else "X-RAY: COARSE 1080 GLASS UNDER DIFF PAIR!",
                         vfx.GREEN if reveal < 0.4 else vfx.RED)
    vfx.draw_plate_badge(im, vp[2] - 16, vp[3] - 46, "32 GT/s SERDES BENCH | 10 mil PITCH", vfx.SLATE, anchor="ra")

    eye_u = vfx.smoothstep(16.0, 20.0, tl)
    skew_now = vfx.lerp(0.97, 123.53, eye_u)
    ddk_now = vfx.lerp(0.073, 0.737, eye_u)
    dse_now = vfx.lerp(0.0, 96.0, eye_u)

    eye_box = (vp[2] - 428, vp[1] + 64, vp[2] - 18, vp[1] + 322)
    vfx.draw_pcie5_eye_inset(im, eye_box, skew_now, t_anim=t)

    if reveal > 0.60:
        vfx.draw_optical_loupe(
            im, blended, (int(bw * 0.50), int(bh * 0.51)),
            (vp[0] + 205, vp[1] + 250), radius=128, mag=2.2,
            ring_col=vfx.RED, label="2.2x 1080 WEAVE", vp_origin=(vp[0], vp[1]),
        )

    draw_case17_scorecard(
        im, 1456, skew_now, ddk_now, dse_now,
        "IDEAL UNIFORM Dk" if reveal < 0.4 else "1080 (1-ply · 0 deg)",
        "CAD VIEW: PASS" if reveal < 0.4 else "1080 WEAVE: FAIL!",
        vfx.GREEN if reveal < 0.4 else vfx.RED,
    )
    return im


def render_shot_1(tl, t):
    """Act 2A: Pixel-locked 500x IPC-TM-650 Cross-Section Morph + Live P/N & Scd21 Bench."""
    pl = get_plates()
    im = Image.new("RGB", (W, H), vfx.BG)
    morph = vfx.smoothstep(8.0, 22.0, tl)
    skew_now = vfx.lerp(0.97, 123.53, morph)
    ddk_now = vfx.lerp(0.073, 0.737, morph)
    dse_now = vfx.lerp(0.0, 96.0, morph)
    bcol = vfx.GREEN if morph < 0.30 else (vfx.AMBER if morph < 0.65 else vfx.RED)

    d = ImageDraw.Draw(im)
    px0, py0, px1, py1 = 42, 186, W - 42, 304
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    d.text((px0 + 22, py0 + 14), "500x IPC-TM-650 X-SEC + LIVE 32 GT/s Scd21 BENCH:",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    draw_slider_row(
        d, px0 + 22, py0 + 48, px1 - 22,
        "DIELECTRIC ASYMMETRY (GLASS vs RESIN)",
        f"dDk = {ddk_now:.3f} ({'UNIFORM 2x1067' if morph < 0.3 else '1080 LUMP'})",
        morph, bcol,
    )

    vp = (42, 320, W - 42, 992)
    bw, bh = vp[2] - vp[0], vp[3] - vp[1]
    c_ok = vfx.fit_plate(pl["s2_xsec_1067"], bw, bh, zoom=1.03)
    c_bad = vfx.fit_plate(pl["s2_xsec_1080"], bw, bh, zoom=1.03)
    blended = Image.blend(c_ok, c_bad, morph)
    vfx.paste_rounded(im, blended, vp, radius=16, border_col=bcol)

    vfx.draw_plate_badge(im, vp[0] + 16, vp[1] + 16,
                         "2-PLY SPREAD 1067 -> MATCHED Dk 4.10!" if morph < 0.35 else "1-PLY 1080 -> P ON GLASS (6.1), N ON RESIN (3.1)!",
                         bcol)
    vfx.draw_plate_badge(im, vp[2] - 16, vp[3] - 46, "500x IPC-TM-650 | 4.5/5.5 mil", vfx.SLATE, anchor="ra")
    vfx.draw_xsec_callouts(im, vp, is_spread=(morph < 0.35), alpha_u=1.0)

    if morph > 0.65:
        vfx.draw_optical_loupe(
            im, blended, (int(bw * 0.27), int(bh * 0.56)),
            (vp[2] - 162, vp[1] + 158), radius=108, mag=2.2,
            ring_col=vfx.AMBER, label="2.2x E-GLASS YARN", vp_origin=(vp[0], vp[1]),
        )

    bench = (42, 1008, W - 42, 1440)
    vfx.draw_pn_skew_and_scd21_bench(im, bench, skew_now, ddk_now, t_anim=t)

    draw_case17_scorecard(
        im, 1456, skew_now, ddk_now, dse_now,
        "1067 (2-ply)" if morph < 0.35 else "1080 (1-ply · 0 deg)",
        "UNIFORM Dk: OK" if morph < 0.35 else "SKEW: 15.44 ps/in!",
        bcol,
    )
    return im


def render_shot_2(tl, t):
    """Act 2B: 200x Top-Down 1080 Weave Half-Pitch Resonance (10.0 vs 21.3 mil)."""
    pl = get_plates()
    im = Image.new("RGB", (W, H), vfx.BG)
    d = ImageDraw.Draw(im)

    px0, py0, px1, py1 = 42, 186, W - 42, 304
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(32, 10, 16), outline=vfx.RED, width=2)
    d.text((px0 + 22, py0 + 14), "200x BACKLIT 1080 WEAVE — HALF-PITCH LOCK DETECTOR:",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.RED)
    d.text((px0 + 22, py0 + 44), "10.0 mil Pair Pitch = 0.47x of 21.3 mil Warp Yarn Pitch!",
           font=vfx.F(vfx.FONT_B, 25), fill=vfx.WHITE)
    d.text((px0 + 22, py0 + 82), "99.6% Worst-Case Coupling -> 123.53 ps Skew (395% UI) Over 8 in!",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.AMBER)

    vp = (42, 320, W - 42, 1064)
    bw, bh = vp[2] - vp[0], vp[3] - vp[1]
    zoom = 1.03 + 0.05 * vfx.smoothstep(0.0, 32.0, tl)
    crop = vfx.fit_plate(pl["s4_1080_top"], bw, bh, zoom=zoom)
    vfx.paste_rounded(im, crop, vp, radius=16, border_col=vfx.RED)
    vfx.draw_plate_badge(im, vp[0] + 16, vp[1] + 16, "200x BACKLIT 1080 E-GLASS · 0 deg PARALLEL", vfx.RED)
    vfx.draw_plate_badge(im, vp[2] - 16, vp[3] - 46, "200x OPTICAL | 21.3 mil YARN", vfx.SLATE, anchor="ra")
    vfx.draw_pitch_resonance_overlay(im, vp, yarn_pitch_mils=21.3, t_anim=t)

    vfx.draw_optical_loupe(
        im, crop, (int(bw * 0.56), int(bh * 0.56)),
        (vp[2] - 156, vp[1] + 195), radius=106, mag=2.2,
        ring_col=vfx.RED, label="2.2x RESIN GAP", vp_origin=(vp[0], vp[1]),
    )

    eye_box = (42, 1080, W - 42, 1440)
    vfx.draw_pcie5_eye_inset(im, eye_box, 123.53, t_anim=t,
                             title="PCIe Gen5 32 GT/s EYE @ 123.53 ps SKEW (395% UI)")

    draw_case17_scorecard(
        im, 1456, 123.53, 0.737, 96.0, "1080 (1-ply · 0 deg)",
        "HALF-PITCH LOCK!", vfx.RED,
    )
    return im


def render_shot_3(tl, t):
    """Act 3: 3 Deadly Fiber-Weave Traps Interactive Forensic Turret."""
    pl = get_plates()
    im = Image.new("RGB", (W, H), vfx.BG)
    d = ImageDraw.Draw(im)

    if t < T_TRAP_2:
        tab = 0
        plate = pl["s3_7628"]
        vp_badge = "TRAP #1 · 200x COARSE 7628 E-GLASS (32.3 mil PITCH)"
        scale_b = "200x BACKLIT | 7628"
        card_t = "TRAP #1 · COARSE 7628 OPEN-WINDOW GLASS"
        card_s = "Gigantic 32.3 mil open resin windows explode 8 in skew!"
        rows = [
            ("GLASS STYLE & PITCH", "7628 Standard E-Glass (32.3 mil yarn pitch)", vfx.WHITE),
            ("WORST-CASE SKEW",     "166.97 ps (20.87 ps/in · 534% UI!)",         vfx.RED),
            ("FIELD SYMPTOM",       "97% DSE LINK DROP — TOTAL EYE COLLAPSE",      vfx.AMBER),
        ]
        l_src, l_lbl = (0.50, 0.54), "2.2x 7628 VOID"
    elif t < T_TRAP_3:
        tab = 1
        plate = pl["s4_1080_top"]
        vp_badge = "TRAP #2 · 200x HALF-PITCH RESONANCE (10.0 vs 21.3 mil)"
        scale_b = "200x BACKLIT | 1080"
        card_t = "TRAP #2 · HALF-PITCH LOCK & PRODUCTION LOTTERY"
        card_s = "99.6% worst-case coupling — random boards fail in field!"
        rows = [
            ("PITCH RATIO",         "10.0 mil / 21.3 mil = 0.47x (RESONANT!)",     vfx.RED),
            ("WORST-CASE SKEW",     "123.53 ps (395% UI · dDk = 0.737)",           vfx.RED),
            ("FIELD SYMPTOM",       "96% DSE RISK — PROTO PASSES, PROD FAILS",     vfx.AMBER),
        ]
        l_src, l_lbl = (0.54, 0.49), "2.2x HALF-PITCH"
    else:
        tab = 2
        plate = pl["s2_xsec_1080"]
        vp_badge = "TRAP #3 · 500x SINGLE-PLY RESIN WINDOW ALIGNMENT"
        scale_b = "500x IPC-TM-650 | 1-PLY"
        card_t = "TRAP #3 · SINGLE-PLY PREPREG RESIN POCKETS"
        card_s = "One thin ply gives zero second-ply randomization under N!"
        rows = [
            ("PREPREG BUILD",       "1-Ply 1080 Open Weave (Zero Averaging)",      vfx.WHITE),
            ("DIELECTRIC DELTA",    "dDk = 0.737 (Dk 4.47 Glass vs 3.73 Resin)",   vfx.RED),
            ("REMEDY REQUIRED",     "2-Ply Spread Glass (2x1067) + 10 deg Angle",  vfx.CYAN),
        ]
        l_src, l_lbl = (0.72, 0.56), "2.2x RESIN VOID"

    px0, py0, px1, py1 = 42, 186, W - 42, 326
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    d.text((px0 + 22, py0 + 14), "FIBER-WEAVE FORENSIC TURRET (200x 7628 -> 200x 1080 -> 500x X-SEC):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.SLATE)
    draw_toggle_buttons(
        d, (px0 + 22, py0 + 50, px1 - 22, py0 + 114),
        ["[1] 7628 VOID", "[2] HALF-PITCH", "[3] 1-PLY TRAP"],
        active_idx=tab, active_cols=[vfx.RED, vfx.RED, vfx.RED],
    )

    vp = (42, 342, W - 42, 1344)
    bw, bh = vp[2] - vp[0], vp[3] - vp[1]
    crop = vfx.fit_plate(plate, bw, bh, zoom=1.04)
    vfx.paste_rounded(im, crop, vp, radius=16, border_col=vfx.RED)
    vfx.draw_plate_badge(im, vp[0] + 16, vp[1] + 16, vp_badge, vfx.RED)
    vfx.draw_plate_badge(im, vp[2] - 16, vp[3] - 46, scale_b, vfx.SLATE, anchor="ra")
    vfx.draw_optical_loupe(
        im, crop, (int(bw * l_src[0]), int(bh * l_src[1])),
        (vp[2] - 175, vp[1] + 195), radius=124, mag=2.2,
        ring_col=vfx.RED, label=l_lbl, vp_origin=(vp[0], vp[1]),
    )

    # Forensic table card
    cx0, cy0, cx1, cy1 = 42, 1360, W - 42, 1754
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((cx0, cy0, cx1, cy1), radius=18, fill=(9, 15, 25), outline=vfx.RED, width=2)
    d.text((cx0 + 24, cy0 + 18), card_t, font=vfx.F(vfx.MONO_B, 17), fill=vfx.RED)
    d.text((cx0 + 24, cy0 + 48), card_s, font=vfx.F(vfx.FONT_B, 23), fill=vfx.WHITE)

    ry = cy0 + 96
    for kl, vt, vc in rows:
        d.rounded_rectangle((cx0 + 22, ry, cx1 - 22, ry + 84), radius=12, fill=(16, 24, 38),
                            outline=(44, 62, 88), width=1)
        d.text((cx0 + 40, ry + 30), kl, font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
        vb = d.textbbox((0, 0), vt, font=vfx.F(vfx.MONO_B, 16))
        d.text((cx1 - 40 - (vb[2] - vb[0]), ry + 29), vt, font=vfx.F(vfx.MONO_B, 16), fill=vc)
        ry += 96
    return im


def render_shot_4(tl, t):
    """Act 4A: 3-Step Real-Lab ECO Workstation synced 1:1 to CASE-17."""
    pl = get_plates()
    im = Image.new("RGB", (W, H), vfx.BG)
    d = ImageDraw.Draw(im)

    if t < T_ECO_2:
        step = 0
        plate = pl["s4_1080_zz"]
        skew_ps, ddk, dse = 6.72, 0.501, 0.0
        col = vfx.AMBER
        sub_h = "ECO #1: 2-ply 1080 @ 10 deg zig-zag -> 6.72 ps (STILL > 4 ps WARN!)"
        live_k = "LIVE CASE-17: 6.72 ps worst (3.09 ps RMS) | dDk 0.501 | 3.1 mm legs"
        vp_b = "ECO #1 · 200x 1080 WEAVE @ 10 deg ZIG-ZAG (2-PLY)"
        sc_b = "200x ECO #1 | 3.1 mm LEG"
        dk_b = "ECO #1: WARN (>4 ps)"
        gl_l = "1080 (2-ply · 10 deg)"
        l_src, l_lbl = (0.50, 0.44), "2.2x 10 deg APEX"
        show_eye = False
    elif t < T_REV_B:
        step = 1
        plate = pl["s4_1067_zz"]
        skew_ps, ddk, dse = 1.43, 0.107, 0.0
        col = vfx.GREEN
        sub_h = "ECO #2: Spread 1067 glass @ 10 deg (1-ply) -> 1.43 ps GREEN PASS!"
        live_k = "LIVE CASE-17: 1.43 ps worst (0.66 ps RMS) | dDk 0.107 | 4.6% UI PASS"
        vp_b = "ECO #2 · 200x SPREAD 1067 GLASS @ 10 deg ZIG-ZAG"
        sc_b = "200x ECO #2 | SPREAD 1067"
        dk_b = "ECO #2: 1.43 ps PASS"
        gl_l = "1067 (1-ply · 10 deg)"
        l_src, l_lbl = (0.50, 0.48), "2.2x SPREAD YARN"
        show_eye = False
    else:
        step = 2
        plate = pl["s2_xsec_1067"]
        skew_ps, ddk, dse = 0.97, 0.073, 0.0
        col = vfx.GREEN
        sub_h = "REV B: 2-ply Spread 1067 @ 10 deg -> 0.97 ps (127x SKEW DROP!)"
        live_k = "LIVE CASE-17: 0.97 ps worst (0.45 ps RMS) | dDk 0.073 | 3.1% UI PASS!"
        vp_b = "REV B · 500x 2-PLY SPREAD 1067 X-SEC (UNIFORM Dk 4.10)"
        sc_b = "500x REV B | 2x1067"
        dk_b = "REV B: 0.97 ps PASS!"
        gl_l = "1067 (2-ply · 10 deg)"
        l_src, l_lbl = (0.50, 0.56), "2.2x 2x1067"
        show_eye = True

    px0, py0, px1, py1 = 42, 186, W - 42, 368
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=col, width=2)
    d.text((px0 + 22, py0 + 14), "3-STEP REAL-LAB ECO WORKSTATION (SYNCED TO TOOLKIT CASE-17):",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    draw_toggle_buttons(
        d, (px0 + 22, py0 + 48, px1 - 22, py0 + 104),
        ["[1] 2x1080 @ 10d", "[2] 1067 @ 10d", "[3] 2x1067 PASS"],
        active_idx=step, active_cols=[vfx.AMBER, vfx.GREEN, vfx.GREEN],
    )
    d.text((px0 + 22, py0 + 118), sub_h, font=vfx.F(vfx.FONT_B, 21), fill=vfx.WHITE)
    d.text((px0 + 22, py0 + 150), live_k, font=vfx.F(vfx.MONO_B, 14), fill=col)

    vp = (42, 384, W - 42, 1440)
    bw, bh = vp[2] - vp[0], vp[3] - vp[1]
    crop = vfx.fit_plate(plate, bw, bh, zoom=1.03)
    vfx.paste_rounded(im, crop, vp, radius=16, border_col=col)
    vfx.draw_plate_badge(im, vp[0] + 16, vp[1] + 16, vp_b, col)
    vfx.draw_plate_badge(im, vp[2] - 16, vp[3] - 46, sc_b, vfx.SLATE, anchor="ra")

    if show_eye:
        eye_box = (vp[2] - 434, vp[1] + 64, vp[2] - 18, vp[1] + 324)
        vfx.draw_pcie5_eye_inset(im, eye_box, 0.97, t_anim=t)
        vfx.draw_xsec_callouts(im, vp, is_spread=True, alpha_u=1.0)
    else:
        vfx.draw_optical_loupe(
            im, crop, (int(bw * l_src[0]), int(bh * l_src[1])),
            (vp[2] - 175, vp[1] + 195), radius=124, mag=2.2,
            ring_col=col, label=l_lbl, vp_origin=(vp[0], vp[1]),
        )

    draw_case17_scorecard(im, 1456, skew_ps, ddk, dse, gl_l, dk_b, col)
    return im


def render_shot_5(tl, t):
    """Act 4B: Pixel-Locked 500x IPC-TM-650 Split-Caliper Proof (1080 vs 2x1067)."""
    pl = get_plates()
    im = Image.new("RGB", (W, H), vfx.BG)
    d = ImageDraw.Draw(im)
    dur = T_ACT4_END - T_ACT4A_END

    px0, py0, px1, py1 = 42, 186, W - 42, 304
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=vfx.GREEN, width=2)
    d.text((px0 + 22, py0 + 14), "PIXEL-LOCKED 500x IPC-TM-650 METALLOGRAPHIC PROOF:",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.CYAN)
    d.text((px0 + 22, py0 + 44), "Coarse 1080 Lump (123.5 ps) -> 2-Ply Spread 1067 (0.97 ps)!",
           font=vfx.F(vfx.FONT_B, 24), fill=vfx.WHITE)
    d.text((px0 + 22, py0 + 82), "dDk: 0.737 -> 0.073 | Skew: 127x Lower | 0% DSE Risk PASS!",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.GREEN)

    vp = (42, 320, W - 42, 1440)
    bw, bh = vp[2] - vp[0], vp[3] - vp[1]
    left_im = vfx.fit_plate(pl["s2_xsec_1080"], bw, bh, zoom=1.02)
    right_im = vfx.fit_plate(pl["s2_xsec_1067"], bw, bh, zoom=1.02)

    u = vfx.clamp(tl / max(dur, 1.0), 0.0, 1.0)
    split_frac = 0.76 - 0.56 * vfx.smoothstep(0.06, 0.70, u) + 0.25 * vfx.smoothstep(0.75, 0.96, u)
    vfx.draw_split_caliper(im, left_im, right_im, vp, split_frac=split_frac)

    if split_frac < 0.56:
        vfx.draw_optical_loupe(
            im, right_im, (int(bw * 0.68), int(bh * 0.56)),
            (vp[0] + 195, vp[1] + 250), radius=118, mag=2.2,
            ring_col=vfx.GREEN, label="2.2x 2x1067 PASS", vp_origin=(vp[0], vp[1]),
        )

    draw_case17_scorecard(
        im, 1456, 0.97, 0.073, 0.0, "1067 (2-ply · 10 deg)",
        "VERIFIED REV B: PASS!", vfx.GREEN,
    )
    return im


def render_shot_6(tl, t):
    """Act 5: 7 Fiber-Weave Design Rules Cheatsheet + CASE-17 Interactive CTA."""
    pl = get_plates()
    bg = vfx.fit_plate(pl["s5_hero"], W, H, zoom=1.04).filter(ImageFilter.GaussianBlur(radius=3))
    im = Image.blend(Image.new("RGB", (W, H), vfx.BG), bg, 0.34)
    d = ImageDraw.Draw(im)

    # Bookmark cheatsheet card
    tx0, ty0, tx1, ty1 = 42, 196, W - 42, 1438
    d.rounded_rectangle((tx0, ty0, tx1, ty1), radius=20, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    vfx.draw_pill(d, tx0 + 24, ty0 + 20, "SAVE & BOOKMARK · 7 FIBER-WEAVE RULES",
                  bg=(22, 18, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 16), pad_x=14, pad_y=6)

    # Column headers
    hy = ty0 + 78
    d.text((tx0 + 28, hy), "PARAMETER", font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    d.text((tx0 + 360, hy), "SAFE TARGET (PASS)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.GREEN)
    d.text((tx0 + 688, hy), "DANGER ZONE", font=vfx.F(vfx.MONO_B, 15), fill=vfx.RED)
    d.line((tx0 + 24, hy + 28, tx1 - 24, hy + 28), fill=(42, 62, 88), width=2)

    rows = [
        ("1. Ban Open Glass",  "Spread 1067 / 1078",     "Coarse 7628 / 1x1080"),
        ("2. 112G PAM4 Glass", "Low-Dk NE-1078 (0.57ps)","Std E-Glass (Dk 6.1)"),
        ("3. Prepreg Plies",   "2-Ply (2x1067 / 2x1078)","1-Ply Window Align"),
        ("4. Route Angle",     "8-12 deg / 2-3 mm Leg",  "0 deg Parallel Warp"),
        ("5. Pair Pitch",      "Avoid 0.5x Yarn Pitch",  "10 vs 21.3 mil Lock"),
        ("6. PCIe Gen5 Limit", "<= 4.0 ps (8.0 ps max)", ">12 ps Eye Collapse"),
        ("7. Sign-Off Audit",  "DSE Risk 0% (CASE-17)",  "CAD 0.0 mil Illusion"),
    ]
    ry = hy + 46
    row_h = 148
    for p_lbl, ok_txt, bad_txt in rows:
        d.rounded_rectangle((tx0 + 22, ry, tx1 - 22, ry + row_h - 14), radius=14,
                            fill=(14, 22, 35), outline=(38, 56, 82), width=1)
        d.text((tx0 + 40, ry + 50), p_lbl, font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        d.text((tx0 + 360, ry + 53), ok_txt, font=vfx.F(vfx.MONO_B, 17), fill=vfx.GREEN)
        d.text((tx0 + 688, ry + 53), bad_txt, font=vfx.F(vfx.MONO_B, 16), fill=vfx.RED)
        ry += row_h

    # Toolkit 3D v10 CTA card
    cx0, cy0, cx1, cy1 = 42, 1456, W - 42, 1756
    d.rounded_rectangle((cx0, cy0, cx1, cy1), radius=20, fill=(8, 18, 30), outline=vfx.CYAN, width=2)
    vfx.draw_pill(d, cx0 + 24, cy0 + 20, "INTERACTIVE LAB · AUDIT YOUR WEAVE & SKEW",
                  bg=(8, 30, 42), fg=vfx.CYAN, outline=vfx.CYAN, font=vfx.F(vfx.MONO_B, 15), pad_x=12, pad_y=5)
    d.text((cx0 + 24, cy0 + 72), "PCB Engineering Toolkit 3D v10.0", font=vfx.F(vfx.FONT_B, 34), fill=vfx.WHITE)
    d.text((cx0 + 24, cy0 + 120), "CASE-17 · Fiber Weave Skew Designer (ext_fiber_weave.js)",
           font=vfx.F(vfx.MONO_B, 18), fill=vfx.CYAN)
    d.text((cx0 + 24, cy0 + 156), "Step Rev A -> ECO #1 -> ECO #2 -> Rev B + live 3D weave!",
           font=vfx.F(vfx.FONT_B, 22), fill=vfx.SLATE)

    px = cx0 + 24
    for txt, col in [("0.97 ps PASS", vfx.GREEN), ("2x1067 + 10 deg", vfx.CYAN), ("?case=17", vfx.GOLD)]:
        px = vfx.draw_pill(d, px, cy0 + 226, txt, bg=(12, 24, 38), fg=col, outline=col,
                           font=vfx.F(vfx.MONO_B, 16), pad_x=14, pad_y=7) + 14
    return im


def _raw_frame(t):
    if t >= OUTRO_START:
        return render_outro_sonar(
            t - OUTRO_START,
            dur=TOTAL_DUR - OUTRO_START,
            lab_subtitle="IPC-4101 · FIBER WEAVE LAB · CASE-17",
        )
    s = SHOTS[-1]
    for sh in SHOTS:
        if sh["t0"] <= t < sh["t1"]:
            s = sh
            break
    tl = t - s["t0"]
    sid = s["id"]
    if sid == 0:
        im = render_shot_0(tl, t)
    elif sid == 1:
        im = render_shot_1(tl, t)
    elif sid == 2:
        im = render_shot_2(tl, t)
    elif sid == 3:
        im = render_shot_3(tl, t)
    elif sid == 4:
        im = render_shot_4(tl, t)
    elif sid == 5:
        im = render_shot_5(tl, t)
    else:
        im = render_shot_6(tl, t)

    draw_top_header(im, s["act_tag"], s["title"], t / OUTRO_START)
    draw_caption_bar(im, t)
    return im


def render_frame_at_t(t):
    t = vfx.clamp(t, 0.0, TOTAL_DUR)
    half = TRANS_DUR * 0.5
    for bnd in (T_ACT1_END, T_ACT2A_END, T_ACT2_END, T_ACT3_END, T_ACT4A_END, T_ACT4_END, OUTRO_START):
        if bnd - half <= t <= bnd + half:
            u = vfx.smoothstep(bnd - half, bnd + half, t)
            return Image.blend(_raw_frame(bnd - 0.01), _raw_frame(bnd + 0.01), u)
    im = _raw_frame(t)
    if t < 0.45:
        im = Image.blend(Image.new("RGB", (W, H), vfx.BG), im, vfx.smoothstep(0.0, 0.45, t))
    return im


# =============================================================================
# 5. AUDIO MASTER (Two-Pass EBU R128 -14 LUFS / TP=-2.6 dBFS Broadcast Safe)
# =============================================================================

def _read_wav_mono(path, target_sr=SR):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        n = wf.getnframes()
        raw = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float64) / 32768.0
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)
    if sr != target_sr:
        t_old = np.linspace(0.0, 1.0, len(raw), endpoint=False)
        t_new = np.linspace(0.0, 1.0, int(round(len(raw) * target_sr / sr)), endpoint=False)
        raw = np.interp(t_new, t_old, raw)
    return raw


def _synth_bed(dur, sr=SR):
    n = int(round(dur * sr))
    t = np.arange(n, dtype=np.float64) / sr
    # Warm dark sub-bass drone + gentle stereo shimmer
    f0 = 55.0
    l = 0.022 * np.sin(2 * np.pi * f0 * t) + 0.011 * np.sin(2 * np.pi * (f0 * 1.5) * t + 0.3) + 0.006 * np.sin(2 * np.pi * (f0 * 2.0) * t)
    r = 0.022 * np.sin(2 * np.pi * f0 * t + 0.15) + 0.011 * np.sin(2 * np.pi * (f0 * 1.502) * t) + 0.006 * np.sin(2 * np.pi * (f0 * 2.003) * t)
    mod = 0.82 + 0.18 * np.sin(2 * np.pi * 0.11 * t)
    # Smooth fade in/out
    fade = np.minimum(1.0, t / 1.5) * np.minimum(1.0, (dur - t) / 2.0)
    return np.stack([l * mod * fade, r * mod * fade], axis=1)


def _synth_sfx(kind, sr=SR):
    if kind == "swoosh":
        n = int(sr * 0.38)
        t = np.arange(n) / sr
        env = np.sin(np.pi * t / 0.38) ** 2
        rng = np.random.default_rng(17)
        noise = rng.standard_normal(n)
        k = np.exp(-np.abs(np.arange(-30, 31)) / 9.0)
        k /= k.sum()
        filt = np.convolve(noise, k, mode="same")
        tone = 0.25 * np.sin(2 * np.pi * (180 + 420 * t) * t)
        return (filt * 0.35 + tone) * env
    elif kind == "alert":
        n = int(sr * 0.22)
        t = np.arange(n) / sr
        env = np.exp(-t * 14.0)
        return (0.6 * np.sin(2 * np.pi * 880 * t) + 0.4 * np.sin(2 * np.pi * 660 * t)) * env
    elif kind == "tick":
        n = int(sr * 0.07)
        t = np.arange(n) / sr
        return np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 48.0)
    else:  # pass chime
        n = int(sr * 0.48)
        t = np.arange(n) / sr
        env = np.exp(-t * 6.5) * np.minimum(1.0, t / 0.01)
        return (0.45 * np.sin(2 * np.pi * 523.25 * t) + 0.35 * np.sin(2 * np.pi * 659.25 * t) + 0.30 * np.sin(2 * np.pi * 783.99 * t)) * env


def build_audio_master():
    os.makedirs(BUILD_DIR, exist_ok=True)
    n_tot = int(round(TOTAL_DUR * SR))
    mix = _synth_bed(TOTAL_DUR, sr=SR)

    vo = np.zeros(n_tot, dtype=np.float64)
    for t0, fn in VO_SCHEDULE:
        s = _read_wav_mono(os.path.join(AUDIO_DIR, fn), target_sr=SR)
        i0 = int(round(t0 * SR))
        i1 = min(n_tot, i0 + len(s))
        if i1 > i0:
            vo[i0:i1] += s[: i1 - i0]

    # Sidechain duck bed under VO
    win = int(SR * 0.12)
    env = np.sqrt(np.convolve(vo ** 2, np.ones(win) / win, mode="same"))
    duck = 1.0 - 0.60 * np.clip(env / 0.035, 0.0, 1.0)
    mix[:, 0] = mix[:, 0] * duck + vo * 0.96
    mix[:, 1] = mix[:, 1] * duck + vo * 0.96

    def _add(t_sec, kind, gain):
        arr = _synth_sfx(kind, sr=SR) * gain
        i0 = int(round(t_sec * SR))
        i1 = min(n_tot, i0 + len(arr))
        if i1 > i0:
            mix[i0:i1, 0] += arr[: i1 - i0]
            mix[i0:i1, 1] += arr[: i1 - i0]

    for bnd in (T_ACT1_END, T_ACT2A_END, T_ACT2_END, T_ACT3_END, T_ACT4A_END, T_ACT4_END, OUTRO_START):
        _add(bnd - 0.18, "swoosh", 0.22)
    for ta in (16.0, 67.0, 113.0, T_TRAP_2, T_TRAP_3):
        _add(ta, "alert", 0.16)
    for tt in (T_ECO_1, T_ECO_2, T_REV_B):
        _add(tt, "tick", 0.24)
    for tp in (T_ECO_2 + 0.15, T_REV_B + 0.15, T_ACT4A_END + 0.20):
        _add(tp, "pass", 0.22)

    pk = np.max(np.abs(mix))
    if pk > 0.92:
        mix *= 0.92 / pk

    raw_wav = os.path.join(BUILD_DIR, "mix_raw.wav")
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Two-pass loudnorm (TP=-2.6 dBFS for generous post-AAC headroom)
    r1 = subprocess.run(
        [FFMPEG, "-y", "-i", raw_wav, "-af", "loudnorm=I=-14.0:TP=-2.6:LRA=7.0:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    js = r1.stderr[r1.stderr.rfind("{") : r1.stderr.rfind("}") + 1]
    st = json.loads(js)
    norm_wav = os.path.join(BUILD_DIR, "mix_master.wav")
    af2 = (
        f"loudnorm=I=-14.0:TP=-2.6:LRA=7.0:"
        f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
        f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']}:linear=true"
    )
    subprocess.run([FFMPEG, "-y", "-i", raw_wav, "-af", af2, "-ar", str(SR), norm_wav],
                   check=True, capture_output=True)
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {norm_wav} (2-pass loudnorm TP=-2.6)")
    return norm_wav


# =============================================================================
# 6. PREVIEW & MULTIPROCESSING RENDER
# =============================================================================

def render_preview():
    times = [
        4.0, 21.0,             # Act 1: CAD 0.000 mil vs Backlit X-Ray 1080 reveal
        42.0, 72.0,            # Act 2A: 500x 2x1067 -> 1080 morph + Scd21
        92.0,                  # Act 2B: 200x 1080 half-pitch resonance
        120.0, 140.0, 155.0,   # Act 3: 3 weave traps (7628, half-pitch, 1-ply)
        178.0, 204.0, 222.0,   # Act 4A: ECO #1, ECO #2, Rev B (with green eye!)
        235.0, 242.0,          # Act 4B: 500x pixel-locked split caliper
        260.0, 282.0,          # Act 5: 7 rules + CASE-17 CTA
        293.5,                 # Outro: Golden Anamorphic Sonar
    ]
    tw, th = 540, 960
    sheets = [Image.new("RGB", (tw * 4, th * 2), (6, 10, 16)) for _ in range(2)]
    for idx, ts in enumerate(times):
        fr = render_frame_at_t(ts).resize((tw, th), Image.LANCZOS)
        s_idx = idx // 8
        loc = idx % 8
        sheets[s_idx].paste(fr, ((loc % 4) * tw, (loc // 4) * th))
    sheets[0].save(os.path.join(ROOT, "preview_sheet_v2_1.jpg"), quality=88)
    sheets[1].save(os.path.join(ROOT, "preview_sheet_v2_2.jpg"), quality=88)
    print(f"[PREVIEW] Saved preview_sheet_v2_1.jpg & preview_sheet_v2_2.jpg ({len(times)} frames)")


def _worker_frame(i):
    return render_frame_at_t(i / FPS).tobytes()


def render_video(workers=2):
    norm_wav = build_audio_master()
    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", norm_wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart",
        "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    t0 = time.time()
    print(f"[RENDER] Starting {N_FRAMES} frames ({TOTAL_DUR:.2f}s) with {workers} worker(s)...")
    with mp.Pool(processes=workers) as pool:
        for idx, raw in enumerate(pool.imap(_worker_frame, range(N_FRAMES), chunksize=16), start=1):
            proc.stdin.write(raw)
            if idx == 1 or idx % 600 == 0 or idx == N_FRAMES:
                el = max(0.001, time.time() - t0)
                fps_now = idx / el
                eta = (N_FRAMES - idx) / max(fps_now, 0.1)
                print(
                    f"[RENDER] {idx:5d}/{N_FRAMES} ({100*idx/N_FRAMES:5.1f}%) · "
                    f"{fps_now:5.1f} fps · ETA {eta:5.0f}s",
                    flush=True,
                )
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] Rendered {OUT_MP4} ({sz_mb:.2f} MiB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    if args.preview:
        render_preview()
    elif args.render:
        render_video(workers=args.workers)
    else:
        ap.print_help()
