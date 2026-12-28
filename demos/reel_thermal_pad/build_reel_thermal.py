#!/usr/bin/env python3
"""
SMTInsider Cinema-CAD v3 Studio Compositor & Audio Mastering Pipeline
Topic: QFN Thermal Pad, 3x3 Thermal Via Arrays & SMT Reflow Solder Wicking
Format: 1080x1920 @ 30fps, 73.50s (2205 frames), -14 LUFS Stereo AAC

Visual Language (Cinema-CAD v3 — zero cartoon clutter):
  - Full-bleed C++ OpenMP 4K-textured 3D hardware studio render (render_therm_v3)
  - Subtle studio corner vignette & clean 'o SMTINSIDER' top-left watermark
  - Minimalist floating frosted JEDEC JESD51 T_j curve card (Acts 2-3)
  - Minimalist floating IPC-7525B SMT Reflow & 60% Window-Pane Grid card (Act 4)
  - Frameless 1px hairline CAD dimension callouts pinned to exact 3D world anchors
  - Borderless soft-shadow pill captions locked to exact voice-02 burst timestamps
  - Clean Act 5 IPC-7525B Design Rule Card + centered brand outro
  - 100% Latin-1 typography (Inter + JetBrains Mono static TTFs; zero glyph drops)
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
DURATION = 73.50
N_FRAMES = int(round(DURATION * FPS))  # 2205 frames

REPO_ROOT = "/home/user/pdf"
RENDER_BIN = "/tmp/render_therm_v3"
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"
AUDIO_DIR = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/audio")
OUT_MP4 = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/SMTInsider_Thermal_Pad_9x16.mp4")

FONT_DIR = "/tmp/ttf"
F_INTER_REG  = os.path.join(FONT_DIR, "Inter-Regular.ttf")
F_INTER_SEMI = os.path.join(FONT_DIR, "Inter-SemiBold.ttf")
F_INTER_BOLD = os.path.join(FONT_DIR, "Inter-Bold.ttf")
F_MONO_MED   = os.path.join(FONT_DIR, "JetBrainsMono-Medium.ttf")
F_MONO_BOLD  = os.path.join(FONT_DIR, "JetBrainsMono-Bold.ttf")

# Refined Cinema-CAD v3 Editorial Palette
C_WHITE    = (246, 249, 247)
C_SOFT     = (196, 208, 201)
C_MUTED    = (146, 162, 154)
C_GOLD     = (232, 194, 102)
C_EMERALD  = (96, 214, 146)
C_CORAL    = (244, 106, 94)
C_AMBER    = (242, 168, 76)
C_CARD_BG  = (10, 17, 14, 196)
C_CARD_BD  = (232, 244, 236, 36)
C_PILL_BG  = (7, 12, 10, 168)

# Exact voice-02 narration clip placements (natural 1.00x speed — calm studio pacing)
VO_CLIPS = [
    ("vo_01_hook.wav",    0.00),  # 10.44s -> ends 10.44s
    ("vo_02_trap.wav",   10.60),  # 16.84s -> ends 27.44s
    ("vo_03_vias.wav",   27.60),  # 15.16s -> ends 42.76s
    ("vo_04_wicking.wav",43.00),  # 18.76s -> ends 61.76s
    ("vo_05_rule.wav",   62.00),  #  9.92s -> ends 71.92s
]

# Captions locked to exact RMS-verified speech bursts (100% Latin-1 characters!)
CAPTIONS = [
    # Act 1 (0.00..10.60s)
    ( 0.25,  2.22, "A 3A QFN buck converter looks tiny on paper."),
    ( 2.28,  3.72, "At 2.5 watts,"),
    ( 3.82,  6.20, "its gold thermal pad keeps the silicon alive."),
    ( 6.30,  8.32, "Leave out thermal vias underneath,"),
    ( 8.88, 10.35, "and it quietly cooks itself."),
    # Act 2 (10.60..27.60s)
    (10.84, 12.45, "Here is the thermal trap."),
    (12.58, 15.92, "Standard 1.60 mm FR-4 acts like a thermal blanket,"),
    (16.30, 18.85, "conducting barely 0.30 W/m·K."),
    (19.04, 20.68, "Without thermal vias,"),
    (20.76, 23.16, "board resistance climbs past 461 °C/W,"),
    (23.40, 27.32, "driving die junction temp to 132.5 °C — past limit."),
    # Act 3 (27.60..43.00s)
    (27.85, 30.40, "Now add a 3×3 array of Ø 0.30 mm copper vias"),
    (30.45, 34.58, "on a 1.0 mm pitch under the pad."),
    (34.66, 36.78, "Copper conducts over 1,000× better than FR-4."),
    (36.98, 41.22, "Board resistance drops 27×, to just 16.8 °C/W,"),
    (41.32, 42.90, "cooling the die by 34 °C, down to 98.4 °C."),
    # Act 4 (43.00..62.00s)
    (43.24, 45.95, "On the SMT line, open vias create a hidden trap."),
    (46.32, 48.58, "During reflow, capillary action"),
    (48.66, 51.50, "wicks molten solder straight down open barrels,"),
    (51.58, 53.30, "leaving voids directly under the die."),
    (53.75, 55.82, "The fix is straightforward:"),
    (55.94, 58.02, "bottom-tent vias or use epoxy-plugged capped vias,"),
    (58.10, 61.68, "and break stencil paste into a 60% window-pane grid."),
    # Act 5 (62.00..73.50s)
    (62.22, 63.20, "The rule of thumb:"),
    (63.44, 67.35, "Ø 0.30 mm vias at 1.0 mm pitch — plugged or tented"),
    (67.56, 68.88, "with 60% window-pane stencil paste."),
    (69.02, 71.90, "Follow SMT Insider for more hardware engineering."),
]


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_fonts():
    return {
        "wm":      ImageFont.truetype(F_INTER_BOLD, 24),
        "wm_sub":  ImageFont.truetype(F_MONO_MED,   17),
        "cap":     ImageFont.truetype(F_INTER_SEMI, 38),
        "label":   ImageFont.truetype(F_INTER_SEMI, 23),
        "label_m": ImageFont.truetype(F_MONO_MED,   19),
        "card_k":  ImageFont.truetype(F_MONO_MED,   18),
        "card_v":  ImageFont.truetype(F_MONO_BOLD,  36),
        "card_s":  ImageFont.truetype(F_MONO_MED,   16),
        "rule_k":  ImageFont.truetype(F_MONO_MED,   20),
        "rule_h":  ImageFont.truetype(F_INTER_BOLD, 42),
        "rule_b":  ImageFont.truetype(F_INTER_SEMI, 28),
        "rule_m":  ImageFont.truetype(F_MONO_BOLD,  22),
        "outro_h": ImageFont.truetype(F_INTER_BOLD, 56),
        "outro_s": ImageFont.truetype(F_MONO_MED,   21),
    }


def make_vignette_mask():
    y = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r2 = (x * 0.85) ** 2 + (y * 0.92) ** 2
    vig = np.clip((r2 - 0.56) * 0.36, 0.0, 0.44)
    # Slightly darker bottom strip for crisp readable captions
    bot = np.clip((y - 0.56) / 0.44, 0.0, 1.0) ** 1.6 * 0.30
    alpha = np.clip((vig + bot) * 255.0, 0, 155).astype(np.uint8)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, 0] = 6
    rgba[:, :, 1] = 10
    rgba[:, :, 2] = 8
    rgba[:, :, 3] = alpha
    return Image.fromarray(rgba, "RGBA")


def draw_watermark(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(235 * alpha_f)
    x0, y0 = 56, 62
    r = 12
    draw.ellipse((x0, y0 + 2, x0 + 2 * r, y0 + 2 + 2 * r), outline=(*C_GOLD, a), width=2)
    draw.ellipse((x0 + r - 3, y0 + 2 + r - 3, x0 + r + 3, y0 + 2 + r + 3), fill=(*C_GOLD, a))
    draw.text((x0 + 34, y0), "SMTINSIDER", font=fonts["wm"], fill=(*C_WHITE, a))
    draw.text((x0 + 34, y0 + 30), "THERMAL · QFN-32", font=fonts["wm_sub"], fill=(*C_MUTED, int(195 * alpha_f)))


def draw_cad_callout(draw, fonts, anchor_xy, label_xy, title, sub, color, alpha_f, align="left"):
    if alpha_f <= 0.01:
        return
    ax, ay = anchor_xy
    lx, ly = label_xy
    a_line = int(220 * alpha_f)
    a_txt  = int(248 * alpha_f)
    a_sub  = int(205 * alpha_f)

    # Measure text first so leader NEVER crosses a single character!
    tb = draw.textbbox((0, 0), title, font=fonts["label"])
    tw = tb[2] - tb[0]
    sb = draw.textbbox((0, 0), sub, font=fonts["label_m"]) if sub else (0, 0, 0, 0)
    sw = sb[2] - sb[0]
    tx = lx if align == "left" else lx - tw
    sx = lx if align == "left" else lx - sw
    box_left = min(tx, sx) if sub else tx
    box_right = max(tx + tw, sx + sw) if sub else (tx + tw)

    # Connect leader cleanly to whichever edge faces the 3D anchor (left or right)
    if ax >= (box_left + box_right) * 0.5:
        elbow_x = box_right + 14
        knee_x  = elbow_x + min(34.0, max(12.0, (ax - elbow_x) * 0.35))
    else:
        elbow_x = box_left - 14
        knee_x  = elbow_x - min(34.0, max(12.0, (elbow_x - ax) * 0.35))
    elbow_y = ly + 13
    draw.line([(ax, ay), (knee_x, elbow_y), (elbow_x, elbow_y)], fill=(*color, a_line), width=2)

    # Precision micro target ring on the exact 3D feature
    draw.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(*color, a_txt))
    draw.ellipse((ax - 10, ay - 10, ax + 10, ay + 10), outline=(*color, int(150 * alpha_f)), width=2)

    # Subtle dark halo behind frameless text for effortless legibility on any material
    for ox, oy in ((-1, 1), (1, 1), (0, 2)):
        draw.text((tx + ox, ly + oy), title, font=fonts["label"], fill=(4, 8, 6, int(185 * alpha_f)))
        if sub:
            draw.text((sx + ox, ly + 28 + oy), sub, font=fonts["label_m"], fill=(4, 8, 6, int(170 * alpha_f)))
    draw.text((tx, ly), title, font=fonts["label"], fill=(*C_WHITE, a_txt))
    if sub:
        draw.text((sx, ly + 28), sub, font=fonts["label_m"], fill=(*color, a_sub))


def eval_tj_at(t_sec):
    """Exact mirror of C++ SceneState::liveTjC (verified calcThermal physics)."""
    heat_up = smoothstep(13.20, 25.00, t_sec)
    cool_dn = smoothstep(31.80, 41.20, t_sec)
    tj_no_via = 25.0 + (132.5 - 25.0) * heat_up
    return tj_no_via + (98.4 - tj_no_via) * cool_dn


def draw_thermal_curve_card(draw, fonts, t_sec, live_tj, alpha_f):
    """Floating minimalist JEDEC JESD51 live T_j temperature curve card (Acts 2-3)."""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 556, 128, 468, 258
    bg_a = int(C_CARD_BG[3] * alpha_f)
    bd_a = int(C_CARD_BD[3] * alpha_f)
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], bg_a), outline=(*C_CARD_BD[:3], bd_a), width=1)

    # Status color based on real T_j vs 125 C silicon limit
    if live_tj >= 125.0:
        stat_col = C_CORAL
        stat_str = "OVERHEAT > 125 °C"
    elif live_tj >= 104.0:
        stat_col = C_AMBER
        stat_str = "COOLING VIA 3×3 CU" if t_sec > 31.0 else "THERMAL RISE"
    else:
        stat_col = C_EMERALD
        stat_str = "SAFE · -34 °C DROP" if t_sec > 35.0 else "NOMINAL 25 °C"

    a_hi = int(246 * alpha_f)
    a_lo = int(195 * alpha_f)
    draw.text((x0 + 22, y0 + 18), "JESD51 · JUNCTION T_j", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
    val_txt = f"{live_tj:5.1f} °C"
    draw.text((x0 + 22, y0 + 42), val_txt, font=fonts["card_v"], fill=(*stat_col, a_hi))

    # Right-aligned status badge text (clean frameless mono)
    sb = draw.textbbox((0, 0), stat_str, font=fonts["card_s"])
    draw.text((x0 + cw - 22 - (sb[2] - sb[0]), y0 + 54), stat_str, font=fonts["card_s"], fill=(*stat_col, a_hi))

    # Plot box inside card (t = 13.0 .. 42.0s mapped cleanly to plot width, T = 20 .. 145 C)
    px0, py0, pw, ph = x0 + 22, y0 + 98, cw - 44, 108
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=8,
                           fill=(5, 9, 7, int(130 * alpha_f)), outline=(255, 255, 255, int(20 * alpha_f)), width=1)

    def map_pt(ts, tc):
        u = clamp((ts - 13.0) / (42.0 - 13.0), 0.0, 1.0)
        v = clamp((tc - 20.0) / (145.0 - 20.0), 0.0, 1.0)
        return px0 + 8 + u * (pw - 16), py0 + ph - 8 - v * (ph - 16)

    # Dashed gold limit hairline at T_j,max = 125 °C!
    _, y_lim = map_pt(13.0, 125.0)
    for dx in range(px0 + 8, px0 + pw - 8, 12):
        draw.line([(dx, y_lim), (min(dx + 6, px0 + pw - 8), y_lim)], fill=(*C_GOLD, int(195 * alpha_f)), width=1)
    draw.text((px0 + pw - 96, y_lim - 18), "125 °C MAX", font=fonts["card_s"], fill=(*C_GOLD, int(215 * alpha_f)))

    # Faint reference horizontal gridline at 100 °C
    _, y_100 = map_pt(13.0, 100.0)
    draw.line([(px0 + 8, y_100), (px0 + pw - 8, y_100)], fill=(255, 255, 255, int(22 * alpha_f)), width=1)

    # Live trajectory curve up to current t_sec
    t_end = clamp(t_sec, 13.0, 42.0)
    n_steps = 64
    pts = []
    for i in range(n_steps + 1):
        ts = 13.0 + (t_end - 13.0) * (i / n_steps)
        pts.append(map_pt(ts, eval_tj_at(ts)))
    if len(pts) >= 2:
        for i in range(len(pts) - 1):
            ts_mid = 13.0 + (t_end - 13.0) * ((i + 0.5) / n_steps)
            tc_mid = eval_tj_at(ts_mid)
            seg_col = C_CORAL if tc_mid >= 125.0 else (C_EMERALD if ts_mid > 33.5 else C_AMBER)
            draw.line([pts[i], pts[i + 1]], fill=(*seg_col, a_hi), width=3)
        ex, ey = pts[-1]
        draw.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=(*stat_col, a_hi))

    # Clean bottom physics footer
    if t_sec < 29.0:
        foot = "0 VIAS · R_th = 461.4 °C/W · 2.5 W"
        fcol = C_CORAL if live_tj >= 125.0 else C_SOFT
    else:
        foot = "3×3 Ø0.30 mm · R_th = 16.8 °C/W (27×)"
        fcol = C_EMERALD
    draw.text((x0 + 22, y0 + 220), foot, font=fonts["card_s"], fill=(*fcol, a_hi))


def draw_smt_reflow_card(draw, fonts, t_sec, wick_p, plug_p, alpha_f):
    """Floating minimalist IPC-7525B SMT Reflow & 60% Window-Pane Grid card (Act 4)."""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 556, 128, 468, 250
    bg_a = int(C_CARD_BG[3] * alpha_f)
    bd_a = int(C_CARD_BD[3] * alpha_f)
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], bg_a), outline=(*C_CARD_BD[:3], bd_a), width=1)
    a_hi = int(246 * alpha_f)
    a_lo = int(195 * alpha_f)

    is_fixed = (t_sec >= 53.70)
    if not is_fixed:
        draw.text((x0 + 22, y0 + 18), "SMT REFLOW · OPEN VIAS", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 44), "WICKING & VOIDS", font=fonts["rule_b"], fill=(*C_CORAL, a_hi))

        # Mini 2D thermal-pad footprint schematic showing open via drain & voids
        sx, sy, sw = x0 + 26, y0 + 96, 118
        draw.rounded_rectangle((sx, sy, sx + sw, sy + sw), radius=6,
                               fill=(140, 108, 40, int(170 * alpha_f)),
                               outline=(*C_GOLD, int(210 * alpha_f)), width=2)
        # 3x3 open dark draining via bores + irregular void blobs
        for r in range(3):
            for c in range(3):
                vx = sx + 24 + c * 35
                vy = sy + 24 + r * 35
                draw.ellipse((vx - 8, vy - 8, vx + 8, vy + 8), fill=(12, 14, 16, a_hi),
                             outline=(*C_CORAL, int(210 * alpha_f)), width=2)
        # Dark void pockets on pad
        draw.ellipse((sx + 34, sy + 44, sx + 74, sy + 72), fill=(18, 22, 24, int(190 * alpha_f)))
        draw.ellipse((sx + 62, sy + 72, sx + 96, sy + 98), fill=(18, 22, 24, int(190 * alpha_f)))

        # Crisp specs to the right of schematic
        rx = sx + sw + 22
        draw.text((rx, sy + 6),  "Capillary drain into", font=fonts["card_k"], fill=(*C_SOFT, a_hi))
        draw.text((rx, sy + 30), "open plated barrels",  font=fonts["card_k"], fill=(*C_SOFT, a_hi))
        draw.text((rx, sy + 66), "VOIDING > 25%",        font=fonts["rule_m"], fill=(*C_CORAL, a_hi))
        draw.text((rx, sy + 96), "Thermal path broken",  font=fonts["card_s"], fill=(*C_MUTED, a_lo))
    else:
        draw.text((x0 + 22, y0 + 18), "IPC-7525B · REFLOW DFM", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 44), "VOID-FREE JOINT", font=fonts["rule_b"], fill=(*C_EMERALD, a_hi))

        # Mini 2D QFN Thermal Pad with 60% 3x3 Window-Pane Stencil Paste Grid!
        sx, sy, sw = x0 + 26, y0 + 96, 118
        draw.rounded_rectangle((sx, sy, sx + sw, sy + sw), radius=6,
                               fill=(128, 98, 36, int(155 * alpha_f)),
                               outline=(*C_GOLD, int(190 * alpha_f)), width=2)
        # 3x3 crisp silver solder paste window-pane tiles (~60% total area coverage!)
        tile = 27
        gap = 9
        off = (sw - (3 * tile + 2 * gap)) // 2
        for r in range(3):
            for c in range(3):
                tx0 = sx + off + c * (tile + gap)
                ty0 = sy + off + r * (tile + gap)
                draw.rounded_rectangle((tx0, ty0, tx0 + tile, ty0 + tile), radius=3,
                                       fill=(212, 222, 228, int(232 * alpha_f)),
                                       outline=(*C_EMERALD, int(185 * alpha_f)), width=1)

        rx = sx + sw + 22
        draw.text((rx, sy + 6),  "Bottom-tented or",     font=fonts["card_k"], fill=(*C_SOFT, a_hi))
        draw.text((rx, sy + 30), "Type VII epoxy plug",  font=fonts["card_k"], fill=(*C_SOFT, a_hi))
        draw.text((rx, sy + 66), "60% PASTE GRID",       font=fonts["rule_m"], fill=(*C_EMERALD, a_hi))
        draw.text((rx, sy + 96), "Outgassing channels",  font=fonts["card_s"], fill=(*C_MUTED, a_lo))


def draw_design_rule_card(draw, fonts, alpha_f):
    """Act 5 minimalist IPC-7525B / IPC-4761 Design Rule Card."""
    if alpha_f <= 0.01:
        return
    cw, ch = 928, 372
    x0 = (W - cw) // 2
    y0 = 156
    bg_a = int(208 * alpha_f)
    bd_a = int(52 * alpha_f)
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=22,
                           fill=(10, 17, 14, bg_a), outline=(*C_GOLD, bd_a), width=2)

    a_hi = int(250 * alpha_f)
    a_md = int(218 * alpha_f)

    # Clean gold accent bar on left edge
    draw.rounded_rectangle((x0 + 28, y0 + 34, x0 + 34, y0 + 130), radius=3, fill=(*C_GOLD, a_hi))

    draw.text((x0 + 54, y0 + 32), "DESIGN RULE · IPC-7525B / IPC-4761", font=fonts["rule_k"], fill=(*C_GOLD, a_hi))
    draw.text((x0 + 54, y0 + 68), "Ø 0.30 mm vias · 1.0 mm pitch", font=fonts["rule_h"], fill=(*C_WHITE, a_hi))

    # Two concise rule bullets
    draw.text((x0 + 54, y0 + 148), "Bottom-tented or Type VII epoxy-plugged", font=fonts["rule_b"], fill=(*C_SOFT, a_md))
    draw.text((x0 + 54, y0 + 194), "50-70% window-pane paste (60% nominal)", font=fonts["rule_b"], fill=(*C_SOFT, a_md))

    # Hairline divider + verified calcThermal metric strip
    draw.line([(x0 + 54, y0 + 258), (x0 + cw - 54, y0 + 258)], fill=(255, 255, 255, int(30 * alpha_f)), width=1)
    draw.text((x0 + 54,  y0 + 280), "0 VIAS: 132.5 °C",          font=fonts["rule_m"], fill=(*C_CORAL, a_hi))
    draw.text((x0 + 332, y0 + 280), "3×3 VIAS: 98.4 °C",         font=fonts["rule_m"], fill=(*C_EMERALD, a_hi))
    draw.text((x0 + 626, y0 + 280), "SAVED: -34 °C",             font=fonts["rule_m"], fill=(*C_GOLD, a_hi))
    draw.text((x0 + 54,  y0 + 318), "2.5 W QFN-32 · 3.4×3.4 mm EPAD · 1.60 mm 4L FR-4",
              font=fonts["card_s"], fill=(*C_MUTED, int(195 * alpha_f)))


def draw_outro(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(252 * alpha_f)
    # Darken scene gently into luxury emerald-charcoal studio fade
    draw.rectangle((0, 0, W, H), fill=(7, 12, 10, int(185 * alpha_f)))

    cy = H // 2 - 20
    # Centered geometric ring + SMTINSIDER wordmark
    r = 22
    cx = W // 2
    draw.ellipse((cx - r, cy - 92 - r, cx + r, cy - 92 + r), outline=(*C_GOLD, a), width=3)
    draw.ellipse((cx - 5, cy - 92 - 5, cx + 5, cy - 92 + 5), fill=(*C_GOLD, a))

    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_h"])
    tw = tb[2] - tb[0]
    draw.text(((W - tw) // 2, cy - 42), "SMTINSIDER", font=fonts["outro_h"], fill=(*C_WHITE, a))

    sub = "HARDWARE ENGINEERING · PCB & SMT"
    sb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = sb[2] - sb[0]
    draw.text(((W - sw) // 2, cy + 32), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(220 * alpha_f)))


def draw_caption(draw, fonts, t_sec):
    active = None
    alpha = 0.0
    for t0, t1, txt in CAPTIONS:
        if t0 - 0.08 <= t_sec <= t1 + 0.10:
            active = txt
            a_in  = smoothstep(t0 - 0.08, t0 + 0.08, t_sec)
            a_out = 1.0 - smoothstep(t1 - 0.06, t1 + 0.10, t_sec)
            alpha = min(a_in, a_out)
            break
    if not active or alpha <= 0.01:
        return

    # Auto-wrap cleanly to max 2 balanced lines within 920px safe zone
    max_w = 920
    words = active.split()
    lines = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        bw = draw.textbbox((0, 0), cand, font=fonts["cap"])[2]
        if bw <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    # Balance 2 lines visually if last line is a single short orphan word
    if len(lines) == 2 and len(lines[1].split()) == 1 and len(lines[0].split()) >= 4:
        w0 = lines[0].split()
        lines = [" ".join(w0[:-1]), w0[-1] + " " + lines[1]]

    line_h = 50
    total_h = len(lines) * line_h
    widths = [draw.textbbox((0, 0), ln, font=fonts["cap"])[2] for ln in lines]
    pill_w = max(widths) + 64
    pill_h = total_h + 32
    px0 = (W - pill_w) // 2
    py0 = 1580 - pill_h // 2

    # Borderless soft-shadow pill (zero neon stroke!)
    draw.rounded_rectangle((px0, py0, px0 + pill_w, py0 + pill_h), radius=24,
                           fill=(*C_PILL_BG[:3], int(C_PILL_BG[3] * alpha)))
    for i, ln in enumerate(lines):
        lw = widths[i]
        lx = (W - lw) // 2
        ly = py0 + 16 + i * line_h
        draw.text((lx, ly + 2), ln, font=fonts["cap"], fill=(0, 0, 0, int(170 * alpha)))
        draw.text((lx, ly), ln, font=fonts["cap"], fill=(*C_WHITE, int(252 * alpha)))


def composite_frame(base_rgb, meta, fonts, vig_mask):
    t = float(meta["t"])
    live_tj = float(meta["liveTjC"])
    wick_p  = float(meta["wickProgress"])
    plug_p  = float(meta["plugProgress"])
    pts     = meta["pts"]

    img = Image.fromarray(base_rgb, "RGB").convert("RGBA")
    img.alpha_composite(vig_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # 1. Persistent minimalist watermark (fades gently into centered outro at 70.2s)
    wm_a = smoothstep(0.25, 1.00, t) * (1.0 - smoothstep(69.80, 70.50, t))
    draw_watermark(draw, fonts, wm_a)

    # 2. Act 1 Callouts (Full 4L Buck PCB -> Levitating Gold QFN Underside!)
    a_act1a = smoothstep(0.80, 1.40, t) * (1.0 - smoothstep(4.20, 4.80, t))
    if a_act1a > 0.01:
        px, py = pts["DIE"]
        draw_cad_callout(draw, fonts, (px, py), (620, 430),
                         "QFN-32 · 5V/3A BUCK", "2.5 W DISSIPATION", C_GOLD, a_act1a, align="left")

    a_act1b = smoothstep(5.40, 6.10, t) * (1.0 - smoothstep(9.90, 10.45, t))
    if a_act1b > 0.01:
        ux, uy = pts["EPAD_U"]
        draw_cad_callout(draw, fonts, (ux, uy), (54, 240),
                         "EXPOSED GOLD THERMAL PAD", "3.4×3.4 mm · PRIMARY HEAT PATH", C_GOLD, a_act1b, align="left")
        gx, gy = pts["VIA_C"]
        draw_cad_callout(draw, fonts, (gx, gy), (590, 1345),
                         "PCB THERMAL LAND", "0 VIAS UNDERNEATH", C_CORAL, a_act1b, align="left")

    # 3. Act 2 Callouts (0-Via FR-4 Thermal Blanket Trap -> 132.5 C!)
    a_fr4 = smoothstep(13.00, 13.70, t) * (1.0 - smoothstep(26.80, 27.45, t))
    if a_fr4 > 0.01:
        # Point cleanly to FR-4 laminate core & glowing trapped silicon die
        draw_cad_callout(draw, fonts, (310, 1040), (54, 1370),
                         "1.60 mm FR-4 CORE", "k = 0.30 W/m·K · INSULATOR", C_AMBER, a_fr4, align="left")
        dx, dy = pts["DIE"]
        a_die_hot = smoothstep(19.00, 20.00, t) * (1.0 - smoothstep(26.80, 27.45, t))
        if a_die_hot > 0.01:
            draw_cad_callout(draw, fonts, (dx, dy), (54, 460),
                             "TRAPPED SILICON DIE", "T_j = 132.5 °C · OVER LIMIT", C_CORAL, a_die_hot, align="left")

    # 4. Act 3 Callouts (3x3 Cu Via Array Drilling & -34 C Cooling!)
    a_via = smoothstep(28.40, 29.20, t) * (1.0 - smoothstep(42.20, 42.90, t))
    if a_via > 0.01:
        vx, vy = pts["VIA_R"]
        draw_cad_callout(draw, fonts, (vx, vy), (54, 460),
                         "3×3 COPPER THERMAL VIAS", "Ø 0.30 mm · 1.0 mm PITCH", C_EMERALD, a_via, align="left")
        a_cool = smoothstep(35.00, 35.80, t) * (1.0 - smoothstep(42.20, 42.90, t))
        if a_cool > 0.01:
            draw_cad_callout(draw, fonts, (780, 1175), (510, 1390),
                             "L2-L4 GND PLANES", "R_th: 461 to 16.8 °C/W", C_EMERALD, a_cool, align="left")

    # 5. Act 4 Callouts (Macro Open-Via Solder Wicking -> Bottom-Tented & Epoxy-Plugged Fix!)
    a_wick = smoothstep(46.80, 47.60, t) * (1.0 - smoothstep(53.20, 53.75, t))
    if a_wick > 0.01:
        sx, sy = pts["SOLDER"]
        draw_cad_callout(draw, fonts, (sx + 48, sy + 18), (54, 440),
                         "SOLDER VOIDS UNDER DIE", "CAPILLARY DRAIN IN REFLOW", C_CORAL, a_wick, align="left")
        vx, vy = pts["VIA_C"]
        draw_cad_callout(draw, fonts, (vx, vy + 20), (54, 1410),
                         "MOLTEN SOLDER WICKING", "OPEN UNTENTED BARRELS", C_CORAL, a_wick, align="left")

    a_plug = smoothstep(55.20, 56.00, t) * (1.0 - smoothstep(61.50, 62.10, t))
    if a_plug > 0.01:
        sx, sy = pts["SOLDER"]
        draw_cad_callout(draw, fonts, (sx + 70, sy + 12), (54, 440),
                         "FLAT VOID-FREE JOINT", "PLANARIZED VIPPO CAP", C_EMERALD, a_plug, align="left")
        tx, ty = pts["TENT"]
        draw_cad_callout(draw, fonts, (tx, ty - 6), (54, 1410),
                         "EPOXY PLUG + BOTTOM TENT", "IPC-4761 TYPE VII SEAL", C_EMERALD, a_plug, align="left")

    # 6. Floating JESD51 T_j Temperature Curve Card (Acts 2-3: 12.2..42.9s)
    a_tcard = smoothstep(12.20, 13.00, t) * (1.0 - smoothstep(42.30, 43.00, t))
    draw_thermal_curve_card(draw, fonts, t, live_tj, a_tcard)

    # 7. Floating IPC-7525B SMT Reflow & 60% Window-Pane Grid Card (Act 4: 44.0..62.0s)
    a_scard = smoothstep(44.00, 44.80, t) * (1.0 - smoothstep(61.40, 62.10, t))
    draw_smt_reflow_card(draw, fonts, t, wick_p, plug_p, a_scard)

    # 8. Act 5 IPC-7525B Design Rule Card (62.2..70.1s)
    a_rule = smoothstep(62.20, 63.00, t) * (1.0 - smoothstep(69.50, 70.20, t))
    draw_design_rule_card(draw, fonts, a_rule)

    # 9. Act 5 Clean Centered Brand Outro (70.1..73.5s)
    a_outro = smoothstep(70.10, 70.90, t)
    draw_outro(draw, fonts, a_outro)

    # 10. Crisp Borderless Soft-Shadow Pill Captions
    draw_caption(draw, fonts, t)

    img.alpha_composite(ov)
    return np.asarray(img.convert("RGB"), dtype=np.uint8)


def read_wav_mono(path, target_sr=48000):
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        arr = arr.reshape(-1, nch).mean(axis=1)
    if sr != target_sr:
        n_out = int(round(len(arr) * (target_sr / sr)))
        xp = np.linspace(0.0, 1.0, len(arr), dtype=np.float32)
        x  = np.linspace(0.0, 1.0, n_out, dtype=np.float32)
        arr = np.interp(x, xp, arr).astype(np.float32)
    return arr


def synth_subtle_bed_and_sfx(sr=48000):
    """Restrained, broadcast-grade studio room bed & tactile mechanical micro-SFX."""
    n = int(round(DURATION * sr))
    t = np.arange(n, dtype=np.float32) / sr

    # Very subtle warm studio harmonic pad (D2/A2/F#3 low-pass breathing) at -34 dB
    bed = (0.011 * np.sin(2.0 * np.pi * 73.42 * t)
           + 0.007 * np.sin(2.0 * np.pi * 110.00 * t)
           + 0.004 * np.sin(2.0 * np.pi * 146.83 * t) * (0.7 + 0.3 * np.sin(2.0 * np.pi * 0.14 * t)))
    env = np.clip(t / 1.8, 0.0, 1.0) * np.clip((DURATION - t) / 2.2, 0.0, 1.0)
    left  = bed * env
    right = bed * env * (0.98 + 0.02 * np.sin(2.0 * np.pi * 0.11 * t))

    def add_tone_ping(t0, dur, f0, f1, amp, pan=0.0):
        i0 = int(round(t0 * sr))
        m = int(round(dur * sr))
        if i0 < 0 or i0 + m > n:
            return
        lt = np.arange(m, dtype=np.float32) / sr
        freq = f0 + (f1 - f0) * (lt / dur)
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        e = np.sin(np.pi * lt / dur) ** 1.5
        sig = np.sin(phase) * e * amp
        left[i0:i0 + m]  += sig * (1.0 - max(0.0, pan))
        right[i0:i0 + m] += sig * (1.0 + min(0.0, pan))

    def add_soft_whoosh(t0, dur, amp):
        i0 = int(round(t0 * sr))
        m = int(round(dur * sr))
        if i0 < 0 or i0 + m > n:
            return
        rng = np.random.default_rng(int(t0 * 1000))
        noise = rng.standard_normal(m).astype(np.float32)
        # Simple 2-pass moving average lowpass for warm velvety studio air sweep
        k = 28
        ker = np.ones(k, dtype=np.float32) / k
        smooth = np.convolve(np.convolve(noise, ker, mode="same"), ker, mode="same")
        lt = np.arange(m, dtype=np.float32) / sr
        e = np.sin(np.pi * lt / dur) ** 2.0
        sig = smooth * e * amp
        left[i0:i0 + m]  += sig * 0.95
        right[i0:i0 + m] += sig * 1.05

    # Tactile, restrained micro-SFX synced to physical CAD events
    add_soft_whoosh(4.30, 1.30, 0.14)    # QFN levitation & flip
    add_soft_whoosh(10.50, 1.20, 0.14)   # Cross-section plunge
    add_tone_ping(23.50, 0.90, 220, 196, 0.045)  # Subtle low thermal warning swell at 132.5 C
    add_soft_whoosh(27.90, 1.80, 0.12)   # 3x3 copper thermal via drilling/plating
    add_tone_ping(34.50, 0.70, 392, 523, 0.045)  # Crisp calm cooling chime (-34 C)
    add_soft_whoosh(46.00, 1.40, 0.11)   # Molten solder wicking transition
    add_tone_ping(54.80, 0.75, 440, 587, 0.048)  # Clean epoxy plug + void-free lock
    add_tone_ping(62.20, 0.85, 523, 659, 0.045)  # IPC-7525B design rule card settle

    return left, right


def build_master_audio():
    sr = 48000
    n = int(round(DURATION * sr))
    left, right = synth_subtle_bed_and_sfx(sr)

    # Voice-over mono centered with gentle studio presence
    vo = np.zeros(n, dtype=np.float32)
    for fname, t0 in VO_CLIPS:
        fpath = os.path.join(AUDIO_DIR, fname)
        clip = read_wav_mono(fpath, sr)
        i0 = int(round(t0 * sr))
        end = min(n, i0 + len(clip))
        vo[i0:end] += clip[:end - i0]

    # Subtle sidechain ducking on bed when voice speaks
    vo_env = np.convolve(np.abs(vo), np.ones(4800, dtype=np.float32) / 4800.0, mode="same")
    duck = 1.0 - np.clip(vo_env * 6.5, 0.0, 0.55)
    mix_l = left * duck + vo * 0.92
    mix_r = right * duck + vo * 0.92

    # Soft peak safety limit before EBU R128 loudness normalization
    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    if peak > 0.95:
        mix_l *= 0.95 / peak
        mix_r *= 0.95 / peak

    inter = np.empty(n * 2, dtype=np.int16)
    inter[0::2] = np.clip(mix_l * 32767.0, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(mix_r * 32767.0, -32768, 32767).astype(np.int16)

    raw_wav = "/tmp/therm_v3_raw_mix.wav"
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(inter.tobytes())

    master_m4a = "/tmp/therm_v3_master.m4a"
    cmd = [
        FFMPEG_BIN, "-y", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14:TP=-1.5:LRA=8",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        master_m4a,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return master_m4a


def run_preview():
    out_dir = "/tmp/therm_comp_kf"
    os.makedirs(out_dir, exist_ok=True)
    fonts = load_fonts()
    vig = make_vignette_mask()

    # 6 key composited frames spanning ALL 5 ACTS + IPC-7525B Design Rule Card!
    samples = [
        ( 7.50, "01_act1_qfn_flip"),
        (24.50, "02_act2_132c_trap"),
        (39.50, "03_act3_3x3_cool"),
        (50.50, "04_act4_wicking"),
        (59.00, "05_act4_plugged"),
        (66.00, "06_act5_rule_card"),
    ]
    thumbs = []
    for ts, name in samples:
        ppm = os.path.join(out_dir, f"{name}_raw.ppm")
        res = subprocess.run([RENDER_BIN, "--keyframe", f"{ts:.3f}", ppm, str(W), str(H)],
                             check=True, capture_output=True, text=True)
        meta = json.loads(res.stdout.strip().splitlines()[-1])
        base = np.asarray(Image.open(ppm), dtype=np.uint8)
        comp = composite_frame(base, meta, fonts, vig)
        jpg = os.path.join(out_dir, f"{name}.jpg")
        im = Image.fromarray(comp, "RGB")
        im.save(jpg, quality=92)
        thumbs.append(im.resize((360, 640), Image.LANCZOS))
        print(f"Previewed {jpg} (T_j={meta['liveTjC']} C)")

    sheet = Image.new("RGB", (360 * 3, 640 * 2))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 3) * 360, (i // 3) * 640))
    sheet_path = os.path.join(out_dir, "comp_sheet_6.jpg")
    sheet.save(sheet_path, quality=92)
    print(f"Saved {sheet_path}")


def run_production():
    t_start = time.time()
    print(f"[1/4] Mastering EBU R128 -14 LUFS stereo audio ({DURATION:.2f}s)...", flush=True)
    master_m4a = build_master_audio()

    print(f"[2/4] Computing exact 3D world-to-screen anchors for {N_FRAMES} frames...", flush=True)
    anc_res = subprocess.run(
        [RENDER_BIN, "--anchors", str(FPS), str(N_FRAMES), str(W), str(H)],
        check=True, capture_output=True, text=True,
    )
    anchors = [json.loads(ln) for ln in anc_res.stdout.splitlines() if ln.strip()]
    if len(anchors) != N_FRAMES:
        raise RuntimeError(f"Expected {N_FRAMES} anchors, got {len(anchors)}")

    print(f"[3/4] Launching C++ OpenMP renderer ({N_FRAMES} frames @ {W}x{H} {FPS}fps) + FFmpeg H.264 High...", flush=True)
    fonts = load_fonts()
    vig = make_vignette_mask()
    frame_bytes = W * H * 3

    rend_proc = subprocess.Popen(
        [RENDER_BIN, "--stream", str(FPS), "0", str(N_FRAMES), str(W), str(H)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        bufsize=frame_bytes * 2,
    )
    ff_proc = subprocess.Popen(
        [
            FFMPEG_BIN, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
            "-i", master_m4a,
            "-c:v", "libx264", "-preset", "medium", "-crf", "17",
            "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", "-shortest",
            OUT_MP4,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    try:
        for i in range(N_FRAMES):
            chunks = []
            rem = frame_bytes
            while rem > 0:
                chunk = rend_proc.stdout.read(rem)
                if not chunk:
                    raise RuntimeError(f"EOF from renderer at frame {i} (missing {rem} bytes)")
                chunks.append(chunk)
                rem -= len(chunk)
            raw = b"".join(chunks) if len(chunks) > 1 else chunks[0]
            base = np.frombuffer(raw, dtype=np.uint8).reshape((H, W, 3))
            comp = composite_frame(base, anchors[i], fonts, vig)
            ff_proc.stdin.write(comp.tobytes())
            if (i + 1) % 150 == 0 or i == N_FRAMES - 1:
                el = time.time() - t_start
                fps_eff = (i + 1) / max(el, 1e-3)
                eta = (N_FRAMES - (i + 1)) / max(fps_eff, 1e-3)
                print(f"  Frame {i+1:4d}/{N_FRAMES} ({100.0*(i+1)/N_FRAMES:5.1f}%) · {fps_eff:.2f} fps · elapsed {el:.1f}s · ETA {eta:.0f}s", flush=True)
    finally:
        ff_proc.stdin.close()
        rend_proc.stdout.close()

    r_rc = rend_proc.wait()
    f_err = ff_proc.stderr.read().decode("utf-8", errors="replace")
    f_rc = ff_proc.wait()
    if r_rc != 0:
        raise RuntimeError(f"render_therm_v3 exited with {r_rc}")
    if f_rc != 0:
        raise RuntimeError(f"ffmpeg exited with {f_rc}:\n{f_err[-2000:]}")

    sz_mb = os.path.getsize(OUT_MP4) / (1024.0 * 1024.0)
    print(f"[4/4] DONE! Wrote {OUT_MP4} ({sz_mb:.2f} MB) in {time.time() - t_start:.1f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 6 composited inspection keyframes")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
