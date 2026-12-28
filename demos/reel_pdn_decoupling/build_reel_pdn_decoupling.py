#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v5 Production Pipeline
Topic: Decoupling Capacitors, Mounting Loop Inductance & PDN Impedance
       (Why 0402 + Dual Vias / VIPPO Beats 0805 + Long Traces)
Standard: demos/SMTINSIDER_PRODUCTION_STANDARD.md (100% Unified Midnight-Blue PCB + voice-00)
Format: 1080x1920 @ 30fps, 94.50s (2835 frames), H.264 High CRF 16, -14 LUFS Stereo AAC

Verified Physics (src/engine/calculators/powerThermalComp.js -> calcPdn & RLC branch model):
  - Rail: 1.8 V, 5% max ripple (90 mV), 2.0 A load transient -> Z_target = 45.0 mOhm
  - Bank: 10x 100 nF (0.1 uF) X7R MLCC, ESR = 15 mOhm each
  - BAD (0805 + 5 mm narrow traces + single distant vias):
      L_pkg = 0.85 nH + L_mount = 3.65 nH = 4.50 nH (81% from PCB layout!)
      SRF = 7.5 MHz | Single |Z|@100MHz = 2.81 Ohm | 10x Bank |Z|@100MHz = 281 mOhm (FAIL 6.2x!)
  - GOOD (0402 + short wide pads + tight dual vias):
      L_pkg = 0.35 nH + L_mount = 0.45 nH = 0.80 nH (5.6x drop) | SRF = 17.8 MHz
  - BEST (0402 + Via-in-Pad / VIPPO straight to L2 GND & L3 PWR):
      L_pkg = 0.35 nH + L_mount = 0.25 nH = 0.60 nH (7.5x drop!)
      SRF = 20.5 MHz | Single |Z|@100MHz = 0.36 Ohm | 10x Bank |Z|@100MHz = 36 mOhm (PASS < 45 mOhm!)

True In-Frame Interactive Motion Graphics on Every Shot:
  - Shot 0 (s01a -> s01b): CAD scan across QFP + long 5 mm trace -> pulsing red inductor coil graphic
            appearing right over the 0805 trace above 10 MHz -> preview wipe showing close 0402 placement
  - Shot 1 (s02a 4L Cutaway): Animated red high-frequency current loop racing down the entire wide 4.5 nH
            rectangular loop (L3 PWR -> distant right via -> 5 mm L1 trace -> 0805 -> 5 mm L1 trace ->
            distant left via -> L2 GND) with pulsing crimson loop-area fill & live log-log PDN |Z|(f) curve!
  - Shot 2 (s03a -> Live Shrink + 4x Sequential Via Drilling -> s03b): Radial emerald compression pulse
            shrinking 0805 -> 0402 followed by 4 crisp sequential drill flashes installing the 4 tight
            dual vias beside short wide pads!
  - Shot 3 (s02a <-> s02b Emerald Split-Scanner): Interactive BEFORE/AFTER vertical emerald slider
            collapsing the giant 4.5 nH 0805 loop into the tiny 0.6 nH 0402 VIPPO loop while the live
            log-log PDN |Z|(f) curve shifts SRF 7.5 -> 20.5 MHz and plunges from 281 to 36 mOhm (PASS)!
  - Shot 4 (s04 BGA Array): Glowing emerald PDN power-delivery pulse ringing the dense 0402 array +
            step-by-step DESIGN RULE · PDN DECOUPLING card + centered SMTINSIDER outro.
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
DURATION = 94.50
N_FRAMES = int(round(DURATION * FPS))  # 2835 frames

REPO_ROOT  = "/home/user/pdf"
SCENES_DIR = os.path.join(REPO_ROOT, "demos/reel_pdn_decoupling/scenes")
AUDIO_DIR  = os.path.join(REPO_ROOT, "demos/reel_pdn_decoupling/audio")
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"
OUT_MP4    = os.path.join(REPO_ROOT, "demos/reel_pdn_decoupling/SMTInsider_PDN_Decoupling_9x16.mp4")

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
C_CARD_BG = (8, 14, 22, 212)
C_CARD_BD = (220, 236, 252, 46)
C_PILL_BG = (5, 9, 15, 186)

# Exact voice-00 placements (natural 1.00x baritone, verified 101-108 Hz)
VO_CLIPS = [
    ("vo_01_hook.wav",        0.00),  # 14.32s -> 14.32s
    ("vo_02_inductance.wav", 14.55),  # 30.02s -> 44.57s
    ("vo_03_shrink.wav",     44.80),  # 14.24s -> 59.04s
    ("vo_04_compare.wav",    59.30),  # 19.32s -> 78.62s
    ("vo_05_rule.wav",       78.90),  # 14.78s -> 93.68s
]

# Captions locked strictly to measured RMS voice-00 speech bursts (text, gold_highlight)
CAPTIONS = [
    # Act 1 (0.00..14.55s)
    ( 0.00,  5.10, "Placing a 100 nF decoupling capacitor on your schematic is easy.", "100 nF decoupling"),
    ( 5.92,  8.95, "Route it with a 5 mm trace and a single via,",                     "5 mm trace"),
    ( 9.28, 14.18, "and above 10 MHz it stops decoupling — and acts like an inductor.", "acts like an inductor"),
    # Act 2 (14.55..44.80s)
    (14.55, 20.62, "On a 1.8 V rail with a 2 A transient, target PDN impedance is 45 mOhm.", "45 mOhm"),
    (21.08, 24.52, "Now look at an 0805 capacitor on long narrow traces.",             "0805 capacitor"),
    (24.95, 30.85, "Package ESL adds 0.85 nH — traces & distant vias pile on 3.65 nH.", "3.65 nH"),
    (31.50, 36.65, "That 4.5 nH loop drags self-resonance down to just 7.5 MHz.",      "7.5 MHz"),
    (37.02, 41.72, "At 100 MHz, ten capacitors still sit at 281 mOhm —",               "281 mOhm"),
    (41.92, 44.48, "failing target PDN impedance by over 6×.",                         "over 6×"),
    # Act 3 (44.80..59.30s)
    (44.82, 49.45, "Over 80% of that inductance came from PCB layout, not the cap.",   "Over 80%"),
    (50.02, 54.52, "Shrink to 0402 and place dual vias right beside the pads —",       "0402"),
    (54.76, 58.78, "or use via-in-pad straight into the power and ground planes.",     "via-in-pad"),
    # Act 4 (59.30..78.90s)
    (59.32, 60.86, "Watch the current loop collapse.",                                 "loop collapse"),
    (61.14, 67.00, "Total inductance drops 7.5× — from 4.5 nH down to 0.6 nH.",       "0.6 nH"),
    (67.42, 70.72, "Self-resonance nearly triples to 20.5 MHz,",                       "20.5 MHz"),
    (71.04, 75.42, "and 100 MHz PDN impedance plunges straight down to 36 mOhm —",     "36 mOhm"),
    (75.72, 78.04, "cleanly below the 45 mOhm target.",                                "45 mOhm target"),
    # Act 5 (78.90..94.50s)
    (78.92, 79.76, "The rule of thumb:",                                               "rule of thumb"),
    (79.96, 83.42, "Place 0402 decoupling caps right at the power pins,",              "0402 decoupling"),
    (83.68, 86.90, "use short wide stubs with dual vias or via-in-pad,",               "dual vias or via-in-pad"),
    (87.14, 89.80, "and keep power and ground planes tightly coupled.",                "tightly coupled"),
    (90.66, 93.52, "Follow SMT Insider for more hardware engineering.",                "SMT Insider"),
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
        "s01a_hero_mcu_bad",
        "s01b_hero_mcu_good",
        "s02a_cutaway_0805_long",
        "s02b_cutaway_0402_vippo",
        "s03a_top_0805_single",
        "s03b_top_0402_dual",
        "s04_bga_decoupling_array",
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


def eval_loop_inductance_nh(t):
    """Exact total mounting loop inductance L_total (nH) synced to voice-00 & sliders."""
    # Act 2 (14.55..44.80s): 0805 + 5 mm traces = 4.50 nH
    # Act 3 (44.80..59.30s): Shrinks 0805 (4.50 nH) -> 0402 + dual vias (0.80 nH) at 50.2..54.5s
    # Act 4 (59.30..78.90s): Emerald slider sweeps 0805 (4.50 nH) -> 0402 VIPPO (0.60 nH) at 61.2..66.5s!
    if t < 44.80:
        return 4.50
    elif t < 59.30:
        u = smoothstep(50.20, 54.60, t)
        return 4.50 + (0.80 - 4.50) * u
    else:
        u = smoothstep(61.10, 66.40, t)
        return 4.50 + (0.60 - 4.50) * u


def calc_bank10_z_mohm(freq_mhz, l_nh, c_nf=100.0, esr_mohm=15.0, n_caps=10):
    """Exact parallel RLC magnitude |Z|(f) in mOhm for N identical 100 nF MLCCs."""
    w = 2.0 * math.pi * freq_mhz * 1e6
    L = l_nh * 1e-9
    C = c_nf * 1e-9
    R = esr_mohm * 1e-3
    x = w * L - 1.0 / (w * C)
    z_single = math.hypot(R, x)
    return (z_single / n_caps) * 1000.0


def calc_srf_mhz(l_nh, c_nf=100.0):
    return 1.0 / (2.0 * math.pi * math.sqrt(l_nh * 1e-9 * c_nf * 1e-9)) / 1e6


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
def draw_curved_flow_ribbon(draw, pts_px, phase, color_core, color_glow, width=9, alpha=1.0, seg_frac=0.35, conduit_a=55):
    if alpha <= 0.01 or len(pts_px) < 2:
        return
    segs = [0.0]
    for i in range(len(pts_px) - 1):
        segs.append(segs[-1] + math.hypot(pts_px[i + 1][0] - pts_px[i][0], pts_px[i + 1][1] - pts_px[i][1]))
    total = segs[-1]
    if total < 12.0:
        return

    def sample(s):
        s = clamp(s, 0.0, total)
        for i in range(len(segs) - 1):
            if s <= segs[i + 1] or i == len(segs) - 2:
                u = (s - segs[i]) / max(segs[i + 1] - segs[i], 1e-6)
                return (pts_px[i][0] + (pts_px[i + 1][0] - pts_px[i][0]) * u,
                        pts_px[i][1] + (pts_px[i + 1][1] - pts_px[i][1]) * u)
        return pts_px[-1]

    if conduit_a > 0:
        draw.line(pts_px, fill=(*color_glow, int(conduit_a * alpha)), width=int(width * 1.45), joint="curve")

    seg_len = min(total * seg_frac, 175.0)
    head_s = phase * (total + seg_len * 0.30)
    s0 = clamp(head_s - seg_len, 0.0, total)
    s1 = clamp(head_s, 0.0, total)
    if s1 - s0 < 10.0:
        return
    fade = math.sin(math.pi * clamp(phase, 0.0, 1.0)) ** 0.65 * alpha
    n_sub = 22
    sub_pts = [sample(s0 + (s1 - s0) * (k / n_sub)) for k in range(n_sub + 1)]
    draw.line(sub_pts, fill=(*color_glow, int(92 * fade)), width=int(width * 2.3), joint="curve")
    draw.line(sub_pts, fill=(*color_core, int(244 * fade)), width=max(3, int(width * 0.78)), joint="curve")

    p_tip = sample(s1)
    p_bk  = sample(max(0.0, s1 - 18.0))
    dx, dy = p_tip[0] - p_bk[0], p_tip[1] - p_bk[1]
    L = math.hypot(dx, dy)
    if L > 2.0:
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        hw = width * 1.45
        tip = (p_tip[0] + ux * 7, p_tip[1] + uy * 7)
        bl  = (p_tip[0] - ux * 13 + nx * hw, p_tip[1] - uy * 13 + ny * hw)
        br  = (p_tip[0] - ux * 13 - nx * hw, p_tip[1] - uy * 13 - ny * hw)
        draw.polygon([tip, bl, br], fill=(*color_core, int(248 * fade)))


def draw_inductor_coil_overlay(draw, p0, p1, t_sec, alpha):
    """Draws a glowing crimson schematic inductor coil right along a long PCB trace!"""
    if alpha <= 0.01:
        return
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = max(math.hypot(dx, dy), 1.0)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    n_turns = 5
    pts = []
    steps = 90
    pulse = 0.78 + 0.22 * math.sin(t_sec * 6.5)
    for k in range(steps + 1):
        u = k / steps
        # Taper into straight ends at 0..0.12 and 0.88..1.0
        if u < 0.12 or u > 0.88:
            amp = 0.0
        else:
            v = (u - 0.12) / 0.76
            amp = -abs(math.sin(v * n_turns * math.pi)) * 28.0
        px = p0[0] + dx * u + nx * amp
        py = p0[1] + dy * u + ny * amp
        pts.append((px, py))
    draw.line(pts, fill=(*C_CORAL, int(86 * alpha * pulse)), width=12, joint="curve")
    draw.line(pts, fill=(255, 185, 165, int(245 * alpha * pulse)), width=3, joint="curve")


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
    draw.line([(sx, 415), (sx, 1425)], fill=(*beam_col, int(46 * alpha)), width=16)
    draw.line([(sx, 415), (sx, 1425)], fill=(*beam_col, int(124 * alpha)), width=6)
    draw.line([(sx, 415), (sx, 1425)], fill=(*C_WHITE,  int(245 * alpha)), width=2)

    r = 25
    draw.ellipse((sx - r, y_mid - r, sx + r, y_mid + r),
                 fill=(8, 14, 22, int(235 * alpha)),
                 outline=(*beam_col, int(242 * alpha)), width=3)
    draw.polygon([(sx - 13, y_mid), (sx - 5, y_mid - 7), (sx - 5, y_mid + 7)], fill=(*C_WHITE, int(245 * alpha)))
    draw.polygon([(sx + 13, y_mid), (sx + 5, y_mid - 7), (sx + 5, y_mid + 7)], fill=(*C_WHITE, int(245 * alpha)))

    if sx > 270:
        lb = draw.textbbox((0, 0), left_label, font=fonts["badge"])
        lw = lb[2] - lb[0]
        lx0 = max(56, sx - lw - 58)
        draw.rounded_rectangle((lx0, y_mid - 20, lx0 + lw + 26, y_mid + 20), radius=10,
                               fill=(7, 15, 22, int(224 * alpha)),
                               outline=(*left_col, int(175 * alpha)), width=1)
        draw.text((lx0 + 13, y_mid - 11), left_label, font=fonts["badge"], fill=(*left_col, int(250 * alpha)))
    if sx < W - 270:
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
    draw.text((x0 + 34, y0 + 30), "PDN · DECOUPLING", font=fonts["wm_sub"], fill=(*C_MUTED, int(208 * alpha_f)))


def draw_pdn_impedance_card(draw, fonts, t_sec, l_nh, alpha_f):
    """Floating Live Log-Log PDN Impedance |Z|(f) Analyzer (1 MHz .. 500 MHz, 10x 100 nF bank)."""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 520, 122, 504, 272
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], int(C_CARD_BG[3] * alpha_f)),
                           outline=(*C_CARD_BD[:3], int(C_CARD_BD[3] * alpha_f)), width=1)

    z100 = calc_bank10_z_mohm(100.0, l_nh)
    srf  = calc_srf_mhz(l_nh)

    if z100 > 90.0:
        stat_col = C_CORAL
        stat_str = f"FAIL · {z100/45.0:.1f}× Z_TGT"
    elif z100 > 45.0:
        stat_col = C_AMBER
        stat_str = "COLLAPSING..."
    else:
        stat_col = C_EMERALD
        stat_str = "PASS · < 45 mOhm"

    a_hi = int(250 * alpha_f)
    a_lo = int(205 * alpha_f)
    draw.text((x0 + 22, y0 + 17), "PDN |Z| @ 100 MHz · 10× 100 nF", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
    draw.text((x0 + 22, y0 + 43), f"{z100:4.0f} mOhm", font=fonts["card_v"], fill=(*stat_col, a_hi))
    sb = draw.textbbox((0, 0), stat_str, font=fonts["card_s"])
    draw.text((x0 + cw - 22 - (sb[2] - sb[0]), y0 + 55), stat_str, font=fonts["card_s"], fill=(*stat_col, a_hi))

    # Live Log-Log V-curve Plot: f in [1 MHz .. 500 MHz], |Z| in [1 mOhm .. 1000 mOhm]
    px0, py0, pw, ph = x0 + 22, y0 + 96, cw - 44, 120
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=8,
                           fill=(4, 8, 13, int(170 * alpha_f)),
                           outline=(255, 255, 255, int(26 * alpha_f)), width=1)

    log_f_min, log_f_max = math.log10(1.0), math.log10(500.0)
    log_z_min, log_z_max = math.log10(1.0), math.log10(1000.0)

    def map_pt(fmhz, zmohm):
        u = clamp((math.log10(max(fmhz, 1.0)) - log_f_min) / (log_f_max - log_f_min), 0.0, 1.0)
        v = clamp((math.log10(clamp(zmohm, 1.0, 1000.0)) - log_z_min) / (log_z_max - log_z_min), 0.0, 1.0)
        return (px0 + 10 + u * (pw - 20), py0 + ph - 10 - v * (ph - 20))

    # Subtle vertical decade markers (10 MHz, 100 MHz)
    for fmk in (10.0, 100.0):
        mx, _ = map_pt(fmk, 10.0)
        draw.line([(mx, py0 + 6), (mx, py0 + ph - 6)], fill=(255, 255, 255, int(22 * alpha_f)), width=1)

    # Gold dashed Z_TARGET = 45 mOhm horizontal limit line
    _, y_tgt = map_pt(10.0, 45.0)
    for dx in range(px0 + 10, px0 + pw - 10, 10):
        draw.line([(dx, y_tgt), (min(dx + 5, px0 + pw - 10), y_tgt)], fill=(*C_GOLD, int(212 * alpha_f)), width=1)
    draw.text((px0 + 14, py0 + ph - 22), "Z_TGT 45 mOhm", font=fonts["card_s"], fill=(*C_GOLD, int(232 * alpha_f)))

    # Faint ghost reference of BAD 4.50 nH curve when improving (< 4.2 nH)
    if l_nh < 4.2:
        ghost_pts = [map_pt(10 ** (log_f_min + (k / 50.0) * (log_f_max - log_f_min)),
                            calc_bank10_z_mohm(10 ** (log_f_min + (k / 50.0) * (log_f_max - log_f_min)), 4.50))
                     for k in range(51)]
        draw.line(ghost_pts, fill=(*C_CORAL, int(55 * alpha_f)), width=2)

    # Active live RLC curve!
    curve_pts = [map_pt(10 ** (log_f_min + (k / 64.0) * (log_f_max - log_f_min)),
                        calc_bank10_z_mohm(10 ** (log_f_min + (k / 64.0) * (log_f_max - log_f_min)), l_nh))
                 for k in range(65)]
    draw.line(curve_pts, fill=(*stat_col, int(68 * alpha_f)), width=8, joint="curve")
    draw.line(curve_pts, fill=(*stat_col, int(248 * alpha_f)), width=3, joint="curve")

    # Highlighted 100 MHz operating marker dot + SRF dip marker
    p100 = map_pt(100.0, z100)
    draw.ellipse((p100[0] - 7, p100[1] - 7, p100[0] + 7, p100[1] + 7), fill=(*stat_col, a_hi))
    draw.ellipse((p100[0] - 3, p100[1] - 3, p100[0] + 3, p100[1] + 3), fill=(*C_WHITE, a_hi))
    draw.text((p100[0] - 30, py0 + ph - 22), "100M", font=fonts["card_s"], fill=(*C_MUTED, int(190 * alpha_f)))

    # Footer telemetry line
    foot = f"LOOP L: {l_nh:4.2f} nH · SRF: {srf:4.1f} MHz"
    draw.text((x0 + 22, y0 + 228), foot, font=fonts["card_s"], fill=(*stat_col, a_hi))


def draw_design_rule_card_animated(draw, fonts, t_sec, alpha_f):
    if alpha_f <= 0.01:
        return
    cw, ch = 944, 404
    x0 = (W - cw) // 2
    y0 = 172
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=22,
                           fill=(7, 13, 21, int(224 * alpha_f)),
                           outline=(*C_GOLD, int(84 * alpha_f)), width=2)

    u0 = smoothstep(79.00, 79.60, t_sec) * alpha_f
    u1 = smoothstep(79.90, 80.55, t_sec) * alpha_f
    u2 = smoothstep(83.55, 84.15, t_sec) * alpha_f
    u3 = smoothstep(86.95, 87.55, t_sec) * alpha_f
    u4 = smoothstep(88.20, 88.90, t_sec) * alpha_f

    draw.rounded_rectangle((x0 + 28, y0 + 34, x0 + 34, y0 + 132), radius=3, fill=(*C_GOLD, int(250 * u0)))
    draw.text((x0 + 54, y0 + 32), "DESIGN RULE · PDN DECOUPLING", font=fonts["rule_k"], fill=(*C_GOLD, int(250 * u0)))

    if u1 > 0.01:
        s = (1.0 - u1) * 14
        draw.text((x0 + 54, y0 + 68 + s), "0402 caps right at power pins", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * u1)))
    if u2 > 0.01:
        s = (1.0 - u2) * 12
        draw.text((x0 + 54, y0 + 150 + s), "Short wide stubs + dual vias or VIPPO", font=fonts["rule_b"], fill=(*C_SOFT, int(234 * u2)))
    if u3 > 0.01:
        s = (1.0 - u3) * 12
        draw.text((x0 + 54, y0 + 198 + s), "Tightly coupled PWR / GND plane pair (2 mil)", font=fonts["rule_b"], fill=(*C_SOFT, int(234 * u3)))

    if u4 > 0.01:
        draw.line([(x0 + 54, y0 + 268), (x0 + cw - 54, y0 + 268)], fill=(255, 255, 255, int(38 * u4)), width=1)
        draw.text((x0 + 54,  y0 + 290), "0805 LONG: 4.5 nH", font=fonts["rule_m"], fill=(*C_CORAL,   int(252 * u4)))
        draw.text((x0 + 344, y0 + 290), "0402 VIPPO: 0.6 nH", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * u4)))
        draw.rounded_rectangle((x0 + 644, y0 + 280, x0 + 894, y0 + 326), radius=10,
                               fill=(*C_GOLD, int(38 * u4)), outline=(*C_GOLD, int(175 * u4)), width=1)
        draw.text((x0 + 662, y0 + 290), "DROP: -7.5× L", font=fonts["rule_m"], fill=(*C_GOLD, int(252 * u4)))
        draw.text((x0 + 54,  y0 + 346), "1.8 V · dI = 2.0 A · Z_TGT = 45 mOhm · 100 MHz: 281 TO 36 mOhm",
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

    def shot_s01_hook(tt):
        u = ease_in_out(tt / 14.55)
        zoom = 1.03 + 0.12 * u
        cx, cy = 0.50 + 0.03 * u, 0.51
        return crop_camera(scenes["s01a_hero_mcu_bad"], zoom, cx, cy)

    def shot_s02a_cutaway(tt):
        u = ease_in_out((tt - 14.35) / 30.6)
        zoom = 1.03 + 0.13 * u
        cx, cy = 0.50, 0.505
        return crop_camera(scenes["s02a_cutaway_0805_long"], zoom, cx, cy)

    def shot_s03_shrink_drill(tt):
        u = ease_in_out((tt - 44.60) / 14.9)
        zoom = 1.04 + 0.11 * u
        cx, cy = 0.50, 0.505
        im_bad,  mfn = crop_camera(scenes["s03a_top_0805_single"], zoom, cx, cy)
        im_good, _   = crop_camera(scenes["s03b_top_0402_dual"],   zoom, cx, cy)
        if tt < 49.90:
            return im_bad, mfn
        if tt > 54.60:
            return im_good, mfn

        a = np.asarray(im_bad,  dtype=np.float32)
        b = np.asarray(im_good, dtype=np.float32)

        # Stage A (50.0..51.8s): Radial compression morph shrinks 0805 + erases long traces into clean 0402!
        su = smoothstep(50.00, 51.85, tt)
        # Mask out the 4 dual-via drill circles until each via sequentially drills at 51.9..54.2s!
        via_coords = [(0.388, 0.483), (0.388, 0.520), (0.610, 0.483), (0.610, 0.520)]
        drill_starts = [51.90, 52.45, 53.00, 53.55]

        # Base weight w = su everywhere EXCEPT inside the 4 via zones before their drill time
        w = np.full((H, W), su, dtype=np.float32)
        px_x = scenes["_xx"] * W
        px_y = scenes["_yy"] * H
        active_sparks = []
        for (vnx, vny), t_st in zip(via_coords, drill_starts):
            vx, vy = mfn(vnx, vny)
            du = smoothstep(t_st, t_st + 0.42, tt)
            r2 = ((px_x - vx) ** 2 + (px_y - vy) ** 2) / (46.0 ** 2)
            v_mask = np.clip(1.0 - r2, 0.0, 1.0)
            # Inside this via zone, cap weight to du so the via pops in cleanly ONLY when drilled!
            w = w * (1.0 - v_mask) + (du * su) * v_mask
            if t_st - 0.02 <= tt <= t_st + 0.55:
                active_sparks.append((vx, vy, clamp((tt - t_st) / 0.55, 0.0, 1.0)))
        meta["drill_sparks"] = active_sparks
        meta["shrink_u"] = su if 49.95 <= tt <= 52.00 else None
        out_arr = np.clip(a * (1.0 - w[:, :, None]) + b * w[:, :, None], 0, 255).astype(np.uint8)
        return Image.fromarray(out_arr, "RGB"), mfn

    def shot_s02_vippo_slider(tt):
        u = ease_in_out((tt - 59.10) / 14.0)
        zoom = 1.04 + 0.10 * u
        cx, cy = 0.50, 0.505
        im_bad,  mfn = crop_camera(scenes["s02a_cutaway_0805_long"], zoom, cx, cy)
        im_best, _   = crop_camera(scenes["s02b_cutaway_0402_vippo"], zoom, cx, cy)
        if tt < 61.00:
            meta["vippo_split"] = 0.06 * W
            return im_bad, mfn
        if tt > 66.60:
            meta["vippo_split"] = None
            return im_best, mfn
        su = smoothstep(61.05, 66.45, tt)
        split_x = 0.06 + 0.92 * su
        meta["vippo_split"] = split_x * W
        w = np.clip((split_x - scenes["_xx"]) / 0.010, 0.0, 1.0)[:, :, None]
        a = np.asarray(im_bad,  dtype=np.float32)
        b = np.asarray(im_best, dtype=np.float32)
        return Image.fromarray(np.clip(a * (1.0 - w) + b * w, 0, 255).astype(np.uint8), "RGB"), mfn

    def shot_s01b_hero_reveal(tt):
        u = ease_in_out((tt - 72.30) / 6.8)
        return crop_camera(scenes["s01b_hero_mcu_good"], 1.04 + 0.10 * u, 0.48, 0.51)

    def shot_s04_outro(tt):
        u = ease_in_out((tt - 78.70) / 15.8)
        im, mfn = crop_camera(scenes["s04_bga_decoupling_array"], 1.04 + 0.10 * u, 0.50, 0.505)
        arr = (np.asarray(im, dtype=np.float32) * (0.92 - 0.46 * smoothstep(79.0, 81.0, tt))).astype(np.uint8)
        return Image.fromarray(arr, "RGB"), mfn

    cuts = [
        ( 0.00, 14.55, shot_s01_hook),
        (14.55, 44.80, shot_s02a_cutaway),
        (44.80, 59.30, shot_s03_shrink_drill),
        (59.30, 72.50, shot_s02_vippo_slider),
        (72.50, 78.90, shot_s01b_hero_reveal),
        (78.90, 95.00, shot_s04_outro),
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

    l_nh = eval_loop_inductance_nh(t)

    # Physical additive studio glows synced to inductance / drill events
    if 9.0 <= t <= 14.4:
        w = smoothstep(9.0, 10.6, t) * (1.0 - smoothstep(13.9, 14.4, t))
        px, py = mfn(0.54, 0.51)
        add_radial_glow(base_rgb, px, py, 210, (255, 62, 42), 0.24 * w * (0.8 + 0.2 * math.sin(t * 6.0)))
    elif 22.0 <= t <= 44.6:
        w = smoothstep(22.0, 26.0, t) * (1.0 - smoothstep(44.0, 44.6, t))
        px, py = mfn(0.50, 0.54)
        add_radial_glow(base_rgb, px, py, 250, (255, 58, 40), 0.20 * w * (0.85 + 0.15 * math.sin(t * 5.0)))
    for (vx, vy, du) in meta.get("drill_sparks", []):
        add_radial_glow(base_rgb, vx, vy, 110, (110, 255, 190), 0.36 * (1.0 - du * 0.6))

    img = Image.fromarray(base_rgb, "RGB").convert("RGBA")
    img.alpha_composite(vig_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # =========================================================================
    # PER-SCENE INTERACTIVE PHYSICAL MOTION GRAPHICS
    # =========================================================================

    # --- SHOT 0 (0.00..14.55s): CAD Scan -> 5 mm Trace Dimension -> Red Parasitic Inductor Coil! ---
    if 0.0 <= t <= 14.55:
        a0 = 1.0 - smoothstep(14.00, 14.50, t)
        if 0.15 <= t <= 1.75:
            su = smoothstep(0.15, 1.75, t)
            sx = -120 + su * (W + 320)
            sa = math.sin(math.pi * su) * a0
            draw.line([(sx, 540), (sx - 180, 1320)], fill=(*C_CYAN, int(52 * sa)), width=26)
            draw.line([(sx, 540), (sx - 180, 1320)], fill=(*C_CYAN, int(195 * sa)), width=3)

        # CAD 5.0 mm trace dimension line above the two long gold traces (5.8..14.4s)
        dim_u = ease_out_cubic((t - 5.80) / 0.60) * a0
        if dim_u > 0.01:
            pL = mfn(0.320, 0.450)
            pR = mfn(0.680, 0.490)
            pE = (pL[0] + (pR[0] - pL[0]) * dim_u, pL[1] + (pR[1] - pL[1]) * dim_u)
            draw.line([pL, mfn(0.310, 0.484)], fill=(*C_GOLD, int(170 * dim_u)), width=2)
            draw.line([pR, mfn(0.690, 0.522)], fill=(*C_GOLD, int(170 * dim_u)), width=2)
            draw.line([pL, pE], fill=(*C_GOLD, int(242 * dim_u)), width=3)
            draw.ellipse((pL[0] - 5, pL[1] - 5, pL[0] + 5, pL[1] + 5), fill=(*C_GOLD, int(248 * dim_u)))
            draw.ellipse((pE[0] - 5, pE[1] - 5, pE[0] + 5, pE[1] + 5), fill=(*C_GOLD, int(248 * dim_u)))
            mx = int((pL[0] + pR[0]) * 0.5) - 52
            my = int((pL[1] + pR[1]) * 0.5) - 48
            draw.rounded_rectangle((mx, my, mx + 104, my + 34), radius=8,
                                   fill=(22, 16, 6, int(218 * dim_u)), outline=(*C_GOLD, int(205 * dim_u)), width=1)
            draw.text((mx + 14, my + 5), "5.0 mm", font=fonts["cad_dim"], fill=(*C_GOLD, int(252 * dim_u)))

        # Glowing red schematic INDUCTOR COIL materializing right on the long traces above 10 MHz (9.2..14.5s)!
        a_coil = smoothstep(9.25, 10.10, t) * a0
        if a_coil > 0.01:
            draw_inductor_coil_overlay(draw, mfn(0.315, 0.490), mfn(0.680, 0.530), t, a_coil)

    # --- SHOT 1 (14.55..44.80s): Giant 4.5 nH Current Loop Racing Around 4L Cutaway! ---
    if 14.55 <= t <= 44.80:
        a1 = smoothstep(14.70, 15.30, t) * (1.0 - smoothstep(44.20, 44.75, t))
        a_loop = smoothstep(20.50, 22.00, t) * a1
        if a_loop > 0.01:
            # Giant rectangular 4.5 nH loop area fill inside the 4L cutaway!
            loop_poly = [
                mfn(0.105, 0.500),
                mfn(0.892, 0.500),
                mfn(0.892, 0.576),
                mfn(0.105, 0.542),
            ]
            draw.polygon(loop_poly, fill=(250, 72, 60, int((42 + 18 * math.sin(t * 5.0)) * a_loop)))

            # Full clockwise HF decoupling current loop: L3 PWR -> right via -> L1 trace -> 0805 -> L1 trace -> left via -> L2 GND!
            big_loop = [
                mfn(0.500, 0.576),
                mfn(0.892, 0.576),
                mfn(0.892, 0.500),
                mfn(0.610, 0.495),
                mfn(0.500, 0.474),
                mfn(0.390, 0.495),
                mfn(0.105, 0.500),
                mfn(0.105, 0.542),
                mfn(0.500, 0.542),
            ]
            for k in range(2):
                ph = (t * 0.48 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, big_loop, ph, (255, 178, 155), C_CORAL, width=9, alpha=a_loop, seg_frac=0.34, conduit_a=72)

            # Inductance breakdown floating badge right beneath cutaway (25.0..44.6s)
            a_brk = smoothstep(25.00, 25.80, t) * a1
            if a_brk > 0.01:
                bx, by = 224, 1244
                bw, bh = 796, 48
                draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=12,
                                       fill=(18, 9, 12, int(218 * a_brk)), outline=(*C_CORAL, int(175 * a_brk)), width=1)
                txt = "L_PKG 0.85 nH  +  PCB LAYOUT 3.65 nH  =  4.50 nH (81% PCB!)"
                tb = draw.textbbox((0, 0), txt, font=fonts["badge"])
                draw.text((bx + (bw - (tb[2] - tb[0])) // 2, by + 13), txt, font=fonts["badge"], fill=(*C_CORAL, int(252 * a_brk)))

    # --- SHOT 2 (44.80..59.30s): Top-Down 0805 -> Radial Shrink -> 4x Live Dual-Via Drilling! ---
    if 44.80 <= t <= 59.30:
        a2 = smoothstep(44.95, 45.45, t) * (1.0 - smoothstep(58.70, 59.25, t))
        # Before shrink (45.0..50.4s): red current racing across the huge horizontal span between distant single vias
        a_wide = smoothstep(45.1, 45.7, t) * (1.0 - smoothstep(49.8, 50.6, t)) * a2
        if a_wide > 0.01:
            span_pts = [mfn(0.080, 0.501), mfn(0.500, 0.494), mfn(0.920, 0.501)]
            for k in range(2):
                ph = (t * 0.72 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, span_pts, ph, (255, 178, 155), C_CORAL, width=9, alpha=a_wide, seg_frac=0.40, conduit_a=68)

        # Radial emerald shrink ring at 50.0..51.9s!
        su = meta.get("shrink_u")
        if su is not None:
            cx_p, cy_p = mfn(0.500, 0.495)
            r_cur = 390.0 * (1.0 - su) + 95.0
            sa = math.sin(math.pi * clamp(su, 0.0, 1.0)) * a2
            draw.ellipse((cx_p - r_cur, cy_p - r_cur * 0.52, cx_p + r_cur, cy_p + r_cur * 0.52),
                         outline=(*C_EMERALD, int(235 * sa)), width=4)

        # 4 sequential laser-drill spark rings as dual vias punch in beside 0402 pads!
        for (vx, vy, du) in meta.get("drill_sparks", []):
            sa = (1.0 - du) * a2
            rr = 14.0 + du * 44.0
            draw.ellipse((vx - rr, vy - rr, vx + rr, vy + rr), outline=(*C_EMERALD, int(245 * sa)), width=3)
            draw.ellipse((vx - 11, vy - 11, vx + 11, vy + 11), fill=(225, 255, 238, int(235 * sa)))

        # After 4x dual vias installed (54.2..59.2s): ultra-tight emerald flow hugging short wide pads!
        a_dual = smoothstep(54.20, 54.90, t) * a2
        if a_dual > 0.01:
            short_top = [mfn(0.388, 0.483), mfn(0.500, 0.490), mfn(0.610, 0.483)]
            short_bot = [mfn(0.388, 0.520), mfn(0.500, 0.505), mfn(0.610, 0.520)]
            draw_curved_flow_ribbon(draw, short_top, (t * 0.95) % 1.0, (175, 255, 215), C_EMERALD, width=7, alpha=a_dual, seg_frac=0.50, conduit_a=72)
            draw_curved_flow_ribbon(draw, short_bot, (t * 0.95 + 0.5) % 1.0, (175, 255, 215), C_EMERALD, width=7, alpha=a_dual, seg_frac=0.50, conduit_a=72)

    # --- SHOT 3 (59.30..72.50s): Interactive Emerald BEFORE/AFTER Slider (0805 4.5nH -> 0402 VIPPO 0.6nH)! ---
    if 59.30 <= t <= 72.50:
        a3 = smoothstep(59.45, 59.95, t) * (1.0 - smoothstep(71.90, 72.45, t))
        sp_px = meta.get("vippo_split")
        if sp_px is not None:
            a_sp = smoothstep(60.95, 61.35, t) * (1.0 - smoothstep(66.30, 66.65, t))
            draw_split_scanner_handle(draw, fonts, sp_px,
                                      "0402 VIPPO · 0.6 nH", C_EMERALD,
                                      "0805 LONG · 4.5 nH",  C_CORAL,
                                      y_mid=660, alpha=a_sp)

        # Once slider completes (> 66.0s), draw the ultra-tight glowing EMERALD 0.6 nH VIPPO current loop!
        a_vip = smoothstep(65.90, 66.85, t) * a3
        if a_vip > 0.01:
            tiny_poly = [
                mfn(0.402, 0.498),
                mfn(0.598, 0.498),
                mfn(0.598, 0.576),
                mfn(0.402, 0.542),
            ]
            draw.polygon(tiny_poly, fill=(72, 232, 152, int((58 + 20 * math.sin(t * 5.0)) * a_vip)))
            tiny_loop = [
                mfn(0.500, 0.576),
                mfn(0.598, 0.576),
                mfn(0.598, 0.498),
                mfn(0.500, 0.474),
                mfn(0.402, 0.498),
                mfn(0.402, 0.542),
                mfn(0.500, 0.542),
            ]
            for k in range(2):
                ph = (t * 0.88 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, tiny_loop, ph, (175, 255, 215), C_EMERALD, width=9, alpha=a_vip, seg_frac=0.45, conduit_a=85)

    # --- SHOT 4 (72.50..78.90s): Close 0402 Right At QFP Power Pins (Ultra-Short Emerald Feed) ---
    if 72.50 <= t <= 78.90:
        a4 = smoothstep(72.65, 73.25, t) * (1.0 - smoothstep(78.30, 78.85, t))
        if a4 > 0.01:
            # Tiny emerald power-delivery arrows from tight 0402 straight into QFP pins!
            feed_u = [mfn(0.470, 0.498), mfn(0.305, 0.484)]
            feed_l = [mfn(0.460, 0.515), mfn(0.295, 0.502)]
            draw_curved_flow_ribbon(draw, feed_u, (t * 1.05) % 1.0, (178, 255, 216), C_EMERALD, width=7, alpha=a4, seg_frac=0.55, conduit_a=65)
            draw_curved_flow_ribbon(draw, feed_l, (t * 1.05 + 0.5) % 1.0, (178, 255, 216), C_EMERALD, width=7, alpha=a4, seg_frac=0.55, conduit_a=65)

    # =========================================================================
    # WATERMARK, ANIMATED DRAW-ON CAD CALLOUTS, LIVE PDN CURVE CARD, CAPTIONS
    # =========================================================================
    wm_a = smoothstep(0.20, 0.90, t) * (1.0 - smoothstep(90.10, 90.70, t))
    draw_watermark(draw, fonts, wm_a)

    # Shot 0 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.725, 0.530), (56, 365),
                              "0805 MLCC · 100 nF", "DISTANT FROM IC POWER PINS", C_GOLD, t, 0.80, 14.35)
    draw_cad_callout_animated(draw, fonts, mfn(0.510, 0.512), (56, 1390),
                              "PARASITIC INDUCTOR ABOVE 10 MHz", "LONG TRACE + LONE VIA = 4.5 nH", C_CORAL, t, 9.35, 14.35)

    # Shot 1 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.500, 0.474), (56, 430),
                              "0805 + 5 mm TRACES", "SRF DROPS TO 7.5 MHz · 4.50 nH", C_CORAL, t, 21.10, 44.60)
    draw_cad_callout_animated(draw, fonts, mfn(0.105, 0.565), (56, 1395),
                              "WIDE HIGH-INDUCTANCE LOOP", "10× BANK: 281 mOhm @ 100 MHz (FAIL)", C_CORAL, t, 31.80, 44.60)

    # Shot 2 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.500, 0.494), (56, 430),
                              "81% INDUCTANCE IS LAYOUT", "SHRINK 0805 TO 0402 PACKAGE", C_GOLD, t, 45.20, 51.60)
    draw_cad_callout_animated(draw, fonts, mfn(0.610, 0.483), (56, 430),
                              "0402 + TIGHT DUAL VIAS", "SHORT WIDE PADS · LOOP L = 0.80 nH", C_EMERALD, t, 53.60, 59.10)

    # Shot 3 callout (appears cleanly AFTER emerald slider completes at 66.5s!)
    draw_cad_callout_animated(draw, fonts, mfn(0.500, 0.474), (56, 430),
                              "0402 VIA-IN-PAD (VIPPO)", "0.60 nH LOOP · SRF = 20.5 MHz", C_EMERALD, t, 66.60, 72.30)
    draw_cad_callout_animated(draw, fonts, mfn(0.598, 0.560), (56, 1395),
                              "7.5× SMALLER CURRENT LOOP", "100 MHz PDN: 36 mOhm (PASS)", C_EMERALD, t, 69.00, 72.30)

    # Shot 4 callout
    draw_cad_callout_animated(draw, fonts, mfn(0.482, 0.508), (56, 1395),
                              "PIN-ADJACENT 0402 + DUAL VIAS", "CLEANLY BELOW 45 mOhm Z_TARGET", C_EMERALD, t, 73.10, 78.70)

    # Live Log-Log PDN |Z|(f) Impedance Curve Card (Acts 2-4: 15.2..78.7s)
    a_pdn = smoothstep(15.20, 16.00, t) * (1.0 - smoothstep(78.15, 78.75, t))
    draw_pdn_impedance_card(draw, fonts, t, l_nh, a_pdn)

    # Act 5 Progressive Design Rule Card + Centered Outro
    a_rule = smoothstep(79.00, 79.60, t) * (1.0 - smoothstep(89.80, 90.45, t))
    draw_design_rule_card_animated(draw, fonts, t, a_rule)

    a_outro = smoothstep(90.35, 91.15, t)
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

    # Precision tactile SFX locked to every interactive physics beat!
    add_whoosh(0.15, 1.15, 0.11)             # Shot 0 CAD scan
    add_click(5.85, 1680.0, 0.045)           # 5.0 mm trace CAD dimension lock
    add_chime(9.30, 0.85, 240, 195, 0.044)   # Parasitic inductor warning
    add_whoosh(14.40, 0.95, 0.12)            # Cut to 4L cutaway
    add_chime(37.20, 0.90, 215, 180, 0.046)  # 281 mOhm FAIL alert
    add_whoosh(44.65, 0.95, 0.11)            # Cut to top-down 0805
    add_whoosh(50.00, 1.50, 0.13)            # Radial shrink 0805 -> 0402
    add_click(51.90, 1460.0, 0.056)          # Dual via drill #1
    add_click(52.45, 1580.0, 0.056)          # Dual via drill #2
    add_click(53.00, 1700.0, 0.056)          # Dual via drill #3
    add_click(53.55, 1840.0, 0.056)          # Dual via drill #4
    add_whoosh(59.15, 0.95, 0.12)            # Cut to VIPPO split-scanner
    add_whoosh(61.05, 1.85, 0.13)            # Emerald BEFORE/AFTER slider collapsing loop
    add_chime(66.50, 0.85, 440, 587, 0.048)  # 36 mOhm PASS confirmation
    add_whoosh(72.35, 0.95, 0.11)            # Pin-adjacent 0402 hero reveal
    add_chime(79.00, 0.95, 523, 659, 0.046)  # Act 5 design rule reveal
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

    raw_wav = "/tmp/pdn_raw_mix.wav"
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(inter.tobytes())

    master_m4a = "/tmp/pdn_master.m4a"
    subprocess.run([
        FFMPEG_BIN, "-y", "-loglevel", "error", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14:TP=-1.5:LRA=8",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        master_m4a,
    ], check=True)
    return master_m4a


def run_preview():
    out_dir = "/tmp/pdn_preview"
    os.makedirs(out_dir, exist_ok=True)
    scenes = load_scenes()
    fonts  = load_fonts()
    vig    = make_vignette_mask()

    samples = [
        ( 6.80, "01_s01a_dim_5mm"),
        (11.50, "02_s01a_inductor_coil"),
        (26.50, "03_s02a_big_loop"),
        (39.00, "04_s02a_fail_281m"),
        (47.20, "05_s03a_top_wide"),
        (51.00, "06_s03_shrink_ring"),
        (53.15, "07_s03_drill_sparks"),
        (56.50, "08_s03b_dual_vias"),
        (63.80, "09_s02_vippo_slider"),
        (69.80, "10_s02b_vippo_pass"),
        (75.50, "11_s01b_hero_good"),
        (88.80, "12_act5_rule"),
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
