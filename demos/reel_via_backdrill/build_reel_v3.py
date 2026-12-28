#!/usr/bin/env python3
"""
SMTInsider Cinema-CAD v3 — Luxury Hardware Studio Reel Compositor & Mastering Engine
Topic: Via Stubs & Controlled-Depth Backdrilling (1080x1920, 30 fps, 61.50 s)

Design Standard:
- Photoreal 4K-textured 36x24x2.60 mm 8-layer PCIe Gen5 PCB on anodized CNC rails
- Seamless macro dive into 8-layer metallurgical cross-section + faceted Kyocera carbide bit
- ZERO neon arcade boxes, ZERO cartoon balls, ZERO squiggles
- Inter + JetBrains Mono luxury typography (gerber.files warm satin-gold on deep obsidian)
- Single-curve minimalist |S21|(f) VNA instrument card with live tracking dot
- gerber.files-exact soft-shadowed dark caption pill (2-3 words, warm gold active word)
- Broadcast -14.1 LUFS stereo audio with physical CNC spindle & RF resonance micro-SFX
"""

import argparse
import json
import math
import os
import subprocess
import time
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
DURATION = 61.50
N_FRAMES = int(round(DURATION * FPS))  # 1845 frames

ROOT = "/home/user/pdf"
REEL_DIR = os.path.join(ROOT, "demos", "reel_via_backdrill")
AUDIO_DIR = os.path.join(REEL_DIR, "audio")
FFMPEG = "/tmp/c2v-bin/ffmpeg"
RENDERER_BIN = "/tmp/render_via_v3"
ANCHORS_PATH = "/tmp/via_v3_anchors.jsonl"

# Exact physics constants (verified against src/engine/calculators/ext_via_stitching.js)
C_MM_GHZ = 299.792458
ER_EFF = 4.2
MAX_DRILL_Y = 0.34
L_STUB_INIT_MM = 2.20
L_STUB_FINAL_MM = 0.20

VOICE_CLIPS = [
    ("vo_01_hook.wav",      0.20),
    ("vo_02_stub.wav",      7.60),
    ("vo_03_physics.wav",  21.25),
    ("vo_04_backdrill.wav",37.20),
    ("vo_05_rule.wav",     54.80),
]

# Crisp 2-3 word gerber.files-paced caption phrases synced verbatim to WAV speech bursts
CAPTION_PHRASES = [
    # vo_01_hook.wav @ 0.20s
    (0.22,  1.25, ["This", "tiny", "piece"]),
    (1.25,  2.30, ["of", "unused", "copper"]),
    (2.30,  3.16, ["inside", "a", "via"]),
    (3.50,  4.80, ["can", "completely", "destroy"]),
    (4.80,  6.02, ["a", "32 Gbps", "signal."]),
    (6.40,  7.10, ["Here", "is", "why."]),

    # vo_02_stub.wav @ 7.60s
    (7.62,  9.30, ["A", "through-hole", "via"]),
    (9.30, 10.75, ["spans", "all", "8", "layers"]),
    (10.75, 12.14, ["of", "this", "2.6 mm", "board."]),
    (13.20, 14.86, ["Your", "signal", "exits", "L3,"]),
    (15.24, 16.70, ["yet", "2.2 mm", "of"]),
    (16.70, 18.06, ["unused", "copper", "remains."]),
    (18.78, 20.54, ["That", "is", "a", "via", "stub."]),

    # vo_03_physics.wav @ 21.25s
    (21.27, 22.85, ["At", "high", "frequencies,"]),
    (22.85, 24.73, ["it", "acts", "like", "an", "antenna."]),
    (24.91, 26.10, ["Energy", "leaks", "down,"]),
    (26.10, 27.11, ["bounces", "off", "the", "bottom,"]),
    (27.31, 29.75, ["and", "returns", "180°", "inverted."]),
    (30.41, 32.00, ["At", "16.6 GHz,"]),
    (32.00, 34.10, ["it", "carves", "an", "18 dB", "notch"]),
    (34.10, 36.45, ["through", "PCIe", "Gen 5."]),

    # vo_04_backdrill.wav @ 37.20s
    (37.20, 39.58, ["The", "fix:", "backdrilling."]),
    (40.30, 41.75, ["From", "the", "bottom", "side,"]),
    (41.75, 43.10, ["a", "carbide", "bit"]),
    (43.10, 44.38, ["removes", "the", "unused", "barrel,"]),
    (44.66, 46.20, ["stopping", "0.2 mm"]),
    (46.20, 47.80, ["below", "Layer", "3."]),
    (48.64, 50.10, ["The", "resonance", "jumps"]),
    (50.10, 51.62, ["past", "180 GHz,"]),
    (51.90, 54.18, ["and", "the", "signal", "clears."]),
]

# Inter + JetBrains Mono studio fonts
F_INTER_B  = "/tmp/ttf/Inter-Bold.ttf"
F_INTER_SB = "/tmp/ttf/Inter-SemiBold.ttf"
F_INTER_M  = "/tmp/ttf/Inter-Medium.ttf"
F_INTER_R  = "/tmp/ttf/Inter-Regular.ttf"
F_MONO_B   = "/tmp/ttf/JetBrainsMono-Bold.ttf"
F_MONO_M   = "/tmp/ttf/JetBrainsMono-Medium.ttf"
F_MONO_R   = "/tmp/ttf/JetBrainsMono-Regular.ttf"

def load_fonts():
    return {
        "watermark": ImageFont.truetype(F_MONO_M,   20),
        "vna_big":   ImageFont.truetype(F_MONO_B,   52),
        "vna_mid":   ImageFont.truetype(F_MONO_M,   26),
        "vna_sm":    ImageFont.truetype(F_MONO_R,   19),
        "cad_lbl":   ImageFont.truetype(F_MONO_B,   21),
        "cad_sub":   ImageFont.truetype(F_INTER_M,  19),
        "cap":       ImageFont.truetype(F_INTER_B,  50),
        "rule_tag":  ImageFont.truetype(F_MONO_M,   21),
        "rule_big":  ImageFont.truetype(F_INTER_SB, 38),
        "rule_sub":  ImageFont.truetype(F_INTER_R,  24),
        "outro_lg":  ImageFont.truetype(F_INTER_B,  58),
        "outro_sm":  ImageFont.truetype(F_MONO_M,   22),
    }

def clamp(x, a, b):
    return a if x < a else (b if x > b else x)

def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def calc_live_stub_mm(drilled_up_to_y):
    if drilled_up_to_y <= -1.30:
        return L_STUB_INIT_MM
    frac = clamp((drilled_up_to_y - (-1.30)) / (MAX_DRILL_Y - (-1.30)), 0.0, 1.0)
    return L_STUB_INIT_MM + (L_STUB_FINAL_MM - L_STUB_INIT_MM) * frac

def calc_f_res_ghz(l_stub_mm):
    return C_MM_GHZ / (4.0 * max(l_stub_mm, 0.05) * math.sqrt(ER_EFF))

def s21_db(freq_ghz, f_res_ghz, notch_strength):
    base = -0.15 - 0.024 * freq_ghz
    bw = max(1.15, f_res_ghz * 0.085)
    delta = (freq_ghz - f_res_ghz) / bw
    notch = -17.95 * notch_strength / (1.0 + delta * delta)
    return max(-24.0, base + notch)

def draw_tracked_text(draw, xy, text, font, fill, tracking=2.0):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking

def draw_watermark(draw, fonts, alpha_scale=1.0):
    """Whisper-quiet gerber.files-exact top-left satin gold emblem (ZERO clutter!)."""
    if alpha_scale <= 0.01:
        return
    a = int(205 * alpha_scale)
    gold = (198, 166, 108, a)
    cx, cy = 72, 134
    draw.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), outline=gold, width=2)
    draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=gold)
    draw_tracked_text(draw, (94, 123), "SMTINSIDER", fonts["watermark"], gold, tracking=4.5)

def draw_minimal_vna_card(overlay, draw, fonts, t, drilled_y):
    """
    gerber_21s.jpg-inspired luxury single-curve floating VNA instrument card:
    - Thin 1px muted satin-gold border, deep matte charcoal glass, soft shadow
    - ONE big clean readout (f_res & notch dB), ONE smooth curve + bright white tracking dot
    - ZERO arcade badges, ZERO heavy grid spam!
    """
    a = smoothstep(21.25, 22.15, t) * (1.0 - smoothstep(54.00, 54.80, t))
    if a <= 0.01:
        return

    l_stub = calc_live_stub_mm(drilled_y)
    f_res = calc_f_res_ghz(l_stub)
    is_clean = (f_res > 40.0)
    notch_ramp = smoothstep(23.50, 30.80, t)
    stub_factor = clamp((l_stub - 0.18) / 0.65, 0.0, 1.0)
    notch_strength = notch_ramp * stub_factor

    x0, y0, x1, y1 = 104, 178, W - 104, 466

    # Soft studio drop shadow behind glass card
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((x0 + 4, y0 + 12, x1 + 4, y1 + 12), radius=24, fill=(0, 0, 0, int(105 * a)))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
    overlay.alpha_composite(sh)

    # Matte translucent obsidian card with single delicate 1.5px satin rim
    rim = (130, 214, 170, int(130 * a)) if is_clean else (206, 176, 118, int(118 * a))
    draw.rounded_rectangle((x0, y0, x1, y1), radius=24, fill=(10, 15, 13, int(204 * a)), outline=rim, width=2)

    # Top-left BIG crisp metric readout (EXACT gerber.files 106 °C layout!)
    f_str = f"{f_res:.0f} GHz" if f_res >= 99.5 else f"{f_res:.1f} GHz"
    big_col = (146, 232, 184, int(252 * a)) if is_clean else (246, 224, 186, int(252 * a))
    draw.text((x0 + 36, y0 + 24), f_str, font=fonts["vna_big"], fill=big_col)

    # Subtle secondary dB & stub telemetry aligned cleanly to the right (no clutter!)
    if f_res <= 32.0 and notch_strength > 0.30:
        db_val = s21_db(f_res, f_res, notch_strength)
        sub_col = (232, 118, 104, int(245 * a))
        right_top = f"{db_val:+.1f} dB  |S21|"
    else:
        db_val = s21_db(16.0, f_res, notch_strength)
        sub_col = (142, 228, 180, int(245 * a)) if is_clean else (216, 188, 136, int(235 * a))
        right_top = f"{db_val:+.1f} dB  @ 16 GHz"
    rw1 = draw.textlength(right_top, font=fonts["vna_mid"])
    draw.text((x1 - 36 - rw1, y0 + 28), right_top, font=fonts["vna_mid"], fill=sub_col)

    right_bot = f"stub {l_stub:.2f} mm  ·  Dk 4.2"
    rw2 = draw.textlength(right_bot, font=fonts["vna_sm"])
    draw.text((x1 - 36 - rw2, y0 + 62), right_bot, font=fonts["vna_sm"], fill=(146, 166, 156, int(215 * a)))

    # Ultra-clean single-curve plot area (ZERO heavy grid!)
    px0, py0, px1, py1 = x0 + 38, y0 + 114, x1 - 38, y1 - 40
    pw_px = px1 - px0
    ph_px = py1 - py0

    def f2x(f): return px0 + (f / 32.0) * pw_px
    def db2y(db): return py0 + ((-db) / 22.0) * ph_px

    # Clean 0 dB baseline & subtle -18 dB reference hairlines
    draw.line((px0, py0, px1, py0), fill=(160, 182, 170, int(52 * a)), width=1)
    draw.line((px0, py1, px1, py1), fill=(160, 182, 170, int(44 * a)), width=1)

    # Subtle dashed 16 GHz PCIe Gen5 Nyquist marker (matching gerber.files's dashed 220 °C line!)
    x16 = f2x(16.0)
    for sy in range(int(py0), int(py1), 11):
        draw.line((x16, sy, x16, min(sy + 5, int(py1))), fill=(235, 182, 108, int(155 * a)), width=2)
    nyq = "16 GHz Nyquist"
    nw = draw.textlength(nyq, font=fonts["vna_sm"])
    draw.text((x16 - nw / 2, py1 + 10), nyq, font=fonts["vna_sm"], fill=(224, 180, 112, int(210 * a)))
    draw.text((px0, py1 + 10), "0", font=fonts["vna_sm"], fill=(130, 150, 140, int(175 * a)))
    w32 = draw.textlength("32 GHz", font=fonts["vna_sm"])
    draw.text((px1 - w32, py1 + 10), "32 GHz", font=fonts["vna_sm"], fill=(130, 150, 140, int(175 * a)))

    # Faint ideal reference curve underneath
    if not is_clean and notch_strength > 0.15:
        ref_pts = [(f2x(f), db2y(s21_db(f, 182.9, 0.0))) for f in np.linspace(0, 32, 80)]
        draw.line(ref_pts, fill=(175, 198, 186, int(52 * a)), width=2)

    # Main live |S21|(f) curve — clean satin amber-coral -> clean emerald-ivory (ZERO thick neon glow!)
    freqs = np.linspace(0.0, 32.0, 180)
    pts = [(f2x(float(f)), db2y(s21_db(float(f), f_res, notch_strength))) for f in freqs]
    c_line = (128, 226, 174, int(248 * a)) if is_clean else (
        (236, 114, 96, int(250 * a)) if notch_strength > 0.35 else (238, 180, 108, int(245 * a))
    )
    draw.line(pts, fill=c_line, width=4, joint="curve")

    # Crisp white tracking dot (EXACT gerber.files signature detail!)
    dot_f = f_res if f_res <= 31.6 else 16.0
    dx, dy = f2x(dot_f), db2y(s21_db(dot_f, f_res, notch_strength))
    draw.ellipse((dx - 11, dy - 11, dx + 11, dy + 11), fill=(255, 255, 255, int(55 * a)))
    draw.ellipse((dx - 6, dy - 6, dx + 6, dy + 6), fill=(255, 255, 255, int(255 * a)))

def draw_architectural_callout(draw, fonts, anchor_xy, label_xy, title, subtitle, color_rgb, alpha, align_right=False):
    """Minimalist frameless CAD hairline leader + crisp engineering typography (ZERO boxy clutter!)."""
    if alpha <= 0.02:
        return
    ax, ay = anchor_xy
    lx, ly = label_xy
    a = int(255 * alpha)
    r, g, b = color_rgb

    tw = draw.textlength(title, font=fonts["cad_lbl"])
    sw = draw.textlength(subtitle, font=fonts["cad_sub"]) if subtitle else 0
    bw = max(tw, sw)

    tx = lx - bw if align_right else lx
    line_end_x = tx + bw if align_right else tx
    # Clean horizontal architectural underline under title
    draw.line([(tx, ly + 2), (tx + bw, ly + 2)], fill=(r, g, b, int(155 * alpha)), width=1)
    # Clean angled leader from exact 3D feature dot -> underline end
    edge_x = tx if (ax < tx) else (tx + bw if ax > tx + bw else clamp(ax, tx, tx + bw))
    draw.line([(ax, ay), (edge_x, ly + 2)], fill=(r, g, b, int(175 * alpha)), width=2)
    # Pinpoint studio target dot
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(255, 255, 255, a), outline=(r, g, b, a), width=2)

    draw.text((tx, ly - 24), title, font=fonts["cad_lbl"], fill=(244, 246, 242, a))
    if subtitle:
        draw.text((tx, ly + 8), subtitle, font=fonts["cad_sub"], fill=(r, g, b, int(225 * alpha)))

def draw_stub_dim(draw, fonts, top_xy, bot_xy, text, alpha):
    if alpha <= 0.02:
        return
    a = int(255 * alpha)
    col = (232, 126, 108, a)
    x = max(top_xy[0], bot_xy[0]) + 46
    y0, y1 = top_xy[1], bot_xy[1]
    if y1 - y0 < 30:
        return
    draw.line((x - 14, y0, x + 8, y0), fill=col, width=2)
    draw.line((x - 14, y1, x + 8, y1), fill=col, width=2)
    draw.line((x, y0, x, y1), fill=col, width=2)
    draw.polygon([(x, y0), (x - 5, y0 + 12), (x + 5, y0 + 12)], fill=col)
    draw.polygon([(x, y1), (x - 5, y1 - 12), (x + 5, y1 - 12)], fill=col)
    my = 0.5 * (y0 + y1)
    draw.text((x + 18, my - 12), text, font=fonts["cad_lbl"], fill=(246, 224, 214, a))

def draw_scene_callouts(draw, fonts, t, pts):
    """Sparse, surgical, museum-grade architectural CAD labels (max 2 at once!)."""
    # Act 2: L1 / L3 architectural tags (10.5 - 20.8s)
    a_io = smoothstep(10.5, 11.4, t) * (1.0 - smoothstep(20.4, 21.0, t))
    if a_io > 0.01:
        draw_architectural_callout(draw, fonts, pts["L1"], (68, 520), "L1  TOP SIGNAL", "32 Gbps Incident",
                                   (232, 192, 122), a_io, align_right=False)
        draw_architectural_callout(draw, fonts, pts["L3"], (W - 68, 520), "L3  STRIPLINE EXIT", "Inner Signal Layer",
                                   (232, 192, 122), a_io, align_right=True)

    # Act 2: 2.20 mm STUB vertical dimension line (15.2 - 20.8s)
    a_st = smoothstep(15.2, 16.0, t) * (1.0 - smoothstep(20.4, 21.0, t))
    if a_st > 0.01:
        draw_stub_dim(draw, fonts, pts["STUB_T"], pts["STUB_B"], "2.20 mm STUB", a_st)

    # Act 3: 180-deg reflection + destructive phase cancellation (25.4 - 36.6s)
    a_ref = smoothstep(25.4, 26.2, t) * (1.0 - smoothstep(36.2, 36.9, t))
    if a_ref > 0.01:
        draw_architectural_callout(draw, fonts, pts["STUB"], (68, 1465), "180° REFLECTION", "Quarter-Wave Stub",
                                   (232, 124, 108), a_ref, align_right=False)
        draw_architectural_callout(draw, fonts, pts["L3"], (W - 68, 1465), "PHASE CANCELLATION", "-18.5 dB @ 16.6 GHz",
                                   (232, 190, 118), a_ref, align_right=True)

    # Act 4a: Bottom-up precision carbide drill (40.5 - 48.0s)
    a_dr = smoothstep(40.5, 41.3, t) * (1.0 - smoothstep(47.6, 48.4, t))
    if a_dr > 0.01:
        dx, dy = pts["DRILL"]
        dy = clamp(dy, 1100, 1410)
        draw_architectural_callout(draw, fonts, (dx + 24, dy), (W - 68, 1435), "Ø 0.50 mm CARBIDE",
                                   "+0.25 mm Oversize · Bottom-Up", (232, 196, 126), a_dr, align_right=True)

    # Act 4b: 0.20 mm residual + clean signal payoff (48.8 - 54.4s)
    a_res = smoothstep(48.8, 49.6, t) * (1.0 - smoothstep(54.0, 54.6, t))
    if a_res > 0.01:
        draw_architectural_callout(draw, fonts, pts["RESID"], (68, 1465), "0.20 mm RESIDUAL",
                                   "f_res = 182.9 GHz", (134, 224, 174), a_res, align_right=False)
        draw_architectural_callout(draw, fonts, pts["L3"], (W - 68, 1465), "CLEAN L3 CHANNEL",
                                   "-0.5 dB @ 16 GHz", (134, 224, 174), a_res, align_right=True)

def draw_luxury_captions(overlay, draw, fonts, t):
    """
    EXACT gerber.files caption capsule (look at gerber_21s.jpg & gerber_27s.jpg!):
    - Matte deep charcoal pill, soft Gaussian drop shadow, ZERO outline border
    - Inter-Bold 50px, warm satin gold (#F2CA7E) active word, muted sage (#8C9B94) others
    """
    active = None
    for t0, t1, words in CAPTION_PHRASES:
        if t0 <= t <= t1:
            active = (t0, t1, words)
            break
    if active is None:
        return

    t0, t1, words = active
    a = smoothstep(t0, min(t0 + 0.10, t1), t) * (1.0 - smoothstep(max(t0, t1 - 0.10), t1, t))
    if a <= 0.02:
        return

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

    font = fonts["cap"]
    sp_w = draw.textlength(" ", font=font)
    ws = [draw.textlength(w, font=font) for w in words]
    total_w = sum(ws) + sp_w * (len(words) - 1)

    pad_x, pad_y = 40, 22
    box_w = total_w + 2 * pad_x
    box_h = 62 + 2 * pad_y
    cx, cy = W / 2, 1655
    bx0, by0 = cx - box_w / 2, cy - box_h / 2
    bx1, by1 = cx + box_w / 2, cy + box_h / 2

    # Soft studio shadow under pill (gerber.files depth!)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((bx0, by0 + 10, bx1, by1 + 10), radius=24, fill=(0, 0, 0, int(135 * a)))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
    overlay.alpha_composite(sh)

    # Pure matte obsidian pill — NO neon rim!
    draw.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(9, 14, 12, int(236 * a)))

    x = cx - total_w / 2
    y = by0 + pad_y - 2
    for idx, w in enumerate(words):
        if idx == hi_idx:
            col = (242, 202, 126, int(255 * a))   # Warm satin gold (#F2CA7E)
        else:
            col = (142, 158, 150, int(225 * a))   # Muted architectural sage
        draw.text((x, y), w, font=font, fill=col)
        x += ws[idx] + sp_w

def draw_act5_outro(overlay, draw, fonts, t):
    # Minimalist engineering rule card (54.8 - 58.9s)
    a_r = smoothstep(54.8, 55.5, t) * (1.0 - smoothstep(58.5, 59.2, t))
    if a_r > 0.01:
        x0, y0, x1, y1 = 104, 186, W - 104, 412
        draw.rounded_rectangle((x0, y0, x1, y1), radius=24,
                               fill=(10, 15, 13, int(214 * a_r)),
                               outline=(206, 176, 118, int(125 * a_r)), width=2)
        tag = "DESIGN RULE  ·  HIGH-SPEED PCB"
        tw = draw.textlength(tag, font=fonts["rule_tag"])
        draw.text(((W - tw) / 2, y0 + 30), tag, font=fonts["rule_tag"], fill=(214, 182, 118, int(235 * a_r)))

        l1 = "> 10 Gbps:  Backdrill stubs > 0.30 mm"
        w1 = draw.textlength(l1, font=fonts["rule_big"])
        draw.text(((W - w1) / 2, y0 + 86), l1, font=fonts["rule_big"], fill=(246, 248, 244, int(255 * a_r)))

        l2 = "Bit oversize +0.25 mm (+10 mil)  ·  Residual < 0.20 mm"
        w2 = draw.textlength(l2, font=fonts["rule_sub"])
        draw.text(((W - w2) / 2, y0 + 154), l2, font=fonts["rule_sub"], fill=(154, 174, 164, int(230 * a_r)))

    # Clean centered cinema outro (58.7 - 61.5s)
    a_o = smoothstep(58.7, 59.5, t)
    if a_o > 0.01:
        cx, cy = W / 2, H / 2 - 20
        gold = (224, 188, 122, int(245 * a_o))
        draw.ellipse((cx - 34, cy - 140, cx + 34, cy - 72), outline=gold, width=5)
        draw.ellipse((cx - 13, cy - 119, cx + 13, cy - 93), fill=gold)

        w_brand = draw.textlength("SMTINSIDER", font=fonts["outro_lg"])
        draw.text((cx - w_brand / 2, cy - 44), "SMTINSIDER", font=fonts["outro_lg"],
                  fill=(246, 248, 244, int(255 * a_o)))

        sub = "PCB ENGINEERING TOOLKIT 3D"
        ws = draw.textlength(sub, font=fonts["outro_sm"])
        draw.text((cx - ws / 2, cy + 36), sub, font=fonts["outro_sm"],
                  fill=(196, 170, 120, int(225 * a_o)))

def composite_frame(rgb_bytes, frame_idx, anchor, fonts):
    t = anchor["t"]
    pts = anchor["pts"]
    drilled_y = anchor["drilledUpToY"]

    base = Image.frombytes("RGB", (W, H), rgb_bytes).convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    draw_watermark(draw, fonts, 1.0 - smoothstep(58.5, 59.3, t))
    draw_minimal_vna_card(overlay, draw, fonts, t, drilled_y)
    draw_scene_callouts(draw, fonts, t, pts)
    draw_luxury_captions(overlay, draw, fonts, t)
    draw_act5_outro(overlay, draw, fonts, t)

    return Image.alpha_composite(base, overlay).convert("RGB")

# ============================================================================
# Broadcast Stereo Mastering (-14.0 LUFS, 48 kHz)
# ============================================================================
def read_wav_mono_48k(path):
    cmd = [FFMPEG, "-y", "-i", path, "-ac", "1", "-ar", "48000", "-f", "f32le", "pipe:1"]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()

def build_master_audio(out_m4a_path):
    print("[audio] Mastering 48 kHz stereo narration + physical CNC/RF micro-SFX + studio bed...")
    sr = 48000
    n_tot = int(round(DURATION * sr))
    t_arr = np.arange(n_tot, dtype=np.float32) / sr

    voice_L = np.zeros(n_tot, dtype=np.float32)
    voice_env = np.zeros(n_tot, dtype=np.float32)

    for fname, t0 in VOICE_CLIPS:
        sig = read_wav_mono_48k(os.path.join(AUDIO_DIR, fname))
        fade = int(0.01 * sr)
        if len(sig) > 2 * fade:
            sig[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
            sig[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        rms = float(np.sqrt(np.mean(sig ** 2) + 1e-12))
        if rms > 1e-4:
            sig = sig * (0.165 / rms)
        i0 = int(round(t0 * sr))
        i1 = min(n_tot, i0 + len(sig))
        seg = sig[:i1 - i0]
        voice_L[i0:i1] += seg
        voice_env[i0:i1] = np.maximum(voice_env[i0:i1], np.abs(seg))

    win = int(0.18 * sr)
    smooth_env = np.convolve(voice_env, np.ones(win, dtype=np.float32) / win, mode="same")
    duck_gain = 1.0 - 0.55 * np.clip(smooth_env / 0.08, 0.0, 1.0)

    # Warm restrained ambient studio bed (never fights voice!)
    bed_L = np.zeros(n_tot, dtype=np.float32)
    bed_R = np.zeros(n_tot, dtype=np.float32)
    for f0, amp, det in [(73.42, 0.36, 0.00), (110.00, 0.26, 0.12), (164.81, 0.14, 0.24)]:
        lfo = 0.75 + 0.25 * np.sin(2.0 * np.pi * (0.08 + det * 0.04) * t_arr + det * 4.0)
        bed_L += amp * lfo * np.sin(2.0 * np.pi * (f0 - det) * t_arr)
        bed_R += amp * lfo * np.sin(2.0 * np.pi * (f0 + det) * t_arr + 0.5)
    bed_fade = np.clip(t_arr / 1.2, 0.0, 1.0) * np.clip((DURATION - t_arr) / 1.8, 0.0, 1.0)
    bed_L *= 0.028 * duck_gain * bed_fade
    bed_R *= 0.028 * duck_gain * bed_fade

    # Crisp physical micro-SFX
    sfx_L = np.zeros(n_tot, dtype=np.float32)
    sfx_R = np.zeros(n_tot, dtype=np.float32)
    rng = np.random.default_rng(7)

    def add_sfx(t_start, dur, gen_fn, gain=0.07, pan=0.0):
        i0 = int(round(t_start * sr))
        i1 = min(n_tot, i0 + int(round(dur * sr)))
        if i1 <= i0:
            return
        lt = np.arange(i1 - i0, dtype=np.float32) / sr
        sig = gen_fn(lt, dur).astype(np.float32) * gain
        sfx_L[i0:i1] += sig * math.sqrt(0.5 * (1.0 - pan))
        sfx_R[i0:i1] += sig * math.sqrt(0.5 * (1.0 + pan))

    # Subtle optical zoom whoosh at cross-section dive (7.4s)
    def macro_whoosh(lt, d):
        u = lt / d
        env = np.sin(np.pi * u) ** 1.6
        n = rng.normal(0, 1, len(lt)).astype(np.float32)
        air = np.convolve(n, np.ones(24, dtype=np.float32) / 24.0, mode="same")
        tone = np.sin(2 * np.pi * (140 + 260 * u) * lt) * 0.25
        return (air * 0.8 + tone) * env
    add_sfx(7.45, 2.0, macro_whoosh, gain=0.068)

    # Subtle RF resonance low hum during Act 3 standing wave
    add_sfx(24.8, 11.4, lambda lt, d: (0.65 * np.sin(2 * np.pi * 196 * lt) + 0.35 * np.sin(2 * np.pi * 392.4 * lt)) * np.sin(np.pi * lt / d), gain=0.018)

    # Authentic high-speed CNC spindle + precision micro-cutting burr (40.3 - 47.9s)
    def cnc_spindle(lt, d):
        u = lt / d
        env = np.clip(u / 0.14, 0.0, 1.0) * np.clip((1.0 - u) / 0.12, 0.0, 1.0)
        cut = np.clip((u - 0.12) / 0.10, 0.0, 1.0) * np.clip((0.92 - u) / 0.10, 0.0, 1.0)
        f_sp = 415.0 - 24.0 * cut + 6.0 * np.sin(2 * np.pi * 4.5 * lt)
        ph = 2 * np.pi * np.cumsum(f_sp) / sr
        sp = 0.50 * np.sin(ph) + 0.26 * np.sin(2.0 * ph) + 0.10 * np.sin(4.0 * ph)
        n = rng.normal(0, 1, len(lt)).astype(np.float32)
        burr = np.convolve(n, np.array([0.25, -0.5, 0.25], dtype=np.float32), mode="same") * cut * 0.50
        return (sp * 0.52 + burr) * env
    add_sfx(40.30, 7.60, cnc_spindle, gain=0.066, pan=0.05)

    # Warm subtle Dmaj9 harmonic resolve when signal clears (48.55s)
    add_sfx(48.55, 1.85, lambda lt, d: (0.45 * np.sin(2 * np.pi * 587.33 * lt) + 0.35 * np.sin(2 * np.pi * 880.0 * lt) + 0.24 * np.sin(2 * np.pi * 1108.73 * lt)) * np.clip(lt / 0.04, 0, 1) * np.exp(-lt * 2.3), gain=0.062)

    mix_L = voice_L + bed_L + sfx_L
    mix_R = voice_L + bed_R + sfx_R
    peak = max(float(np.max(np.abs(mix_L))), float(np.max(np.abs(mix_R))), 1e-6)
    if peak > 0.92:
        mix_L *= 0.92 / peak
        mix_R *= 0.92 / peak

    raw_wav = "/tmp/via_v3_raw_mix.wav"
    pcm16 = np.clip(np.stack([mix_L, mix_R], axis=1) * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm16.tobytes())

    p1 = subprocess.run([
        FFMPEG, "-y", "-i", raw_wav,
        "-af", "highpass=f=75,loudnorm=I=-14.0:TP=-1.5:LRA=5.0:print_format=json",
        "-f", "null", "-"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
    m = json.loads(p1.stderr[p1.stderr.rfind("{"):p1.stderr.rfind("}") + 1])
    ln = (f"highpass=f=75,loudnorm=I=-14.0:TP=-1.5:LRA=5.0:linear=true:"
          f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}")
    subprocess.run([
        FFMPEG, "-y", "-i", raw_wav, "-af", ln,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out_m4a_path
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"[audio] Mastered audio ready: {out_m4a_path}")

def load_anchors():
    with open(ANCHORS_PATH, "r") as f:
        return [json.loads(line) for line in f if line.strip()]

def render_preview(anchors, fonts):
    sample_ts = [1.0, 5.2, 16.5, 26.8, 32.5, 44.5, 50.8, 56.5, 60.2]
    out_dir = "/tmp/v3_comp_kf"
    os.makedirs(out_dir, exist_ok=True)
    thumbs = []
    for idx, ts in enumerate(sample_ts):
        fi = min(len(anchors) - 1, int(round(ts * FPS)))
        ppm = f"{out_dir}/raw_{idx:02d}.ppm"
        t0 = time.time()
        subprocess.run([RENDERER_BIN, "--keyframe", f"{fi / FPS:.4f}", ppm, str(W), str(H)],
                       stdout=subprocess.DEVNULL, check=True)
        dt = time.time() - t0
        comp = composite_frame(Image.open(ppm).convert("RGB").tobytes(), fi, anchors[fi], fonts)
        jpg = f"{out_dir}/comp_{idx:02d}.jpg"
        comp.save(jpg, quality=92)
        thumbs.append(comp.resize((360, 640), Image.LANCZOS))
        print(f"  [preview] t={ts:5.1f}s ({dt:.2f}s render) -> {jpg}")
    sheet = Image.new("RGB", (360 * 3, 640 * 3))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % 3) * 360, (i // 3) * 640))
    sheet.save(f"{out_dir}/contact_9.jpg", quality=92)
    print(f"[preview] Saved 3x3 contact sheet -> {out_dir}/contact_9.jpg")

def render_full_reel(anchors, fonts, out_mp4):
    t_start = time.time()
    audio_m4a = "/tmp/via_v3_master.m4a"
    build_master_audio(audio_m4a)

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
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )

    frame_bytes = W * H * 3
    for fi in range(N_FRAMES):
        buf = r_proc.stdout.read(frame_bytes)
        if len(buf) != frame_bytes:
            raise RuntimeError(f"Short read at frame {fi}")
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
        raise RuntimeError(f"Render failed: r={r_proc.returncode} ff={ff_proc.returncode}\n{ff_err.decode(errors='ignore')[-1200:]}")
    print(f"[DONE] Rendered {out_mp4} ({os.path.getsize(out_mp4)/1048576:.2f} MB) in {time.time()-t_start:.1f}s!")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--out", default=os.path.join(REEL_DIR, "SMTInsider_Via_Stubs_Backdrilling_Studio_9x16.mp4"))
    args = ap.parse_args()

    if not os.path.exists(ANCHORS_PATH) or sum(1 for _ in open(ANCHORS_PATH)) != N_FRAMES:
        with open(ANCHORS_PATH, "w") as af:
            subprocess.run([RENDERER_BIN, "--anchors", str(FPS), str(N_FRAMES), str(W), str(H)],
                           stdout=af, check=True)
    anchors = load_anchors()
    fonts = load_fonts()
    if args.preview:
        render_preview(anchors, fonts)
    else:
        render_full_reel(anchors, fonts, args.out)

if __name__ == "__main__":
    main()
