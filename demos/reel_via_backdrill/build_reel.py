#!/usr/bin/env python3
"""
SMTInsider Cinema-CAD v2 — Flagship 9:16 Vertical Reel Compositor & Mastering Engine
Topic: Via Stubs & Controlled-Depth Backdrilling (1080x1920, 30 fps, 61.50 s)

Features:
- Real-time C++ PBR raytracer streaming over stdout (zero intermediate disk bloat!)
- Floating |S21|(f) Vector Network Analyzer telemetry card driven by live L_stub(t)
  from the 3D backdrill depth (exact calcExtViaStitching physics: er=4.2, 2.20->0.20 mm,
  f_res: 16.62 GHz FAIL -> 182.9 GHz PASS)
- Projected hairline 3D CAD callouts locked to exact camera projection anchors
- gerber.files-style 2-4 word highlighted dark-glass caption capsule synced to WAV bursts
- Custom physical micro-SFX (laser cutaway, RF resonance hum, CNC carbide spindle + chips,
  PASS harmonic chime) + sidechain-ducked studio bed mastered to -14.0 LUFS
"""

import argparse
import json
import math
import os
import subprocess
import sys
import time
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
DURATION = 61.50
N_FRAMES = int(round(DURATION * FPS))  # 1845 frames

ROOT = "/home/user/pdf"
REEL_DIR = os.path.join(ROOT, "demos", "reel_via_backdrill")
AUDIO_DIR = os.path.join(REEL_DIR, "audio")
FFMPEG = "/tmp/c2v-bin/ffmpeg"
RENDERER_BIN = "/tmp/render_via_bd"
ANCHORS_PATH = "/tmp/via_anchors.jsonl"

# Exact physics constants (verified against src/engine/calculators/ext_via_stitching.js)
C_MM_GHZ = 299.792458  # speed of light in mm*GHz
ER_EFF = 4.2
L3_Y_WORLD = 0.58
BOARD_BOT_Y = -1.30
STUB_TOP_Y = 0.55
MAX_DRILL_Y = 0.34
L_STUB_INIT_MM = 2.20
L_STUB_FINAL_MM = 0.20

# Voice clip placement on the 61.50 s master timeline (1.0x natural pacing)
VOICE_CLIPS = [
    ("vo_01_hook.wav",      0.20),
    ("vo_02_stub.wav",      7.60),
    ("vo_03_physics.wav",  21.25),
    ("vo_04_backdrill.wav",37.20),
    ("vo_05_rule.wav",     54.80),
]

# Verbatim word-highlighted caption phrases synced directly to measured WAV speech bursts!
# Each item: (t_start, t_end, [words], highlight_style)
# highlight_style: "cyan" | "warn" | "pass" | "gold"
CAPTION_PHRASES = [
    # vo_01_hook.wav @ 0.20s (bursts: 0.02-2.96, 3.30-5.82, 6.20-6.76)
    (0.22,  1.65, ["This", "tiny", "piece", "of"],        "cyan"),
    (1.65,  3.16, ["unused", "copper", "in", "a", "via"], "warn"),
    (3.50,  4.80, ["can", "completely", "destroy"],       "warn"),
    (4.80,  6.02, ["a", "32 Gbps", "signal."],            "cyan"),
    (6.40,  7.10, ["Here", "is", "why."],                 "gold"),

    # vo_02_stub.wav @ 7.60s (bursts: 0.02-4.54, 5.60-7.26, 7.64-10.46, 11.18-12.94)
    (7.62,  9.55, ["A", "standard", "through-hole", "via"], "cyan"),
    (9.55, 11.00, ["spans", "all", "8", "layers"],          "cyan"),
    (11.00, 12.14, ["of", "this", "2.6 mm", "board."],      "gold"),
    (13.20, 14.86, ["Your", "signal", "exits", "Layer 3,"], "cyan"),
    (15.24, 16.75, ["yet", "2.2 mm", "of", "unused"],       "warn"),
    (16.75, 18.06, ["copper", "hang", "below."],            "warn"),
    (18.78, 20.54, ["That", "dead", "end", "is", "a", "via", "stub."], "warn"),

    # vo_03_physics.wav @ 21.25s (bursts: 0.02-3.48, 3.66-5.86, 6.06-8.50, 9.16-15.20)
    (21.27, 22.90, ["At", "high", "frequencies,"],          "cyan"),
    (22.90, 24.73, ["that", "stub", "acts", "like", "an", "antenna."], "warn"),
    (24.91, 26.15, ["Energy", "leaks", "down,"],            "cyan"),
    (26.15, 27.11, ["bounces", "off", "the", "bottom,"],    "warn"),
    (27.31, 29.75, ["and", "returns", "180°", "out", "of", "phase."], "warn"),
    (30.41, 32.00, ["At", "16.6 GHz,"],                     "warn"),
    (32.00, 34.10, ["it", "carves", "an", "18 dB", "notch"], "warn"),
    (34.10, 36.45, ["right", "through", "PCIe", "Gen 5."],  "gold"),

    # vo_04_backdrill.wav @ 37.20s (bursts: 0.00-2.38, 3.10-7.18, 7.46-10.60, 11.44-14.42, 14.70-16.98)
    (37.20, 39.58, ["The", "fix:", "controlled-depth", "backdrilling."], "pass"),
    (40.30, 41.75, ["From", "the", "bottom", "side,"],      "gold"),
    (41.75, 43.10, ["an", "oversize", "carbide", "bit"],    "cyan"),
    (43.10, 44.38, ["removes", "the", "unused", "barrel,"], "pass"),
    (44.66, 46.20, ["stopping", "just", "0.2 mm"],          "pass"),
    (46.20, 47.80, ["below", "Layer", "3."],                "cyan"),
    (48.64, 50.10, ["Instantly,", "the", "resonance"],      "pass"),
    (50.10, 51.62, ["jumps", "past", "180 GHz,"],           "pass"),
    (51.90, 54.18, ["and", "your", "signal", "is", "crystal", "clear."], "pass"),
]

# Fonts
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG  = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_MONO_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

def load_fonts():
    return {
        "brand":     ImageFont.truetype(FONT_BOLD, 34),
        "tag":       ImageFont.truetype(FONT_MONO, 20),
        "hero":      ImageFont.truetype(FONT_BOLD, 56),
        "hero_sub":  ImageFont.truetype(FONT_MONO, 24),
        "card_hdr":  ImageFont.truetype(FONT_MONO, 22),
        "card_big":  ImageFont.truetype(FONT_BOLD, 42),
        "card_med":  ImageFont.truetype(FONT_BOLD, 28),
        "card_sm":   ImageFont.truetype(FONT_MONO_REG, 19),
        "card_sm_b": ImageFont.truetype(FONT_MONO, 20),
        "badge":     ImageFont.truetype(FONT_BOLD, 25),
        "callout":   ImageFont.truetype(FONT_BOLD, 24),
        "callout_s": ImageFont.truetype(FONT_MONO_REG, 18),
        "caption":   ImageFont.truetype(FONT_BOLD, 46),
        "rule_hdr":  ImageFont.truetype(FONT_MONO, 24),
        "rule_big":  ImageFont.truetype(FONT_BOLD, 38),
        "outro_lg":  ImageFont.truetype(FONT_BOLD, 68),
        "outro_sm":  ImageFont.truetype(FONT_REG,  26),
    }

def clamp(x, a, b):
    return a if x < a else (b if x > b else x)

def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def calc_live_stub_mm(drilled_up_to_y):
    """Map C++ 3D drill depth strictly to exact physical stub length (2.20 mm -> 0.20 mm)."""
    if drilled_up_to_y <= -1.30:
        return L_STUB_INIT_MM
    frac = clamp((drilled_up_to_y - (-1.30)) / (MAX_DRILL_Y - (-1.30)), 0.0, 1.0)
    return L_STUB_INIT_MM + (L_STUB_FINAL_MM - L_STUB_INIT_MM) * frac

def calc_f_res_ghz(l_stub_mm):
    """Exact quarter-wave resonance formula from ext_via_stitching.js."""
    return C_MM_GHZ / (4.0 * max(l_stub_mm, 0.05) * math.sqrt(ER_EFF))

def s21_db(freq_ghz, f_res_ghz, notch_strength):
    """Physically realistic single-via insertion loss with quarter-wave stub notch."""
    # Base dielectric + conductor loss (~ -0.028 dB/GHz)
    base = -0.15 - 0.024 * freq_ghz
    # Quarter-wave notch (Lorentzian Q ~ 7.5, peak -18.0 dB at f_res for 2.2 mm stub)
    # As stub shortens, f_res slides up past 32 GHz so notch exits the 0..32 GHz band!
    bw = max(1.15, f_res_ghz * 0.085)
    delta = (freq_ghz - f_res_ghz) / bw
    notch = -17.95 * notch_strength / (1.0 + delta * delta)
    # Secondary gentle shoulder near 0.7..1.3 f_res
    return max(-24.5, base + notch)

def rounded_glass(overlay_draw, box, radius, fill_rgba, outline_rgba=None, width=2):
    overlay_draw.rounded_rectangle(box, radius=radius, fill=fill_rgba, outline=outline_rgba, width=width)

def draw_top_brand(draw, fonts, alpha_scale=1.0):
    if alpha_scale <= 0.01:
        return
    a = int(255 * alpha_scale)
    # Crisp copper/cyan micro-via emblem at (56, 64)
    cx, cy = 76, 86
    draw.ellipse((cx-18, cy-18, cx+18, cy+18), outline=(240, 186, 84, a), width=4)
    draw.ellipse((cx-8, cy-8, cx+8, cy+8), fill=(56, 242, 255, a))
    # SMTInsider wordmark
    draw.text((108, 66), "SMT", font=fonts["brand"], fill=(246, 250, 249, a))
    w_smt = draw.textlength("SMT", font=fonts["brand"])
    draw.text((108 + w_smt, 66), "Insider", font=fonts["brand"], fill=(56, 242, 255, a))
    # Right engineering tag
    tag = "HIGH-SPEED PCB · SI PHYSICS"
    tw = draw.textlength(tag, font=fonts["tag"])
    draw.text((W - 56 - tw, 75), tag, font=fonts["tag"], fill=(162, 196, 188, int(215 * alpha_scale)))
    # Subtle hairline
    draw.line((56, 120, W - 56, 120), fill=(110, 175, 162, int(68 * alpha_scale)), width=1)

def draw_hook_header(draw, fonts, t):
    """Act 1 (0.0 - 7.45s): Bold minimal upper-sky title card (never touches 3D PCB!)."""
    a = smoothstep(0.15, 0.65, t) * (1.0 - smoothstep(6.70, 7.45, t))
    if a <= 0.01:
        return
    # Top pill badge
    pill_txt = "PCIe Gen5 · 32 Gbps · 16 GHz NYQUIST"
    pw = draw.textlength(pill_txt, font=fonts["hero_sub"]) + 42
    px0 = (W - pw) / 2
    rounded_glass(draw, (px0, 152, px0 + pw, 200), 24,
                  (10, 26, 25, int(205 * a)), (56, 242, 255, int(145 * a)), width=2)
    draw.text((px0 + 21, 163), pill_txt, font=fonts["hero_sub"], fill=(108, 244, 255, int(245 * a)))

    # 2-line punchy engineering headline
    l1 = "WHY VIA STUBS"
    l2 = "KILL 32 Gbps SIGNALS"
    w1 = draw.textlength(l1, font=fonts["hero"])
    w2 = draw.textlength(l2, font=fonts["hero"])
    draw.text(((W - w1) / 2, 226), l1, font=fonts["hero"], fill=(246, 252, 250, int(252 * a)))
    # Second line with crimson "KILL" accent!
    x2 = (W - w2) / 2
    draw.text((x2, 294), "KILL", font=fonts["hero"], fill=(255, 92, 108, int(255 * a)))
    wk = draw.textlength("KILL", font=fonts["hero"])
    draw.text((x2 + wk, 294), " 32 Gbps SIGNALS", font=fonts["hero"], fill=(246, 252, 250, int(252 * a)))

def draw_stackup_strip(draw, fonts, t):
    """Act 2 (7.6 - 21.1s): Compact clean top stackup badge + stub alert pill."""
    a = smoothstep(7.80, 8.60, t) * (1.0 - smoothstep(20.50, 21.15, t))
    if a <= 0.01:
        return
    # Top telemetry bar
    rounded_glass(draw, (56, 150, W - 56, 246), 22,
                  (10, 20, 19, int(208 * a)), (108, 205, 190, int(115 * a)), width=2)
    draw.text((84, 166), "8-LAYER HIGH-SPEED STACKUP", font=fonts["card_hdr"],
              fill=(110, 240, 250, int(240 * a)))
    draw.text((84, 200), "Thickness: 2.60 mm (102 mil)   ·   FR-4 εr = 4.2   ·   L1 → L3 Via",
              font=fonts["card_sm_b"], fill=(228, 240, 236, int(235 * a)))

    # Stub alert pill drops in cleanly right on "yet 2.2 mm of unused copper hang below" (15.0s)
    a2 = smoothstep(14.90, 15.65, t) * (1.0 - smoothstep(20.50, 21.15, t))
    if a2 > 0.01:
        rounded_glass(draw, (112, 268, W - 112, 342), 20,
                      (42, 12, 16, int(218 * a2)), (255, 92, 108, int(185 * a2)), width=2)
        txt = "UNUSED VIA STUB:  2.20 mm  (86.6 mil)"
        tw = draw.textlength(txt, font=fonts["card_med"])
        draw.text(((W - tw) / 2, 289), txt, font=fonts["card_med"], fill=(255, 132, 144, int(255 * a2)))

def draw_s21_vna_card(draw, fonts, t, drilled_y):
    """
    Act 3 & Act 4 (21.2 - 54.6s): Floating Vector Network Analyzer |S21|(f) Telemetry Card.
    Notch depth ramps in smoothly during Act 3 (24.5..31.5s), then SLIDES RIGHT OFF THE CHART
    IN EXACT REAL TIME as the carbide drill removes copper from 2.20 mm -> 0.20 mm!
    """
    a = smoothstep(21.25, 22.10, t) * (1.0 - smoothstep(54.00, 54.75, t))
    if a <= 0.01:
        return

    l_stub = calc_live_stub_mm(drilled_y)
    f_res = calc_f_res_ghz(l_stub)
    is_pass = (f_res > 40.0)

    # Notch strength ramps smoothly during Act 3 as reflection waves establish, then stays physical
    notch_ramp = smoothstep(23.50, 30.80, t)
    # Physical stub Q drops as stub becomes ultra-short (<0.4 mm)
    stub_factor = clamp((l_stub - 0.18) / 0.65, 0.0, 1.0)
    notch_strength = notch_ramp * stub_factor

    # Card frame in upper sky (y = 144..486 — NEVER touches 3D PCB below y = 550!)
    x0, y0, x1, y1 = 56, 144, W - 56, 486
    rim_col = (52, 245, 164, int(175 * a)) if is_pass else (
        (255, 92, 108, int(165 * a)) if t > 29.8 else (72, 224, 245, int(135 * a))
    )
    rounded_glass(draw, (x0, y0, x1, y1), 24, (9, 16, 16, int(218 * a)), rim_col, width=2)

    # Header row: Title + exact formula + PASS/FAIL badge
    draw.text((x0 + 26, y0 + 18), "LIVE CHANNEL INSERTION LOSS  |S21|(f)",
              font=fonts["card_hdr"], fill=(195, 224, 218, int(235 * a)))
    draw.text((x0 + 26, y0 + 48), "f_res = c / (4 · L_stub · √εr)    εr = 4.2",
              font=fonts["card_sm"], fill=(138, 178, 172, int(220 * a)))

    # Status badge top-right
    if is_pass:
        b_txt = "PASS"
        b_bg = (14, 62, 42, int(235 * a))
        b_ol = (52, 245, 164, int(230 * a))
        b_fg = (96, 255, 190, int(255 * a))
    elif t > 29.8:
        pulse = 0.78 + 0.22 * math.sin(t * 7.5)
        b_txt = "FAIL"
        b_bg = (74, 16, 22, int(235 * a))
        b_ol = (255, 86, 104, int(245 * a * pulse))
        b_fg = (255, 128, 140, int(255 * a))
    else:
        b_txt = "STUB"
        b_bg = (48, 34, 12, int(220 * a))
        b_ol = (255, 192, 76, int(210 * a))
        b_fg = (255, 212, 118, int(255 * a))

    rounded_glass(draw, (x1 - 144, y0 + 18, x1 - 24, y0 + 68), 14, b_bg, b_ol, width=2)
    bw = draw.textlength(b_txt, font=fonts["badge"])
    draw.text((x1 - 84 - bw / 2, y0 + 29), b_txt, font=fonts["badge"], fill=b_fg)

    # Right metric readout column (clean big numbers!)
    mx = x1 - 246
    draw.line((mx - 18, y0 + 84, mx - 18, y1 - 22), fill=(110, 165, 155, int(60 * a)), width=1)

    draw.text((mx, y0 + 90), "STUB LENGTH", font=fonts["card_sm"], fill=(138, 178, 172, int(220 * a)))
    stub_col = (80, 250, 180, int(255 * a)) if is_pass else (255, 124, 136, int(255 * a))
    draw.text((mx, y0 + 114), f"{l_stub:.2f} mm", font=fonts["card_big"], fill=stub_col)

    draw.text((mx, y0 + 182), "STUB RESONANCE", font=fonts["card_sm"], fill=(138, 178, 172, int(220 * a)))
    f_str = f"{f_res:.0f} GHz" if f_res >= 99.5 else f"{f_res:.1f} GHz"
    f_col = (80, 250, 180, int(255 * a)) if is_pass else (255, 118, 132, int(255 * a))
    draw.text((mx, y0 + 206), f_str, font=fonts["card_big"], fill=f_col)

    if f_res <= 32.0 and notch_strength > 0.35:
        s21_pk = s21_db(f_res, f_res, notch_strength)
        draw.text((mx, y0 + 272), "NOTCH DEPTH", font=fonts["card_sm"], fill=(138, 178, 172, int(220 * a)))
        l_col = (255, 118, 132, int(255 * a))
        draw.text((mx, y0 + 296), f"{s21_pk:+.1f} dB", font=fonts["card_med"], fill=l_col)
    else:
        s21_16 = s21_db(16.0, f_res, notch_strength)
        draw.text((mx, y0 + 272), "LOSS @ 16 GHz", font=fonts["card_sm"], fill=(138, 178, 172, int(220 * a)))
        l_col = (80, 250, 180, int(255 * a)) if s21_16 > -3.0 else (255, 118, 132, int(255 * a))
        draw.text((mx, y0 + 296), f"{s21_16:+.1f} dB", font=fonts["card_med"], fill=l_col)

    # Plot area (left side of card)
    px0, py0, px1, py1 = x0 + 68, y0 + 96, mx - 42, y1 - 48
    pw_px = px1 - px0
    ph_px = py1 - py0

    def f_to_x(f):
        return px0 + (f / 32.0) * pw_px

    def db_to_y(db):
        return py0 + ((-db) / 24.0) * ph_px

    # Grid lines
    for db in (0, -6, -12, -18, -24):
        yy = db_to_y(db)
        draw.line((px0, yy, px1, yy), fill=(110, 165, 155, int(48 * a)), width=1)
        lbl = f"{db}"
        lw = draw.textlength(lbl, font=fonts["card_sm"])
        draw.text((px0 - lw - 10, yy - 10), lbl, font=fonts["card_sm"], fill=(135, 170, 164, int(195 * a)))
    draw.text((x0 + 18, py0 - 2), "dB", font=fonts["card_sm"], fill=(135, 170, 164, int(170 * a)))

    for fq in (0, 8, 16, 24, 32):
        xx = f_to_x(fq)
        draw.line((xx, py0, xx, py1), fill=(110, 165, 155, int(38 * a)), width=1)
        lbl = f"{fq}G" if fq > 0 else "0"
        lw = draw.textlength(lbl, font=fonts["card_sm"])
        draw.text((xx - lw / 2, py1 + 8), lbl, font=fonts["card_sm"], fill=(135, 170, 164, int(195 * a)))

    # Vertical dashed PCIe Gen5 16 GHz Nyquist reference line!
    x16 = f_to_x(16.0)
    for sy in range(int(py0), int(py1), 12):
        draw.line((x16, sy, x16, min(sy + 6, int(py1))), fill=(255, 206, 86, int(175 * a)), width=2)
    nyq_lbl = "16 GHz Nyquist"
    nw = draw.textlength(nyq_lbl, font=fonts["card_sm"])
    draw.text((x16 - nw / 2, py0 - 22), nyq_lbl, font=fonts["card_sm"], fill=(255, 212, 108, int(225 * a)))

    # Subtle ghost baseline (clean backdrilled reference curve) when failing so viewer sees target!
    if not is_pass and notch_strength > 0.15:
        ghost_pts = [(f_to_x(f), db_to_y(s21_db(f, 182.9, 0.0))) for f in np.linspace(0, 32, 96)]
        draw.line(ghost_pts, fill=(80, 245, 170, int(72 * a)), width=2)

    # Live |S21|(f) curve (glow halo + crisp core stroke)
    freqs = np.linspace(0.0, 32.0, 180)
    pts = [(f_to_x(float(f)), db_to_y(s21_db(float(f), f_res, notch_strength))) for f in freqs]
    if is_pass:
        c_halo = (52, 245, 164, int(95 * a))
        c_core = (92, 255, 188, int(255 * a))
    else:
        c_halo = (255, 86, 104, int(95 * a)) if notch_strength > 0.35 else (56, 232, 255, int(85 * a))
        c_core = (255, 104, 120, int(255 * a)) if notch_strength > 0.35 else (96, 244, 255, int(255 * a))
    draw.line(pts, fill=c_halo, width=9, joint="curve")
    draw.line(pts, fill=c_core, width=4, joint="curve")

    # Notch nadir dot when resonance is inside 0..32 GHz
    if f_res <= 31.8 and notch_strength > 0.20:
        nx = f_to_x(f_res)
        ny = db_to_y(s21_db(f_res, f_res, notch_strength))
        draw.ellipse((nx - 8, ny - 8, nx + 8, ny + 8), fill=(255, 92, 108, int(255 * a)),
                     outline=(255, 230, 234, int(255 * a)), width=2)

def draw_callout(draw, fonts, anchor_xy, label_xy, title, subtitle, color_rgb, alpha, align_right=False):
    if alpha <= 0.02:
        return
    ax, ay = anchor_xy
    lx, ly = label_xy
    a = int(255 * alpha)
    r, g, b = color_rgb

    tw = draw.textlength(title, font=fonts["callout"])
    sw = draw.textlength(subtitle, font=fonts["callout_s"]) if subtitle else 0
    bw = max(tw, sw) + 32
    bh = 62 if subtitle else 42

    bx0 = lx - bw if align_right else lx
    bx1 = lx if align_right else lx + bw
    by0 = ly - bh / 2
    by1 = ly + bh / 2

    # Crisp CAD leader line connecting cleanly to the NEAREST border of the tag (zero stray stubs!)
    if ay < by0 - 14:
        # Anchor is above tag: connect to top edge near anchor x (clamped nicely inside box)
        tx = clamp(ax, bx0 + 26, bx1 - 26)
        draw.line([(ax, ay), (tx, by0)], fill=(r, g, b, int(215 * alpha)), width=2)
    elif ay > by1 + 14:
        # Anchor is below tag: connect to bottom edge
        tx = clamp(ax, bx0 + 26, bx1 - 26)
        draw.line([(ax, ay), (tx, by1)], fill=(r, g, b, int(215 * alpha)), width=2)
    elif ax < bx0:
        # Anchor is to the left of tag: connect cleanly to left edge bx0
        mid_x = max(ax + 12, bx0 - 22)
        draw.line([(ax, ay), (mid_x, ly), (bx0, ly)], fill=(r, g, b, int(215 * alpha)), width=2)
    else:
        # Anchor is to the right of tag: connect cleanly to right edge bx1
        mid_x = min(ax - 12, bx1 + 22)
        draw.line([(ax, ay), (mid_x, ly), (bx1, ly)], fill=(r, g, b, int(215 * alpha)), width=2)

    # Glowing anchor target dot on exact 3D feature
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), fill=(r, g, b, int(75 * alpha)))
    draw.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(255, 255, 255, a), outline=(r, g, b, a), width=2)

    # Translucent CAD glass tag
    rounded_glass(draw, (bx0, by0, bx1, by1), 12,
                  (8, 16, 16, int(212 * alpha)), (r, g, b, int(185 * alpha)), width=2)
    draw.text((bx0 + 16, by0 + 9), title, font=fonts["callout"], fill=(246, 252, 250, a))
    if subtitle:
        draw.text((bx0 + 16, by0 + 36), subtitle, font=fonts["callout_s"], fill=(r, g, b, a))

def draw_stub_bracket(draw, fonts, top_xy, bot_xy, text, color_rgb, alpha):
    if alpha <= 0.02:
        return
    a = int(255 * alpha)
    r, g, b = color_rgb
    x = max(top_xy[0], bot_xy[0]) + 42
    y0, y1 = top_xy[1], bot_xy[1]
    if y1 - y0 < 30:
        return
    # Dimension ticks + vertical shaft
    draw.line((x - 16, y0, x + 10, y0), fill=(r, g, b, a), width=2)
    draw.line((x - 16, y1, x + 10, y1), fill=(r, g, b, a), width=2)
    draw.line((x, y0, x, y1), fill=(r, g, b, a), width=3)
    # Arrowheads
    draw.polygon([(x, y0), (x - 6, y0 + 14), (x + 6, y0 + 14)], fill=(r, g, b, a))
    draw.polygon([(x, y1), (x - 6, y1 - 14), (x + 6, y1 - 14)], fill=(r, g, b, a))
    # Dimension badge centered vertically to right of shaft
    my = (y0 + y1) * 0.5
    tw = draw.textlength(text, font=fonts["callout"])
    rounded_glass(draw, (x + 14, my - 22, x + 42 + tw, my + 22), 11,
                  (36, 10, 14, int(222 * alpha)), (r, g, b, int(210 * alpha)), width=2)
    draw.text((x + 28, my - 13), text, font=fonts["callout"], fill=(255, 224, 228, a))

def draw_3d_callouts(draw, fonts, t, pts):
    """Sparse, surgical, camera-locked CAD callouts (MAX 2-3 on screen at once!)."""
    # Act 2: L1 IN + L3 EXIT (9.8 - 20.8s)
    a_io = smoothstep(9.8, 10.6, t) * (1.0 - smoothstep(20.4, 21.0, t))
    if a_io > 0.01:
        draw_callout(draw, fonts, pts["L1"], (56, 508), "L1 · 32 Gbps IN", "Top Signal Trace",
                     (70, 236, 255), a_io, align_right=False)
        draw_callout(draw, fonts, pts["L3"], (W - 56, 540), "L3 · SIGNAL EXIT", "Inner Stripline",
                     (70, 236, 255), a_io, align_right=True)

    # Act 2: Vertical 2.20 mm STUB CAD dimension bracket (15.2 - 20.8s)
    a_stub = smoothstep(15.2, 16.0, t) * (1.0 - smoothstep(20.4, 21.0, t))
    if a_stub > 0.01:
        draw_stub_bracket(draw, fonts, pts["STUB_T"], pts["STUB_B"],
                          "2.20 mm STUB", (255, 100, 114), a_stub)

    # Act 3: 180-deg reflection + resonant ringing (25.2 - 36.6s) — positioned cleanly below PCB bottom!
    a_ref = smoothstep(25.2, 26.0, t) * (1.0 - smoothstep(36.2, 36.9, t))
    if a_ref > 0.01:
        draw_callout(draw, fonts, pts["STUB"], (56, 1456), "180° REFLECTION", "Open-End Stub Bounce",
                     (255, 96, 112), a_ref, align_right=False)
        draw_callout(draw, fonts, pts["L3"], (W - 56, 1456), "DESTRUCTIVE NOTCH", "-18.5 dB @ 16.6 GHz",
                     (255, 198, 86), a_ref, align_right=True)

    # Act 4a: Bottom-up oversize carbide drill callout (40.5 - 48.0s)
    a_dr = smoothstep(40.5, 41.3, t) * (1.0 - smoothstep(47.6, 48.4, t))
    if a_dr > 0.01:
        dx, dy = pts["DRILL"]
        dy = clamp(dy, 1080, 1420)
        draw_callout(draw, fonts, (dx + 22, dy), (W - 56, 1435), "Ø 0.50 mm BACKDRILL",
                     "+0.25 mm Oversize · Bottom-Up", (255, 206, 92), a_dr, align_right=True)

    # Act 4b: Residual 0.20 mm stub + clean signal payoff (48.8 - 54.4s)
    a_res = smoothstep(48.8, 49.6, t) * (1.0 - smoothstep(54.0, 54.6, t))
    if a_res > 0.01:
        draw_callout(draw, fonts, pts["RESID"], (56, 1456), "0.20 mm RESIDUAL",
                     "f_res = 182.9 GHz · PASS", (70, 248, 174), a_res, align_right=False)
        draw_callout(draw, fonts, pts["L3"], (W - 56, 1456), "CLEAN L3 SIGNAL",
                     "-0.5 dB @ 16 GHz", (70, 248, 174), a_res, align_right=True)

def draw_word_captions(draw, fonts, t):
    """
    gerber.files-style bottom dark-glass caption capsule (y = 1560..1720):
    2-4 words per beat, current word illuminated in crisp semantic accent!
    """
    active = None
    for t0, t1, words, style in CAPTION_PHRASES:
        if t0 <= t <= t1:
            active = (t0, t1, words, style)
            break
    if active is None:
        return

    t0, t1, words, style = active
    a = smoothstep(t0, min(t0 + 0.12, t1), t) * (1.0 - smoothstep(max(t0, t1 - 0.12), t1, t))
    if a <= 0.02:
        return

    # Weight word slots by character length (+2 floor) for natural speech rhythm
    weights = [max(2.0, len(w)) for w in words]
    tot_w = sum(weights)
    prog = clamp((t - t0) / max(0.05, t1 - t0), 0.0, 0.9999)
    acc = 0.0
    hi_idx = len(words) - 1
    for i, wt in enumerate(weights):
        acc += wt / tot_w
        if prog < acc:
            hi_idx = i
            break

    accent_map = {
        "cyan": (84, 244, 255),
        "warn": (255, 108, 122),
        "pass": (76, 252, 178),
        "gold": (255, 210, 92),
    }
    hi_rgb = accent_map.get(style, (84, 244, 255))

    # Measure total line width (wrap nicely into 2 lines if > 860 px)
    font = fonts["caption"]
    space_w = draw.textlength(" ", font=font)
    word_ws = [draw.textlength(w, font=font) for w in words]
    total_line_w = sum(word_ws) + space_w * (len(words) - 1)

    lines = []
    if total_line_w <= 880:
        lines.append((list(range(len(words))), total_line_w))
    else:
        # Split near middle
        mid = len(words) // 2
        l1 = list(range(0, mid))
        l2 = list(range(mid, len(words)))
        w1 = sum(word_ws[i] for i in l1) + space_w * max(0, len(l1) - 1)
        w2 = sum(word_ws[i] for i in l2) + space_w * max(0, len(l2) - 1)
        lines.append((l1, w1))
        lines.append((l2, w2))

    max_lw = max(lw for _, lw in lines)
    line_h = 58
    pad_x, pad_y = 42, 24
    box_w = min(W - 80, max_lw + 2 * pad_x)
    box_h = len(lines) * line_h + 2 * pad_y
    cx = W / 2
    cy = 1650
    bx0, by0 = cx - box_w / 2, cy - box_h / 2
    bx1, by1 = cx + box_w / 2, cy + box_h / 2

    rounded_glass(draw, (bx0, by0, bx1, by1), 24,
                  (8, 15, 15, int(222 * a)),
                  (hi_rgb[0], hi_rgb[1], hi_rgb[2], int(110 * a)), width=2)

    for li, (idxs, lw) in enumerate(lines):
        x = cx - lw / 2
        y = by0 + pad_y + li * line_h
        for idx in idxs:
            w = words[idx]
            ww = word_ws[idx]
            if idx == hi_idx:
                # Subtle highlight pill behind active spoken word!
                rounded_glass(draw, (x - 10, y - 4, x + ww + 10, y + 52), 12,
                              (hi_rgb[0], hi_rgb[1], hi_rgb[2], int(38 * a)), None, 0)
                col = (hi_rgb[0], hi_rgb[1], hi_rgb[2], int(255 * a))
            elif idx < hi_idx:
                col = (242, 250, 248, int(245 * a))
            else:
                col = (176, 198, 194, int(185 * a))
            draw.text((x, y), w, font=font, fill=col)
            x += ww + space_w

def draw_act5_rule_and_outro(draw, fonts, t):
    """Act 5 (54.6 - 61.5s): Screenshot-worthy Engineering Rule + clean SMTInsider outro."""
    # Phase A: Engineering Design Rule Card (54.7 - 58.9s) positioned cleanly over pullback PCB!
    a_rule = smoothstep(54.7, 55.4, t) * (1.0 - smoothstep(58.5, 59.2, t))
    if a_rule > 0.01:
        x0, y0, x1, y1 = 68, 150, W - 68, 428
        rounded_glass(draw, (x0, y0, x1, y1), 24,
                      (9, 20, 18, int(226 * a_rule)), (72, 248, 178, int(185 * a_rule)), width=2)
        hdr = "HIGH-SPEED PCB DESIGN RULE"
        hw = draw.textlength(hdr, font=fonts["rule_hdr"])
        draw.text(((W - hw) / 2, y0 + 28), hdr, font=fonts["rule_hdr"],
                  fill=(80, 250, 182, int(245 * a_rule)))
        draw.line((x0 + 60, y0 + 70, x1 - 60, y0 + 70),
                  fill=(80, 250, 182, int(85 * a_rule)), width=1)

        l1 = "> 10 Gbps  →  Backdrill stubs > 0.30 mm"
        w1 = draw.textlength(l1, font=fonts["rule_big"])
        draw.text(((W - w1) / 2, y0 + 96), l1, font=fonts["rule_big"],
                  fill=(248, 254, 252, int(255 * a_rule)))

        l2 = "Drill oversize: +0.25 mm (+10 mil)   ·   Residual stub ≤ 0.20 mm"
        w2 = draw.textlength(l2, font=fonts["card_sm_b"])
        draw.text(((W - w2) / 2, y0 + 168), l2, font=fonts["card_sm_b"],
                  fill=(182, 224, 214, int(235 * a_rule)))

        l3 = "IPC-2221 / 2024 DFM  ·  SMTInsider Physics Engine"
        w3 = draw.textlength(l3, font=fonts["card_sm"])
        draw.text(((W - w3) / 2, y0 + 216), l3, font=fonts["card_sm"],
                  fill=(128, 176, 168, int(215 * a_rule)))

    # Phase B: Clean Studio Brand End Card (58.7 - 61.5s) centered over dimmed 3D PCB
    a_out = smoothstep(58.7, 59.5, t)
    if a_out > 0.01:
        cx, cy = W / 2, H / 2 - 40
        # Glowing via emblem
        draw.ellipse((cx - 46, cy - 175, cx + 46, cy - 83),
                     outline=(240, 186, 84, int(245 * a_out)), width=7)
        draw.ellipse((cx - 20, cy - 149, cx + 20, cy - 109),
                     fill=(56, 242, 255, int(255 * a_out)))
        # Wordmark
        w_smt = draw.textlength("SMT", font=fonts["outro_lg"])
        w_ins = draw.textlength("Insider", font=fonts["outro_lg"])
        tot = w_smt + w_ins
        draw.text((cx - tot / 2, cy - 48), "SMT", font=fonts["outro_lg"],
                  fill=(248, 252, 250, int(255 * a_out)))
        draw.text((cx - tot / 2 + w_smt, cy - 48), "Insider", font=fonts["outro_lg"],
                  fill=(56, 242, 255, int(255 * a_out)))

        sub1 = "PCB Engineering Toolkit 3D"
        ws1 = draw.textlength(sub1, font=fonts["outro_sm"])
        draw.text((cx - ws1 / 2, cy + 48), sub1, font=fonts["outro_sm"],
                  fill=(212, 232, 226, int(235 * a_out)))

        sub2 = "Deterministic SI · PI · DFM Physics"
        ws2 = draw.textlength(sub2, font=fonts["card_hdr"])
        draw.text((cx - ws2 / 2, cy + 92), sub2, font=fonts["card_hdr"],
                  fill=(92, 242, 180, int(225 * a_out)))

def composite_frame(rgb_bytes, frame_idx, anchor, fonts):
    t = anchor["t"]
    pts = anchor["pts"]
    drilled_y = anchor["drilledUpToY"]

    base = Image.frombytes("RGB", (W, H), rgb_bytes).convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    # Top subtle brand header fades slightly during final full-center brand outro
    brand_a = 1.0 - smoothstep(58.5, 59.3, t)
    draw_top_brand(draw, fonts, brand_a)

    # Top Zone (Act 1 -> Act 2 -> Act 3/4 Live |S21| VNA Card -> Act 5 Rule Card)
    draw_hook_header(draw, fonts, t)
    draw_stackup_strip(draw, fonts, t)
    draw_s21_vna_card(draw, fonts, t, drilled_y)

    # Center Hero Zone: Surgical camera-projected hairline CAD callouts
    draw_3d_callouts(draw, fonts, t, pts)

    # Bottom Safe Zone: gerber.files-style word-by-word highlighted caption capsule
    draw_word_captions(draw, fonts, t)

    # Act 5 Engineering Rule & Clean SMTInsider Studio Outro
    draw_act5_rule_and_outro(draw, fonts, t)

    # Subtle bottom timeline progress hairbar (2px)
    prog_x = int((t / DURATION) * W)
    draw.rectangle((0, H - 5, prog_x, H), fill=(56, 242, 255, 190))

    comp = Image.alpha_composite(base, overlay).convert("RGB")
    return comp

# ============================================================================
# Physical Audio & Broadcast Mastering Pipeline (-14.0 LUFS, 48 kHz Stereo)
# ============================================================================
def read_wav_mono_48k(path):
    """Use ffmpeg to cleanly resample any WAV to 48 kHz float32 mono."""
    cmd = [
        FFMPEG, "-y", "-i", path,
        "-ac", "1", "-ar", "48000", "-f", "f32le", "pipe:1"
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()

def build_master_audio(out_m4a_path):
    print("[audio] Building 48 kHz stereo narration + physical micro-SFX + ducked ambient bed...")
    sr = 48000
    n_tot = int(round(DURATION * sr))
    t_arr = np.arange(n_tot, dtype=np.float32) / sr

    voice_L = np.zeros(n_tot, dtype=np.float32)
    voice_env = np.zeros(n_tot, dtype=np.float32)

    # 1. Place all 5 narration clips cleanly on the master timeline
    for fname, t0 in VOICE_CLIPS:
        wav_path = os.path.join(AUDIO_DIR, fname)
        sig = read_wav_mono_48k(wav_path)
        # Gentle 10 ms fade-in / fade-out to prevent any click
        fade = int(0.01 * sr)
        if len(sig) > 2 * fade:
            sig[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
            sig[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        # Normalize each clip gently to consistent speech RMS (~0.16)
        rms = float(np.sqrt(np.mean(sig ** 2) + 1e-12))
        if rms > 1e-4:
            sig = sig * (0.165 / rms)
        idx0 = int(round(t0 * sr))
        idx1 = min(n_tot, idx0 + len(sig))
        seg = sig[:idx1 - idx0]
        voice_L[idx0:idx1] += seg
        voice_env[idx0:idx1] = np.maximum(voice_env[idx0:idx1], np.abs(seg))

    # Smooth sidechain envelope for tasteful ambient bed ducking
    win = int(0.18 * sr)
    kernel = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(voice_env, kernel, mode="same")
    duck_gain = 1.0 - 0.55 * np.clip(smooth_env / 0.08, 0.0, 1.0)

    # 2. Dark-tech studio harmonic ambient bed (warm stereo D2 + A2 + E3 + F#3 subtle shimmer)
    bed_L = np.zeros(n_tot, dtype=np.float32)
    bed_R = np.zeros(n_tot, dtype=np.float32)
    freqs_pad = [(73.42, 0.36, 0.00), (110.00, 0.28, 0.14), (164.81, 0.16, 0.27), (220.00, 0.10, 0.42)]
    for f0, amp, det in freqs_pad:
        lfo = 0.72 + 0.28 * np.sin(2.0 * np.pi * (0.09 + det * 0.05) * t_arr + det * 5.0)
        bed_L += amp * lfo * np.sin(2.0 * np.pi * (f0 - det) * t_arr)
        bed_R += amp * lfo * np.sin(2.0 * np.pi * (f0 + det) * t_arr + 0.6)
    # Subtle rhythmic engineering pulse (soft 112 BPM muted sub-pulse)
    beat_phase = (t_arr * (112.0 / 60.0)) % 1.0
    sub_pulse = np.exp(-beat_phase * 9.5) * np.sin(2.0 * np.pi * 68.0 * t_arr) * 0.18
    bed_L = (bed_L + sub_pulse) * 0.032 * duck_gain
    bed_R = (bed_R + sub_pulse) * 0.032 * duck_gain
    # Smooth intro & outro fades on bed
    bed_fade = np.clip(t_arr / 1.2, 0.0, 1.0) * np.clip((DURATION - t_arr) / 1.8, 0.0, 1.0)
    bed_L *= bed_fade
    bed_R *= bed_fade

    # 3. Custom Physical Micro-SFX (stereo, crisp, subordinate to voice!)
    sfx_L = np.zeros(n_tot, dtype=np.float32)
    sfx_R = np.zeros(n_tot, dtype=np.float32)
    rng = np.random.default_rng(42)

    def add_sfx(t_start, dur, gen_fn, gain=0.08, pan=0.0):
        i0 = int(round(t_start * sr))
        n = int(round(dur * sr))
        i1 = min(n_tot, i0 + n)
        if i1 <= i0:
            return
        lt = np.arange(i1 - i0, dtype=np.float32) / sr
        sig = gen_fn(lt, dur).astype(np.float32) * gain
        gL = math.sqrt(0.5 * (1.0 - pan))
        gR = math.sqrt(0.5 * (1.0 + pan))
        sfx_L[i0:i1] += sig * gL
        sfx_R[i0:i1] += sig * gR

    # (a) 0.10s subtle cinematic hero swell
    add_sfx(0.10, 1.30, lambda lt, d: np.sin(2 * np.pi * (55 + 40 * lt / d) * lt) * np.sin(np.pi * lt / d) ** 1.4, gain=0.065)

    # (b) 7.55s laser cutaway whoosh + crystalline slice
    def laser_whoosh(lt, d):
        u = lt / d
        env = np.sin(np.pi * u) ** 1.5
        sweep = np.sin(2 * np.pi * (180 + 920 * u * u) * lt) * 0.45
        noise = rng.normal(0, 1, len(lt)).astype(np.float32)
        # Smooth low-pass air whoosh
        k = np.ones(18, dtype=np.float32) / 18.0
        air = np.convolve(noise, k, mode="same") * 0.9
        return (sweep + air) * env
    add_sfx(7.55, 1.90, laser_whoosh, gain=0.075, pan=0.10)

    # (c) 15.18s subtle stub warning ping
    add_sfx(15.18, 0.55, lambda lt, d: (np.sin(2 * np.pi * 620 * lt) + 0.4 * np.sin(2 * np.pi * 930 * lt)) * np.exp(-lt * 8.0), gain=0.055)

    # (d) 24.80s RF standing-wave subtle resonant hum + 30.35s notch plunge tone
    add_sfx(24.80, 11.4, lambda lt, d: (0.6 * np.sin(2 * np.pi * 196 * lt) + 0.4 * np.sin(2 * np.pi * 392.4 * lt)) * np.sin(np.pi * lt / d) ** 0.8, gain=0.022)
    add_sfx(30.35, 0.95, lambda lt, d: np.sin(2 * np.pi * (540 - 320 * (lt / d)) * lt) * np.exp(-lt * 3.8), gain=0.060, pan=-0.12)

    # (e) 40.30-47.90s Authentic High-Speed CNC Carbide Backdrill Spindle + Micro Copper Chips!
    def cnc_drill(lt, d):
        u = lt / d
        env = np.clip(u / 0.14, 0.0, 1.0) * np.clip((1.0 - u) / 0.12, 0.0, 1.0)
        # Cutting load intensity peaks from 41.3s to 47.2s (u = 0.13 .. 0.90)
        cut = np.clip((u - 0.12) / 0.10, 0.0, 1.0) * np.clip((0.92 - u) / 0.10, 0.0, 1.0)
        # Smooth precision spindle whine (420 Hz + 840 Hz + 1680 Hz slightly loaded under cut)
        f_sp = 420.0 - 28.0 * cut + 8.0 * np.sin(2 * np.pi * 5.0 * lt)
        phase = 2 * np.pi * np.cumsum(f_sp) / sr
        spindle = 0.50 * np.sin(phase) + 0.28 * np.sin(2.0 * phase) + 0.12 * np.sin(4.0 * phase)
        # Filtered fine metallic cutting burr texture
        raw_n = rng.normal(0, 1, len(lt)).astype(np.float32)
        k_bp = np.array([0.25, -0.5, 0.25], dtype=np.float32)
        burr = np.convolve(raw_n, k_bp, mode="same") * cut * 0.55
        return (spindle * 0.55 + burr) * env
    add_sfx(40.30, 7.60, cnc_drill, gain=0.072, pan=0.06)

    # (f) 48.55s Uplifting emerald PASS harmonic chime (Dmaj9 crystalline chord!)
    def pass_chime(lt, d):
        env = np.clip(lt / 0.03, 0.0, 1.0) * np.exp(-lt * 2.2)
        chord = (0.45 * np.sin(2 * np.pi * 587.33 * lt) +
                 0.35 * np.sin(2 * np.pi * 880.00 * lt) +
                 0.28 * np.sin(2 * np.pi * 1108.73 * lt) +
                 0.22 * np.sin(2 * np.pi * 1318.51 * lt))
        return chord * env
    add_sfx(48.55, 1.95, pass_chime, gain=0.078, pan=0.0)

    # (g) 58.75s Subtle studio outro resolve chime
    add_sfx(58.75, 2.20, lambda lt, d: (0.5 * np.sin(2 * np.pi * 440 * lt) + 0.35 * np.sin(2 * np.pi * 659.25 * lt)) * np.clip(lt / 0.08, 0, 1) * np.exp(-lt * 1.9), gain=0.048)

    # Combine stereo master bus
    mix_L = voice_L + bed_L + sfx_L
    mix_R = voice_L + bed_R + sfx_R
    peak = max(float(np.max(np.abs(mix_L))), float(np.max(np.abs(mix_R))), 1e-6)
    if peak > 0.92:
        scale = 0.92 / peak
        mix_L *= scale
        mix_R *= scale

    raw_wav = "/tmp/via_reel_raw_mix.wav"
    stereo = np.stack([mix_L, mix_R], axis=1)
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    # Broadcast 2-pass EBU R128 loudness normalization (-14.0 LUFS, -1.5 dBTP, LRA 5.0)
    print("[audio] Applying 2-pass EBU R128 broadcast loudnorm (-14.0 LUFS)...")
    p1 = subprocess.run([
        FFMPEG, "-y", "-i", raw_wav,
        "-af", "highpass=f=75,loudnorm=I=-14.0:TP=-1.5:LRA=5.0:print_format=json",
        "-f", "null", "-"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
    # Extract loudnorm JSON block
    js_start = p1.stderr.rfind("{")
    js_end = p1.stderr.rfind("}") + 1
    m = json.loads(p1.stderr[js_start:js_end])
    ln_filter = (
        f"highpass=f=75,loudnorm=I=-14.0:TP=-1.5:LRA=5.0:linear=true:"
        f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
        f"offset={m['target_offset']}"
    )
    subprocess.run([
        FFMPEG, "-y", "-i", raw_wav,
        "-af", ln_filter,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_m4a_path
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"[audio] Mastered audio ready: {out_m4a_path}")

def load_anchors():
    anchors = []
    with open(ANCHORS_PATH, "r") as f:
        for line in f:
            if line.strip():
                anchors.append(json.loads(line))
    return anchors

def render_preview_keyframes(anchors, fonts):
    """Render 8 fully composited 1080x1920 keyframes across all 5 acts in ~4 seconds!"""
    sample_ts = [1.8, 8.4, 16.5, 26.8, 32.5, 44.2, 50.8, 56.5, 60.2]
    out_dir = "/tmp/via_comp_kf"
    os.makedirs(out_dir, exist_ok=True)
    thumbs = []
    for idx, ts in enumerate(sample_ts):
        fi = min(len(anchors) - 1, int(round(ts * FPS)))
        ppm_path = f"{out_dir}/raw_{idx:02d}.ppm"
        subprocess.run([RENDERER_BIN, "--keyframe", f"{fi / FPS:.4f}", ppm_path, str(W), str(H)],
                       stdout=subprocess.DEVNULL, check=True)
        raw_img = Image.open(ppm_path).convert("RGB")
        comp = composite_frame(raw_img.tobytes(), fi, anchors[fi], fonts)
        jpg_path = f"{out_dir}/comp_{idx:02d}.jpg"
        comp.save(jpg_path, quality=92)
        thumbs.append(comp.resize((360, 640), Image.LANCZOS))
        print(f"  [preview] t={ts:5.1f}s (frame {fi:4d}) -> {jpg_path}")

    # 3x3 contact sheet
    sheet = Image.new("RGB", (360 * 3, 640 * 3))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % 3) * 360, (i // 3) * 640))
    sheet_path = f"{out_dir}/contact_9.jpg"
    sheet.save(sheet_path, quality=92)
    print(f"[preview] Saved 3x3 contact sheet -> {sheet_path}")

def render_full_reel(anchors, fonts, out_mp4):
    t_start = time.time()
    audio_m4a = "/tmp/via_reel_master.m4a"
    build_master_audio(audio_m4a)

    # Stream raw 1080x1920 RGB24 directly from C++ PBR raytracer -> Python compositor -> ffmpeg H.264!
    print(f"[video] Streaming {N_FRAMES} frames ({DURATION:.2f}s @ {FPS}fps, {W}x{H})...")
    r_proc = subprocess.Popen(
        [RENDERER_BIN, "--stream", str(FPS), "0", str(N_FRAMES), str(W), str(H)],
        stdout=subprocess.PIPE
    )
    ff_proc = subprocess.Popen(
        [
            FFMPEG, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
            "-i", audio_m4a,
            "-c:v", "libx264", "-preset", "medium", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "copy", "-shortest",
            out_mp4
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE
    )

    frame_bytes = W * H * 3
    for fi in range(N_FRAMES):
        buf = r_proc.stdout.read(frame_bytes)
        if len(buf) != frame_bytes:
            raise RuntimeError(f"Short read from renderer at frame {fi}: {len(buf)} bytes")
        comp = composite_frame(buf, fi, anchors[fi], fonts)
        ff_proc.stdin.write(comp.tobytes())
        if (fi + 1) % 150 == 0 or fi == N_FRAMES - 1:
            el = time.time() - t_start
            fps_eff = (fi + 1) / max(0.01, el)
            rem = (N_FRAMES - fi - 1) / max(0.01, fps_eff)
            print(f"  [video] {fi+1:4d}/{N_FRAMES} ({100*(fi+1)/N_FRAMES:5.1f}%) | {fps_eff:.2f} fps | elapsed {el:.1f}s | ETA {rem:.0f}s", flush=True)

    ff_proc.stdin.close()
    r_proc.wait()
    ff_err = ff_proc.stderr.read()
    ff_proc.wait()
    if r_proc.returncode != 0 or ff_proc.returncode != 0:
        raise RuntimeError(f"Render failed: renderer={r_proc.returncode}, ffmpeg={ff_proc.returncode}\n{ff_err.decode(errors='ignore')[-1200:]}")

    total_s = time.time() - t_start
    sz_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"[DONE] Rendered {out_mp4} ({sz_mb:.2f} MB) in {total_s:.1f}s!")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 9 composited inspection keyframes")
    ap.add_argument("--out", default=os.path.join(REEL_DIR, "SMTInsider_Via_Stubs_Backdrilling_9x16.mp4"))
    args = ap.parse_args()

    # Re-export anchors matching N_FRAMES cleanly
    if not os.path.exists(ANCHORS_PATH) or sum(1 for _ in open(ANCHORS_PATH)) != N_FRAMES:
        with open(ANCHORS_PATH, "w") as af:
            subprocess.run([RENDERER_BIN, "--anchors", str(FPS), str(N_FRAMES), str(W), str(H)],
                           stdout=af, check=True)

    anchors = load_anchors()
    fonts = load_fonts()
    if args.preview:
        render_preview_keyframes(anchors, fonts)
    else:
        render_full_reel(anchors, fonts, args.out)

if __name__ == "__main__":
    main()
