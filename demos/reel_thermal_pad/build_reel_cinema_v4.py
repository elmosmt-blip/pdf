#!/usr/bin/env python3
"""
SMTInsider Cinema-Macro v4 Studio Pipeline (Photoreal Octane-Grade 3D + Procedural VFX)
Topic: QFN Thermal Pad, 3x3 Thermal Via Arrays & SMT Reflow Solder Wicking
Voice: User's signature calm deep baritone (voice-00, ~108 Hz)
Format: 1080x1920 @ 30fps, 84.50s (2535 frames), H.264 High CRF 16, -14 LUFS Stereo AAC

Visual Architecture (inspired by pcbdesigner_jnr + gerber.files):
  - 8 bespoke 2.7K (1530x2720) photoreal macro 3D studio renders (zero flat 2D boxes!)
  - Smooth subpixel Ken Burns camera drift/zoom & seamless cross-dissolves
  - Pixel-aligned 3D live morph: s03 (0-via 132.5 C heat trap) -> s05 (3x3 Cu vias 98.4 C cool)
  - Procedural studio VFX: glowing animated IC->PCB thermal flux chevrons, pulsing crimson die glow,
    streaming golden heat particles down Cu via barrels & sideways across L2-L4 copper planes
  - Minimalist floating JESD51 T_j temperature curve card (125 C MAX dashed gold hairline)
  - Minimalist floating IPC-7525B Reflow DFM card (voiding warning -> 60% window-pane schematic)
  - Camera-locked frameless CAD leader callouts (zero leader-text crossings!)
  - Editorial gerber.files-style soft-shadow pill captions with warm-gold keyword emphasis
  - Clean Act 5 IPC-7525B / IPC-4761 Design Rule Card + luxury centered 'o SMTINSIDER' outro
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
FPS = 30
DURATION = 84.50
N_FRAMES = int(round(DURATION * FPS))  # 2535 frames

REPO_ROOT  = "/home/user/pdf"
SCENES_DIR = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/scenes")
AUDIO_DIR  = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/audio")
FFMPEG_BIN = "/tmp/c2v-bin/ffmpeg"
OUT_MP4    = os.path.join(REPO_ROOT, "demos/reel_thermal_pad/SMTInsider_Thermal_Pad_9x16.mp4")

FONT_DIR     = "/tmp/ttf"
F_INTER_SEMI = os.path.join(FONT_DIR, "Inter-SemiBold.ttf")
F_INTER_BOLD = os.path.join(FONT_DIR, "Inter-Bold.ttf")
F_MONO_MED   = os.path.join(FONT_DIR, "JetBrainsMono-Medium.ttf")
F_MONO_BOLD  = os.path.join(FONT_DIR, "JetBrainsMono-Bold.ttf")

# Luxury Studio Editorial Palette (deep slate-navy + brushed copper-gold + emerald/coral telemetry)
C_WHITE   = (246, 249, 252)
C_SOFT    = (202, 214, 224)
C_MUTED   = (144, 160, 174)
C_GOLD    = (242, 196, 102)
C_COPPER  = (238, 158, 92)
C_EMERALD = (92, 218, 152)
C_CORAL   = (248, 102, 88)
C_AMBER   = (246, 168, 72)
C_CARD_BG = (9, 15, 22, 204)
C_CARD_BD = (224, 238, 250, 40)
C_PILL_BG = (6, 10, 16, 178)

# Exact voice-00 narration placements (natural 1.00x baritone pacing)
VO_CLIPS = [
    ("vo_01_hook.wav",     0.00),  # 12.68s -> ends 12.68s
    ("vo_02_trap.wav",    12.80),  # 19.94s -> ends 32.74s
    ("vo_03_vias.wav",    32.90),  # 19.14s -> ends 52.04s
    ("vo_04_wicking.wav", 52.20),  # 19.07s -> ends 71.27s
    ("vo_05_rule.wav",    71.40),  # 12.11s -> ends 83.51s
]

# Captions locked to exact RMS-verified voice-00 speech bursts (text, highlight_substring)
CAPTIONS = [
    # Act 1 (0.00..12.80s)
    ( 0.02,  3.15, "A 3A QFN buck converter looks tiny on paper.",           "3A QFN"),
    ( 3.65,  5.12, "At 2.5 watts,",                                          "2.5 watts"),
    ( 5.35,  9.18, "this gold thermal pad underneath keeps silicon alive.",  "gold thermal pad"),
    ( 9.60, 12.55, "Leave out thermal vias, and it quietly cooks itself.",   "cooks itself"),
    # Act 2 (12.80..32.90s)
    (12.82, 13.72, "Here is the trap.",                                      "trap"),
    (14.20, 18.36, "Standard 1.60 mm FR-4 acts like a thermal blanket,",     "thermal blanket"),
    (18.74, 21.88, "conducting barely 0.30 W/m·K.",                          "0.30 W/m·K"),
    (22.46, 26.92, "With zero vias, resistance climbs past 461 °C/W,",       "461 °C/W"),
    (27.30, 32.30, "pushing silicon die temp to 132.5 °C — past limit.",     "132.5 °C"),
    # Act 3 (32.90..52.20s)
    (32.92, 38.22, "Add a 3×3 array of Ø 0.30 mm copper vias at 1.0 mm pitch.", "3×3 array"),
    (38.86, 42.06, "Copper conducts over 1,000× better than FR-4.",          "1,000× better"),
    (42.60, 46.94, "Resistance drops 27×, down to just 16.8 °C/W,",          "16.8 °C/W"),
    (47.40, 51.85, "cooling the die by 34 °C — down to 98.4 °C.",            "98.4 °C"),
    # Act 4 (52.20..71.40s)
    (52.22, 55.92, "On the SMT line, open vias create a hidden reflow trap.", "reflow trap"),
    (56.36, 60.14, "Capillary action wicks molten solder down open barrels,", "wicks molten solder"),
    (60.34, 62.48, "leaving hollow voids right under the die.",              "hollow voids"),
    (62.94, 66.55, "The fix: bottom-tent or use epoxy-plugged capped vias,", "epoxy-plugged"),
    (66.58, 70.72, "and break stencil paste into a 60% window-pane grid.",   "60% window-pane"),
    # Act 5 (71.40..84.50s)
    (71.42, 72.30, "The rule of thumb:",                                     "rule of thumb"),
    (72.48, 77.20, "Ø 0.30 mm vias at 1.0 mm pitch — tented or plugged,",    "Ø 0.30 mm vias"),
    (77.24, 80.32, "with a 60% window-pane stencil paste grid.",             "60% window-pane"),
    (80.56, 83.45, "Follow SMT Insider for more hardware engineering.",      "SMT Insider"),
]


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_in_out(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def load_fonts():
    return {
        "wm":      ImageFont.truetype(F_INTER_BOLD, 24),
        "wm_sub":  ImageFont.truetype(F_MONO_MED,   17),
        "cap":     ImageFont.truetype(F_INTER_BOLD, 37),
        "label":   ImageFont.truetype(F_INTER_BOLD, 23),
        "label_m": ImageFont.truetype(F_MONO_MED,   19),
        "card_k":  ImageFont.truetype(F_MONO_MED,   18),
        "card_v":  ImageFont.truetype(F_MONO_BOLD,  36),
        "card_s":  ImageFont.truetype(F_MONO_MED,   16),
        "rule_k":  ImageFont.truetype(F_MONO_MED,   20),
        "rule_h":  ImageFont.truetype(F_INTER_BOLD, 42),
        "rule_b":  ImageFont.truetype(F_INTER_SEMI, 27),
        "rule_m":  ImageFont.truetype(F_MONO_BOLD,  22),
        "outro_h": ImageFont.truetype(F_INTER_BOLD, 56),
        "outro_s": ImageFont.truetype(F_MONO_MED,   21),
    }


def load_scenes():
    """Load all 8 bespoke 2.7K photoreal macro renders (upscaling s05 cleanly to match s03)."""
    names = [
        "s01_hero_pcb",
        "s02_qfn_hover",
        "s03_heat_trap_0via",
        "s04_top_vias_array",
        "s05_3d_section_vias_cool",
        "s06_reflow_wicking_voids",
        "s07_vippo_plugged_clean",
        "s08_window_pane_paste",
    ]
    out = {}
    target = (1530, 2720)
    for nm in names:
        path = os.path.join(SCENES_DIR, f"{nm}.png")
        im = Image.open(path).convert("RGB")
        if im.size != target:
            im = im.resize(target, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=65, threshold=2))
        out[nm] = im
    return out


def crop_camera(im, zoom, cx=0.5, cy=0.5):
    """Subpixel cinematic Ken Burns crop -> (1080x1920 RGB PIL Image, transform fn nx,ny -> px,py)."""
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
    vig = np.clip((r2 - 0.58) * 0.34, 0.0, 0.42)
    top = np.clip((-y - 0.68) / 0.32, 0.0, 1.0) ** 1.5 * 0.24
    bot = np.clip((y - 0.54) / 0.46, 0.0, 1.0) ** 1.5 * 0.36
    alpha = np.clip((vig + top + bot) * 255.0, 0, 175).astype(np.uint8)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[:, :, 0] = 5
    rgba[:, :, 1] = 9
    rgba[:, :, 2] = 14
    rgba[:, :, 3] = alpha
    return Image.fromarray(rgba, "RGBA")


def eval_tj(t):
    """Exact verified calcThermal() physics trajectory locked to voice-00 callouts: 25.0 -> 132.5 C -> 98.4 C."""
    heat_up = smoothstep(14.50, 29.20, t)
    cool_dn = smoothstep(41.40, 48.20, t)
    tj_trap = 25.0 + (132.5 - 25.0) * heat_up
    return tj_trap + (98.4 - tj_trap) * cool_dn


def add_radial_glow(base_rgb, cx, cy, radius, color_rgb, strength):
    """Fast localized additive studio thermal bloom (zero flat cartoon shapes!)."""
    if strength <= 0.005 or radius <= 4:
        return base_rgb
    x0 = max(0, int(cx - radius))
    x1 = min(W, int(cx + radius + 1))
    y0 = max(0, int(cy - radius))
    y1 = min(H, int(cy + radius + 1))
    if x1 <= x0 or y1 <= y0:
        return base_rgb
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    r2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (radius * radius)
    g = np.exp(-r2 * 3.4) * strength
    patch = base_rgb[y0:y1, x0:x1].astype(np.float32)
    for c in range(3):
        patch[:, :, c] = np.clip(patch[:, :, c] + g * color_rgb[c], 0.0, 255.0)
    base_rgb[y0:y1, x0:x1] = patch.astype(np.uint8)
    return base_rgb


def draw_flux_arrows_ic_to_pcb(draw, map_fn, t, alpha_f):
    """Subtle luminous golden chevrons flowing from floating QFN copper pad down to PCB copper land."""
    if alpha_f <= 0.01:
        return
    # 3 vertical flux lanes spanning under the floating QFN thermal pad
    lanes = [0.41, 0.50, 0.59]
    for li, lx in enumerate(lanes):
        for k in range(3):
            phase = ((t * 0.95 + k * 0.333 + li * 0.11) % 1.0)
            ny = 0.535 + phase * 0.135
            fade = math.sin(math.pi * phase) ** 1.3 * alpha_f
            px, py = map_fn(lx, ny)
            sz = 13 if li == 1 else 10
            a = int(205 * fade)
            if a < 6:
                continue
            # Soft warm halo + crisp downward chevron
            pts = [(px - sz, py - sz * 0.55), (px, py + sz * 0.55), (px + sz, py - sz * 0.55)]
            draw.line(pts, fill=(*C_COPPER, int(a * 0.45)), width=6, joint="curve")
            draw.line(pts, fill=(*C_GOLD, a), width=2, joint="curve")


def draw_thermal_flow_particles(draw, map_fn, t, mode, alpha_f):
    """Procedural glowing heat micro-particles: trapped upward shimmer (0-via) or smooth downward drain (3x3 vias)."""
    if alpha_f <= 0.01:
        return
    if mode == "trap":
        # Hot crimson-amber shimmer trapped right above the insulating FR-4 weave
        for i in range(14):
            phase = (t * 0.65 + i * 0.173) % 1.0
            nx = 0.44 + 0.12 * math.sin(i * 2.3 + t * 0.8)
            ny = 0.485 - phase * 0.055
            fade = math.sin(math.pi * phase) * alpha_f
            px, py = map_fn(nx, ny)
            r = 2.0 + 2.5 * (1.0 - phase)
            col = C_CORAL if (i % 2 == 0) else C_AMBER
            draw.ellipse((px - r * 2.0, py - r * 2.0, px + r * 2.0, py + r * 2.0),
                         fill=(*col, int(60 * fade)))
            draw.ellipse((px - r, py - r, px + r, py + r), fill=(255, 226, 175, int(190 * fade)))
    elif mode == "drain":
        # Smooth golden heat beads streaming DOWN the 3 Cu via barrels & SPREADING sideways into L2-L4 planes!
        via_x = [0.435, 0.500, 0.565]
        for vi, vx in enumerate(via_x):
            for k in range(4):
                phase = (t * 0.90 + k * 0.25 + vi * 0.14) % 1.0
                if phase < 0.62:
                    u = phase / 0.62
                    nx = vx
                    ny = 0.465 + u * 0.145
                else:
                    u = (phase - 0.62) / 0.38
                    dir_x = -1.0 if (vi == 0 or (vi == 1 and k % 2 == 0)) else 1.0
                    nx = vx + dir_x * u * 0.19
                    ny = 0.610 + u * 0.030  # follows isometric perspective slope!
                fade = math.sin(math.pi * phase) ** 0.85 * alpha_f
                px, py = map_fn(nx, ny)
                r = 3.2
                draw.ellipse((px - r * 2.6, py - r * 2.6, px + r * 2.6, py + r * 2.6),
                             fill=(*C_AMBER, int(75 * fade)))
                draw.ellipse((px - r, py - r, px + r, py + r), fill=(255, 238, 186, int(225 * fade)))


def draw_watermark(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(238 * alpha_f)
    x0, y0 = 56, 62
    r = 12
    draw.ellipse((x0, y0 + 2, x0 + 2 * r, y0 + 2 + 2 * r), outline=(*C_GOLD, a), width=2)
    draw.ellipse((x0 + r - 3, y0 + 2 + r - 3, x0 + r + 3, y0 + 2 + r + 3), fill=(*C_GOLD, a))
    draw.text((x0 + 34, y0), "SMTINSIDER", font=fonts["wm"], fill=(*C_WHITE, a))
    draw.text((x0 + 34, y0 + 30), "THERMAL · QFN-32", font=fonts["wm_sub"], fill=(*C_MUTED, int(205 * alpha_f)))


def draw_cad_callout(draw, fonts, anchor_xy, label_xy, title, sub, color, alpha_f, align="left"):
    """Precision frameless CAD hairline callout — leader ALWAYS connects cleanly outside text bounds."""
    if alpha_f <= 0.01:
        return
    ax, ay = anchor_xy
    lx, ly = label_xy
    a_line = int(225 * alpha_f)
    a_txt  = int(250 * alpha_f)
    a_sub  = int(220 * alpha_f)

    tb = draw.textbbox((0, 0), title, font=fonts["label"])
    tw = tb[2] - tb[0]
    sb = draw.textbbox((0, 0), sub, font=fonts["label_m"]) if sub else (0, 0, 0, 0)
    sw = sb[2] - sb[0]
    tx = lx if align == "left" else lx - tw
    sx = lx if align == "left" else lx - sw
    box_left  = min(tx, sx) if sub else tx
    box_right = max(tx + tw, sx + sw) if sub else (tx + tw)

    # Sleek ultra-subtle dark glass backplate so typography stays razor-crisp over bright copper/FR-4
    pad_x, pad_y = 12, 7
    bg_b = (box_left - pad_x, ly - pad_y, box_right + pad_x, ly + (54 if sub else 28) + pad_y)
    draw.rounded_rectangle(bg_b, radius=8, fill=(5, 9, 15, int(138 * alpha_f)))

    if ax >= (box_left + box_right) * 0.5:
        elbow_x = box_right + pad_x + 4
        knee_x  = elbow_x + min(34.0, max(14.0, (ax - elbow_x) * 0.36))
    else:
        elbow_x = box_left - pad_x - 4
        knee_x  = elbow_x - min(34.0, max(14.0, (elbow_x - ax) * 0.36))
    elbow_y = ly + 13

    # Subtle shadow under hairline + crisp leader
    draw.line([(ax, ay + 1), (knee_x, elbow_y + 1), (elbow_x, elbow_y + 1)], fill=(0, 0, 0, int(130 * alpha_f)), width=3)
    draw.line([(ax, ay), (knee_x, elbow_y), (elbow_x, elbow_y)], fill=(*color, a_line), width=2)

    # Micro precision crosshair dot on 3D target
    draw.ellipse((ax - 11, ay - 11, ax + 11, ay + 11), outline=(*color, int(160 * alpha_f)), width=2)
    draw.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(*color, a_txt))

    for ox, oy in ((-1, 1), (1, 1), (0, 2)):
        draw.text((tx + ox, ly + oy), title, font=fonts["label"], fill=(3, 6, 10, int(205 * alpha_f)))
        if sub:
            draw.text((sx + ox, ly + 28 + oy), sub, font=fonts["label_m"], fill=(3, 6, 10, int(190 * alpha_f)))
    draw.text((tx, ly), title, font=fonts["label"], fill=(*C_WHITE, a_txt))
    if sub:
        draw.text((sx, ly + 28), sub, font=fonts["label_m"], fill=(*color, a_sub))


def draw_thermal_curve_card(draw, fonts, t_sec, live_tj, alpha_f):
    """Floating frosted JEDEC JESD51 T_j curve card (Acts 2-3)."""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 556, 128, 468, 258
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], int(C_CARD_BG[3] * alpha_f)),
                           outline=(*C_CARD_BD[:3], int(C_CARD_BD[3] * alpha_f)), width=1)

    if live_tj >= 125.0:
        stat_col = C_CORAL
        stat_str = "OVERHEAT > 125 °C"
    elif live_tj >= 104.0:
        stat_col = C_AMBER
        stat_str = "COOLING · 3×3 VIAS" if t_sec > 41.0 else "THERMAL RISE"
    else:
        stat_col = C_EMERALD
        stat_str = "SAFE · -34 °C DROP" if t_sec > 45.0 else "NOMINAL 25 °C"

    a_hi = int(248 * alpha_f)
    a_lo = int(200 * alpha_f)
    draw.text((x0 + 22, y0 + 18), "JESD51 · JUNCTION T_j", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
    draw.text((x0 + 22, y0 + 42), f"{live_tj:5.1f} °C", font=fonts["card_v"], fill=(*stat_col, a_hi))
    sb = draw.textbbox((0, 0), stat_str, font=fonts["card_s"])
    draw.text((x0 + cw - 22 - (sb[2] - sb[0]), y0 + 54), stat_str, font=fonts["card_s"], fill=(*stat_col, a_hi))

    px0, py0, pw, ph = x0 + 22, y0 + 98, cw - 44, 108
    draw.rounded_rectangle((px0, py0, px0 + pw, py0 + ph), radius=8,
                           fill=(4, 8, 12, int(150 * alpha_f)),
                           outline=(255, 255, 255, int(24 * alpha_f)), width=1)

    def map_pt(ts, tc):
        u = clamp((ts - 14.0) / (51.5 - 14.0), 0.0, 1.0)
        v = clamp((tc - 20.0) / (145.0 - 20.0), 0.0, 1.0)
        return px0 + 8 + u * (pw - 16), py0 + ph - 8 - v * (ph - 16)

    _, y_lim = map_pt(14.0, 125.0)
    for dx in range(px0 + 8, px0 + pw - 8, 12):
        draw.line([(dx, y_lim), (min(dx + 6, px0 + pw - 8), y_lim)], fill=(*C_GOLD, int(205 * alpha_f)), width=1)
    draw.text((px0 + pw - 96, y_lim - 18), "125 °C MAX", font=fonts["card_s"], fill=(*C_GOLD, int(225 * alpha_f)))

    _, y_100 = map_pt(14.0, 100.0)
    draw.line([(px0 + 8, y_100), (px0 + pw - 8, y_100)], fill=(255, 255, 255, int(22 * alpha_f)), width=1)

    t_end = clamp(t_sec, 14.0, 51.5)
    n_steps = 72
    pts = [map_pt(14.0 + (t_end - 14.0) * (i / n_steps), eval_tj(14.0 + (t_end - 14.0) * (i / n_steps)))
           for i in range(n_steps + 1)]
    for i in range(len(pts) - 1):
        ts_m = 14.0 + (t_end - 14.0) * ((i + 0.5) / n_steps)
        tc_m = eval_tj(ts_m)
        seg_col = C_CORAL if tc_m >= 125.0 else (C_EMERALD if ts_m > 43.0 else C_AMBER)
        draw.line([pts[i], pts[i + 1]], fill=(*seg_col, a_hi), width=3)
    ex, ey = pts[-1]
    draw.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), fill=(*stat_col, a_hi))

    if t_sec < 33.5:
        foot = "0 VIAS · R_th = 461.4 °C/W · 2.5 W"
        fcol = C_CORAL if live_tj >= 125.0 else C_SOFT
    else:
        foot = "3×3 Ø0.30 mm · R_th = 16.8 °C/W (27×)"
        fcol = C_EMERALD
    draw.text((x0 + 22, y0 + 220), foot, font=fonts["card_s"], fill=(*fcol, a_hi))


def draw_smt_reflow_card(draw, fonts, t_sec, alpha_f):
    """Floating minimalist IPC-7525B SMT Reflow DFM badge card (Act 4)."""
    if alpha_f <= 0.01:
        return
    x0, y0, cw, ch = 564, 128, 460, 174
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=16,
                           fill=(*C_CARD_BG[:3], int(C_CARD_BG[3] * alpha_f)),
                           outline=(*C_CARD_BD[:3], int(C_CARD_BD[3] * alpha_f)), width=1)
    a_hi = int(248 * alpha_f)
    a_lo = int(200 * alpha_f)

    if t_sec < 62.60:
        draw.text((x0 + 22, y0 + 18), "SMT REFLOW · OPEN VIAS", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 46), "WICKING & VOIDS",        font=fonts["rule_b"], fill=(*C_CORAL, a_hi))
        draw.text((x0 + 22, y0 + 96), "VOIDING > 25% UNDER DIE", font=fonts["rule_m"], fill=(*C_CORAL, a_hi))
        draw.text((x0 + 22, y0 + 130), "Capillary drain into open Cu bores", font=fonts["card_s"], fill=(*C_SOFT, a_lo))
    elif t_sec < 67.60:
        draw.text((x0 + 22, y0 + 18), "IPC-4761 TYPE VII · VIPPO", font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 46), "PLUGGED & TENTED",          font=fonts["rule_b"], fill=(*C_EMERALD, a_hi))
        draw.text((x0 + 22, y0 + 96), "VOID-FREE SOLDER JOINT",    font=fonts["rule_m"], fill=(*C_EMERALD, a_hi))
        draw.text((x0 + 22, y0 + 130), "Epoxy resin fill + bottom mask tent", font=fonts["card_s"], fill=(*C_SOFT, a_lo))
    else:
        draw.text((x0 + 22, y0 + 18), "IPC-7525B · STENCIL DFM",   font=fonts["card_k"], fill=(*C_MUTED, a_lo))
        draw.text((x0 + 22, y0 + 46), "60% WINDOW-PANE",           font=fonts["rule_b"], fill=(*C_GOLD, a_hi))
        draw.text((x0 + 22, y0 + 96), "3×3 PASTE GRID · 50-70%",   font=fonts["rule_m"], fill=(*C_EMERALD, a_hi))
        draw.text((x0 + 22, y0 + 130), "Flux outgassing channels · 0 voids", font=fonts["card_s"], fill=(*C_SOFT, a_lo))


def draw_design_rule_card(draw, fonts, alpha_f):
    """Act 5 minimalist IPC-7525B / IPC-4761 Design Rule Card."""
    if alpha_f <= 0.01:
        return
    cw, ch = 936, 380
    x0 = (W - cw) // 2
    y0 = 178
    draw.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=22,
                           fill=(8, 14, 21, int(218 * alpha_f)),
                           outline=(*C_GOLD, int(72 * alpha_f)), width=2)
    a_hi = int(252 * alpha_f)
    a_md = int(224 * alpha_f)
    draw.rounded_rectangle((x0 + 28, y0 + 34, x0 + 34, y0 + 132), radius=3, fill=(*C_GOLD, a_hi))
    draw.text((x0 + 54, y0 + 32),  "DESIGN RULE · IPC-7525B / IPC-4761", font=fonts["rule_k"], fill=(*C_GOLD, a_hi))
    draw.text((x0 + 54, y0 + 68),  "Ø 0.30 mm vias · 1.0 mm pitch",      font=fonts["rule_h"], fill=(*C_WHITE, a_hi))
    draw.text((x0 + 54, y0 + 150), "Bottom-tented or Type VII epoxy-plugged", font=fonts["rule_b"], fill=(*C_SOFT, a_md))
    draw.text((x0 + 54, y0 + 196), "50-70% window-pane paste (60% nominal)",  font=fonts["rule_b"], fill=(*C_SOFT, a_md))

    draw.line([(x0 + 54, y0 + 260), (x0 + cw - 54, y0 + 260)], fill=(255, 255, 255, int(34 * alpha_f)), width=1)
    draw.text((x0 + 54,  y0 + 282), "0 VIAS: 132.5 °C",   font=fonts["rule_m"], fill=(*C_CORAL, a_hi))
    draw.text((x0 + 336, y0 + 282), "3×3 VIAS: 98.4 °C",  font=fonts["rule_m"], fill=(*C_EMERALD, a_hi))
    draw.text((x0 + 634, y0 + 282), "SAVED: -34 °C",      font=fonts["rule_m"], fill=(*C_GOLD, a_hi))
    draw.text((x0 + 54,  y0 + 324), "2.5 W QFN-32 · 3.4×3.4 mm EPAD · 1.60 mm 4L FR-4",
              font=fonts["card_s"], fill=(*C_MUTED, int(205 * alpha_f)))


def draw_outro(draw, fonts, alpha_f):
    if alpha_f <= 0.01:
        return
    a = int(252 * alpha_f)
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(205 * alpha_f)))
    cy = H // 2 - 20
    cx = W // 2
    r = 22
    draw.ellipse((cx - r, cy - 92 - r, cx + r, cy - 92 + r), outline=(*C_GOLD, a), width=3)
    draw.ellipse((cx - 5, cy - 92 - 5, cx + 5, cy - 92 + 5), fill=(*C_GOLD, a))
    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_h"])
    draw.text(((W - (tb[2] - tb[0])) // 2, cy - 42), "SMTINSIDER", font=fonts["outro_h"], fill=(*C_WHITE, a))
    sub = "HARDWARE ENGINEERING · PCB & SMT"
    sb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    draw.text(((W - (sb[2] - sb[0])) // 2, cy + 32), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(225 * alpha_f)))


def draw_caption(draw, fonts, t_sec):
    """gerber.files-inspired borderless soft-shadow pill captions with warm-gold keyword emphasis."""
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

    # Wrap cleanly to max 2 balanced lines within 910px safe zone
    max_w = 910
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

    line_h = 49
    widths = [draw.textbbox((0, 0), ln, font=fonts["cap"])[2] for ln in lines]
    pill_w = max(widths) + 64
    pill_h = len(lines) * line_h + 30
    px0 = (W - pill_w) // 2
    py0 = 1588 - pill_h // 2

    draw.rounded_rectangle((px0, py0, px0 + pill_w, py0 + pill_h), radius=22,
                           fill=(*C_PILL_BG[:3], int(C_PILL_BG[3] * alpha)))

    a_txt = int(252 * alpha)
    a_shd = int(175 * alpha)
    for i, ln in enumerate(lines):
        lx = (W - widths[i]) // 2
        ly = py0 + 15 + i * line_h
        # Render with warm-gold highlight if hi_sub appears in this line
        pos = ln.find(hi_sub) if hi_sub else -1
        if pos >= 0:
            pre = ln[:pos]
            mid = ln[pos:pos + len(hi_sub)]
            suf = ln[pos + len(hi_sub):]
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


def render_base_scene(t, scenes):
    """Compose smooth Ken Burns camera & cross-dissolves across all 8 bespoke 2.7K macro scenes."""
    def shot_s01(tt):
        u = ease_in_out((tt - 0.0) / 4.4)
        return crop_camera(scenes["s01_hero_pcb"], 1.03 + 0.14 * u, 0.50 + 0.01 * u, 0.50 - 0.015 * u)

    def shot_s02(tt):
        u = ease_in_out((tt - 3.8) / 9.4)
        return crop_camera(scenes["s02_qfn_hover"], 1.04 + 0.12 * u, 0.50, 0.54 - 0.04 * u)

    def shot_s03(tt):
        u = ease_in_out((tt - 12.6) / 20.6)
        return crop_camera(scenes["s03_heat_trap_0via"], 1.03 + 0.14 * u, 0.50, 0.51 + 0.015 * u)

    def shot_s04(tt):
        u = ease_in_out((tt - 32.7) / 8.0)
        return crop_camera(scenes["s04_top_vias_array"], 1.04 + 0.15 * u, 0.50, 0.51 - 0.01 * u)

    def shot_s05_morph(tt):
        # Smooth camera push on pixel-aligned s03 -> s05 live thermal-via morph!
        u = ease_in_out((tt - 40.3) / 12.2)
        zoom = 1.05 + 0.13 * u
        cx, cy = 0.50, 0.52
        im3, mfn = crop_camera(scenes["s03_heat_trap_0via"], zoom, cx, cy)
        im5, _   = crop_camera(scenes["s05_3d_section_vias_cool"], zoom, cx, cy)
        morph_w = smoothstep(41.20, 44.60, tt)
        if morph_w <= 0.001:
            return im3, mfn
        if morph_w >= 0.999:
            return im5, mfn
        return Image.blend(im3, im5, morph_w), mfn

    def shot_s06(tt):
        u = ease_in_out((tt - 52.0) / 11.0)
        return crop_camera(scenes["s06_reflow_wicking_voids"], 1.04 + 0.14 * u, 0.50 + 0.015 * u, 0.50)

    def shot_s07(tt):
        u = ease_in_out((tt - 62.4) / 5.5)
        return crop_camera(scenes["s07_vippo_plugged_clean"], 1.04 + 0.10 * u, 0.50, 0.52)

    def shot_s08(tt):
        u = ease_in_out((tt - 67.4) / 4.4)
        return crop_camera(scenes["s08_window_pane_paste"], 1.04 + 0.11 * u, 0.50 - 0.01 * u, 0.51)

    def shot_outro_bg(tt):
        u = ease_in_out((tt - 71.2) / 13.3)
        im, mfn = crop_camera(scenes["s02_qfn_hover"], 1.14 - 0.10 * u, 0.50, 0.53)
        # Subtle luxury studio dimming under Act 5 Design Rule Card
        arr = (np.asarray(im, dtype=np.float32) * 0.56).astype(np.uint8)
        return Image.fromarray(arr, "RGB"), mfn

    # Smooth 0.45s cross-dissolves between cinematic angles
    cuts = [
        ( 0.00,  4.00, shot_s01),
        ( 4.00, 12.80, shot_s02),
        (12.80, 32.90, shot_s03),
        (32.90, 40.50, shot_s04),
        (40.50, 52.20, shot_s05_morph),
        (52.20, 62.60, shot_s06),
        (62.60, 67.60, shot_s07),
        (67.60, 71.40, shot_s08),
        (71.40, 85.00, shot_outro_bg),
    ]
    xf = 0.42
    for idx, (t0, t1, fn) in enumerate(cuts):
        if t0 <= t < t1:
            im, mfn = fn(t)
            if idx + 1 < len(cuts) and t > t1 - xf:
                w = smoothstep(t1 - xf, t1, t)
                im_next, _ = cuts[idx + 1][2](t)
                im = Image.blend(im, im_next, w)
            return im, mfn, idx
    im, mfn = shot_outro_bg(t)
    return im, mfn, len(cuts) - 1


def composite_frame(t, scenes, fonts, vig_mask):
    base_im, mfn, shot_idx = render_base_scene(t, scenes)
    base_rgb = np.asarray(base_im, dtype=np.uint8).copy()

    # Subtle physical additive thermal bloom on Act 2 overheat & Act 3 copper cooling
    live_tj = eval_tj(t)
    if 14.5 <= t <= 33.2:
        heat_norm = clamp((live_tj - 40.0) / 92.5, 0.0, 1.0)
        pulse = 0.90 + 0.10 * math.sin(t * 4.2)
        dx, dy = mfn(0.50, 0.47)
        add_radial_glow(base_rgb, dx, dy, 210, (255, 68, 22), 0.28 * heat_norm * pulse)
    elif 41.2 <= t <= 52.4:
        morph_w = smoothstep(41.2, 44.6, t)
        pulse = 0.92 + 0.08 * math.sin(t * 3.6)
        vx, vy = mfn(0.50, 0.56)
        add_radial_glow(base_rgb, vx, vy, 230, (255, 178, 56), 0.20 * morph_w * pulse)

    img = Image.fromarray(base_rgb, "RGB").convert("RGBA")
    img.alpha_composite(vig_mask)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # 1. Procedural studio thermal VFX
    if 4.4 <= t <= 12.7:
        a_fl = smoothstep(4.6, 5.4, t) * (1.0 - smoothstep(12.0, 12.7, t))
        draw_flux_arrows_ic_to_pcb(draw, mfn, t, a_fl)
    if 17.5 <= t <= 33.0:
        a_tr = smoothstep(17.5, 19.5, t) * (1.0 - smoothstep(32.2, 32.9, t))
        draw_thermal_flow_particles(draw, mfn, t, "trap", a_tr)
    if 42.2 <= t <= 52.3:
        a_dr = smoothstep(42.4, 44.2, t) * (1.0 - smoothstep(51.5, 52.2, t))
        draw_thermal_flow_particles(draw, mfn, t, "drain", a_dr)

    # 2. Persistent minimalist top-left brand watermark
    wm_a = smoothstep(0.20, 0.90, t) * (1.0 - smoothstep(80.10, 80.70, t))
    draw_watermark(draw, fonts, wm_a)

    # 3. Camera-locked frameless CAD callouts (every single shot!)
    # Shot 0: Hero Buck PCB
    a0 = smoothstep(0.45, 1.05, t) * (1.0 - smoothstep(3.40, 3.95, t))
    if a0 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.50, 0.51), (56, 360),
                         "QFN-32 · 5V/3A BUCK", "2.5 W DISSIPATION", C_GOLD, a0)

    # Shot 1: Floating QFN underside thermal pad
    a1 = smoothstep(4.50, 5.20, t) * (1.0 - smoothstep(12.05, 12.65, t))
    if a1 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.50, 0.44), (56, 290),
                         "EXPOSED COPPER PAD", "3.4×3.4 mm · PRIMARY HEAT PATH", C_GOLD, a1)
        a1b = smoothstep(8.40, 9.10, t) * (1.0 - smoothstep(12.05, 12.65, t))
        if a1b > 0.01:
            draw_cad_callout(draw, fonts, mfn(0.50, 0.70), (540, 1410),
                             "PCB THERMAL LAND", "0 VIAS UNDERNEATH", C_CORAL, a1b)

    # Shot 2: 0-Via 3D Isometric Heat Trap
    a2_fr4 = smoothstep(14.30, 15.10, t) * (1.0 - smoothstep(32.15, 32.80, t))
    if a2_fr4 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.26, 0.59), (56, 1365),
                         "1.60 mm FR-4 WEAVE", "k = 0.30 W/m·K · INSULATOR", C_AMBER, a2_fr4)
    a2_die = smoothstep(23.20, 24.10, t) * (1.0 - smoothstep(32.15, 32.80, t))
    if a2_die > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.50, 0.47), (56, 440),
                         "TRAPPED SILICON DIE", "T_j = 132.5 °C · OVER LIMIT", C_CORAL, a2_die)

    # Shot 3: Top-down 3x3 Copper Thermal Via Array
    a3 = smoothstep(33.30, 34.00, t) * (1.0 - smoothstep(39.85, 40.45, t))
    if a3 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.59, 0.46), (56, 430),
                         "3×3 THERMAL VIA ARRAY", "Ø 0.30 mm · 1.0 mm PITCH", C_EMERALD, a3)

    # Shot 4: Live 3D Morph -> Copper Barrels Draining Heat to L2-L4 Planes!
    a4 = smoothstep(42.20, 43.10, t) * (1.0 - smoothstep(51.40, 52.10, t))
    if a4 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.50, 0.56), (56, 440),
                         "PLATED CU HEAT PIPES", "R_th: 461 to 16.8 °C/W (27×)", C_EMERALD, a4)
        draw_cad_callout(draw, fonts, mfn(0.70, 0.62), (56, 1370),
                         "L2-L4 COPPER PLANES", "DIE COOLED BY -34 °C", C_GOLD, a4)

    # Shot 5: Ultra-Macro Reflow Solder Wicking & Hollow Voids!
    a5 = smoothstep(53.00, 53.80, t) * (1.0 - smoothstep(61.90, 62.55, t))
    if a5 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.52, 0.45), (56, 420),
                         "SOLDER VOIDS UNDER DIE", "TRAPPED AIR CAVITIES", C_CORAL, a5)
        draw_cad_callout(draw, fonts, mfn(0.35, 0.58), (56, 1435),
                         "MOLTEN SOLDER WICKING", "OPEN UNTENTED BARRELS", C_CORAL, a5)

    # Shot 6: Ultra-Macro IPC-4761 Type VII Epoxy Plug + Bottom Tent + Void-Free Joint!
    a6 = smoothstep(63.00, 63.65, t) * (1.0 - smoothstep(66.95, 67.55, t))
    if a6 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.55, 0.40), (56, 415),
                         "VOID-FREE SOLDER JOINT", "PLANARIZED VIPPO CAP", C_EMERALD, a6)
        draw_cad_callout(draw, fonts, mfn(0.51, 0.71), (56, 1435),
                         "EPOXY PLUG + BOTTOM TENT", "IPC-4761 TYPE VII SEAL", C_EMERALD, a6)

    # Shot 7: Ultra-Macro 60% Window-Pane Stencil Paste Grid!
    a7 = smoothstep(67.95, 68.55, t) * (1.0 - smoothstep(70.75, 71.35, t))
    if a7 > 0.01:
        draw_cad_callout(draw, fonts, mfn(0.49, 0.50), (56, 415),
                         "60% WINDOW-PANE PASTE", "3×3 STENCIL APERTURE GRID", C_GOLD, a7)
        draw_cad_callout(draw, fonts, mfn(0.538, 0.555), (56, 1435),
                         "FLUX OUTGASSING CHANNELS", "IPC-7525B · PREVENTS VOIDS", C_EMERALD, a7)

    # 4. Floating JESD51 T_j Curve Card (Acts 2-3: 13.8..52.1s)
    a_tcard = smoothstep(13.80, 14.60, t) * (1.0 - smoothstep(51.40, 52.15, t))
    draw_thermal_curve_card(draw, fonts, t, live_tj, a_tcard)

    # 5. Floating IPC-7525B Reflow DFM Card (Act 4: 53.0..71.3s)
    a_scard = smoothstep(53.00, 53.80, t) * (1.0 - smoothstep(70.75, 71.35, t))
    draw_smt_reflow_card(draw, fonts, t, a_scard)

    # 6. Act 5 Design Rule Card (71.6..80.4s)
    a_rule = smoothstep(71.60, 72.40, t) * (1.0 - smoothstep(79.70, 80.40, t))
    draw_design_rule_card(draw, fonts, a_rule)

    # 7. Centered Luxury Brand Outro (80.3..84.5s)
    a_outro = smoothstep(80.30, 81.10, t)
    draw_outro(draw, fonts, a_outro)

    # 8. Editorial Soft-Shadow Pill Captions with Gold Keyword Emphasis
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
    """Restrained dark-studio harmonic bed + tactile cinematic micro-SFX."""
    n = int(round(DURATION * sr))
    t = np.arange(n, dtype=np.float32) / sr

    bed = (0.010 * np.sin(2.0 * np.pi * 65.41 * t)   # C2 warm sub
           + 0.006 * np.sin(2.0 * np.pi * 98.00 * t) # G2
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
        ker = np.ones(30, dtype=np.float32) / 30.0
        sm = np.convolve(np.convolve(noise, ker, mode="same"), ker, mode="same")
        lt = np.arange(m, dtype=np.float32) / sr
        sig = sm * (np.sin(np.pi * lt / dur) ** 2.0) * amp
        left[i0:i0 + m]  += sig * 0.94
        right[i0:i0 + m] += sig * 1.06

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

    # Precision scene-cut & physical-event micro-SFX
    add_whoosh(3.85,  0.90, 0.13)   # Reveal floating QFN thermal pad
    add_whoosh(12.60, 0.95, 0.13)   # Cut to 3D isometric cutaway
    add_chime(27.20,  0.85, 220, 196, 0.042)  # Subtle low swell as die breaks 125 C limit
    add_whoosh(32.75, 0.90, 0.12)   # Cut to 3x3 thermal via array
    add_whoosh(41.20, 1.40, 0.13)   # Live 3D morph s03 -> s05 via drilling & heat drain
    add_chime(47.20,  0.75, 392, 523, 0.044)  # Clean cooling lock (-34 C)
    add_whoosh(52.05, 0.95, 0.12)   # Cut to macro solder wicking defect
    add_whoosh(62.45, 0.85, 0.11)   # Cut to epoxy-plugged void-free VIPPO
    add_chime(67.50,  0.70, 440, 587, 0.044)  # Cut to 60% window-pane paste grid
    add_chime(71.50,  0.90, 523, 659, 0.045)  # Design rule card settle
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
    duck = 1.0 - np.clip(vo_env * 6.5, 0.0, 0.58)
    mix_l = left * duck + vo * 0.94
    mix_r = right * duck + vo * 0.94

    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    if peak > 0.95:
        mix_l *= 0.95 / peak
        mix_r *= 0.95 / peak

    inter = np.empty(n * 2, dtype=np.int16)
    inter[0::2] = np.clip(mix_l * 32767.0, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(mix_r * 32767.0, -32768, 32767).astype(np.int16)

    raw_wav = "/tmp/therm_v4_raw_mix.wav"
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(inter.tobytes())

    master_m4a = "/tmp/therm_v4_master.m4a"
    subprocess.run([
        FFMPEG_BIN, "-y", "-loglevel", "error", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14:TP=-1.5:LRA=8",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        master_m4a,
    ], check=True)
    return master_m4a


def run_preview():
    out_dir = "/tmp/therm_v4_preview"
    os.makedirs(out_dir, exist_ok=True)
    scenes = load_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    samples = [
        ( 1.80, "01_s01_hero_pcb"),
        ( 7.50, "02_s02_qfn_hover"),
        (29.50, "03_s03_heat_trap"),
        (36.00, "04_s04_3x3_vias"),
        (48.50, "05_s05_morph_cool"),
        (58.00, "06_s06_wicking"),
        (65.00, "07_s07_vippo"),
        (69.50, "08_s08_paste_60"),
        (75.50, "09_act5_rule"),
    ]
    thumbs = []
    for ts, name in samples:
        comp = composite_frame(ts, scenes, fonts, vig)
        im = Image.fromarray(comp, "RGB")
        jpg = os.path.join(out_dir, f"{name}.jpg")
        im.save(jpg, quality=92)
        thumbs.append(im.resize((360, 640), Image.LANCZOS))
        print(f"Previewed {jpg}")

    sheet = Image.new("RGB", (360 * 3, 640 * 3))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 3) * 360, (i // 3) * 640))
    sp = os.path.join(out_dir, "sheet_9.jpg")
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering EBU R128 -14 LUFS voice-00 stereo audio ({DURATION:.2f}s)...", flush=True)
    master_m4a = build_master_audio()

    print(f"[2/3] Loading 8 photoreal 2.7K macro scenes & streaming {N_FRAMES} frames to H.264 High...", flush=True)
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
    ap.add_argument("--preview", action="store_true", help="Render 9 composited inspection keyframes")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
