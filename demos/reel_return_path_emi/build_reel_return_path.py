#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v5 Production Pipeline
Topic: Return Path Discontinuity, Split Ground Planes & EMI (CISPR 32 / FCC Part 15 Class B)
Standard: demos/SMTINSIDER_PRODUCTION_STANDARD.md (100% Unified Midnight-Blue PCB + voice-00)
Format: 1080x1920 @ 30fps, 93.20s (2796 frames), H.264 High CRF 16, -14 LUFS Stereo AAC

Verified Physics (src/engine/calculators/ext_emi_slot_shield.js):
  - 250 MHz harmonic, 20 mA, 25 mm L1 microstrip, 4 mil (0.10 mm) over L2 GND, 40 mm x 1.5 mm split
  - Solid GND: Loop Area = 2.54 mm^2 -> E_DM = 28.9 dBuV/m (PASS, 18.1 dB below 47.0 dBuV/m CISPR 32 Class B)
  - Split GND: Loop Area = 32.54 mm^2 (12.8x), L_detour = +26.0 nH -> Surge = +22.2 dB -> 51.0 dBuV/m (FAIL!)
  - Layer transition rule: GND stitching via <= 1.0 mm from high-speed signal via

True In-Frame Interactive Motion Graphics on Every Shot:
  - Shot 0 (s01 -> s01b X-Ray): Live CAD scan + glowing X-Ray beam peeling open midnight-blue mask
            to expose hidden L2 GND split + live pulsing 3D red EMI arcs radiating from slot
  - Shot 1 (s03a -> Laser Cut -> s03b): Wide DC return flow tightening above 10 MHz into a razor-tight
            emerald ribbon directly under the gold L1 trace -> live crimson laser carving the 40 mm L2 slot
            with sparks -> return current slamming into slot wall, detouring in a glowing red U-loop
            while 3D EMI radiation rings explode upward & live CISPR 32 spectrum card breaches 47 dBuV/m!
  - Shot 2 (s04a -> Live Drill -> s04b): Fast signal diving L1->L4 through isolated via with wide red
            hunting return arc -> live drill spark & vertical reveal materializing adjacent hollow copper
            GND stitching via fused solidly to L2 & L3 + CAD dimension <= 1.0 mm + instant tight emerald loop!
  - Shot 3 (s03b <-> s03a Slider): Interactive emerald BEFORE/AFTER split-scanner healing the split back
            to solid copper while CISPR 32 spectrum drops -22.2 dB from 51.0 to 28.9 dBuV/m (PASS)!
  - Shot 4 (s05 Partitioning): Live Analog (cyan) vs Digital (gold) non-overlapping layout zones over
            ONE solid unbroken L2 ground plane with self-contained return loops!
  - Shot 5 (Act 5): Progressive step-by-step CISPR 32 / EMC Design Rule Card + centered 'o SMTINSIDER' outro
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
DURATION = 93.20
N_FRAMES = int(round(DURATION * FPS))  # 2796 frames

REPO_ROOT  = "/home/user/pdf"
SCENES_DIR = os.path.join(REPO_ROOT, "demos/reel_return_path_emi/scenes")
AUDIO_DIR  = os.path.join(REPO_ROOT, "demos/reel_return_path_emi/audio")
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"
OUT_MP4    = os.path.join(REPO_ROOT, "demos/reel_return_path_emi/SMTInsider_Return_Path_EMI_9x16.mp4")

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

# Exact voice-00 placements (natural 1.00x baritone, verified 99-113 Hz)
VO_CLIPS = [
    ("vo_01_hook.wav",    0.00),  # 13.10s -> 13.10s
    ("vo_02_split.wav",  13.30),  # 27.84s -> 41.14s
    ("vo_03_stitch.wav", 41.35),  # 17.89s -> 59.24s
    ("vo_04_fix.wav",    59.45),  # 17.93s -> 77.38s
    ("vo_05_rule.wav",   77.60),  # 14.71s -> 92.31s
]

# Captions locked strictly to measured RMS voice-00 speech bursts (text, gold_highlight)
CAPTIONS = [
    # Act 1 (0.00..13.30s)
    ( 0.00,  3.84, "Every PCB engineer learns to separate analog and digital ground.", "analog and digital"),
    ( 4.28,  8.26, "Cut a split in ground, route just one fast trace across it,",       "split in ground"),
    ( 8.62, 12.88, "and you silently build an EMI antenna that fails compliance.",      "EMI antenna"),
    # Act 2 (13.30..41.35s)
    (13.46, 15.98, "At DC, return current takes the shortest path.",                    "shortest path"),
    (16.62, 20.76, "Above 10 MHz, it hugs right under the trace — least inductance.",   "least inductance"),
    (21.32, 23.82, "Now cut a 40 mm split in the ground plane.",                        "40 mm split"),
    (24.58, 28.98, "Return current hits a wall, detouring and adding 26 nH.",           "adding 26 nH"),
    (29.58, 34.40, "Loop area explodes 13×, spiking 250 MHz EMI by +22 dB",             "+22 dB"),
    (34.42, 40.86, "to 51.0 dBµV/m — failing CISPR 32 Class B.",                        "51.0 dBµV/m"),
    # Act 3 (41.35..59.45s)
    (41.37, 45.98, "The same trap strikes when a fast signal jumps layers via a via.",  "jumps layers"),
    (46.88, 52.98, "Without a ground stitching via beside it, return current hunts wide.", "hunts wide"),
    (53.72, 56.76, "Drop one ground stitching via within 1.0 mm,",                      "within 1.0 mm"),
    (57.00, 59.08, "and the return loop snaps tight again.",                            "snaps tight"),
    # Act 4 (59.45..77.60s)
    (59.49, 60.62, "Here is the real fix.",                                             "real fix"),
    (61.24, 64.58, "Keep one solid, unbroken ground plane across the entire board,",    "solid, unbroken"),
    (64.86, 69.80, "and separate analog and digital by layout zones — never cut GND.",  "layout zones"),
    (70.20, 75.56, "Radiation drops 22 dB right back to 28.9 dBµV/m,",                  "28.9 dBµV/m"),
    (75.84, 77.22, "safely under the CISPR 32 limit.",                                  "safely under"),
    # Act 5 (77.60..93.20s)
    (77.60, 78.48, "The rule of thumb:",                                                "rule of thumb"),
    (78.82, 83.60, "One solid ground plane — partition analog & digital by zones,",     "solid ground plane"),
    (84.28, 88.68, "and add a GND stitching via within 1.0 mm of every layer jump.",    "1.0 mm"),
    (89.22, 92.20, "Follow SMT Insider for more hardware engineering.",                 "SMT Insider"),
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
        "s01_hero_board",
        "s01b_board_xray",
        "s03a_solid_gnd",
        "s03b_split_gnd",
        "s04a_signal_via_alone",
        "s04b_signal_plus_stitch",
        "s05_partitioned_zones",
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


def eval_emi_dbuvm(t):
    """Exact calcExtEmiSlotShield() 250 MHz EMI field (dBuV/m @ 3 m) synced to voice-00."""
    # Act 2: Solid GND (28.9) -> laser cut @ 21.5s -> surge to 51.0 dBuV/m by 34.0s
    # Act 3: Layer transition without stitch via (~49.2) -> drill stitch via @ 53.6s -> drops to 30.2
    # Act 4: Split slider heals @ 61.0..65.0s -> drops 51.0 -> 28.9 dBuV/m!
    if t < 41.35:
        u = smoothstep(22.20, 33.80, t)
        return 28.9 + (51.0 - 28.9) * u
    elif t < 59.45:
        u_fix = smoothstep(53.80, 56.60, t)
        return 49.4 + (29.8 - 49.4) * u_fix
    else:
        u_heal = smoothstep(61.00, 65.20, t)
        return 51.0 + (28.9 - 51.0) * u_heal


def eval_loop_area(t):
    if t < 41.35:
        u = smoothstep(22.20, 32.00, t)
        return 2.54 + (32.54 - 2.54) * u
    elif t < 59.45:
        u_fix = smoothstep(53.80, 56.40, t)
        return 28.0 + (3.1 - 28.0) * u_fix
    else:
        u_heal = smoothstep(61.00, 65.00, t)
        return 32.54 + (2.54 - 32.54) * u_heal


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
def draw_curved_flow_ribbon(draw, pts_px, phase, color_core, color_glow, width=9, alpha=1.0, seg_frac=0.38, conduit_a=50):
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

    seg_len = min(total * seg_frac, 160.0)
    head_s = phase * (total + seg_len * 0.35)
    s0 = clamp(head_s - seg_len, 0.0, total)
    s1 = clamp(head_s, 0.0, total)
    if s1 - s0 < 10.0:
        return
    fade = math.sin(math.pi * clamp(phase, 0.0, 1.0)) ** 0.65 * alpha
    n_sub = 16
    sub_pts = [sample(s0 + (s1 - s0) * (k / n_sub)) for k in range(n_sub + 1)]
    draw.line(sub_pts, fill=(*color_glow, int(92 * fade)), width=int(width * 2.3), joint="curve")
    draw.line(sub_pts, fill=(*color_core, int(242 * fade)), width=max(3, int(width * 0.78)), joint="curve")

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


def draw_emi_radiation_waves(draw, cx, cy, t, alpha, scale=1.0):
    """Pulsating 3D crimson electromagnetic radiation arcs erupting upward from a slot antenna."""
    if alpha <= 0.01:
        return
    for k in range(4):
        ph = (t * 0.92 + k * 0.25) % 1.0
        rx = (38.0 + ph * 235.0) * scale
        ry = (22.0 + ph * 145.0) * scale
        y_off = -ph * 125.0 * scale
        fade = (math.sin(math.pi * ph) ** 0.8) * (1.0 - ph * 0.35) * alpha
        if fade <= 0.02:
            continue
        bbox = (cx - rx, cy + y_off - ry, cx + rx, cy + y_off + ry)
        draw.arc(bbox, start=202, end=338, fill=(*C_CORAL, int(72 * fade)), width=12)
        draw.arc(bbox, start=205, end=335, fill=(255, 165, 135, int(225 * fade)), width=3)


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
                               fill=(5, 9, 16, int(160 * al)),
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
    draw.line([(sx, 405), (sx, 1455)], fill=(*beam_col, int(46 * alpha)), width=16)
    draw.line([(sx, 405), (sx, 1455)], fill=(*beam_col, int(124 * alpha)), width=6)
    draw.line([(sx, 405), (sx, 1455)], fill=(*C_WHITE,  int(245 * alpha)), width=2)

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
                               fill=(7, 15, 22, int(222 * alpha)),
                               outline=(*left_col, int(175 * alpha)), width=1)
        draw.text((lx0 + 13, y_mid - 11), left_label, font=fonts["badge"], fill=(*left_col, int(250 * alpha)))
    if sx < W - 280:
        rb = draw.textbbox((0, 0), right_label, font=fonts["badge"])
        rw = rb[2] - rb[0]
        rx0 = min(W - 56 - rw - 26, sx + 32)
        draw.rounded_rectangle((rx0, y_mid - 20, rx0 + rw + 26, y_mid + 20), radius=10,
                               fill=(16, 10, 14, int(222 * alpha)),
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
    draw.text((x0 + 34, y0 + 30), "EMC · RETURN PATH", font=fonts["wm_sub"], fill=(*C_MUTED, int(208 * alpha_f)))


def draw_cispr_spectrum_card(draw, fonts, t_sec, emi_db, loop_mm2, alpha_f):
    """Floating live CISPR 32 Class B (3 m) EMI Spectrum Analyzer Card (Acts 2-4)."""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 532, 122, 492, 266
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], int(C_CARD_BG[3] * alpha_f)),
                           outline=(*C_CARD_BD[:3], int(C_CARD_BD[3] * alpha_f)), width=1)

    if emi_db > 47.0:
        stat_col = C_CORAL
        stat_str = "FAIL · > 47 dB"
    elif emi_db > 40.0:
        stat_col = C_AMBER
        stat_str = "SURGING..." if t_sec < 41.3 else "SEALING..."
    else:
        stat_col = C_EMERALD
        stat_str = "PASS · -18 dB MGN" if emi_db < 29.5 else "PASS · TIGHT LOOP"

    a_hi = int(250 * alpha_f)
    a_lo = int(205 * alpha_f)
    draw.text((x0 + 22, y0 + 18), "CISPR 32 CLASS B · 250 MHz (3 m)", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
    draw.text((x0 + 22, y0 + 44), f"{emi_db:4.1f} dBµV/m", font=fonts["card_v"], fill=(*stat_col, a_hi))
    sb = draw.textbbox((0, 0), stat_str, font=fonts["card_s"])
    draw.text((x0 + cw - 22 - (sb[2] - sb[0]), y0 + 56), stat_str, font=fonts["card_s"], fill=(*stat_col, a_hi))

    # Real-time 50..500 MHz harmonic spectrum bar graph!
    px0, py0, pw, ph = x0 + 22, y0 + 98, cw - 44, 112
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=8,
                           fill=(4, 8, 13, int(165 * alpha_f)),
                           outline=(255, 255, 255, int(26 * alpha_f)), width=1)

    def db_to_y(db):
        v = clamp((db - 15.0) / (60.0 - 15.0), 0.0, 1.0)
        return py0 + ph - 8 - v * (ph - 16)

    # CISPR 32 Class B limit line (40 dB < 230 MHz, 47 dB >= 230 MHz)
    x_step = px0 + int(pw * 0.42)
    y_40 = db_to_y(40.0)
    y_47 = db_to_y(47.0)
    for dx in range(px0 + 8, x_step, 10):
        draw.line([(dx, y_40), (min(dx + 5, x_step), y_40)], fill=(*C_GOLD, int(210 * alpha_f)), width=1)
    draw.line([(x_step, y_40), (x_step, y_47)], fill=(*C_GOLD, int(210 * alpha_f)), width=1)
    for dx in range(x_step, px0 + pw - 8, 10):
        draw.line([(dx, y_47), (min(dx + 5, px0 + pw - 8), y_47)], fill=(*C_GOLD, int(210 * alpha_f)), width=1)
    draw.text((px0 + pw - 112, y_47 - 18), "47 dB LIMIT", font=fonts["card_s"], fill=(*C_GOLD, int(230 * alpha_f)))

    # 18 spectrum bins (50 MHz fundamentals + strong 250 MHz harmonic at bin 9!)
    surge_u = clamp((emi_db - 28.9) / (51.0 - 28.9), 0.0, 1.0)
    n_bins = 18
    bw = (pw - 24) / n_bins
    for b in range(n_bins):
        # Realistic clock harmonic comb: peaks at bins 2 (100M), 5 (150M), 9 (250M primary!), 13 (350M), 16 (450M)
        if b == 9:
            h_db = emi_db
        elif b in (5, 13):
            h_db = 24.5 + 18.5 * surge_u + 0.8 * math.sin(t_sec * 5.0 + b)
        elif b in (2, 16):
            h_db = 22.0 + 13.0 * surge_u + 0.6 * math.sin(t_sec * 4.2 + b)
        else:
            h_db = 18.2 + 4.8 * surge_u + 1.1 * math.sin(t_sec * 7.5 + b * 1.7)
        bx = px0 + 12 + b * bw
        by = db_to_y(h_db)
        lim = 40.0 if bx < x_step else 47.0
        bcol = C_CORAL if h_db > lim else (C_AMBER if b == 9 and h_db > 39.0 else (C_EMERALD if b == 9 else (68, 126, 158)))
        draw.rounded_rectangle((bx + 2, by, bx + bw - 3, py0 + ph - 6), radius=3,
                               fill=(*bcol, int((242 if b == 9 else 185) * alpha_f)))

    # Footer telemetry line
    ratio = loop_mm2 / 2.54
    if ratio > 3.0:
        foot = f"LOOP: {loop_mm2:4.1f} mm² ({ratio:4.1f}×) · +26 nH"
        fcol = C_CORAL
    else:
        foot = f"LOOP: {loop_mm2:4.1f} mm² (1.0×) · SOLID GND"
        fcol = C_EMERALD
    draw.text((x0 + 22, y0 + 224), foot, font=fonts["card_s"], fill=(*fcol, a_hi))


def draw_design_rule_card_animated(draw, fonts, t_sec, alpha_f):
    if alpha_f <= 0.01:
        return
    cw, ch = 944, 396
    x0 = (W - cw) // 2
    y0 = 174
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=22,
                           fill=(7, 13, 21, int(224 * alpha_f)),
                           outline=(*C_GOLD, int(84 * alpha_f)), width=2)

    u0 = smoothstep(77.70, 78.30, t_sec) * alpha_f
    u1 = smoothstep(78.80, 79.40, t_sec) * alpha_f
    u2 = smoothstep(81.10, 81.70, t_sec) * alpha_f
    u3 = smoothstep(84.20, 84.80, t_sec) * alpha_f
    u4 = smoothstep(86.20, 86.90, t_sec) * alpha_f

    draw.rounded_rectangle((x0 + 28, y0 + 34, x0 + 34, y0 + 132), radius=3, fill=(*C_GOLD, int(250 * u0)))
    draw.text((x0 + 54, y0 + 32), "DESIGN RULE · CISPR 32 / EMC", font=fonts["rule_k"], fill=(*C_GOLD, int(250 * u0)))

    if u1 > 0.01:
        s = (1.0 - u1) * 14
        draw.text((x0 + 54, y0 + 68 + s), "One solid, unbroken GND plane", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * u1)))
    if u2 > 0.01:
        s = (1.0 - u2) * 12
        draw.text((x0 + 54, y0 + 150 + s), "Partition analog & digital by layout zones", font=fonts["rule_b"], fill=(*C_SOFT, int(234 * u2)))
    if u3 > 0.01:
        s = (1.0 - u3) * 12
        draw.text((x0 + 54, y0 + 198 + s), "GND stitching via <= 1.0 mm from layer jump", font=fonts["rule_b"], fill=(*C_SOFT, int(234 * u3)))

    if u4 > 0.01:
        draw.line([(x0 + 54, y0 + 266), (x0 + cw - 54, y0 + 266)], fill=(255, 255, 255, int(38 * u4)), width=1)
        draw.text((x0 + 54,  y0 + 288), "SPLIT: 51.0 dBµV/m", font=fonts["rule_m"], fill=(*C_CORAL,   int(252 * u4)))
        draw.text((x0 + 348, y0 + 288), "SOLID: 28.9 dBµV/m", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * u4)))
        draw.rounded_rectangle((x0 + 640, y0 + 278, x0 + 894, y0 + 324), radius=10,
                               fill=(*C_GOLD, int(38 * u4)), outline=(*C_GOLD, int(175 * u4)), width=1)
        draw.text((x0 + 656, y0 + 288), "SAVED: -22.2 dB", font=fonts["rule_m"], fill=(*C_GOLD, int(252 * u4)))
        draw.text((x0 + 54,  y0 + 342), "250 MHz · 20 mA · 4L FR-4 (4 mil L1-L2) · 40 mm SPLIT",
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
        u = ease_in_out(tt / 13.3)
        zoom = 1.03 + 0.13 * u
        cx, cy = 0.50, 0.505
        im_top, mfn = crop_camera(scenes["s01_hero_board"],  zoom, cx, cy)
        im_xr,  _   = crop_camera(scenes["s01b_board_xray"], zoom, cx, cy)
        # X-Ray beam sweeps top-to-bottom across center bridge at 4.35..6.45s revealing hidden L2 split!
        if tt < 4.30:
            return im_top, mfn
        if tt > 6.50:
            return im_xr, mfn
        xu = smoothstep(4.35, 6.40, tt)
        meta["s01_xray_y"] = (0.35 + 0.34 * xu) * H
        front_y = 0.35 + 0.34 * xu
        w = np.clip((front_y - scenes["_yy"]) / 0.025, 0.0, 1.0)[:, :, None]
        a = np.asarray(im_top, dtype=np.float32)
        b = np.asarray(im_xr,  dtype=np.float32)
        return Image.fromarray(np.clip(a * (1.0 - w) + b * w, 0, 255).astype(np.uint8), "RGB"), mfn

    def shot_s03_lasercut(tt):
        u = ease_in_out((tt - 13.1) / 28.4)
        zoom = 1.04 + 0.13 * u
        cx, cy = 0.50, 0.505
        im_sol, mfn = crop_camera(scenes["s03a_solid_gnd"], zoom, cx, cy)
        im_spl, _   = crop_camera(scenes["s03b_split_gnd"], zoom, cx, cy)
        if tt < 21.35:
            return im_sol, mfn
        if tt > 23.65:
            return im_spl, mfn
        # Live crimson laser physically carves the diagonal slot from (0.415,0.435) -> (0.600,0.555)!
        cu = smoothstep(21.40, 23.55, tt)
        p0 = mfn(0.415, 0.435)
        p1 = mfn(0.600, 0.555)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = max(math.hypot(dx, dy), 1.0)
        ux, uy = dx / L, dy / L
        # Projection of every pixel onto the slot axis (0 .. L)
        proj = ((scenes["_xx"] * W - p0[0]) * ux + (scenes["_yy"] * H - p0[1]) * uy) / L
        w = np.clip((cu - proj) / 0.07, 0.0, 1.0)[:, :, None]
        meta["laser_pt"] = (p0[0] + dx * cu, p0[1] + dy * cu)
        meta["laser_a"]  = math.sin(math.pi * clamp(cu, 0.0, 1.0)) ** 0.4
        a = np.asarray(im_sol, dtype=np.float32)
        b = np.asarray(im_spl, dtype=np.float32)
        return Image.fromarray(np.clip(a * (1.0 - w) + b * w, 0, 255).astype(np.uint8), "RGB"), mfn

    def shot_s04_stitch_drill(tt):
        u = ease_in_out((tt - 41.2) / 18.4)
        zoom = 1.03 + 0.12 * u
        cx, cy = 0.52 + 0.02 * u, 0.51
        im_one, mfn = crop_camera(scenes["s04a_signal_via_alone"],   zoom, cx, cy)
        im_two, _   = crop_camera(scenes["s04b_signal_plus_stitch"], zoom, cx, cy)
        if tt < 53.60:
            return im_one, mfn
        if tt > 54.90:
            return im_two, mfn
        # Vertical drill-down mask right through the new GND stitching via at x = 0.855, y: 0.39 -> 0.69!
        du = ease_out_cubic((tt - 53.65) / 1.15)
        vx_p, vy_top = mfn(0.855, 0.395)
        _,    vy_bot = mfn(0.855, 0.685)
        cur_y = vy_top + (vy_bot - vy_top) * du
        meta["drill_pt"] = (vx_p, cur_y)
        meta["drill_u"]  = du
        w_y = np.clip((cur_y - scenes["_yy"] * H) / 36.0, 0.0, 1.0)
        w_x = np.clip((scenes["_xx"] * W - mfn(0.68, 0.50)[0]) / 24.0, 0.0, 1.0)
        w = (w_y * w_x)[:, :, None]
        a = np.asarray(im_one, dtype=np.float32)
        b = np.asarray(im_two, dtype=np.float32)
        return Image.fromarray(np.clip(a * (1.0 - w) + b * w, 0, 255).astype(np.uint8), "RGB"), mfn

    def shot_s03_heal_slider(tt):
        u = ease_in_out((tt - 59.3) / 10.4)
        zoom = 1.05 + 0.10 * u
        cx, cy = 0.50, 0.505
        im_spl, mfn = crop_camera(scenes["s03b_split_gnd"], zoom, cx, cy)
        im_sol, _   = crop_camera(scenes["s03a_solid_gnd"], zoom, cx, cy)
        if tt < 60.80:
            meta["heal_split"] = 0.06 * W
            return im_spl, mfn
        if tt > 65.20:
            meta["heal_split"] = None
            return im_sol, mfn
        su = smoothstep(60.85, 65.05, tt)
        split_x = 0.06 + 0.92 * su
        meta["heal_split"] = split_x * W
        w = np.clip((split_x - scenes["_xx"]) / 0.010, 0.0, 1.0)[:, :, None]
        a = np.asarray(im_spl, dtype=np.float32)
        b = np.asarray(im_sol, dtype=np.float32)
        return Image.fromarray(np.clip(a * (1.0 - w) + b * w, 0, 255).astype(np.uint8), "RGB"), mfn

    def shot_s05_zones(tt):
        u = ease_in_out((tt - 69.3) / 8.5)
        return crop_camera(scenes["s05_partitioned_zones"], 1.04 + 0.11 * u, 0.50, 0.50)

    def shot_outro_bg(tt):
        u = ease_in_out((tt - 77.4) / 15.8)
        im, mfn = crop_camera(scenes["s05_partitioned_zones"], 1.14 - 0.10 * u, 0.50, 0.50)
        arr = (np.asarray(im, dtype=np.float32) * 0.46).astype(np.uint8)
        return Image.fromarray(arr, "RGB"), mfn

    cuts = [
        ( 0.00, 13.30, shot_s01_xray),
        (13.30, 41.35, shot_s03_lasercut),
        (41.35, 59.45, shot_s04_stitch_drill),
        (59.45, 69.50, shot_s03_heal_slider),
        (69.50, 77.60, shot_s05_zones),
        (77.60, 94.00, shot_outro_bg),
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
    im, mfn = shot_outro_bg(t)
    return im, mfn, len(cuts) - 1, meta


def composite_frame(t, scenes, fonts, vig_mask):
    base_im, mfn, shot_idx, meta = render_base_scene(t, scenes)
    base_rgb = np.asarray(base_im, dtype=np.uint8).copy()

    # Physical additive studio blooms synced to EMI / laser / drill events
    emi_db = eval_emi_dbuvm(t)
    loop_mm2 = eval_loop_area(t)

    if 7.5 <= t <= 13.2:
        w = smoothstep(7.5, 9.0, t) * (1.0 - smoothstep(12.6, 13.2, t))
        px, py = mfn(0.50, 0.50)
        add_radial_glow(base_rgb, px, py, 220, (255, 62, 42), 0.25 * w * (0.8 + 0.2 * math.sin(t * 6.0)))
    elif "laser_pt" in meta:
        lx, ly = meta["laser_pt"]
        add_radial_glow(base_rgb, lx, ly, 165, (255, 90, 35), 0.45 * meta["laser_a"])
    elif 23.8 <= t <= 41.2:
        w = smoothstep(23.8, 26.5, t) * (1.0 - smoothstep(40.6, 41.2, t))
        px, py = mfn(0.505, 0.495)
        add_radial_glow(base_rgb, px, py, 235, (255, 58, 36), 0.26 * w * (0.85 + 0.15 * math.sin(t * 5.2)))
    elif "drill_pt" in meta:
        dx, dy = meta["drill_pt"]
        add_radial_glow(base_rgb, dx, dy, 150, (120, 255, 190), 0.42 * (1.0 - meta["drill_u"] * 0.4))

    img = Image.fromarray(base_rgb, "RGB").convert("RGBA")
    img.alpha_composite(vig_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # =========================================================================
    # PER-SCENE INTERACTIVE PHYSICAL MOTION GRAPHICS
    # =========================================================================

    # --- SHOT 0 (0.00..13.30s): CAD Laser Scan -> X-Ray Beam -> Slot EMI Burst ---
    if 0.0 <= t <= 13.3:
        a0 = 1.0 - smoothstep(12.75, 13.25, t)
        # Initial CAD scan (0.2..1.7s)
        if 0.15 <= t <= 1.75:
            su = smoothstep(0.15, 1.75, t)
            sx = -120 + su * (W + 320)
            sa = math.sin(math.pi * su) * a0
            draw.line([(sx, 540), (sx - 180, 1320)], fill=(*C_CYAN, int(52 * sa)), width=26)
            draw.line([(sx, 540), (sx - 180, 1320)], fill=(*C_CYAN, int(195 * sa)), width=3)

        # Glowing horizontal X-Ray scanner beam peeling open the midnight-blue mask (4.35..6.45s)!
        xy = meta.get("s01_xray_y")
        if xy is not None:
            xa = smoothstep(4.30, 4.55, t) * (1.0 - smoothstep(6.20, 6.45, t))
            xL, _ = mfn(0.35, 0.50)
            xR, _ = mfn(0.65, 0.50)
            draw.line([(xL, xy), (xR, xy)], fill=(*C_CYAN, int(68 * xa)), width=26)
            draw.line([(xL, xy), (xR, xy)], fill=(*C_WHITE, int(238 * xa)), width=4)

        # Fast golden signal pulses crossing the horizontal bus (4.5..13.2s)
        a_sig = smoothstep(4.5, 5.2, t) * a0
        if a_sig > 0.01:
            bus_pts = [mfn(0.335, 0.502), mfn(0.665, 0.502)]
            for k in range(2):
                ph = (t * 0.85 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, bus_pts, ph, (255, 240, 170), C_GOLD, width=8, alpha=a_sig, seg_frac=0.45, conduit_a=35)

        # Red 3D EMI radiation arcs erupting from the hidden L2 split slot (6.6..13.2s)!
        a_emi = smoothstep(6.6, 7.8, t) * a0
        if a_emi > 0.01:
            ex, ey = mfn(0.50, 0.49)
            draw_emi_radiation_waves(draw, ex, ey, t, a_emi, scale=1.05)

    # --- SHOT 1 (13.30..41.35s): DC Spread -> >10MHz Tight Ribbon -> Laser Cut -> Red U-Detour + EMI! ---
    if 13.3 <= t <= 41.35:
        a1 = smoothstep(13.4, 13.9, t) * (1.0 - smoothstep(40.75, 41.30, t))
        # Always show golden L1 signal pulse flowing left -> right along the golden microstrip!
        sig_pts = [mfn(0.145, 0.566), mfn(0.865, 0.424)]
        for k in range(2):
            ph = (t * 0.72 + k * 0.50) % 1.0
            draw_curved_flow_ribbon(draw, sig_pts, ph, (255, 242, 180), C_GOLD, width=8, alpha=a1, seg_frac=0.35, conduit_a=30)

        # Phase 1A (13.5..17.2s): Wide DC return current spreading across full L2 copper sheet!
        a_dc = smoothstep(13.5, 14.1, t) * (1.0 - smoothstep(16.4, 17.4, t))
        if a_dc > 0.01:
            dc_arcs = [
                [mfn(0.82, 0.435), mfn(0.58, 0.435), mfn(0.32, 0.485), mfn(0.19, 0.556)],
                [mfn(0.82, 0.435), mfn(0.50, 0.496), mfn(0.19, 0.556)],
                [mfn(0.82, 0.435), mfn(0.65, 0.525), mfn(0.38, 0.568), mfn(0.19, 0.556)],
            ]
            for ai, pts in enumerate(dc_arcs):
                ph = (t * 0.55 + ai * 0.18) % 1.0
                draw_curved_flow_ribbon(draw, pts, ph, (175, 238, 255), C_CYAN, width=7, alpha=a_dc * 0.90, conduit_a=42)

        # Phase 1B (16.5..22.0s): Above 10 MHz -> return current snaps into a tight emerald mirror under trace!
        a_hf = smoothstep(16.5, 17.5, t) * (1.0 - smoothstep(21.6, 22.3, t))
        if a_hf > 0.01:
            # Slightly offset downward in screen Y to sit visibly right on the L2 copper beneath L1!
            ret_pts = [mfn(0.825, 0.445), mfn(0.185, 0.571)]
            for k in range(2):
                ph = (t * 0.78 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, ret_pts, ph, (165, 255, 208), C_EMERALD, width=10, alpha=a_hf, seg_frac=0.40, conduit_a=72)

        # Phase 1C (21.4..23.6s): LIVE CRIMSON LASER CUTTING THE 40 mm L2 SPLIT SLOT!
        if "laser_pt" in meta:
            lx, ly = meta["laser_pt"]
            la = meta["laser_a"]
            # Laser beam entering cleanly from top edge of frame onto the exact cutting tip
            top_x = lx - (ly + 40) * 0.25
            draw.line([(top_x, -40), (lx, ly)], fill=(*C_CORAL, int(75 * la)), width=18)
            draw.line([(top_x, -40), (lx, ly)], fill=(255, 230, 170, int(245 * la)), width=4)
            # Hot cutting spark cluster at tip
            draw.ellipse((lx - 18, ly - 18, lx + 18, ly + 18), fill=(255, 240, 190, int(235 * la)))
            for sp in range(7):
                ang = sp * 0.92 + t * 18.0
                sr = 18.0 + 30.0 * ((t * 5.0 + sp * 0.37) % 1.0)
                draw.line([(lx, ly), (lx + math.cos(ang) * sr, ly + math.sin(ang) * sr)],
                          fill=(255, 210, 110, int(220 * la)), width=2)

        # Phase 1D (22.6..41.3s): HUGE RED RETURN-CURRENT U-DETOUR + PULSATING 3D EMI ARCS!
        a_det = smoothstep(22.6, 23.8, t) * a1
        if a_det > 0.01:
            # Return current approaches right edge of slot, hits wall, detours around lower end of slot!
            detour_pts = [
                mfn(0.825, 0.445),
                mfn(0.555, 0.495),
                mfn(0.648, 0.552),
                mfn(0.578, 0.592),
                mfn(0.468, 0.515),
                mfn(0.185, 0.571),
            ]
            # Shaded crimson EMI loop-area highlight polygon between trace and detour!
            loop_poly = [mfn(0.555, 0.485), mfn(0.648, 0.552), mfn(0.578, 0.592), mfn(0.468, 0.506)]
            draw.polygon(loop_poly, fill=(250, 72, 62, int((52 + 22 * math.sin(t * 5.0)) * a_det)))
            for k in range(2):
                ph = (t * 0.62 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, detour_pts, ph, (255, 175, 155), C_CORAL, width=10, alpha=a_det, seg_frac=0.36, conduit_a=82)

            # Pulsating 3D EMI waves erupting straight upward out of the slot!
            ex, ey = mfn(0.505, 0.485)
            draw_emi_radiation_waves(draw, ex, ey, t, a_det * smoothstep(24.5, 27.5, t), scale=1.18)

    # --- SHOT 2 (41.35..59.45s): Signal Via Layer Jump -> Live Drill GND Stitch Via -> Tight Emerald Loop! ---
    if 41.35 <= t <= 59.45:
        a2 = smoothstep(41.45, 41.95, t) * (1.0 - smoothstep(58.85, 59.40, t))
        # Golden signal diving from L1 -> down center copper via -> out to L4!
        sig_v = [mfn(0.14, 0.352), mfn(0.50, 0.422), mfn(0.50, 0.658)]
        for k in range(2):
            ph = (t * 0.72 + k * 0.50) % 1.0
            draw_curved_flow_ribbon(draw, sig_v, ph, (255, 240, 175), C_GOLD, width=8, alpha=a2, seg_frac=0.40, conduit_a=45)

        # BEFORE stitch via (42.0..54.0s): Wide red hunting return current trapped between L2 & L3!
        a_hunt = smoothstep(42.2, 43.2, t) * (1.0 - smoothstep(53.7, 54.4, t))
        if a_hunt > 0.01:
            hunt_pts = [
                mfn(0.615, 0.526),
                mfn(0.890, 0.470),
                mfn(0.955, 0.508),
                mfn(0.890, 0.555),
                mfn(0.615, 0.606),
            ]
            for k in range(2):
                ph = (t * 0.68 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, hunt_pts, ph, (255, 168, 150), C_CORAL, width=9, alpha=a_hunt, seg_frac=0.40, conduit_a=72)
            # Small pulsing red alert ring on dark anti-pad gap
            apx, apy = mfn(0.585, 0.528)
            draw.ellipse((apx - 22, apy - 22, apx + 22, apy + 22),
                         outline=(*C_CORAL, int(195 * a_hunt * (0.7 + 0.3 * math.sin(t * 7.0)))), width=2)

        # LIVE DRILL SPARK RING as right-side GND stitching via drills in (53.65..54.90s)!
        if "drill_pt" in meta:
            dx, dy = meta["drill_pt"]
            du = meta["drill_u"]
            draw.line([(dx, dy - 280), (dx, dy)], fill=(*C_EMERALD, int(90 * (1.0 - du * 0.3))), width=14)
            draw.line([(dx, dy - 280), (dx, dy)], fill=(230, 255, 240, int(240 * (1.0 - du * 0.2))), width=3)
            rr = 22.0 + 38.0 * du
            draw.ellipse((dx - rr, dy - rr * 0.42, dx + rr, dy + rr * 0.42),
                         outline=(*C_EMERALD, int(245 * (1.0 - du * 0.5))), width=3)

        # AFTER stitch via (54.4..59.4s): Return current SNAPS tight straight down the new GND stitching via!
        a_tight = smoothstep(54.4, 55.1, t) * a2
        if a_tight > 0.01:
            tight_pts = [
                mfn(0.615, 0.538),
                mfn(0.855, 0.515),
                mfn(0.855, 0.592),
                mfn(0.615, 0.612),
            ]
            for k in range(2):
                ph = (t * 0.90 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, tight_pts, ph, (170, 255, 212), C_EMERALD, width=10, alpha=a_tight, seg_frac=0.45, conduit_a=82)

            # Live CAD spacing dimension "<= 1.0 mm" bridging Signal Via <-> GND Stitching Via!
            dim_u = ease_out_cubic((t - 54.85) / 0.55) * a2
            if dim_u > 0.01:
                p_s = mfn(0.500, 0.365)
                p_g = mfn(0.855, 0.365)
                p_e = (p_s[0] + (p_g[0] - p_s[0]) * dim_u, p_s[1])
                # Vertical witness ticks down to via tops
                draw.line([p_s, mfn(0.500, 0.415)], fill=(*C_CYAN, int(170 * dim_u)), width=2)
                draw.line([p_g, mfn(0.855, 0.422)], fill=(*C_CYAN, int(170 * dim_u)), width=2)
                draw.line([p_s, p_e], fill=(*C_CYAN, int(245 * dim_u)), width=3)
                draw.ellipse((p_s[0] - 5, p_s[1] - 5, p_s[0] + 5, p_s[1] + 5), fill=(*C_CYAN, int(250 * dim_u)))
                draw.ellipse((p_e[0] - 5, p_e[1] - 5, p_e[0] + 5, p_e[1] + 5), fill=(*C_CYAN, int(250 * dim_u)))
                mx = int((p_s[0] + p_g[0]) * 0.5) - 68
                my = int(p_s[1]) - 46
                draw.rounded_rectangle((mx, my, mx + 136, my + 36), radius=8,
                                       fill=(6, 14, 24, int(218 * dim_u)), outline=(*C_CYAN, int(200 * dim_u)), width=1)
                draw.text((mx + 14, my + 6), "<= 1.0 mm", font=fonts["cad_dim"], fill=(*C_CYAN, int(252 * dim_u)))

    # --- SHOT 3 (59.45..69.50s): Interactive Emerald BEFORE/AFTER Slider Healing Split GND -> Solid GND! ---
    if 59.45 <= t <= 69.50:
        a3 = smoothstep(59.55, 60.05, t) * (1.0 - smoothstep(68.90, 69.45, t))
        sp_px = meta.get("heal_split")
        if sp_px is not None:
            a_sp = smoothstep(60.75, 61.10, t) * (1.0 - smoothstep(64.95, 65.25, t))
            draw_split_scanner_handle(draw, fonts, sp_px,
                                      "SOLID GND · 28.9 dB", C_EMERALD,
                                      "SPLIT GND · 51.0 dB", C_CORAL,
                                      y_mid=580, alpha=a_sp)

        # Once healed (> 64.5s), calm gleaming emerald return ribbon glides smoothly directly under gold trace!
        a_calm = smoothstep(64.4, 65.4, t) * a3
        if a_calm > 0.01:
            sig_pts = [mfn(0.145, 0.566), mfn(0.865, 0.424)]
            ret_pts = [mfn(0.825, 0.445), mfn(0.185, 0.571)]
            for k in range(2):
                ph = (t * 0.78 + k * 0.50) % 1.0
                draw_curved_flow_ribbon(draw, sig_pts, ph, (255, 242, 180), C_GOLD,    width=8, alpha=a_calm, seg_frac=0.38, conduit_a=35)
                draw_curved_flow_ribbon(draw, ret_pts, ph, (168, 255, 210), C_EMERALD, width=10, alpha=a_calm, seg_frac=0.40, conduit_a=72)

    # --- SHOT 4 (69.50..77.60s): Partitioned Analog & Digital Layout Zones Over ONE Solid GND! ---
    if 69.50 <= t <= 77.60:
        a4 = smoothstep(69.75, 70.45, t) * (1.0 - smoothstep(76.95, 77.55, t))
        if a4 > 0.01:
            # Left Analog Zone glowing cyan boundary (strictly inside board perimeter via fence)
            an_poly = [mfn(0.055, 0.425), mfn(0.410, 0.340), mfn(0.575, 0.625), mfn(0.220, 0.725)]
            draw.polygon(an_poly, fill=(65, 190, 245, int(26 * a4)))
            draw.line(an_poly + [an_poly[0]], fill=(*C_CYAN, int(195 * a4)), width=3)

            # Right Digital Zone glowing gold boundary (cleanly below CISPR 32 card)
            dg_poly = [mfn(0.475, 0.325), mfn(0.790, 0.262), mfn(0.955, 0.542), mfn(0.640, 0.610)]
            draw.polygon(dg_poly, fill=(246, 196, 88, int(24 * a4)))
            draw.line(dg_poly + [dg_poly[0]], fill=(*C_GOLD, int(195 * a4)), width=3)

            # Clean emerald dashed spatial boundary line (NO copper cut underneath!)
            p_b0, p_b1 = mfn(0.442, 0.325), mfn(0.610, 0.622)
            for s in range(0, 14, 2):
                u0, u1 = s / 14.0, (s + 1.0) / 14.0
                q0 = (p_b0[0] + (p_b1[0] - p_b0[0]) * u0, p_b0[1] + (p_b1[1] - p_b0[1]) * u0)
                q1 = (p_b0[0] + (p_b1[0] - p_b0[0]) * u1, p_b0[1] + (p_b1[1] - p_b0[1]) * u1)
                draw.line([q0, q1], fill=(*C_EMERALD, int(235 * a4)), width=4)

            # Self-contained animated return loops staying neatly inside their own zones!
            an_loop = [mfn(0.24, 0.53), mfn(0.36, 0.62), mfn(0.26, 0.65), mfn(0.24, 0.53)]
            dg_loop = [mfn(0.72, 0.43), mfn(0.62, 0.35), mfn(0.76, 0.33), mfn(0.72, 0.43)]
            draw_curved_flow_ribbon(draw, an_loop, (t * 0.75) % 1.0, (185, 244, 255), C_CYAN, width=6, alpha=a4, conduit_a=38)
            draw_curved_flow_ribbon(draw, dg_loop, (t * 0.95 + 0.3) % 1.0, (255, 238, 172), C_GOLD, width=6, alpha=a4, conduit_a=38)

            # Crisp zone pills floating neatly inside left & right zones
            ax0, ay0 = int(mfn(0.09, 0.385)[0]), int(mfn(0.09, 0.385)[1])
            draw.rounded_rectangle((ax0, ay0, ax0 + 188, ay0 + 36), radius=8,
                                   fill=(6, 16, 26, int(212 * a4)), outline=(*C_CYAN, int(195 * a4)), width=1)
            draw.text((ax0 + 14, ay0 + 7), "ANALOG ZONE", font=fonts["badge"], fill=(*C_CYAN, int(250 * a4)))

            dx0, dy0 = int(mfn(0.58, 0.285)[0]), int(mfn(0.58, 0.285)[1])
            draw.rounded_rectangle((dx0, dy0, dx0 + 196, dy0 + 36), radius=8,
                                   fill=(22, 16, 8, int(212 * a4)), outline=(*C_GOLD, int(195 * a4)), width=1)
            draw.text((dx0 + 14, dy0 + 7), "DIGITAL ZONE", font=fonts["badge"], fill=(*C_GOLD, int(250 * a4)))

    # =========================================================================
    # WATERMARK, ANIMATED DRAW-ON CAD CALLOUTS, SPECTRUM CARD, CAPTIONS
    # =========================================================================
    wm_a = smoothstep(0.20, 0.90, t) * (1.0 - smoothstep(88.80, 89.40, t))
    draw_watermark(draw, fonts, wm_a)

    # Shot 0 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.50, 0.502), (56, 365),
                              "50-OHM HIGH-SPEED TRACE", "250 MHz CLOCK HARMONIC · 20 mA", C_GOLD, t, 0.70, 13.10)
    draw_cad_callout_animated(draw, fonts, mfn(0.50, 0.585), (56, 1410),
                              "HIDDEN L2 GROUND SPLIT", "TURNS TRACE INTO SLOT ANTENNA", C_CORAL, t, 6.35, 13.10)

    # Shot 1 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.35, 0.530), (56, 425),
                              "TIGHT HF RETURN PATH", "LOOP AREA: 2.5 mm² · 28.9 dBµV/m", C_EMERALD, t, 16.80, 21.60)
    draw_cad_callout_animated(draw, fonts, mfn(0.505, 0.495), (56, 425),
                              "40 mm GROUND PLANE SPLIT", "FORCES +26 nH RETURN DETOUR", C_CORAL, t, 23.80, 41.20)
    draw_cad_callout_animated(draw, fonts, mfn(0.610, 0.568), (56, 1410),
                              "13× LARGER LOOP AREA", "32.5 mm² · +22.2 dB EMI SURGE", C_CORAL, t, 28.20, 41.20)

    # Shot 2 callouts
    draw_cad_callout_animated(draw, fonts, mfn(0.50, 0.422), (56, 425),
                              "SIGNAL VIA · L1 TO L4", "ISOLATED FROM L2 & L3 PLANES", C_GOLD, t, 42.10, 59.30)
    draw_cad_callout_animated(draw, fonts, mfn(0.75, 0.545), (56, 1410),
                              "NO RETURN PATH JUMP", "WIDE DETOUR LOOP ACROSS BOARD", C_CORAL, t, 46.80, 53.75)
    draw_cad_callout_animated(draw, fonts, mfn(0.855, 0.545), (56, 1410),
                              "GND STITCHING VIA", "SOLID L2-L3 BRIDGE · TIGHT LOOP", C_EMERALD, t, 54.65, 59.30)

    # Shot 3 callout (appears cleanly AFTER emerald slider finishes healing @ 65.1s!)
    draw_cad_callout_animated(draw, fonts, mfn(0.505, 0.495), (56, 425),
                              "UNBROKEN SOLID L2 GND", "EMI DROPS -22.2 dB TO 28.9 dBµV/m", C_EMERALD, t, 65.15, 69.35)

    # Shot 4 callout
    draw_cad_callout_animated(draw, fonts, mfn(0.525, 0.470), (56, 1445),
                              "ONE CONTINUOUS SOLID GND", "PARTITION ZONES · NEVER CUT COPPER", C_EMERALD, t, 70.60, 77.45)

    # Live CISPR 32 Spectrum Analyzer Card (Acts 2-4: 14.0..77.4s)
    a_spec = smoothstep(14.00, 14.80, t) * (1.0 - smoothstep(76.85, 77.45, t))
    draw_cispr_spectrum_card(draw, fonts, t, emi_db, loop_mm2, a_spec)

    # Act 5 Progressive Design Rule Card + Centered Outro
    a_rule = smoothstep(77.70, 78.30, t) * (1.0 - smoothstep(88.40, 89.05, t))
    draw_design_rule_card_animated(draw, fonts, t, a_rule)

    a_outro = smoothstep(88.95, 89.75, t)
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

    # Precision interactive SFX locked to every in-frame action!
    add_whoosh(0.15, 1.15, 0.11)             # Shot 0 CAD scan
    add_whoosh(4.35, 1.60, 0.13)             # Shot 0 X-Ray mask reveal
    add_whoosh(13.15, 0.95, 0.12)            # Cut to L2 cutaway
    add_whoosh(21.40, 1.95, 0.14)            # Live crimson laser cutting 40 mm slot
    add_chime(33.20, 0.95, 220, 185, 0.046)  # CISPR 32 Class B limit breach
    add_whoosh(41.20, 0.95, 0.12)            # Cut to 4L signal via cutaway
    add_click(53.70, 1480.0, 0.060)          # Live GND stitching via drill
    add_click(54.85, 1860.0, 0.048)          # CAD <= 1.0 mm lock
    add_chime(56.40, 0.75, 392, 523, 0.044)  # Tight return loop snap
    add_whoosh(60.85, 1.75, 0.13)            # Emerald BEFORE/AFTER slider healing split
    add_chime(65.10, 0.85, 440, 587, 0.046)  # -22.2 dB EMI drop pass lock
    add_whoosh(69.35, 0.95, 0.11)            # Partitioned layout zones reveal
    add_chime(77.70, 0.95, 523, 659, 0.046)  # Act 5 design rule reveal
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

    raw_wav = "/tmp/emi_raw_mix.wav"
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(inter.tobytes())

    master_m4a = "/tmp/emi_master.m4a"
    subprocess.run([
        FFMPEG_BIN, "-y", "-loglevel", "error", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14:TP=-1.5:LRA=8",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        master_m4a,
    ], check=True)
    return master_m4a


def run_preview():
    out_dir = "/tmp/emi_preview"
    os.makedirs(out_dir, exist_ok=True)
    scenes = load_scenes()
    fonts  = load_fonts()
    vig    = make_vignette_mask()

    samples = [
        ( 5.40, "01_s01_xray_sweep"),
        ( 9.80, "02_s01_slot_emi"),
        (18.50, "03_s03a_tight_hf"),
        (22.45, "04_s03_laser_cut"),
        (35.00, "05_s03b_detour_fail"),
        (48.50, "06_s04a_hunt_loop"),
        (54.25, "07_s04_stitch_drill"),
        (57.20, "08_s04b_tight_dim"),
        (62.95, "09_s03_heal_slider"),
        (73.20, "10_s05_zones"),
        (86.80, "11_act5_rule"),
        (91.20, "12_outro"),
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
