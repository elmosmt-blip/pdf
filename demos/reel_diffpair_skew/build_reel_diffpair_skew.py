#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v5 Production Pipeline
Topic: Differential Pairs, Intra-Pair Skew & Fiber Weave Effect
       (PCIe Gen4 16 GT/s · 1080 E-Glass vs 10-deg Zig-Zag & 1067 Spread Glass)
Standard: demos/SMTINSIDER_PRODUCTION_STANDARD.md (100% Unified Midnight-Blue PCB + voice-00)
Format: 1080x1920 @ 30fps, 104.50s (3135 frames), H.264 High CRF 16, -14 LUFS Stereo AAC

Verified Physics (src/engine/calculators/ext_fiber_weave.js -> calcExtFiberWeave):
  - Protocol: PCIe Gen4 (16 GT/s NRZ, UI = 62.5 ps, Nyquist = 8 GHz, Max Skew = 15.0 ps)
  - Channel: 3.0 in (76 mm) stripline/microstrip, 4.5 mil W / 5.5 mil S, 2-ply prepreg, Er = 4.1
  - BAD (1080 Std Glass @ 0 deg):
      Dk contrast [3.85 resin .. 4.35 glass] -> Worst Skew = 31.5 ps (50% UI!)
      DSE (>15 ps) = 68% of boards | Mode Conversion SCD21 @ 8 GHz = -3.0 dB (71% CM!) -> EYE CLOSED
  - FIX 1 (1080 Std Glass @ 10 deg Zig-Zag / Panel Rotation):
      Worst Skew = 2.5 ps (4% UI, 12.6x drop!) | SCD21 = -24.0 dB (-21.0 dB CM noise drop!) -> PASS
  - FIX 2 (1067 Spread Glass @ 10 deg Zig-Zag):
      Dk contrast [4.06 .. 4.14] -> Worst Skew = 0.4 ps (1% UI) | SCD21 = -40.7 dB -> WIDE-OPEN EYE!

True In-Frame Interactive Motion Graphics on Every Shot:
  - Shot 0 (s01a -> s01b X-Ray): CAD scan across PCIe trombone + glowing horizontal X-Ray beam peeling
            open the midnight-blue mask to expose the woven fiberglass grid hiding underneath
  - Shot 1 (s02a 1080 Straight Weave): Live synchronized D+ (cyan on slow glass) vs D- (gold on fast resin)
            wavefront race visibly separating into a glowing crimson 31.5 ps skew gap + live PCIe Gen4 Eye Diagram!
  - Shot 2 (s03 Cross-Section): Out-of-phase D+/D- field loops failing to cancel + pulsating crimson
            Common-Mode dipole EMI waves erupting upward above the pair (71% CM · SCD21 = -3.0 dB)
  - Shot 3 (s02a -> s02b -> s02c Double Emerald Split-Scanner):
            Slider #1 re-routes traces onto 10-deg diagonal (31.5 -> 2.5 ps, -21 dB CM)
            Slider #2 upgrades 1080 coarse cloth to flat 1067 Spread Glass (2.5 -> 0.4 ps)
            while the live PCIe Gen4 Eye Diagram snaps wide open in real time!
  - Shot 4 (s04 SerDes Board): Progressive DESIGN RULE · FIBER WEAVE & SKEW card + centered SMTINSIDER outro.
"""
import argparse
import math
import os
import subprocess
import time
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
SRC_W, SRC_H = 1530, 2720
FPS = 30
DURATION = 104.50
N_FRAMES = int(round(DURATION * FPS))  # 3135 frames

REPO_ROOT  = "/home/user/pdf"
SCENES_DIR = os.path.join(REPO_ROOT, "demos/reel_diffpair_skew/scenes")
AUDIO_DIR  = os.path.join(REPO_ROOT, "demos/reel_diffpair_skew/audio")
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"
OUT_MP4    = os.path.join(REPO_ROOT, "demos/reel_diffpair_skew/SMTInsider_DiffPair_Skew_9x16.mp4")

FONT_DIR     = "/tmp/ttf"
F_INTER_SEMI = os.path.join(FONT_DIR, "Inter-SemiBold.ttf")
F_INTER_BOLD = os.path.join(FONT_DIR, "Inter-Bold.ttf")
F_MONO_MED   = os.path.join(FONT_DIR, "JetBrainsMono-Medium.ttf")
F_MONO_BOLD  = os.path.join(FONT_DIR, "JetBrainsMono-Bold.ttf")

# Unified SMTInsider Cinema-Interactive v5 Palette
C_WHITE   = (246, 249, 252)
C_SOFT    = (204, 216, 228)
C_MUTED   = (144, 162, 178)
C_GOLD    = (246, 200, 102)
C_COPPER  = (240, 160, 88)
C_CYAN    = (92, 210, 248)
C_EMERALD = (88, 224, 154)
C_CORAL   = (250, 96, 84)
C_AMBER   = (250, 172, 68)
C_CARD_BG = (8, 14, 22, 214)
C_CARD_BD = (220, 236, 252, 46)
C_PILL_BG = (5, 9, 15, 186)

# Exact voice-00 placements (natural 1.00x baritone, verified 103-112 Hz)
VO_CLIPS = [
    ("vo_01_hook.wav",   0.00),  # 12.78s -> 12.78s
    ("vo_02_weave.wav", 13.00),  # 34.56s -> 47.56s
    ("vo_03_mode.wav",  47.80),  # 10.79s -> 58.59s
    ("vo_04_fix.wav",   58.85),  # 27.09s -> 85.94s
    ("vo_05_rule.wav",  86.20),  # 17.50s -> 103.70s
]

# Captions locked strictly to measured RMS voice-00 speech bursts (text, gold_highlight)
CAPTIONS = [
    # Act 1 (0.00..13.00s)
    ( 0.00,  3.90, "Your differential pair is length-matched to 0.01 mm in CAD.", "0.01 mm"),
    ( 4.68,  8.66, "Yet on the bench, the PCIe link drops packets and fails EMI.", "fails EMI"),
    ( 9.10, 12.75, "The culprit is hiding inside the fiberglass under your traces.", "inside the fiberglass"),
    # Act 2 (13.00..47.80s)
    (13.00, 15.35, "FR-4 is not a uniform dielectric.", "not a uniform"),
    (15.62, 21.70, "It is woven glass bundles (Dk ~ 6) soaked in epoxy resin (Dk ~ 3).", "Dk ~ 6"),
    (22.32, 27.80, "On a 3-inch PCIe Gen4 pair routed at 0 deg over 1080 glass,", "1080 glass"),
    (27.82, 32.80, "one trace rides a slow glass bundle while its partner races over resin.", "slow glass bundle"),
    (33.14, 40.08, "Even at identical lengths, fiber weave injects 31.5 ps of skew — half a bit.", "31.5 ps of skew"),
    (40.70, 47.42, "At 8 GHz, over 70% converts to common-mode EMI and closes the eye.", "common-mode EMI"),
    # Act 3 (47.80..58.85s)
    (47.82, 52.18, "When D+ and D- arrive out of phase, opposing fields stop canceling.", "out of phase"),
    (52.64, 55.72, "Differential voltage shrinks, eye margin vanishes,", "eye margin vanishes"),
    (55.98, 58.38, "and the pair radiates like a dipole antenna.", "dipole antenna"),
    # Act 4 (58.85..86.20s)
    (58.85, 61.50, "You can eliminate fiber weave skew in two moves.", "two moves"),
    (61.95, 67.70, "First, route on a 10-deg zig-zag — or rotate the board 10 deg on the panel —", "10-deg zig-zag"),
    (67.95, 70.80, "so both traces average glass and resin equally.", "average glass and resin"),
    (71.22, 77.98, "Skew collapses from 31.5 to 2.5 ps, cutting common-mode noise by 21 dB.", "2.5 ps"),
    (78.40, 85.82, "Second, specify spread-glass 1067 — driving skew to 0.4 ps and opening the eye.", "0.4 ps"),
    # Act 5 (86.20..104.50s)
    (86.20, 86.96, "The rule of thumb:", "rule of thumb"),
    (87.34, 91.95, "Never route multi-gigabit diff pairs straight along standard 1080 glass.", "1080 glass"),
    (92.70, 97.35, "Use 10-deg zig-zag routing, specify spread glass like 1067,", "spread glass like 1067"),
    (97.68, 100.46, "and keep intra-pair skew under 5 picoseconds.", "under 5 picoseconds"),
    (101.10, 103.65, "Follow SMT Insider for more hardware engineering.", "SMT Insider"),
]


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(u):
    u = clamp(u, 0.0, 1.0)
    return 1.0 - (1.0 - u) ** 3


def ease_in_out(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def load_fonts():
    return {
        "wm":      ImageFont.truetype(F_INTER_BOLD, 24),
        "wm_sub":  ImageFont.truetype(F_MONO_MED,   17),
        "cap":     ImageFont.truetype(F_INTER_BOLD, 36),
        "label":   ImageFont.truetype(F_INTER_BOLD, 23),
        "label_m": ImageFont.truetype(F_MONO_MED,   19),
        "cad_dim": ImageFont.truetype(F_MONO_BOLD,  21),
        "badge":   ImageFont.truetype(F_MONO_BOLD,  18),
        "card_k":  ImageFont.truetype(F_MONO_MED,   18),
        "card_v":  ImageFont.truetype(F_MONO_BOLD,  35),
        "card_s":  ImageFont.truetype(F_MONO_MED,   16),
        "rule_k":  ImageFont.truetype(F_MONO_MED,   20),
        "rule_h":  ImageFont.truetype(F_INTER_BOLD, 40),
        "rule_b":  ImageFont.truetype(F_INTER_SEMI, 26),
        "rule_m":  ImageFont.truetype(F_MONO_BOLD,  21),
        "outro_h": ImageFont.truetype(F_INTER_BOLD, 56),
        "outro_s": ImageFont.truetype(F_MONO_MED,   21),
    }


def load_scenes():
    names = [
        "s01a_pcie_hero",
        "s01b_pcie_xray_weave",
        "s02a_weave_straight_1080",
        "s02b_weave_zigzag_10deg",
        "s02c_weave_spread_1067",
        "s03_cross_section_fields",
        "s04_highspeed_serdes_board",
    ]
    out = {}
    target = (SRC_W, SRC_H)
    for nm in names:
        path = os.path.join(SCENES_DIR, f"{nm}.png")
        im = Image.open(path).convert("RGB")
        if im.size != target:
            im = im.resize(target, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.1, percent=55, threshold=2))
        out[nm] = im
    out["_xx"] = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    out["_yy"] = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    return out


def crop_camera(im, zoom, cx=0.5, cy=0.5):
    iw, ih = im.size
    crop_w = iw / zoom
    crop_h = ih / zoom
    x0 = clamp(cx * iw - crop_w * 0.5, 0.0, iw - crop_w)
    y0 = clamp(cy * ih - crop_h * 0.5, 0.0, ih - crop_h)
    box = (x0, y0, x0 + crop_w, y0 + crop_h)
    frame = im.resize((W, H), Image.BICUBIC, box=box)

    def map_norm(nx, ny):
        px = (nx * iw - x0) * (W / crop_w)
        py = (ny * ih - y0) * (H / crop_h)
        return (px, py)

    return frame, map_norm


def make_vignette_mask():
    y = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r2 = (x * 0.88) ** 2 + (y * 0.94) ** 2
    vig = np.clip((r2 - 0.58) * 0.32, 0.0, 0.40)
    top = np.clip((-y - 0.68) / 0.32, 0.0, 1.0) ** 1.5 * 0.22
    bot = np.clip((y - 0.54) / 0.46, 0.0, 1.0) ** 1.5 * 0.36
    alpha = np.clip((vig + top + bot) * 255.0, 0, 175).astype(np.uint8)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, 0] = 4
    rgba[:, :, 1] = 8
    rgba[:, :, 2] = 14
    rgba[:, :, 3] = alpha
    return Image.fromarray(rgba, "RGBA")


def eval_skew_ps(t):
    """Exact calcExtFiberWeave() intra-pair skew (ps) synced to narration & sliders."""
    # Act 2 (13.0..47.8s): Starts growing along the 3-in pair to 31.5 ps by 35.0s!
    # Act 3 (47.8..58.85s): Holds at 31.5 ps showing common-mode dipole radiation
    # Act 4 Slider #1 (62.8..68.8s): 10-deg zig-zag drops skew 31.5 -> 2.5 ps!
    # Act 4 Slider #2 (78.5..82.8s): 1067 Spread Glass drops skew 2.5 -> 0.4 ps!
    if t < 24.0:
        return 1.2
    elif t < 47.80:
        u = smoothstep(24.0, 35.2, t)
        return 1.2 + (31.5 - 1.2) * u
    elif t < 58.85:
        return 31.5
    elif t < 78.40:
        u1 = smoothstep(62.80, 68.80, t)
        return 31.5 + (2.5 - 31.5) * u1
    else:
        u2 = smoothstep(78.50, 82.80, t)
        return 2.5 + (0.4 - 2.5) * u2


def calc_scd21_db(skew_ps, f_ghz=8.0):
    cm = abs(math.sin(math.pi * f_ghz * 1e9 * (skew_ps * 1e-12)))
    return 20.0 * math.log10(max(cm, 1e-4)), cm * 100.0


def add_radial_glow(base_rgb, cx, cy, radius, color_rgb, strength):
    if strength <= 0.004 or radius <= 4:
        return base_rgb
    x0 = max(0, int(cx - radius))
    x1 = min(W, int(cx + radius + 1))
    y0 = max(0, int(cy - radius))
    y1 = min(H, int(cy + radius + 1))
    if x1 <= x0 or y1 <= y0:
        return base_rgb
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    r2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (radius * radius)
    g = np.exp(-r2 * 3.2) * strength
    patch = base_rgb[y0:y1, x0:x1].astype(np.float32)
    for c in range(3):
        patch[:, :, c] = np.clip(patch[:, :, c] + g * color_rgb[c], 0.0, 255.0)
    base_rgb[y0:y1, x0:x1] = patch.astype(np.uint8)
    return base_rgb


# ---------------------------------------------------------------------------
# INTERACTIVE MOTION-GRAPHICS DRAWING PRIMITIVES
# ---------------------------------------------------------------------------
def draw_signal_pulse_on_line(draw, p0, p1, frac, color_core, color_glow, width=10, alpha=1.0, label=None, font=None, label_dy=-30):
    """Draws a crisp traveling Gaussian/ribbon wavefront pulse along a trace segment."""
    if alpha <= 0.01:
        return (0.0, 0.0)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = max(math.hypot(dx, dy), 1.0)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux

    f1 = clamp(frac, 0.0, 1.0)
    f0 = clamp(frac - 0.24, 0.0, 1.0)
    fade = math.sin(math.pi * clamp(frac, 0.0, 1.0)) ** 0.55 * alpha
    if f1 - f0 < 0.01 or fade <= 0.02:
        return (p0[0] + dx * f1, p0[1] + dy * f1)

    q0 = (p0[0] + dx * f0, p0[1] + dy * f0)
    q1 = (p0[0] + dx * f1, p0[1] + dy * f1)
    draw.line([q0, q1], fill=(*color_glow, int(88 * fade)), width=int(width * 2.4))
    draw.line([q0, q1], fill=(*color_core, int(246 * fade)), width=max(4, int(width * 0.8)))

    # Arrowhead at wavefront tip
    hw = width * 1.45
    tip = (q1[0] + ux * 8, q1[1] + uy * 8)
    bl  = (q1[0] - ux * 14 + nx * hw, q1[1] - uy * 14 + ny * hw)
    br  = (q1[0] - ux * 14 - nx * hw, q1[1] - uy * 14 - ny * hw)
    draw.polygon([tip, bl, br], fill=(*color_core, int(250 * fade)))

    if label and font and 0.12 < f1 < 0.88:
        tb = draw.textbbox((0, 0), label, font=font)
        lw = tb[2] - tb[0]
        lx = int(q1[0] - lw * 0.5)
        ly = int(q1[1] + label_dy)
        draw.rounded_rectangle((lx - 9, ly - 4, lx + lw + 9, ly + 24), radius=6,
                               fill=(6, 12, 20, int(222 * fade)), outline=(*color_glow, int(195 * fade)), width=1)
        draw.text((lx, ly), label, font=font, fill=(*color_core, int(252 * fade)))
    return q1


def draw_emi_radiation_waves(draw, cx, cy, t, alpha, scale=1.0):
    if alpha <= 0.01:
        return
    for k in range(4):
        ph = (t * 0.95 + k * 0.25) % 1.0
        rx = (42.0 + ph * 250.0) * scale
        ry = (24.0 + ph * 155.0) * scale
        y_off = -ph * 135.0 * scale
        fade = (math.sin(math.pi * ph) ** 0.8) * (1.0 - ph * 0.32) * alpha
        if fade <= 0.02:
            continue
        bbox = (cx - rx, cy + y_off - ry, cx + rx, cy + y_off + ry)
        draw.arc(bbox, start=202, end=338, fill=(*C_CORAL, int(76 * fade)), width=12)
        draw.arc(bbox, start=205, end=335, fill=(255, 168, 138, int(228 * fade)), width=3)


def draw_cad_callout_animated(draw, fonts, anchor_xy, label_xy, title, sub, color, t_now, t_in, t_out, align="left"):
    if t_now < t_in - 0.05 or t_now > t_out + 0.05:
        return
    a_out = 1.0 - smoothstep(t_out - 0.45, t_out, t_now)
    u_dot = smoothstep(t_in, t_in + 0.16, t_now)
    u_ln  = ease_out_cubic((t_now - (t_in + 0.08)) / 0.28)
    u_txt = ease_out_cubic((t_now - (t_in + 0.22)) / 0.24)
    if a_out <= 0.01 or u_dot <= 0.01:
        return

    ax, ay = anchor_xy
    lx, ly = label_xy

    tb = draw.textbbox((0, 0), title, font=fonts["label"])
    tw = tb[2] - tb[0]
    sb = draw.textbbox((0, 0), sub, font=fonts["label_m"]) if sub else (0, 0, 0, 0)
    sw = sb[2] - sb[0]
    tx = lx if align == "left" else lx - tw
    sx = lx if align == "left" else lx - sw
    box_left  = min(tx, sx) if sub else tx
    box_right = max(tx + tw, sx + sw) if sub else (tx + tw)

    pad_x, pad_y = 13, 7
    if ax >= (box_left + box_right) * 0.5:
        elbow_x = box_right + pad_x + 4
        knee_x  = elbow_x + min(36.0, max(14.0, (ax - elbow_x) * 0.36))
    else:
        elbow_x = box_left - pad_x - 4
        knee_x  = elbow_x - min(36.0, max(14.0, (elbow_x - ax) * 0.36))
    elbow_y = ly + 13

    pulse_u = clamp((t_now - t_in) / 0.55, 0.0, 1.0)
    if pulse_u < 1.0:
        rr = 7.0 + pulse_u * 28.0
        draw.ellipse((ax - rr, ay - rr, ax + rr, ay + rr),
                     outline=(*color, int(195 * (1.0 - pulse_u) * a_out)), width=2)
    r_outer = 11.0 * u_dot
    draw.ellipse((ax - r_outer, ay - r_outer, ax + r_outer, ay + r_outer),
                 outline=(*color, int(170 * u_dot * a_out)), width=2)
    draw.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(*color, int(250 * u_dot * a_out)))

    if u_ln > 0.01:
        p0, p1, p2 = (ax, ay), (knee_x, elbow_y), (elbow_x, elbow_y)
        l1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        l2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        tot = max(l1 + l2, 1e-4)
        cur = u_ln * tot
        if cur <= l1:
            f = cur / max(l1, 1e-4)
            pts = [p0, (p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f)]
        else:
            f = (cur - l1) / max(l2, 1e-4)
            pts = [p0, p1, (p1[0] + (p2[0] - p1[0]) * f, p1[1] + (p2[1] - p1[1]) * f)]
        draw.line([(x, y + 1) for x, y in pts], fill=(0, 0, 0, int(135 * a_out)), width=4)
        draw.line(pts, fill=(*color, int(230 * a_out)), width=2)

    if u_txt > 0.01:
        al = u_txt * a_out
        slide_y = (1.0 - u_txt) * 10.0
        bg_b = (box_left - pad_x, ly - pad_y + slide_y,
                box_right + pad_x, ly + (54 if sub else 28) + pad_y + slide_y)
        draw.rounded_rectangle(bg_b, radius=9,
                               fill=(5, 9, 16, int(162 * al)),
                               outline=(*color, int(52 * al)), width=1)
        draw.rounded_rectangle((box_left - pad_x, ly - pad_y + 5 + slide_y,
                                box_left - pad_x + 3, ly + (50 if sub else 24) + slide_y),
                               radius=2, fill=(*color, int(235 * al)))
        for ox, oy in ((-1, 1), (1, 1)):
            draw.text((tx + ox, ly + oy + slide_y), title, font=fonts["label"], fill=(2, 5, 10, int(195 * al)))
            if sub:
                draw.text((sx + ox, ly + 28 + oy + slide_y), sub, font=fonts["label_m"], fill=(2, 5, 10, int(185 * al)))
        draw.text((tx, ly + slide_y), title, font=fonts["label"], fill=(*C_WHITE, int(252 * al)))
        if sub:
            draw.text((sx, ly + 28 + slide_y), sub, font=fonts["label_m"], fill=(*color, int(232 * al)))


def draw_split_scanner_handle(draw, fonts, split_px, left_label, left_col, right_label, right_col, y_mid, alpha):
    if alpha <= 0.01:
        return
    sx = int(clamp(split_px, 40, W - 40))
    beam_col = left_col
    draw.line([(sx, 415), (sx, 1445)], fill=(*beam_col, int(46 * alpha)), width=16)
    draw.line([(sx, 415), (sx, 1445)], fill=(*beam_col, int(124 * alpha)), width=6)
    draw.line([(sx, 415), (sx, 1445)], fill=(*C_WHITE,  int(245 * alpha)), width=2)

    r = 25
    draw.ellipse((sx - r, y_mid - r, sx + r, y_mid + r),
                 fill=(8, 14, 22, int(235 * alpha)),
                 outline=(*beam_col, int(242 * alpha)), width=3)
    draw.polygon([(sx - 13, y_mid), (sx - 5, y_mid - 7), (sx - 5, y_mid + 7)], fill=(*C_WHITE, int(245 * alpha)))
    draw.polygon([(sx + 13, y_mid), (sx + 5, y_mid - 7), (sx + 5, y_mid + 7)], fill=(*C_WHITE, int(245 * alpha)))

    if sx > 280:
        lb = draw.textbbox((0, 0), left_label, font=fonts["badge"])
        lw = lb[2] - lb[0]
        lx0 = max(56, sx - lw - 58)
        draw.rounded_rectangle((lx0, y_mid - 20, lx0 + lw + 26, y_mid + 20), radius=10,
                               fill=(7, 15, 22, int(224 * alpha)),
                               outline=(*left_col, int(175 * alpha)), width=1)
        draw.text((lx0 + 13, y_mid - 11), left_label, font=fonts["badge"], fill=(*left_col, int(250 * alpha)))
    if sx < W - 280:
        rb = draw.textbbox((0, 0), right_label, font=fonts["badge"])
        rw = rb[2] - rb[0]
        rx0 = min(W - 56 - rw - 26, sx + 32)
        draw.rounded_rectangle((rx0, y_mid - 20, rx0 + rw + 26, y_mid + 20), radius=10,
                               fill=(16, 10, 14, int(224 * alpha)),
                               outline=(*right_col, int(175 * alpha)), width=1)
        draw.text((rx0 + 13, y_mid - 11), right_label, font=fonts["badge"], fill=(*right_col, int(250 * alpha)))


def draw_watermark(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(240 * alpha_f)
    x0, y0 = 56, 62
    r = 12
    draw.ellipse((x0, y0 + 2, x0 + 2 * r, y0 + 2 + 2 * r), outline=(*C_GOLD, a), width=2)
    draw.ellipse((x0 + r - 3, y0 + 2 + r - 3, x0 + r + 3, y0 + 2 + r + 3), fill=(*C_GOLD, a))
    draw.text((x0 + 34, y0), "SMTINSIDER", font=fonts["wm"], fill=(*C_WHITE, a))
    draw.text((x0 + 34, y0 + 30), "SI · FIBER WEAVE", font=fonts["wm_sub"], fill=(*C_MUTED, int(208 * alpha_f)))


def draw_eye_diagram_card(draw, fonts, t_sec, skew_ps, alpha_f):
    """Floating Live PCIe Gen4 (16 GT/s, UI = 62.5 ps) Oscilloscope Eye Diagram & SCD21 Card!"""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 516, 122, 508, 276
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], int(C_CARD_BG[3] * alpha_f)),
                           outline=(*C_CARD_BD[:3], int(C_CARD_BD[3] * alpha_f)), width=1)

    ui_ps = 62.5
    ui_pct = (skew_ps / ui_ps) * 100.0
    scd21_db, cm_pct = calc_scd21_db(skew_ps, 8.0)

    if skew_ps > 15.0:
        stat_col = C_CORAL
        stat_str = f"FAIL · {ui_pct:2.0f}% UI"
    elif skew_ps > 5.0:
        stat_col = C_AMBER
        stat_str = "OPENING EYE..."
    else:
        stat_col = C_EMERALD
        stat_str = f"PASS · {ui_pct:2.0f}% UI"

    a_hi = int(250 * alpha_f)
    a_lo = int(205 * alpha_f)
    draw.text((x0 + 22, y0 + 17), "PCIe GEN4 EYE · 16 GT/s (62.5 ps)", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
    draw.text((x0 + 22, y0 + 43), f"{skew_ps:4.1f} ps", font=fonts["card_v"], fill=(*stat_col, a_hi))
    sb = draw.textbbox((0, 0), stat_str, font=fonts["card_s"])
    draw.text((x0 + cw - 22 - (sb[2] - sb[0]), y0 + 55), stat_str, font=fonts["card_s"], fill=(*stat_col, a_hi))

    # Oscilloscope Eye Diagram Box
    px0, py0, pw, ph = x0 + 22, y0 + 96, cw - 44, 124
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=8,
                           fill=(4, 8, 13, int(176 * alpha_f)),
                           outline=(255, 255, 255, int(26 * alpha_f)), width=1)

    yc = py0 + ph * 0.5
    xc = px0 + pw * 0.5
    # Graticule crosshairs
    draw.line([(px0 + 8, yc), (px0 + pw - 8, yc)], fill=(255, 255, 255, int(26 * alpha_f)), width=1)
    draw.line([(xc, py0 + 6), (xc, py0 + ph - 6)], fill=(255, 255, 255, int(26 * alpha_f)), width=1)

    # Real differential eye waveform physics: V_diff(t) = 0.5 * (V_p(t) - V_n(t - skew))
    # Shifting one leg by skew_frac = skew_ps / 62.5 closes BOTH eye height AND eye width!
    sf = clamp(skew_ps / ui_ps, 0.0, 0.58)
    amp = (ph * 0.39)
    n_pts = 72

    def nrz_edge(u, polarity, shift):
        # Smooth tanh transition centered at u = 0.16 and u = 0.84 (1 UI window)
        s1 = math.tanh((u - 0.16 - shift) * 14.0)
        s2 = math.tanh((0.84 - shift - u) * 14.0)
        return polarity * 0.5 * (s1 + s2)

    # Draw 6 slightly jittered eye traces (upper rail, lower rail, rising/falling crossings)
    for tr in range(3):
        jit = (tr - 1) * 0.014 + 0.005 * math.sin(t_sec * 9.0 + tr * 2.1)
        top_pts, bot_pts = [], []
        for k in range(n_pts + 1):
            u = k / n_pts
            # Differential sum of unskewed D+ and skewed D-:
            vp_hi = nrz_edge(u, +1.0, jit)
            vn_hi = nrz_edge(u, -1.0, jit + sf * 0.65)
            v_hi  = 0.5 * (vp_hi - vn_hi) * (1.0 - 0.36 * sf)

            vp_lo = nrz_edge(u, -1.0, jit)
            vn_lo = nrz_edge(u, +1.0, jit + sf * 0.65)
            v_lo  = 0.5 * (vp_lo - vn_lo) * (1.0 - 0.36 * sf)

            xx = px0 + 12 + u * (pw - 24)
            top_pts.append((xx, yc - v_hi * amp))
            bot_pts.append((xx, yc - v_lo * amp))
        w_ln = 3 if tr == 1 else 1
        a_ln = int((230 if tr == 1 else 95) * alpha_f)
        draw.line(top_pts, fill=(*stat_col, a_ln), width=w_ln, joint="curve")
        draw.line(bot_pts, fill=(*stat_col, a_ln), width=w_ln, joint="curve")

    # Center PCIe compliance hexagonal Eye Mask (gold outline, red fill if violated!)
    mask_poly = [
        (xc - 46, yc),
        (xc - 24, yc - 21),
        (xc + 24, yc - 21),
        (xc + 46, yc),
        (xc + 24, yc + 21),
        (xc - 24, yc + 21),
    ]
    if skew_ps > 15.0:
        draw.polygon(mask_poly, fill=(250, 72, 62, int((72 + 30 * math.sin(t_sec * 8.0)) * alpha_f)))
        draw.line(mask_poly + [mask_poly[0]], fill=(*C_CORAL, int(235 * alpha_f)), width=2)
    else:
        draw.polygon(mask_poly, fill=(72, 232, 152, int(36 * alpha_f)))
        draw.line(mask_poly + [mask_poly[0]], fill=(*C_GOLD, int(215 * alpha_f)), width=2)

    # Footer telemetry line (SCD21 & Common-Mode EMI conversion)
    foot = f"SCD21 (8 GHz): {scd21_db:5.1f} dB · CM: {cm_pct:2.0f}%"
    draw.text((x0 + 22, y0 + 232), foot, font=fonts["card_s"], fill=(*stat_col, a_hi))


def draw_design_rule_card_animated(draw, fonts, t_sec, alpha_f):
    if alpha_f <= 0.01:
        return
    cw, ch = 944, 404
    x0 = (W - cw) // 2
    y0 = 172
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=22,
                           fill=(7, 13, 21, int(224 * alpha_f)),
                           outline=(*C_GOLD, int(84 * alpha_f)), width=2)

    u0 = smoothstep(86.30, 86.90, t_sec) * alpha_f
    u1 = smoothstep(87.30, 87.95, t_sec) * alpha_f
    u2 = smoothstep(92.60, 93.25, t_sec) * alpha_f
    u3 = smoothstep(97.50, 98.15, t_sec) * alpha_f
    u4 = smoothstep(98.80, 99.50, t_sec) * alpha_f

    draw.rounded_rectangle((x0 + 28, y0 + 34, x0 + 34, y0 + 132), radius=3, fill=(*C_GOLD, int(250 * u0)))
    draw.text((x0 + 54, y0 + 32), "DESIGN RULE · FIBER WEAVE & SKEW", font=fonts["rule_k"], fill=(*C_GOLD, int(250 * u0)))

    if u1 > 0.01:
        s = (1.0 - u1) * 14
        draw.text((x0 + 54, y0 + 68 + s), "Never route 0 deg over 1080 glass", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * u1)))
    if u2 > 0.01:
        s = (1.0 - u2) * 12
        draw.text((x0 + 54, y0 + 150 + s), "Use 10-deg zig-zag routing or panel rotation", font=fonts["rule_b"], fill=(*C_SOFT, int(234 * u2)))
    if u3 > 0.01:
        s = (1.0 - u3) * 12
        draw.text((x0 + 54, y0 + 198 + s), "Specify spread glass (1067) · Skew < 5 ps", font=fonts["rule_b"], fill=(*C_SOFT, int(234 * u3)))

    if u4 > 0.01:
        draw.line([(x0 + 54, y0 + 268), (x0 + cw - 54, y0 + 268)], fill=(255, 255, 255, int(38 * u4)), width=1)
        draw.text((x0 + 54,  y0 + 290), "1080 @ 0 deg: 31.5 ps", font=fonts["rule_m"], fill=(*C_CORAL,   int(252 * u4)))
        draw.text((x0 + 362, y0 + 290), "1067 @ 10 deg: 0.4 ps", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * u4)))
        draw.rounded_rectangle((x0 + 662, y0 + 280, x0 + 894, y0 + 326), radius=10,
                               fill=(*C_GOLD, int(38 * u4)), outline=(*C_GOLD, int(175 * u4)), width=1)
        draw.text((x0 + 678, y0 + 290), "CM: -37.7 dB", font=fonts["rule_m"], fill=(*C_GOLD, int(252 * u4)))
        draw.text((x0 + 54,  y0 + 346), "PCIe GEN4 (16 GT/s) · 3.0 in PAIR · 2-PLY PREPREG · SCD21 @ 8 GHz",
                  font=fonts["card_s"], fill=(*C_MUTED, int(212 * u4)))


def draw_outro(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(252 * alpha_f)
    draw.rectangle((0, 0, W, H), fill=(5, 9, 15, int(198 * alpha_f)))
    cy = H // 2 - 20
    cx = W // 2
    r = 22
    draw.ellipse((cx - r, cy - 92 - r, cx + r, cy - 92 + r), outline=(*C_GOLD, a), width=3)
    draw.ellipse((cx - 5, cy - 92 - 5, cx + 5, cy - 92 + 5), fill=(*C_GOLD, a))
    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_h"])
    draw.text(((W - (tb[2] - tb[0])) // 2, cy - 42), "SMTINSIDER", font=fonts["outro_h"], fill=(*C_WHITE, a))
    sub = "HARDWARE ENGINEERING · PCB & SMT"
    sb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    draw.text(((W - (sb[2] - sb[0])) // 2, cy + 32), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(228 * alpha_f)))


def draw_caption(draw, fonts, t_sec):
    active = None
    hi_sub = ""
    alpha = 0.0
    for t0, t1, txt, hl in CAPTIONS:
        if t0 - 0.07 <= t_sec <= t1 + 0.09:
            active = txt
            hi_sub = hl
            a_in  = smoothstep(t0 - 0.07, t0 + 0.07, t_sec)
            a_out = 1.0 - smoothstep(t1 - 0.05, t1 + 0.09, t_sec)
            alpha = min(a_in, a_out)
            break
    if not active or alpha <= 0.01:
        return

    max_w = 920
    words = active.split()
    lines = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if draw.textbbox((0, 0), cand, font=fonts["cap"])[2] <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) == 2 and len(lines[1].split()) == 1 and len(lines[0].split()) >= 4:
        w0 = lines[0].split()
        lines = [" ".join(w0[:-1]), w0[-1] + " " + lines[1]]

    line_h = 48
    widths = [draw.textbbox((0, 0), ln, font=fonts["cap"])[2] for ln in lines]
    pill_w = max(widths) + 62
    pill_h = len(lines) * line_h + 28
    px0 = (W - pill_w) // 2
    py0 = 1588 - pill_h // 2

    draw.rounded_rectangle((px0, py0, px0 + pill_w, py0 + pill_h), radius=22,
                           fill=(*C_PILL_BG[:3], int(C_PILL_BG[3] * alpha)))

    a_txt = int(252 * alpha)
    a_shd = int(180 * alpha)
    for i, ln in enumerate(lines):
        lx = (W - widths[i]) // 2
        ly = py0 + 14 + i * line_h
        pos = ln.find(hi_sub) if hi_sub else -1
        if pos >= 0:
            pre, mid, suf = ln[:pos], ln[pos:pos + len(hi_sub)], ln[pos + len(hi_sub):]
            x_cur = lx
            for seg, col in ((pre, C_WHITE), (mid, C_GOLD), (suf, C_WHITE)):
                if not seg:
                    continue
                draw.text((x_cur, ly + 2), seg, font=fonts["cap"], fill=(0, 0, 0, a_shd))
                draw.text((x_cur, ly), seg, font=fonts["cap"], fill=(*col, a_txt))
                x_cur += draw.textbbox((0, 0), seg, font=fonts["cap"])[2]
        else:
            draw.text((lx, ly + 2), ln, font=fonts["cap"], fill=(0, 0, 0, a_shd))
            draw.text((lx, ly), ln, font=fonts["cap"], fill=(*C_WHITE, a_txt))


# ---------------------------------------------------------------------------
# INTERACTIVE 3D SCENE PHASE COMPOSITORS (100% UNIFIED MIDNIGHT-BLUE PCB!)
# ---------------------------------------------------------------------------
def render_base_scene(t, scenes):
    meta = {}

    def shot_s01_xray(tt):
        u = ease_in_out(tt / 13.0)
        zoom = 1.03 + 0.12 * u
        cx, cy = 0.50 + 0.02 * u, 0.505
        im_a, mfn = crop_camera(scenes["s01a_pcie_hero"],       zoom, cx, cy)
        im_b, _   = crop_camera(scenes["s01b_pcie_xray_weave"], zoom, cx, cy)
        if tt < 8.85:
            return im_a, mfn
        if tt > 11.15:
            return im_b, mfn
        xu = smoothstep(8.90, 11.10, tt)
        front_x = 0.34 + 0.58 * xu
        meta["s01_xray_x"] = front_x * W
        w = np.clip((front_x - scenes["_xx"]) / 0.022, 0.0, 1.0)[:, :, None]
        a = np.asarray(im_a, dtype=np.float32)
        b = np.asarray(im_b, dtype=np.float32)
        return Image.fromarray(np.clip(a * (1.0 - w) + b * w, 0, 255).astype(np.uint8), "RGB"), mfn

    def shot_s02a_race(tt):
        u = ease_in_out((tt - 12.8) / 35.2)
        return crop_camera(scenes["s02a_weave_straight_1080"], 1.03 + 0.11 * u, 0.50, 0.50)

    def shot_s03_fields(tt):
        u = ease_in_out((tt - 47.6) / 11.5)
        return crop_camera(scenes["s03_cross_section_fields"], 1.03 + 0.12 * u, 0.50, 0.51)

    def shot_s02_double_slider(tt):
        u = ease_in_out((tt - 58.6) / 27.8)
        zoom = 1.04 + 0.09 * u
        cx, cy = 0.50, 0.50
        im_a, mfn = crop_camera(scenes["s02a_weave_straight_1080"], zoom, cx, cy)
        im_b, _   = crop_camera(scenes["s02b_weave_zigzag_10deg"],  zoom, cx, cy)
        im_c, _   = crop_camera(scenes["s02c_weave_spread_1067"],   zoom, cx, cy)

        # Stage 1 (58.85..62.75s): 1080 straight
        if tt < 62.75:
            meta["slider_mode"] = 1
            meta["split_px"] = 0.06 * W
            return im_a, mfn
        # Slider #1 (62.75..68.85s): 1080 Straight (0 deg) -> 1080 10-deg Zig-Zag!
        if tt < 68.85:
            su = smoothstep(62.80, 68.75, tt)
            sx = 0.06 + 0.92 * su
            meta["slider_mode"] = 1
            meta["split_px"] = sx * W
            w = np.clip((sx - scenes["_xx"]) / 0.010, 0.0, 1.0)[:, :, None]
            a = np.asarray(im_a, dtype=np.float32)
            b = np.asarray(im_b, dtype=np.float32)
            return Image.fromarray(np.clip(a * (1.0 - w) + b * w, 0, 255).astype(np.uint8), "RGB"), mfn
        # Hold 1080 10-deg Zig-Zag (68.85..78.40s)
        if tt < 78.40:
            return im_b, mfn
        # Slider #2 (78.40..82.90s): 1080 Std Glass -> 1067 Spread Glass!
        if tt < 82.90:
            su = smoothstep(78.45, 82.80, tt)
            sx = 0.06 + 0.92 * su
            meta["slider_mode"] = 2
            meta["split_px"] = sx * W
            w = np.clip((sx - scenes["_xx"]) / 0.010, 0.0, 1.0)[:, :, None]
            b = np.asarray(im_b, dtype=np.float32)
            c = np.asarray(im_c, dtype=np.float32)
            return Image.fromarray(np.clip(b * (1.0 - w) + c * w, 0, 255).astype(np.uint8), "RGB"), mfn
        # Final hold: 1067 Spread Glass @ 10-deg (0.4 ps!)
        return im_c, mfn

    def shot_s04_outro(tt):
        u = ease_in_out((tt - 86.0) / 18.6)
        im, mfn = crop_camera(scenes["s04_highspeed_serdes_board"], 1.04 + 0.10 * u, 0.50, 0.505)
        arr = (np.asarray(im, dtype=np.float32) * (0.90 - 0.45 * smoothstep(86.3, 88.2, tt))).astype(np.uint8)
        return Image.fromarray(arr, "RGB"), mfn

    cuts = [
        ( 0.00, 13.00, shot_s01_xray),
        (13.00, 47.80, shot_s02a_race),
        (47.80, 58.85, shot_s03_fields),
        (58.85, 86.20, shot_s02_double_slider),
        (86.20, 105.5, shot_s04_outro),
    ]
    xf = 0.38
    for idx, (t0, t1, fn) in enumerate(cuts):
        if t0 <= t < t1:
            im, mfn = fn(t)
            if idx + 1 < len(cuts) and t > t1 - xf:
                w = smoothstep(t1 - xf, t1, t)
                im_next, _ = cuts[idx + 1][2](t)
                im = Image.blend(im, im_next, w)
            return im, mfn, idx, meta
    im, mfn = shot_s04_outro(t)
    return im, mfn, len(cuts) - 1, meta


def composite_frame(t, scenes, fonts, vig_mask):
    base_im, mfn, shot_idx, meta = render_base_scene(t, scenes)
    base_rgb = np.asarray(base_im, dtype=np.uint8).copy()

    skew_ps = eval_skew_ps(t)

    # Physical additive studio glows synced to skew / CM EMI events
    if 48.5 <= t <= 58.7:
        w = smoothstep(48.5, 50.2, t) * (1.0 - smoothstep(58.1, 58.7, t))
        px, py = mfn(0.50, 0.50)
        add_radial_glow(base_rgb, px, py, 240, (255, 62, 42), 0.25 * w * (0.82 + 0.18 * math.sin(t * 6.0)))
    elif 33.0 <= t <= 47.6:
        w = smoothstep(33.0, 35.5, t) * (1.0 - smoothstep(47.0, 47.6, t))
        px, py = mfn(0.68, 0.49)
        add_radial_glow(base_rgb, px, py, 210, (255, 68, 46), 0.20 * w * (0.8 + 0.2 * math.sin(t * 5.0)))

    img = Image.fromarray(base_rgb, "RGB").convert("RGBA")
    img.alpha_composite(vig_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # =========================================================================
    # PER-SCENE INTERACTIVE PHYSICAL MOTION GRAPHICS
    # =========================================================================

    # --- SHOT 0 (0.00..13.00s): CAD Scan -> Length-Match Check -> X-Ray Weave Peel ---
    if 0.0 <= t <= 13.0:
        a0 = 1.0 - smoothstep(12.45, 12.95, t)
        if 0.15 <= t <= 1.75:
            su = smoothstep(0.15, 1.75, t)
            sx = -120 + su * (W + 320)
            sa = math.sin(math.pi * su) * a0
            draw.line([(sx, 540), (sx - 180, 1320)], fill=(*C_CYAN, int(52 * sa)), width=26)
            draw.line([(sx, 540), (sx - 180, 1320)], fill=(*C_CYAN, int(195 * sa)), width=3)

        # Glowing vertical X-Ray scanner beam peeling back the blue solder mask (8.9..11.1s)!
        xx_p = meta.get("s01_xray_x")
        if xx_p is not None:
            xa = smoothstep(8.85, 9.15, t) * (1.0 - smoothstep(10.85, 11.15, t))
            _, yT = mfn(0.55, 0.35)
            _, yB = mfn(0.55, 0.62)
            draw.line([(xx_p, yT), (xx_p, yB)], fill=(*C_CYAN, int(68 * xa)), width=26)
            draw.line([(xx_p, yT), (xx_p, yB)], fill=(*C_WHITE, int(238 * xa)), width=4)

        # Fast differential pulses traveling along the straight PCIe lane (4.5..12.8s)
        a_p = smoothstep(4.5, 5.2, t) * a0
        if a_p > 0.01:
            ph = (t * 0.65) % 1.0
            draw_signal_pulse_on_line(draw, mfn(0.49, 0.484), mfn(0.98, 0.416), ph, (180, 240, 255), C_CYAN, width=7, alpha=a_p)
            draw_signal_pulse_on_line(draw, mfn(0.49, 0.498), mfn(0.98, 0.430), clamp(ph + 0.09, 0, 1), (255, 238, 170), C_GOLD, width=7, alpha=a_p)

    # --- SHOT 1 (13.00..47.80s): LIVE D+ (Slow Glass) vs D- (Fast Resin) WAVEFRONT RACE!! ---
    if 13.0 <= t <= 47.80:
        a1 = smoothstep(13.20, 13.80, t) * (1.0 - smoothstep(47.20, 47.75, t))
        # Dielectric Dk contrast pills appear during glass/resin explanation (15.6..23.2s), then clear for clean phase race!
        a_dk = smoothstep(15.6, 16.4, t) * (1.0 - smoothstep(22.4, 23.3, t)) * a1
        if a_dk > 0.01:
            gx, gy = int(mfn(0.64, 0.398)[0]), int(mfn(0.64, 0.398)[1])
            draw.rounded_rectangle((gx, gy, gx + 244, gy + 34), radius=8,
                                   fill=(8, 18, 28, int(220 * a_dk)), outline=(*C_CYAN, int(195 * a_dk)), width=1)
            draw.text((gx + 14, gy + 6), "GLASS BUNDLE · Dk ~ 6", font=fonts["card_s"], fill=(*C_CYAN, int(250 * a_dk)))

            rx, ry = int(mfn(0.64, 0.562)[0]), int(mfn(0.64, 0.562)[1])
            draw.rounded_rectangle((rx, ry, rx + 244, ry + 34), radius=8,
                                   fill=(26, 16, 6, int(220 * a_dk)), outline=(*C_AMBER, int(195 * a_dk)), width=1)
            draw.text((rx + 14, ry + 6), "RESIN WINDOW · Dk ~ 3", font=fonts["card_s"], fill=(*C_AMBER, int(250 * a_dk)))

        # LIVE PHASE RACE (22.5..47.7s): D+ (slow, glass) vs D- (fast, resin) visibly separating!
        a_race = smoothstep(22.5, 23.5, t) * a1
        if a_race > 0.01:
            cyc = ((t - 22.5) * 0.42) % 1.0  # 2.38s per race sweep
            # D- races 28% faster across the window than D+ (visualizing Dk 3.85 vs 4.35 over 3 inches!)
            f_slow = clamp(cyc * 0.88, 0.0, 1.0)
            f_fast = clamp(cyc * 1.18, 0.0, 1.0)
            p_dp = draw_signal_pulse_on_line(draw, mfn(0.03, 0.448), mfn(0.97, 0.448), f_slow,
                                             (178, 242, 255), C_CYAN, width=10, alpha=a_race,
                                             label="D+ SLOW", font=fonts["badge"], label_dy=-46)
            p_dn = draw_signal_pulse_on_line(draw, mfn(0.03, 0.528), mfn(0.97, 0.528), f_fast,
                                             (255, 238, 168), C_GOLD, width=10, alpha=a_race,
                                             label="D- FAST", font=fonts["badge"], label_dy=24)

            # Crimson SKEW GAP bracket dynamically stretching between D+ tip and D- tip!
            if p_dn[0] - p_dp[0] > 28.0 and f_fast < 0.96 and f_slow > 0.08:
                ym = (p_dp[1] + p_dn[1]) * 0.5
                draw.line([(p_dp[0], p_dp[1]), (p_dp[0], ym)], fill=(*C_CORAL, int(225 * a_race)), width=2)
                draw.line([(p_dn[0], p_dn[1]), (p_dn[0], ym)], fill=(*C_CORAL, int(225 * a_race)), width=2)
                draw.line([(p_dp[0], ym), (p_dn[0], ym)],      fill=(*C_CORAL, int(248 * a_race)), width=4)
                # Shaded red skew zone between the two wavefronts
                draw.rectangle((p_dp[0], p_dp[1] + 6, p_dn[0], p_dn[1] - 6),
                               fill=(250, 72, 62, int(48 * a_race)))
                if p_dn[0] - p_dp[0] > 95.0:
                    mx = int((p_dp[0] + p_dn[0]) * 0.5) - 48
                    draw.rounded_rectangle((mx, int(ym) - 16, mx + 96, int(ym) + 16), radius=6,
                                           fill=(24, 8, 10, int(228 * a_race)), outline=(*C_CORAL, int(215 * a_race)), width=1)
                    draw.text((mx + 10, int(ym) - 9), "31.5 ps", font=fonts["card_s"], fill=(*C_CORAL, int(252 * a_race)))

    # --- SHOT 2 (47.80..58.85s): Cross-Section E-Fields Out-of-Phase -> Common-Mode Dipole EMI! ---
    if 47.80 <= t <= 58.85:
        a2 = smoothstep(47.95, 48.50, t) * (1.0 - smoothstep(58.25, 58.80, t))
        if a2 > 0.01:
            pL = mfn(0.402, 0.502)
            pR = mfn(0.600, 0.502)
            pG = mfn(0.500, 0.588)
            # Out-of-phase glowing markers on D+ (cyan) and D- (coral-gold) showing phase mismatch!
            ph_p = 0.5 + 0.5 * math.sin(t * 7.5)
            ph_n = 0.5 + 0.5 * math.sin(t * 7.5 + math.pi * 0.50)  # 90-deg (50% UI) skew!
            rL = 22.0 + 18.0 * ph_p
            rR = 22.0 + 18.0 * ph_n
            draw.ellipse((pL[0] - rL, pL[1] - rL, pL[0] + rL, pL[1] + rL), outline=(*C_CYAN, int(210 * a2)), width=3)
            draw.ellipse((pR[0] - rR, pR[1] - rR, pR[0] + rR, pR[1] + rR), outline=(*C_GOLD, int(210 * a2)), width=3)

            # Vertical return-field lines down to L2 GND (asymmetric because of glass vs resin!)
            for ox in (-16, 0, 16):
                draw.line([(pL[0] + ox, pL[1] + 10), (pL[0] + ox, pG[1])], fill=(*C_CYAN, int(115 * a2)), width=2)
                draw.line([(pR[0] + ox, pR[1] + 10), (pR[0] + ox, pG[1])], fill=(*C_GOLD, int(115 * a2)), width=2)

            # Uncanceled Common-Mode Dipole EMI waves erupting straight upward above the pair!
            a_cm = smoothstep(50.2, 52.0, t) * a2
            if a_cm > 0.01:
                draw_emi_radiation_waves(draw, (pL[0] + pR[0]) * 0.5, pL[1] - 12, t, a_cm, scale=1.18)

    # --- SHOT 3 (58.85..86.20s): DOUBLE EMERALD SPLIT-SCANNER (0 deg -> 10 deg -> 1067 Spread Glass!) ---
    if 58.85 <= t <= 86.20:
        a3 = smoothstep(59.00, 59.50, t) * (1.0 - smoothstep(85.60, 86.15, t))
        sp_px = meta.get("split_px")
        s_mode = meta.get("slider_mode")
        if sp_px is not None:
            if s_mode == 1:
                a_sp = smoothstep(62.70, 63.10, t) * (1.0 - smoothstep(68.55, 68.85, t))
                draw_split_scanner_handle(draw, fonts, sp_px,
                                          "10-DEG ZIG-ZAG · 2.5 ps", C_EMERALD,
                                          "0-DEG STRAIGHT · 31.5 ps", C_CORAL,
                                          y_mid=555, alpha=a_sp)
            elif s_mode == 2:
                a_sp = smoothstep(78.40, 78.75, t) * (1.0 - smoothstep(82.55, 82.90, t))
                draw_split_scanner_handle(draw, fonts, sp_px,
                                          "1067 SPREAD · 0.4 ps", C_EMERALD,
                                          "1080 STD · 2.5 ps",    C_GOLD,
                                          y_mid=555, alpha=a_sp)

        # Synchronized LOCK-STEP emerald/gold wavefronts racing neck-and-neck along the 10-deg diagonal pair (> 68.4s)!
        a_sync = smoothstep(68.40, 69.30, t) * a3
        if a_sync > 0.01:
            cyc = ((t - 68.4) * 0.52) % 1.0
            # At 2.5 ps tiny 2% offset; at 0.4 ps (after 82.5s) dead-locked 0.3% offset!
            tiny_lag = 0.022 * (1.0 - smoothstep(78.5, 82.8, t)) + 0.003
            draw_signal_pulse_on_line(draw, mfn(0.02, 0.373), mfn(0.98, 0.622), clamp(cyc, 0.0, 1.0),
                                      (175, 255, 215), C_EMERALD, width=9, alpha=a_sync)
            draw_signal_pulse_on_line(draw, mfn(0.02, 0.402), mfn(0.98, 0.649), clamp(cyc + tiny_lag, 0.0, 1.0),
                                      (255, 240, 175), C_GOLD, width=9, alpha=a_sync)

    # =========================================================================
    # WATERMARK, ANIMATED DRAW-ON CAD CALLOUTS, LIVE EYE DIAGRAM CARD, CAPTIONS
    # =========================================================================
    wm_a = smoothstep(0.20, 0.90, t) * (1.0 - smoothstep(100.30, 100.90, t))
    draw_watermark(draw, fonts, wm_a)

    # Shot 0 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.365, 0.515), (56, 365),
                              "LENGTH MATCHED: 0.01 mm", "PCIe GEN4 DIFF PAIR (16 GT/s)", C_GOLD, t, 0.70, 12.80)
    draw_cad_callout_animated(draw, fonts, mfn(0.620, 0.535), (56, 1395),
                              "HIDDEN FIBERGLASS WEAVE", "ASYMMETRIC Dk RIGHT UNDER TRACES", C_CORAL, t, 9.80, 12.80)

    # Shot 1 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.28, 0.448), (56, 430),
                              "D+ OVER GLASS BUNDLE", "HIGHER Dk (4.35) · SLOWER PHASE", C_CYAN, t, 22.80, 47.60)
    draw_cad_callout_animated(draw, fonts, mfn(0.28, 0.528), (56, 1395),
                              "D- OVER RESIN WINDOW", "LOWER Dk (3.85) · 31.5 ps SKEW!", C_CORAL, t, 33.00, 47.60)

    # Shot 2 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.388, 0.548), (56, 430),
                              "D+ GLASS vs D- RESIN", "50% UI PHASE SHIFT · NO CANCELING", C_CORAL, t, 48.40, 58.65)
    draw_cad_callout_animated(draw, fonts, mfn(0.500, 0.588), (56, 1395),
                              "COMMON-MODE DIPOLE EMI", "71% MODE CONVERSION · -3.0 dB SCD21", C_CORAL, t, 52.20, 58.65)

    # Shot 3 callouts (appear cleanly AFTER Slider #1 @ 68.9s and AFTER Slider #2 @ 82.95s!)
    draw_cad_callout_animated(draw, fonts, mfn(0.45, 0.480), (56, 430),
                              "10-DEG ZIG-ZAG ROUTING", "AVERAGES GLASS & RESIN · 2.5 ps", C_EMERALD, t, 68.95, 78.30)
    draw_cad_callout_animated(draw, fonts, mfn(0.52, 0.520), (56, 1395),
                              "COMMON-MODE DROPS -21 dB", "SCD21: -3.0 TO -24.0 dB (PASS)", C_EMERALD, t, 72.00, 78.30)
    draw_cad_callout_animated(draw, fonts, mfn(0.48, 0.480), (56, 430),
                              "1067 SPREAD GLASS + 10 DEG", "UNIFORM Dk · 0.4 ps SKEW · WIDE EYE!", C_EMERALD, t, 82.95, 86.00)

    # Live PCIe Gen4 Oscilloscope Eye Diagram Card (Acts 2-4: 14.0..86.0s)
    a_eye = smoothstep(14.00, 14.80, t) * (1.0 - smoothstep(85.40, 86.05, t))
    draw_eye_diagram_card(draw, fonts, t, skew_ps, a_eye)

    # Act 5 Progressive Design Rule Card + Centered Outro
    a_rule = smoothstep(86.30, 86.90, t) * (1.0 - smoothstep(100.00, 100.65, t))
    draw_design_rule_card_animated(draw, fonts, t, a_rule)

    a_outro = smoothstep(100.55, 101.35, t)
    draw_outro(draw, fonts, a_outro)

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


def synth_studio_bed_and_sfx(sr=48000):
    n = int(round(DURATION * sr))
    t = np.arange(n, dtype=np.float32) / sr

    bed = (0.010 * np.sin(2.0 * np.pi * 65.41 * t)
           + 0.006 * np.sin(2.0 * np.pi * 98.00 * t)
           + 0.004 * np.sin(2.0 * np.pi * 146.83 * t) * (0.72 + 0.28 * np.sin(2.0 * np.pi * 0.12 * t)))
    env = np.clip(t / 1.6, 0.0, 1.0) * np.clip((DURATION - t) / 2.2, 0.0, 1.0)
    left  = bed * env
    right = bed * env * (0.98 + 0.02 * np.sin(2.0 * np.pi * 0.10 * t))

    def add_whoosh(t0, dur, amp):
        i0 = int(round(t0 * sr))
        m = int(round(dur * sr))
        if i0 < 0 or i0 + m > n:
            return
        rng = np.random.default_rng(int(t0 * 1000))
        noise = rng.standard_normal(m).astype(np.float32)
        ker = np.ones(28, dtype=np.float32) / 28.0
        sm = np.convolve(np.convolve(noise, ker, mode="same"), ker, mode="same")
        lt = np.arange(m, dtype=np.float32) / sr
        sig = sm * (np.sin(np.pi * lt / dur) ** 2.0) * amp
        left[i0:i0 + m]  += sig * 0.94
        right[i0:i0 + m] += sig * 1.06

    def add_click(t0, freq=1520.0, amp=0.055):
        i0 = int(round(t0 * sr))
        m = int(round(0.06 * sr))
        if i0 < 0 or i0 + m > n:
            return
        lt = np.arange(m, dtype=np.float32) / sr
        sig = np.sin(2.0 * np.pi * freq * lt) * np.exp(-lt * 80.0) * amp
        left[i0:i0 + m]  += sig
        right[i0:i0 + m] += sig

    def add_chime(t0, dur, f0, f1, amp):
        i0 = int(round(t0 * sr))
        m = int(round(dur * sr))
        if i0 < 0 or i0 + m > n:
            return
        lt = np.arange(m, dtype=np.float32) / sr
        freq = f0 + (f1 - f0) * (lt / dur)
        sig = np.sin(2.0 * np.pi * np.cumsum(freq) / sr) * (np.sin(np.pi * lt / dur) ** 1.6) * amp
        left[i0:i0 + m]  += sig
        right[i0:i0 + m] += sig

    # Precision interactive SFX locked to every physics beat!
    add_whoosh(0.15, 1.15, 0.11)             # Shot 0 CAD scan
    add_whoosh(8.90, 1.65, 0.13)             # Shot 0 X-Ray fiberglass weave peel
    add_whoosh(12.85, 0.95, 0.12)            # Cut to 1080 weave window
    add_chime(35.00, 0.95, 220, 180, 0.046)  # 31.5 ps Eye Closure FAIL
    add_whoosh(47.65, 0.95, 0.12)            # Cut to cross-section fields
    add_chime(52.20, 0.85, 240, 195, 0.042)  # Common-mode dipole EMI burst
    add_whoosh(58.70, 0.95, 0.11)            # Cut to double emerald slider
    add_whoosh(62.80, 1.90, 0.13)            # Slider #1: 10-deg zig-zag
    add_chime(68.80, 0.85, 392, 523, 0.046)  # 2.5 ps PASS lock
    add_whoosh(78.45, 1.75, 0.13)            # Slider #2: 1067 Spread Glass
    add_chime(82.85, 0.90, 440, 659, 0.048)  # 0.4 ps wide-open eye lock!
    add_whoosh(86.05, 0.95, 0.11)            # Cut to Act 5 SerDes board
    add_chime(86.40, 0.95, 523, 659, 0.044)  # Design rule reveal
    return left, right


def build_master_audio():
    sr = 48000
    n = int(round(DURATION * sr))
    left, right = synth_studio_bed_and_sfx(sr)

    vo = np.zeros(n, dtype=np.float32)
    for fname, t0 in VO_CLIPS:
        clip = read_wav_mono(os.path.join(AUDIO_DIR, fname), sr)
        i0 = int(round(t0 * sr))
        end = min(n, i0 + len(clip))
        vo[i0:end] += clip[:end - i0]

    vo_env = np.convolve(np.abs(vo), np.ones(4800, dtype=np.float32) / 4800.0, mode="same")
    duck = 1.0 - np.clip(vo_env * 6.5, 0.0, 0.56)
    mix_l = left * duck + vo * 0.94
    mix_r = right * duck + vo * 0.94

    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    if peak > 0.95:
        mix_l *= 0.95 / peak
        mix_r *= 0.95 / peak

    inter = np.empty(n * 2, dtype=np.int16)
    inter[0::2] = np.clip(mix_l * 32767.0, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(mix_r * 32767.0, -32768, 32767).astype(np.int16)

    raw_wav = "/tmp/fwe_raw_mix.wav"
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(inter.tobytes())

    master_m4a = "/tmp/fwe_master.m4a"
    subprocess.run([
        FFMPEG_BIN, "-y", "-loglevel", "error", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14:TP=-1.5:LRA=8",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        master_m4a,
    ], check=True)
    return master_m4a


def run_preview():
    out_dir = "/tmp/fwe_preview"
    os.makedirs(out_dir, exist_ok=True)
    scenes = load_scenes()
    fonts  = load_fonts()
    vig    = make_vignette_mask()

    samples = [
        ( 6.00, "01_s01a_hero"),
        (10.10, "02_s01_xray_peel"),
        (19.00, "03_s02a_dk_contrast"),
        (36.10, "04_s02a_phase_race"),
        (43.20, "05_s02a_eye_closed"),
        (54.50, "06_s03_dipole_emi"),
        (65.80, "07_s02_slider1_10deg"),
        (73.50, "08_s02b_sync_2p5ps"),
        (80.65, "09_s02_slider2_1067"),
        (84.40, "10_s02c_open_0p4ps"),
        (99.20, "11_act5_rule"),
        (102.5, "12_outro"),
    ]
    thumbs = []
    for ts, name in samples:
        comp = composite_frame(ts, scenes, fonts, vig)
        im = Image.fromarray(comp, "RGB")
        jpg = os.path.join(out_dir, f"{name}.jpg")
        im.save(jpg, quality=92)
        thumbs.append(im.resize((360, 640), Image.LANCZOS))
        print(f"Previewed {jpg}")

    sheet = Image.new("RGB", (360 * 4, 640 * 3))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 4) * 360, (i // 4) * 640))
    sp = os.path.join(out_dir, "sheet_12.jpg")
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering EBU R128 -14 LUFS voice-00 + interactive SFX stereo audio ({DURATION:.2f}s)...", flush=True)
    master_m4a = build_master_audio()

    print(f"[2/3] Loading unified Midnight-Blue PCB phase assets & streaming {N_FRAMES} frames...", flush=True)
    scenes = load_scenes()
    fonts  = load_fonts()
    vig    = make_vignette_mask()

    ff_proc = subprocess.Popen(
        [
            FFMPEG_BIN, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
            "-i", master_m4a,
            "-c:v", "libx264", "-preset", "medium", "-crf", "16",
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
            t_sec = i / float(FPS)
            comp = composite_frame(t_sec, scenes, fonts, vig)
            ff_proc.stdin.write(comp.tobytes())
            if (i + 1) % 250 == 0 or i == N_FRAMES - 1:
                el = time.time() - t0
                fps_eff = (i + 1) / max(el, 1e-3)
                eta = (N_FRAMES - (i + 1)) / max(fps_eff, 1e-3)
                print(f"  Frame {i+1:4d}/{N_FRAMES} ({100.0*(i+1)/N_FRAMES:5.1f}%) · {fps_eff:.2f} fps · elapsed {el:.1f}s · ETA {eta:.0f}s", flush=True)
    finally:
        ff_proc.stdin.close()

    f_err = ff_proc.stderr.read().decode("utf-8", errors="replace")
    rc = ff_proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}):\n{f_err[-2000:]}")

    sz_mb = os.path.getsize(OUT_MP4) / (1024.0 * 1024.0)
    print(f"[3/3] DONE! Wrote {OUT_MP4} ({sz_mb:.2f} MB) in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 12 mid-action interactive keyframes")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
