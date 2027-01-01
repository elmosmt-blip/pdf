"""
SMTInsider — Reel #26: 2D EM Field Solver — LPI Mask Drop & Trapezoidal Etch
============================================================================
Cinema-Interactive v6.0 ("Real-Lab Cinema") — 100% Photorealistic Lab Plates +
Live 2D Laplace |E(x,y)| Solver Map + Live TDR Z(t) Oscilloscope (ZERO 2D Cartoons).

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_field_solver_2d/build_reel_field_solver_2d.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_field_solver_2d/build_reel_field_solver_2d.py --render
"""

import math
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
import field2d_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
FFMPEG = "/tmp/c2v-bin/ffmpeg"
AUDIO_DIR = os.path.join(BASE_DIR, "audio_v2")
BUILD_DIR = os.path.join(BASE_DIR, "build_v2")
OUT_MP4 = os.path.join(BASE_DIR, "SMTInsider_2D_EM_Field_Solver_Impedance_v2_9x16.mp4")

# =============================================================================
# LOCKED TIMELINE (Synced 1:1 to voice-00 audio_v2/ WAV durations)
# =============================================================================
TOTAL_DUR = 244.00
OUTRO_START = 238.10
N_FRAMES = int(round(TOTAL_DUR * FPS))
TRANS_DUR = 0.84

SHOTS = [
    dict(id=0, t0=0.00,   t1=28.90,  act_tag="ACT 1 · TDR FAIL",    title="100 OHM IN CAD — 74 OHM IN FAB?!"),
    dict(id=1, t0=28.90,  t1=71.50,  act_tag="ACT 2 · 2D LAPLACE",  title="LPI MASK FLOODS THE GAP"),
    dict(id=2, t0=71.50,  t1=99.90,  act_tag="ACT 2 · 500x ETCH",   title="TRAPEZOIDAL ETCH & TDR"),
    dict(id=3, t0=99.90,  t1=143.80, act_tag="ACT 3 · 3 TRAPS",     title="3 SILENT IMPEDANCE TRAPS"),
    dict(id=4, t0=143.80, t1=196.80, act_tag="ACT 4 · 3 ECOs",      title="2D LAPLACE RETUNE -> 100 OHM"),
    dict(id=5, t0=196.80, t1=210.10, act_tag="ACT 4 · PROOF",       title="REAL COUPON SPLIT-CALIPER"),
    dict(id=6, t0=210.10, t1=238.10, act_tag="ACT 5 · CHEATSHEET",  title="2D FIELD SOLVER RULES"),
]

VO_SCHEDULE = [
    (0.40,   "vo_01_hook.wav"),
    (29.50,  "vo_02_physics.wav"),
    (100.50, "vo_03_traps.wav"),
    (144.40, "vo_04_fix.wav"),
    (210.70, "vo_05_rule.wav"),
]

CAPTIONS = [
    (0.40,   8.80,  "1D formula promises 51.6 Ohm (~100 Ohm diff, 0 DRC)..."),
    (9.00,   19.20, "Yet TDR coupon crashes to 74.2 Ohm (-26% FAIL!)"),
    (19.40,  28.00, "15% edge reflection! Why 1D fails vs 2D Laplace:"),
    (29.50,  43.00, "1D assumes bare rectangular copper in open air..."),
    (43.20,  57.50, "400x: 2.2 mil LPI (Er 4.2) floods the 4.5 mil valley!"),
    (57.80,  71.20, "C jumps +46% (170 pF/m) -> Zdiff plunges -15.3 Ohm!"),
    (71.50,  86.50, "500x: Acid etch carves 65-75 deg trapezoid (not 90)!"),
    (86.80,  99.00, "Only 2D div(eps grad V) = 0 matches real TDR scope!"),
    (100.5,  118.4, "TRAP #1 (400x): Thick LPI in gap adds +53 pF/m!"),
    (118.7,  130.6, "TRAP #2 (500x): 2 oz walls + trapezoid shift coupling!"),
    (130.9,  143.0, "TRAP #3 (TDR): 74.2 Ohm -> -14.8% step (RL 16.6 dB)!"),
    (144.4,  168.4, "ECO #1: 0.8 mil Low-Dk 3.3 LPI -> 82.2 Ohm (still FAIL!)"),
    (168.8,  185.6, "ECO #2: 72 deg + 6.5 mil gap -> 85.5 Ohm (still -14.5%!)"),
    (186.0,  196.6, "REV B: 1 oz + W=7.0 / S=6.5 -> 100.0 Ohm (RL 60 dB!)"),
    (196.9,  209.2, "74.2 -> 100.0 Ohm (-0.04%!) · 0.02% reflection PASS!"),
    (210.7,  224.0, "Model LPI + 70-75 deg trapezoid + 1 oz outer Cu in 2D!"),
    (224.3,  237.3, "Run the live 2D Laplace solver in Toolkit 3D — CASE-26!"),
]

SFX_EVENTS = [
    (9.00,   "vna_ping",  0.65),
    (28.90,  "whoosh",    0.55),
    (43.40,  "ui_click",  0.60),
    (71.50,  "whoosh",    0.55),
    (85.00,  "ui_click",  0.55),
    (99.90,  "turret",    0.65),
    (118.5,  "turret",    0.60),
    (130.8,  "turret",    0.60),
    (143.8,  "whoosh",    0.60),
    (168.5,  "vna_ping",  0.65),
    (185.8,  "vna_ping",  0.70),
    (196.8,  "whoosh",    0.60),
    (210.1,  "whoosh",    0.55),
    (238.1,  "sonar",     0.85),
]


# =============================================================================
# HUD CHROME & 2D LAPLACE LIVE SCORECARD
# =============================================================================
def draw_top_header(im: Image.Image, act_tag: str, title: str, progress: float):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 168), fill=(7, 11, 18))
    d.line((0, 168, W, 168), fill=(38, 56, 82), width=2)
    d.text((44, 24), "SMTINSIDER · REEL #26 (REAL-LAB)", font=vfx.F(vfx.MONO_B, 17), fill=vfx.GOLD)
    tb = d.textbbox((0, 0), act_tag, font=vfx.F(vfx.MONO_B, 16))
    tw = tb[2] - tb[0]
    vfx.draw_pill_vfx(d, W - 44 - tw - 24, 18, act_tag, bg=(18, 28, 44), fg=vfx.CYAN, outline=vfx.CYAN,
                      font=vfx.F(vfx.MONO_B, 15), pad_x=12, pad_y=5)
    # Auto-size headline so long titles never touch edge
    f_sz = 38 if len(title) > 28 else 42
    d.text((44, 64), title, font=vfx.F(vfx.FONT_B, f_sz), fill=vfx.WHITE)
    bx0, bx1, by = 44, W - 44, 134
    d.rounded_rectangle((bx0, by, bx1, by + 10), radius=5, fill=(22, 32, 48))
    pw = int((bx1 - bx0) * vfx.clamp(progress, 0.0, 1.0))
    if pw > 8:
        d.rounded_rectangle((bx0, by, bx0 + pw, by + 10), radius=5, fill=vfx.CYAN)


def draw_caption_bar(im: Image.Image, t: float):
    txt = None
    for t0, t1, c in CAPTIONS:
        if t0 <= t <= t1:
            txt = c
            break
    if not txt:
        return
    d = ImageDraw.Draw(im)
    ft = vfx.F(vfx.FONT_B, 28)
    bb = d.textbbox((0, 0), txt, font=ft)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px0, py0, px1, py1 = 42, H - 144, W - 42, H - 48
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(7, 11, 18), outline=(58, 86, 122), width=2)
    d.text(((W - tw) // 2, py0 + (py1 - py0 - th) // 2 - 2), txt, font=ft, fill=vfx.WHITE)


def draw_field2d_scorecard(im: Image.Image, y0: int, st: dict, status_label: str, status_col):
    d = ImageDraw.Draw(im)
    x0, x1, y1 = 42, W - 42, y0 + 298
    d.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=(9, 15, 25), outline=(48, 72, 102), width=2)
    d.text((x0 + 22, y0 + 18), "2D LAPLACE PDE SOLVER AUDIT (CASE-26 · ext_field_solver_2d.js)",
           font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    sb = d.textbbox((0, 0), status_label, font=vfx.F(vfx.MONO_B, 15))
    sw = sb[2] - sb[0]
    vfx.draw_pill_vfx(d, x1 - 22 - sw - 22, y0 + 12, status_label,
                      bg=(8, 38, 24) if status_col == vfx.GREEN else (52, 10, 16),
                      fg=status_col, outline=status_col, font=vfx.F(vfx.MONO_B, 15), pad_x=11, pad_y=4)

    # Metric 1: Differential Impedance Z_diff (Target 100.0 Ohm +/-10%)
    z_col = vfx.GREEN if st["passed"] else (vfx.AMBER if st["z_diff"] >= 82.0 else vfx.RED)
    my = y0 + 66
    d.text((x0 + 22, my), "2D SOLVED Z_diff (TARGET 100.0 Ohm +/-10%)", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v1 = f"{st['z_diff']:.2f} Ohm ({st['err_pct']:+.1f}%)"
    vb1 = d.textbbox((0, 0), v1, font=vfx.F(vfx.MONO_B, 17))
    d.text((x1 - 22 - (vb1[2] - vb1[0]), my - 2), v1, font=vfx.F(vfx.MONO_B, 17), fill=z_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp((st["z_diff"] - 60.0) / 55.0, 0.05, 1.0)), my + 40),
                        radius=6, fill=z_col)
    lx = x0 + 22 + int((x1 - x0 - 44) * ((100.0 - 60.0) / 55.0))
    d.line((lx, my + 22, lx, my + 44), fill=vfx.GOLD, width=3)

    # Metric 2: Effective Permittivity & Odd-Mode Capacitance
    c_col = vfx.GREEN if st["c_pfm"] <= 122.0 else (vfx.AMBER if st["c_pfm"] <= 145.0 else vfx.RED)
    my = y0 + 140
    d.text((x0 + 22, my), "EFFECTIVE Er_eff · CAPACITANCE C · kC COUPLING", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v2 = f"Er {st['er_eff']:.2f} | {st['c_pfm']:.1f} pF/m | kC {st['kc']:.3f}"
    vb2 = d.textbbox((0, 0), v2, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb2[2] - vb2[0]), my - 2), v2, font=vfx.F(vfx.MONO_B, 16), fill=c_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(st["c_pfm"] / 185.0, 0.05, 1.0)), my + 40),
                        radius=6, fill=c_col)

    # Metric 3: Return Loss & Reflection Coefficient Gamma
    r_col = vfx.GREEN if st["rl_db"] >= 30.0 else (vfx.AMBER if st["rl_db"] >= 20.0 else vfx.RED)
    my = y0 + 214
    d.text((x0 + 22, my), "RETURN LOSS (RL) · REFLECTION |Gamma| · W_top", font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE)
    v3 = f"RL {st['rl_db']:.1f} dB | {st['gamma_pct']:+.2f}% | Wtop {st['w_top']:.2f}m"
    vb3 = d.textbbox((0, 0), v3, font=vfx.F(vfx.MONO_B, 16))
    d.text((x1 - 22 - (vb3[2] - vb3[0]), my - 2), v3, font=vfx.F(vfx.MONO_B, 16), fill=r_col)
    d.rounded_rectangle((x0 + 22, my + 26, x1 - 22, my + 40), radius=6, fill=(22, 32, 48))
    d.rounded_rectangle((x0 + 22, my + 26, x0 + 22 + int((x1 - x0 - 44) * vfx.clamp(st["rl_db"] / 60.0, 0.08, 1.0)), my + 40),
                        radius=6, fill=r_col)


def draw_slider_row(d, x0, y, x1, label, val_text, frac, col):
    d.text((x0, y), label, font=vfx.F(vfx.MONO_B, 16), fill=vfx.WHITE)
    vb = d.textbbox((0, 0), val_text, font=vfx.F(vfx.MONO_B, 17))
    d.text((x1 - (vb[2] - vb[0]), y - 1), val_text, font=vfx.F(vfx.MONO_B, 17), fill=col)
    ty = y + 28
    d.rounded_rectangle((x0, ty, x1, ty + 10), radius=5, fill=(24, 34, 52))
    kx = x0 + int((x1 - x0) * vfx.clamp(frac, 0.0, 1.0))
    d.rounded_rectangle((x0, ty, max(x0 + 8, kx), ty + 10), radius=5, fill=col)
    d.ellipse((kx - 11, ty - 6, kx + 11, ty + 16), fill=vfx.WHITE, outline=col, width=3)
    return kx, ty + 5


# =============================================================================
# SHOT RENDERERS (0..6 + GOLDEN ANAMORPHIC SONAR OUTRO)
# =============================================================================
def render_shot_0(tl: float, t: float) -> Image.Image:
    base = vfx.load_plate("em_s1_bad_coupon_macro.png")
    tdr_u = vfx.smoothstep(9.00, 9.80, tl)
    im = vfx.render_act1_coupon_overlay(base, tdr_u, t)
    d = ImageDraw.Draw(im)

    px0, py0, px1, py1 = 42, 186, W - 42, 332
    d.rounded_rectangle((px0, py0, px1, py1), radius=16, fill=(9, 14, 24), outline=(56, 82, 114), width=2)
    d.text((px0 + 22, py0 + 16), "1D HANDBOOK FORMULA VS LIVE TDR COUPON + 2D LAPLACE:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.SLATE)
    bw = (px1 - px0 - 60) // 2
    b1 = (px0 + 22, py0 + 54, px0 + 22 + bw, py0 + 116)
    b2 = (px0 + 38 + bw, py0 + 54, px1 - 22, py0 + 116)
    d.rounded_rectangle(b1, radius=10, fill=(20, 198, 128) if tdr_u < 0.5 else (16, 26, 40),
                        outline=vfx.GREEN if tdr_u < 0.5 else (52, 72, 98), width=2)
    d.rounded_rectangle(b2, radius=10, fill=(228, 54, 76) if tdr_u >= 0.5 else (16, 26, 40),
                        outline=vfx.RED if tdr_u >= 0.5 else (52, 72, 98), width=2)
    t1, t2 = "1D CAD: 51.6R (0 DRC!)", "PROBE TDR + 2D SOLVER!"
    d.text(((b1[0] + b1[2] - d.textbbox((0, 0), t1, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b1[1] + 20),
           t1, font=vfx.F(vfx.MONO_B, 18), fill=(6, 14, 20) if tdr_u < 0.5 else vfx.SLATE)
    d.text(((b2[0] + b2[2] - d.textbbox((0, 0), t2, font=vfx.F(vfx.MONO_B, 18))[2]) // 2, b2[1] + 20),
           t2, font=vfx.F(vfx.MONO_B, 18), fill=vfx.WHITE if tdr_u >= 0.5 else vfx.SLATE)

    if 7.8 <= tl <= 9.8:
        cu = vfx.smoothstep(7.8, 8.95, tl)
        vfx.draw_cursor(d, vfx.lerp(b1[0] + bw * 0.5, b2[0] + bw * 0.5, cu), b1[1] + 34, clicking=(8.9 <= tl <= 9.3))

    if tdr_u < 0.5:
        st = vfx.blend_state("revb", "revb", 1.0)
        draw_field2d_scorecard(im, 1404, st, "1D CAD: 100 OHM OK", vfx.GREEN)
    else:
        st = vfx.blend_state("reva", "reva", 1.0)
        draw_field2d_scorecard(im, 1404, st, "TDR FAIL: 74.2 OHM!", vfx.RED)
    return im


def render_shot_1(tl: float, t: float) -> Image.Image:
    """Act 2A: Real-Lab Bench Split — 400x LPI Mask Flood + Live 2D Laplace |E(x,y)| Map."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    mask_u = vfx.smoothstep(14.0, 26.0, tl)
    m_mil = vfx.lerp(0.0, 2.2, mask_u)

    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 202), "400x OPTICAL X-SEC + LIVE 2D LAPLACE |E(x,y)| BENCH SPLIT:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.CYAN)
    col = vfx.RED if mask_u > 0.5 else vfx.CYAN
    kx, ky = draw_slider_row(d, 64, 240, W - 64, "LPI SOLDER MASK OVERCOAT (mil · Er 4.2)",
                             f"{m_mil:.2f} mil ({'FLOODED GAP!' if mask_u > 0.5 else 'BARE AIR GAP'})",
                             m_mil / 2.4, col)
    if 13.0 <= tl <= 26.8:
        vfx.draw_cursor(d, kx, ky + 6, clicking=(14.0 <= tl <= 26.0))

    vw, vh = W - 84, 1054
    bench = vfx.render_act2a_mask_laplace_bench(vw, vh, mask_u=mask_u, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=col, width=3)

    st = vfx.blend_state("bare", "reva", mask_u)
    draw_field2d_scorecard(im, 1404, st, "MASK DROP: -15.3 OHM!" if mask_u > 0.5 else "BARE AIR: 89.6 OHM", col)
    return im


def render_shot_2(tl: float, t: float) -> Image.Image:
    """Act 2B: Real-Lab Bench Split — 500x Trapezoidal Etch + Live TDR Z(t) Scope."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    tune_u = vfx.smoothstep(13.2, 21.0, tl)
    d.rounded_rectangle((42, 186, W - 42, 316), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 202), "500x TRAPEZOIDAL ETCH X-SEC + LIVE 40 GHz TDR SCOPE:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.VIOLET)
    bw = (W - 148) // 2
    b1 = (64, 236, 64 + bw, 296)
    b2 = (84 + bw, 236, W - 64, 296)
    d.rounded_rectangle(b1, radius=10, fill=(228, 54, 76) if tune_u < 0.5 else (16, 26, 40),
                        outline=vfx.RED if tune_u < 0.5 else (52, 72, 98), width=2)
    d.rounded_rectangle(b2, radius=10, fill=(20, 198, 128) if tune_u >= 0.5 else (16, 26, 40),
                        outline=vfx.GREEN if tune_u >= 0.5 else (52, 72, 98), width=2)
    s1, s2 = "REV A: 2oz + 2.2m LPI (74R)", "2D RETUNED: 75 deg 1oz (100R)"
    d.text(((b1[0] + b1[2] - d.textbbox((0, 0), s1, font=vfx.F(vfx.MONO_B, 15))[2]) // 2, b1[1] + 20),
           s1, font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE if tune_u < 0.5 else vfx.SLATE)
    d.text(((b2[0] + b2[2] - d.textbbox((0, 0), s2, font=vfx.F(vfx.MONO_B, 15))[2]) // 2, b2[1] + 20),
           s2, font=vfx.F(vfx.MONO_B, 15), fill=(6, 14, 20) if tune_u >= 0.5 else vfx.SLATE)
    if 12.2 <= tl <= 14.4:
        cu = vfx.smoothstep(12.2, 13.2, tl)
        vfx.draw_cursor(d, vfx.lerp(b1[0] + bw * 0.5, b2[0] + bw * 0.5, cu), b1[1] + 30, clicking=(13.1 <= tl <= 13.6))

    vw, vh = W - 84, 1054
    bench = vfx.render_act2b_trapezoid_tdr_bench(vw, vh, tune_u=tune_u, t=t)
    im.paste(bench, (42, 330))
    d = ImageDraw.Draw(im)
    col = vfx.GREEN if tune_u >= 0.5 else vfx.RED
    d.rounded_rectangle((42, 330, W - 42, 330 + vh), radius=14, outline=col, width=3)

    st = vfx.blend_state("reva", "revb", tune_u)
    draw_field2d_scorecard(im, 1404, st, "2D SOLVED: 100.0R PASS!" if tune_u >= 0.5 else "TDR STEP: -14.8% FAIL!", col)
    return im


def render_shot_3(tl: float, t: float) -> Image.Image:
    """Act 3: 3-Specimen Real SI Lab Forensic Turret (400x -> 500x -> TDR Probe)."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    if tl < 18.5:
        trap_idx, loc_u = 0, vfx.clamp(tl / 18.5, 0.0, 1.0)
    elif tl < 30.8:
        trap_idx, loc_u = 1, vfx.clamp((tl - 18.5) / 12.3, 0.0, 1.0)
    else:
        trap_idx, loc_u = 2, vfx.clamp((tl - 30.8) / 13.1, 0.0, 1.0)

    d.rounded_rectangle((42, 186, W - 42, 304), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "IMPEDANCE LAB FORENSIC TURRET (400x -> 500x -> TDR PROBE):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.SLATE)
    tabs = ["[1] 400x LPI GAP", "[2] 500x ETCH WALL", "[3] TDR COUPON"]
    tw = (W - 148) // 3
    for i, lbl in enumerate(tabs):
        bx = 64 + i * (tw + 10)
        act = (i == trap_idx)
        d.rounded_rectangle((bx, 232, bx + tw, 288), radius=10,
                            fill=(228, 54, 76) if act else (16, 26, 40),
                            outline=vfx.RED if act else (52, 72, 98), width=2)
        bb = d.textbbox((0, 0), lbl, font=vfx.F(vfx.MONO_B, 15))
        d.text((bx + (tw - (bb[2] - bb[0])) // 2, 250), lbl,
               font=vfx.F(vfx.MONO_B, 15), fill=vfx.WHITE if act else vfx.SLATE)

    vw, vh = W - 84, 962
    spec = vfx.render_act3_forensic_specimen(vw, vh, trap_idx, loc_u, t)
    im.paste(spec, (42, 322))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 322, W - 42, 322 + vh), radius=14, outline=vfx.RED, width=3)

    cards = [
        ("TRAP #1 · 400x THICK LPI SOLDER MASK IN VALLEY",
         "2.2 mil epoxy (Er 4.2) replaces air in peak odd-mode E-field!",
         "HIDDEN CAPACITANCE", "+53.3 pF/m (+46% OVER BARE AIR GAP)",
         "FIELD SYMPTOM",      "-15.3 OHM COLLAPSE ON EVERY COUPON"),
        ("TRAP #2 · 500x HEAVY 2 oz PLATING & ACID ETCH",
         "Tall 2.1 mil sidewalls couple hard while acid tapers W_top!",
         "ODD-MODE COUPLING",  "kC = 0.197 · W_top SHRINKS TO 6.6 mil",
         "FIELD SYMPTOM",      "1D RECTANGLE FORMULAS OFF BY 10-15 OHM"),
        ("TRAP #3 · LIVE TDR IMPEDANCE COUPON FAILURE",
         "74.2 Ohm line into 100 Ohm load rings right inside the eye!",
         "TDR REFLECTION",     "Gamma = -14.8% (RETURN LOSS 16.6 dB)",
         "FIELD SYMPTOM",      "IPC-6012F +/-10% FAB REJECTION & RINGING"),
    ]
    ct, sub, k1, v1, k2, v2 = cards[trap_idx]
    cy0, cy1 = 1304, 1742
    d.rounded_rectangle((42, cy0, W - 42, cy1), radius=18, fill=(10, 16, 26), outline=(140, 44, 58), width=2)
    d.text((68, cy0 + 22), ct, font=vfx.F(vfx.MONO_B, 19), fill=vfx.RED)
    d.text((68, cy0 + 58), sub, font=vfx.F(vfx.FONT_B, 23), fill=vfx.WHITE)
    for row_i, (kk, vv, vc) in enumerate([
        ("IPC-6012F SPEC", "100.0 Ohm +/-10% (90-110R) · RL >= 20 dB", vfx.GREEN),
        (k1, v1, vfx.RED),
        (k2, v2, vfx.AMBER),
    ]):
        ry = cy0 + 114 + row_i * 98
        d.rounded_rectangle((68, ry, W - 68, ry + 78), radius=10, fill=(15, 24, 38), outline=(44, 62, 88), width=1)
        d.text((88, ry + 26), kk, font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
        vb = d.textbbox((0, 0), vv, font=vfx.F(vfx.MONO_B, 16))
        d.text((W - 88 - (vb[2] - vb[0]), ry + 26), vv, font=vfx.F(vfx.MONO_B, 16), fill=vc)
    return im


def render_shot_4(tl: float, t: float) -> Image.Image:
    """Act 4A: 3-Step Verified 2D Laplace ECO Workstation synced 1:1 to CASE-26."""
    im = Image.new("RGB", (W, H), vfx.DARKBG)
    d = ImageDraw.Draw(im)

    if tl < 24.4:
        step_idx, u = 0, vfx.smoothstep(2.0, 10.5, tl)
        st = vfx.blend_state("reva", "eco1", u)
        st_lbl, st_col = "ECO #1: 82.2R (-17.8% FAIL)", vfx.AMBER
        expl = "ECO #1: Thin 0.8 mil Low-Dk 3.3 LPI recovers +8.0 Ohm -> still -17.8% FAIL!"
    elif tl < 41.5:
        step_idx, u = 1, vfx.smoothstep(25.2, 33.0, tl)
        st = vfx.blend_state("eco1", "eco2", u)
        st_lbl, st_col = "ECO #2: 85.5R (-14.5% FAIL)", vfx.AMBER
        expl = "ECO #2: 72 deg trapezoid + 6.5 mil gap halves kC -> still 85.5 Ohm FAIL!"
    else:
        step_idx, u = 2, vfx.smoothstep(42.2, 48.0, tl)
        st = vfx.blend_state("eco2", "revb", u)
        st_lbl, st_col = "REV B: 100.0R BULLSEYE!", vfx.GREEN
        expl = "REV B: 1 oz Cu (1.4 mil) + W=7.0 / S=6.5 mil -> 99.96 Ohm (RL 60 dB PASS!)"

    d.rounded_rectangle((42, 186, W - 42, 368), radius=16, fill=(10, 16, 26), outline=(52, 74, 106), width=2)
    d.text((64, 200), "3-STEP 2D LAPLACE ECO WORKSTATION (SYNCED TO TOOLKIT CASE-26):",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.CYAN)
    eco_tabs = ["[1] 0.8 mil LPI", "[2] 72 deg + 6.5m", "[3] 1oz + W=7.0m"]
    tw = (W - 148) // 3
    for i, lbl in enumerate(eco_tabs):
        bx = 64 + i * (tw + 10)
        act = (i == step_idx)
        c_fill = (20, 198, 128) if (act and i == 2) else ((240, 152, 34) if act else (16, 26, 40))
        d.rounded_rectangle((bx, 230, bx + tw, 286), radius=10, fill=c_fill,
                            outline=st_col if act else (52, 72, 98), width=2)
        bb = d.textbbox((0, 0), lbl, font=vfx.F(vfx.MONO_B, 15))
        d.text((bx + (tw - (bb[2] - bb[0])) // 2, 248), lbl,
               font=vfx.F(vfx.MONO_B, 15), fill=(6, 14, 20) if act else vfx.SLATE)
    d.text((64, 304), expl, font=vfx.F(vfx.FONT_B, 19), fill=vfx.WHITE)
    d.text((64, 336), f"LIVE 2D PDE: Zdiff {st['z_diff']:.2f} Ohm ({st['err_pct']:+.1f}%) | Er {st['er_eff']:.2f} | RL {st['rl_db']:.1f} dB",
           font=vfx.F(vfx.MONO_B, 14), fill=vfx.GOLD)

    vw, vh = W - 84, 1002
    stage_im = vfx.render_act4a_eco_stage(vw, vh, step_idx, u, t)
    im.paste(stage_im, (42, 384))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 384, W - 42, 384 + vh), radius=14, outline=st_col, width=3)

    draw_field2d_scorecard(im, 1404, st, st_lbl, st_col)
    return im


def render_shot_5(tl: float, t: float) -> Image.Image:
    bad_im  = vfx.load_plate("em_s1_bad_coupon_macro.png")
    good_im = vfx.load_plate("em_s4_fixed_coupon_macro.png")
    sp = 0.50 + 0.36 * math.cos(tl * 0.54)
    im = vfx.render_split_caliper_coupon(bad_im, good_im, sp)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((42, 186, W - 42, 326), radius=16, fill=(9, 15, 25), outline=vfx.GREEN, width=2)
    d.text((66, 202), "PIXEL-LOCKED REAL TDR IMPEDANCE COUPON PROOF:", font=vfx.F(vfx.MONO_B, 15), fill=vfx.GREEN)
    d.text((66, 232), "7.0 mil Trace + 6.5 mil Gap + 0.8 mil Low-Dk LPI!", font=vfx.F(vfx.FONT_B, 25), fill=vfx.WHITE)
    d.text((66, 276), "Z_diff: 74.2 -> 100.0 Ohm (-0.04%!)  |  RL: 16.6 -> 60.0 dB!",
           font=vfx.F(vfx.MONO_B, 16), fill=vfx.CYAN)

    st = vfx.blend_state("revb", "revb", 1.0)
    draw_field2d_scorecard(im, 1404, st, "VERIFIED REV B: 100R!", vfx.GREEN)
    return im


def render_shot_6(tl: float, t: float) -> Image.Image:
    bg = vfx.load_plate("em_s5_hero_em_pcb.png")
    arr = np.asarray(bg, dtype=np.float32) * 0.36
    im = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((42, 186, W - 42, 1344), radius=20, fill=(9, 15, 25), outline=vfx.GOLD, width=2)
    vfx.draw_pill_vfx(d, 64, 210, "SAVE & BOOKMARK · 2D EM FIELD SOLVER CHEATSHEET",
                      bg=(34, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 16))
    d.text((68, 294), "PARAMETER", font=vfx.F(vfx.MONO_B, 16), fill=vfx.SLATE)
    d.text((406, 294), "SAFE TARGET (PASS)", font=vfx.F(vfx.MONO_B, 16), fill=vfx.GREEN)
    d.text((730, 294), "DANGER ZONE", font=vfx.F(vfx.MONO_B, 16), fill=vfx.RED)
    d.line((64, 326, W - 64, 326), fill=(52, 72, 98), width=2)

    rows = [
        ("1. Impedance Solver", "2D Laplace PDE",      "1D Bare Handbook"),
        ("2. LPI Mask Thick",   "0.6-0.9 mil Uniform", ">=2.0 mil Flooded"),
        ("3. LPI Mask Dk",      "Low-Dk 3.1-3.4",      "High-Dk >=4.0"),
        ("4. Etch Angle",       "Model 70-75 deg",     "Assume 90 deg Rect"),
        ("5. Outer Copper",     "<=1 oz (1.4 mil)",    ">=2 oz Tight Pairs"),
        ("6. Diff Gap S",       ">=1.0x H1 (Low kC)",  "Tight Mask Valley"),
        ("7. TDR Tolerance",    "100R +/-5-10% PASS",  ">12% Reflection"),
    ]
    for i, (prm, safe, bad) in enumerate(rows):
        vis = vfx.smoothstep(i * 0.45, i * 0.45 + 0.55, tl)
        if vis <= 0.02:
            continue
        ry = 344 + i * 116
        d.rounded_rectangle((64, ry, W - 64, ry + 96), radius=12, fill=(13, 21, 34), outline=(42, 60, 86), width=1)
        d.text((84, ry + 32), prm, font=vfx.F(vfx.FONT_B, 22), fill=vfx.WHITE)
        d.text((406, ry + 34), safe, font=vfx.F(vfx.MONO_B, 17), fill=vfx.GREEN)
        d.text((730, ry + 34), bad, font=vfx.F(vfx.MONO_B, 17), fill=vfx.RED)

    cta_y = 1384
    d.rounded_rectangle((42, cta_y, W - 42, 1732), radius=20, fill=(11, 20, 34), outline=vfx.CYAN, width=3)
    vfx.draw_pill_vfx(d, 68, cta_y + 24, "INTERACTIVE LAB · SOLVE YOUR EXACT 2D CROSS-SECTION",
                      bg=(8, 36, 40), fg=vfx.CYAN, outline=vfx.CYAN, font=vfx.F(vfx.MONO_B, 15))
    d.text((68, cta_y + 84), "PCB Engineering Toolkit 3D v10.0", font=vfx.F(vfx.FONT_B, 34), fill=vfx.WHITE)
    d.text((68, cta_y + 136), "CASE-26 · 2D EM Field Solver (ext_field_solver_2d.js)",
           font=vfx.F(vfx.MONO_B, 19), fill=vfx.GOLD)
    d.text((68, cta_y + 180), "Step Rev A -> ECO #1 -> ECO #2 -> Rev B + live |E(x,y)| map!",
           font=vfx.F(vfx.FONT_R, 22), fill=(210, 224, 240))
    vfx.draw_pill_vfx(d, 68, cta_y + 248, "Zdiff: 100.0 Ohm PASS", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 364, cta_y + 248, "RL: 60.0 dB", bg=(8, 40, 24), fg=vfx.GREEN, outline=vfx.GREEN, font=vfx.F(vfx.MONO_B, 15))
    vfx.draw_pill_vfx(d, 558, cta_y + 248, "?case=26", bg=(30, 24, 10), fg=vfx.GOLD, outline=vfx.GOLD, font=vfx.F(vfx.MONO_B, 15))
    return im


def render_golden_sonar_outro(tl: float) -> Image.Image:
    im = Image.new("RGB", (W, H), (5, 8, 14))
    cx, cy = W // 2, H // 2

    def _rings(gd, s):
        scx, scy = int(cx * s), int(cy * s)
        for k in range(4):
            phase = (tl * 0.55 + k * 0.25) % 1.0
            r = int((110 + phase * 390) * s)
            fade = (1.0 - phase) ** 1.4
            col = (int(221 * fade), int(187 * fade), int(131 * fade))
            gd.ellipse((scx - r, scy - r, scx + r, scy + r), outline=col, width=max(2, int(6 * s)))
        fw = int(420 * s * vfx.smoothstep(0.0, 1.2, tl))
        gd.line((scx - fw, scy, scx + fw, scy), fill=vfx.GOLD, width=max(2, int(5 * s)))

    im = vfx.add_glow_layer(im, _rings, blur_r=18.0, gain=0.95)
    d = ImageDraw.Draw(im)
    d.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), outline=vfx.GOLD, width=3)
    t_brand = "SMTINSIDER"
    bb = d.textbbox((0, 0), t_brand, font=vfx.F(vfx.FONT_B, 68))
    d.text((cx - (bb[2] - bb[0]) // 2, cy - 52), t_brand, font=vfx.F(vfx.FONT_B, 68), fill=vfx.WHITE)
    t_sub = "HARDWARE ENGINEERING PHYSICS"
    bs = d.textbbox((0, 0), t_sub, font=vfx.F(vfx.MONO_B, 20))
    d.text((cx - (bs[2] - bs[0]) // 2, cy + 32), t_sub, font=vfx.F(vfx.MONO_B, 20), fill=vfx.GOLD)
    t_tag = "2D LAPLACE PDE · TDR IMPEDANCE · CASE-26 LAB"
    bt = d.textbbox((0, 0), t_tag, font=vfx.F(vfx.MONO_B, 17))
    d.text((cx - (bt[2] - bt[0]) // 2, cy + 72), t_tag, font=vfx.F(vfx.MONO_B, 17), fill=vfx.CYAN)
    return im


SHOT_FNS = [render_shot_0, render_shot_1, render_shot_2, render_shot_3, render_shot_4, render_shot_5, render_shot_6]


def render_shot_frame(shot_idx: int, t: float) -> Image.Image:
    sh = SHOTS[shot_idx]
    tl = max(0.0, t - sh["t0"])
    im = SHOT_FNS[shot_idx](tl, t)
    draw_top_header(im, sh["act_tag"], sh["title"], t / OUTRO_START)
    draw_caption_bar(im, t)
    return im


def render_frame_at(t: float) -> Image.Image:
    if t >= OUTRO_START:
        tl = t - OUTRO_START
        outro = render_golden_sonar_outro(tl)
        if tl < 1.20:
            u = vfx.smoothstep(0.0, 1.20, tl)
            prev = render_shot_frame(6, OUTRO_START - 0.02)
            outro = Image.blend(prev, outro, u)
        if t > TOTAL_DUR - 0.60:
            fade = 1.0 - vfx.smoothstep(TOTAL_DUR - 0.60, TOTAL_DUR, t)
            outro = Image.fromarray((np.asarray(outro, dtype=np.float32) * fade).astype(np.uint8))
        return outro

    idx = 0
    for i, sh in enumerate(SHOTS):
        if sh["t0"] <= t < sh["t1"]:
            idx = i
            break
    else:
        idx = len(SHOTS) - 1

    im = render_shot_frame(idx, t)
    if idx < len(SHOTS) - 1:
        t_edge = SHOTS[idx]["t1"]
        if t >= t_edge - TRANS_DUR * 0.5:
            u = vfx.smoothstep(t_edge - TRANS_DUR * 0.5, t_edge + TRANS_DUR * 0.5, t)
            nxt = render_shot_frame(idx + 1, t_edge + 0.02)
            im = Image.blend(im, nxt, u)
    elif idx > 0:
        t_edge = SHOTS[idx]["t0"]
        if t < t_edge + TRANS_DUR * 0.5:
            u = vfx.smoothstep(t_edge - TRANS_DUR * 0.5, t_edge + TRANS_DUR * 0.5, t)
            prv = render_shot_frame(idx - 1, t_edge - 0.02)
            im = Image.blend(prv, im, u)

    if t < 0.45:
        fade = vfx.smoothstep(0.0, 0.45, t)
        im = Image.fromarray((np.asarray(im, dtype=np.float32) * fade).astype(np.uint8))
    return im


# =============================================================================
# 48 kHz STEREO AUDIO MIXER (NaN-free + Broadcast -14 LUFS)
# =============================================================================
def _load_wav_48k(path: str, sr_out: int = 48000) -> np.ndarray:
    with wave.open(path, "rb") as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        raw = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)
    if sr != sr_out:
        new_n = int(round(len(raw) * sr_out / sr))
        raw = np.interp(np.linspace(0.0, 1.0, new_n), np.linspace(0.0, 1.0, len(raw)), raw).astype(np.float32)
    return raw


def _synth_sfx(kind: str, sr: int = 48000) -> np.ndarray:
    if kind == "ui_click":
        n = int(sr * 0.09); tt = np.arange(n, dtype=np.float32) / sr
        return (np.sin(2 * np.pi * 1350 * tt) * np.exp(-tt * 65.0) * 0.45).astype(np.float32)
    if kind == "turret":
        n = int(sr * 0.22); tt = np.arange(n, dtype=np.float32) / sr
        s = np.sin(2 * np.pi * 520 * tt) * np.exp(-tt * 38.0) * 0.35
        s += np.sin(2 * np.pi * 1650 * np.maximum(0, tt - 0.06)) * np.exp(-np.maximum(0, tt - 0.06) * 55.0) * 0.30
        return s.astype(np.float32)
    if kind == "vna_ping":
        n = int(sr * 0.38); tt = np.arange(n, dtype=np.float32) / sr
        f = 720.0 + 1850.0 * (tt / 0.38)
        return (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 9.0) * 0.32).astype(np.float32)
    if kind == "whoosh":
        n = int(sr * 0.42); tt = np.arange(n, dtype=np.float32) / sr
        rng = np.random.default_rng(826)
        env = np.sin(np.pi * tt / 0.42) ** 1.5
        s = (rng.normal(0, 1, n) * 0.14 + np.sin(2 * np.pi * (140 + 260 * tt) * tt) * 0.18) * env
        return s.astype(np.float32)
    if kind == "sonar":
        n = int(sr * 4.5); tt = np.arange(n, dtype=np.float32) / sr
        chord = sum(np.sin(2 * np.pi * f * tt) * a for f, a in
                    [(146.83, 0.22), (220.0, 0.18), (277.18, 0.15), (329.63, 0.14), (440.0, 0.12), (659.25, 0.08)])
        env = (1.0 - np.exp(-tt * 8.0)) * np.exp(-tt * 0.65)
        return (chord * env * 0.72).astype(np.float32)
    return np.zeros(1, dtype=np.float32)


def build_audio_master(out_wav: str):
    sr = 48000
    n_tot = int(round(TOTAL_DUR * sr))
    tt = np.arange(n_tot, dtype=np.float32) / sr

    pad = (0.28 * np.sin(2 * np.pi * 55.0 * tt)
           + 0.20 * np.sin(2 * np.pi * 110.0 * tt + 0.4)
           + 0.14 * np.sin(2 * np.pi * 164.81 * tt + 1.1)
           + 0.08 * np.sin(2 * np.pi * 246.94 * tt)) * (0.72 + 0.28 * np.sin(2 * np.pi * 0.11 * tt))
    pad *= 0.052

    vo_track = np.zeros(n_tot, dtype=np.float32)
    for t0, fn in VO_SCHEDULE:
        clip = _load_wav_48k(os.path.join(AUDIO_DIR, fn), sr)
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(clip))
        if i1 > i0:
            vo_track[i0:i1] += clip[:i1 - i0]

    vo_env = np.convolve(np.abs(vo_track), np.ones(sr // 8, dtype=np.float32) / (sr // 8), mode="same")
    duck = np.clip(1.0 - vo_env * 4.5, 0.36, 1.0)
    mix_l = vo_track * 0.96 + pad * duck
    mix_r = vo_track * 0.96 + pad * duck * 0.98

    for t0, kind, gain in SFX_EVENTS:
        sfx = _synth_sfx(kind, sr) * gain
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(sfx))
        if i1 > i0:
            mix_l[i0:i1] += sfx[:i1 - i0]
            mix_r[i0:i1] += sfx[:i1 - i0] * 0.94

    fade_n = int(sr * 0.8)
    mix_l[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    mix_r[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

    stereo = np.stack([mix_l, mix_r], axis=1)
    peak = float(np.max(np.abs(stereo))) + 1e-6
    if peak > 0.90:
        stereo *= (0.90 / peak)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"[AUDIO] Mixed {TOTAL_DUR:.2f}s stereo master -> {out_wav}")


def _worker_frame(idx: int) -> bytes:
    return render_frame_at(idx / float(FPS)).tobytes()


def run_preview():
    times = [
        2.5, 14.0,
        34.0, 62.0,
        76.0, 95.0,
        106.0, 124.0,
        136.0, 156.0,
        176.0, 192.0,
        198.0, 203.0,
        226.0, 240.8,
    ]
    tw, th = 540, 960
    for s_idx, group in enumerate([times[:8], times[8:]], start=1):
        sheet = Image.new("RGB", (tw * 4, th * 2), (4, 7, 12))
        for i, tt in enumerate(group):
            fr = render_frame_at(tt).resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(fr, ((i % 4) * tw, (i // 4) * th))
        outp = os.path.join(BASE_DIR, f"preview_sheet_v2_{s_idx}.jpg")
        sheet.save(outp, quality=88)
    print(f"[PREVIEW] Saved preview_sheet_v2_1.jpg & preview_sheet_v2_2.jpg ({len(times)} frames)")


def run_render():
    os.makedirs(BUILD_DIR, exist_ok=True)
    raw_wav = os.path.join(BUILD_DIR, "mix_raw.wav")
    build_audio_master(raw_wav)

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", raw_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-af", "loudnorm=I=-14.0:TP=-2.2:LRA=7.0,alimiter=limit=0.80:level=disabled",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    workers = max(1, min(2, (os.cpu_count() or 2)))
    t_start = time.time()
    print(f"[RENDER] Starting {N_FRAMES} frames ({TOTAL_DUR:.2f}s) with {workers} worker(s)...", flush=True)
    with mp.Pool(processes=workers) as pool:
        for i, buf in enumerate(pool.imap(_worker_frame, range(N_FRAMES), chunksize=12)):
            proc.stdin.write(buf)
            if (i + 1) % 600 == 0 or i == 0 or i == N_FRAMES - 1:
                el = max(0.1, time.time() - t_start)
                fps = (i + 1) / el
                eta = (N_FRAMES - i - 1) / max(0.1, fps)
                print(f"[RENDER] {i+1:5d}/{N_FRAMES} ({100*(i+1)/N_FRAMES:5.1f}%) · {fps:5.1f} fps · ETA {eta:5.0f}s", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    rc = proc.wait()
    if rc != 0:
        print(err[-2000:])
        raise RuntimeError(f"ffmpeg failed with rc={rc}")
    sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] Rendered {OUT_MP4} ({sz:.2f} MiB) in {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    if "--render" in sys.argv:
        run_render()
    else:
        run_preview()
