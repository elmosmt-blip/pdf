#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 ("Real-Lab Cinema") — Shared Core Engine.

Zero 2D cartoon canvases. Zero black letterboxing. Zero hard cuts.
Provides:
  - Font cache & verified ASCII/UTF-8 safe rendering (Inter + JetBrainsMono)
  - Core math, Ironbow FLIR colormap, smooth/quintic easing, quarter-res glow
  - Glassmorphism UI primitives (cards, pills, cursors, sliders, scorecards, loupes)
  - 5 Act-1 Real Measurement Instrument Probes: FLIR, H-Probe, TDR, 3D AXI, Microscope
  - 3 Act-2 Photorealistic Stand Formats:
      * Format A: Pixel-Locked Dual-Plate Morph
      * Format B: Real Bench Split (Oscilloscope, VNA/Spectrum, PAM4/NRZ Eye)
      * Format C: IPC-TM-650 Cutaway Field Map (E/H/J/T lines + um scalebar + FLIR bar)
  - Act-3 Forensic Objective Turret (50x -> 200x -> 500x) + Field Symptom cards
  - Act-4 Pixel-Locked Hardware Split-Caliper (< SLIDE >)
  - Act-5 Bookmark Engineering Cheatsheet Table (save/screenshot trigger)
  - Optical Focus-Rack Transitions (dolly_dive, pull_glide, focus_zoom, tilt_bloom)
  - Global Cinema Chrome + Golden Anamorphic Sonar Outro
  - NaN-free 48 kHz Cinema Audio Engine with thematic physical Foley presets
    (hv_corona, magnetic_whine, microscope_turret, i2t_pop, vna_ping, ui_click, whoosh)
  - Unified CLI Studio Pipeline (--qa-only, --preview, --render, --shorts, --thumb, --srt, --all)
"""

import math
import os
import re
import subprocess
import sys
import time
import wave
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

# ==============================================================================
# GLOBAL CONSTANTS & PALETTE
# ==============================================================================
W, H = 1080, 1920
FPS = 30
SR = 48000
FONT_DIR = "/tmp/ttf"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

C_BG      = (8, 12, 20)
C_PANEL   = (11, 17, 29, 218)
C_CYAN    = (56, 189, 248)
C_BLUE    = (59, 130, 246)
C_GOLD    = (251, 191, 36)
C_AMBER   = (245, 158, 11)
C_RED     = (244, 63, 94)
C_CRIMSON = (239, 68, 68)
C_GREEN   = (52, 211, 153)
C_EMERALD = (16, 185, 129)
C_VIOLET  = (167, 139, 250)
C_WHITE   = (248, 250, 252)
C_MUTED   = (148, 163, 184)
C_DIM     = (94, 112, 138)
C_BORDER  = (56, 189, 248, 95)

# ==============================================================================
# FONT CACHE
# ==============================================================================
_FONT_CACHE = {}


def F(name, size):
    key = (name, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    return _FONT_CACHE[key]


# ==============================================================================
# MATH & COLOR HELPERS
# ==============================================================================
def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else (hi if x > hi else x)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def smootherstep(e0, e1, x):
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def ironbow_rgb(val):
    """Maps scalar or ndarray [0..1] to authentic FLIR Ironbow RGB."""
    stops = np.array([0.00, 0.20, 0.42, 0.65, 0.85, 1.00], dtype=np.float32)
    cols = np.array([
        [ 12,  10,  46],
        [ 88,  16, 116],
        [188,  34,  96],
        [244, 108,  26],
        [252, 206,  42],
        [255, 255, 236],
    ], dtype=np.float32)
    v = np.clip(val, 0.0, 1.0)
    r = np.interp(v, stops, cols[:, 0])
    g = np.interp(v, stops, cols[:, 1])
    b = np.interp(v, stops, cols[:, 2])
    if np.ndim(v) == 0:
        return (int(r), int(g), int(b))
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


# ==============================================================================
# IMAGE & OPTICS HELPERS
# ==============================================================================
def load_plate(path, size=(W, H)):
    """Loads any hardware plate, center-crops cleanly to aspect ratio, full-bleed."""
    im = Image.open(path).convert("RGB")
    tw, th = size
    if im.size == (tw, th):
        return im
    iw, ih = im.size
    scale = max(tw / iw, th / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return im.crop((x0, y0, x0 + tw, y0 + th))


def zoom_pan(im, scale=1.0, dx=0.0, dy=0.0, target_size=None):
    """Smooth sub-pixel camera Ken Burns / Dolly zoom on real plates."""
    tw, th = target_size if target_size else im.size
    iw, ih = im.size
    if abs(scale - 1.0) < 1e-4 and abs(dx) < 0.5 and abs(dy) < 0.5 and (iw, ih) == (tw, th):
        return im.copy()
    cw = max(16.0, iw / scale)
    ch = max(16.0, ih / scale)
    cx = clamp(iw * 0.5 + dx, cw * 0.5, iw - cw * 0.5)
    cy = clamp(ih * 0.5 + dy, ch * 0.5, ih - ch * 0.5)
    box = (cx - cw * 0.5, cy - ch * 0.5, cx + cw * 0.5, cy + ch * 0.5)
    return im.transform((tw, th), Image.Transform.EXTENT, box, Image.Resampling.BICUBIC)


def add_glow_layer(base_rgb, draw_fn, blur_radius=12, alpha_scale=0.88):
    """Quarter-resolution additive bloom layer (fast, clean studio neon glow)."""
    ov = Image.new("RGBA", base_rgb.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(ov))
    qw, qh = max(1, base_rgb.size[0] // 4), max(1, base_rgb.size[1] // 4)
    small = ov.resize((qw, qh), Image.Resampling.BILINEAR)
    blur = small.filter(ImageFilter.GaussianBlur(max(1.0, blur_radius / 4.0))).resize(
        base_rgb.size, Image.Resampling.BILINEAR
    )
    ba = np.asarray(blur, dtype=np.float32)
    ba[..., 3] *= alpha_scale
    comp = Image.alpha_composite(base_rgb.convert("RGBA"), Image.fromarray(ba.astype(np.uint8), "RGBA"))
    comp = Image.alpha_composite(comp, ov)
    return comp.convert("RGB")


def render_cold_open_flash(base_rgb, t_local, flash_color=C_RED,
                           cx=540, cy=860, radius=380,
                           paradox_badge="0 DRC ERRORS -> 18% FIELD FAIL!"):
    """
    A1. Cold-Open (0:00-0:04): Instant physical failure pulse on Frame #0.
    Avoids static passive opening frames by triggering a controlled optical surge
    and bold paradox ribbon right as the reel begins.
    """
    if t_local > 4.2:
        return base_rgb
    arr = np.asarray(base_rgb, dtype=np.float32)
    # Rapid physical strike at 0.15s..1.4s + subtle afterglow
    surge = (
        math.exp(-((t_local - 0.35) / 0.28) ** 2) * 0.65
        + math.exp(-((t_local - 1.10) / 0.55) ** 2) * 0.35
    ) * (1.0 - smoothstep(2.6, 4.1, t_local))
    if surge > 0.01:
        yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
        dist = np.sqrt(((xx - cx) ** 2 + (yy - cy) ** 2)) / max(1.0, radius)
        fall = np.exp(-dist * dist * 1.45) * surge
        fall_full = np.asarray(
            Image.fromarray((np.clip(fall, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.Resampling.BILINEAR),
            dtype=np.float32,
        ) / 255.0
        col = np.array(flash_color, dtype=np.float32)[None, None, :]
        arr = np.clip(arr + col * fall_full[..., None] * 0.72, 0, 255)
    out = Image.fromarray(arr.astype(np.uint8), "RGB")

    # Sharp paradox alert pill (fades out cleanly by 3.9s)
    vis = smoothstep(0.08, 0.35, t_local) * (1.0 - smoothstep(3.15, 3.85, t_local))
    if vis > 0.02 and paradox_badge:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        f = F("JetBrainsMono-Bold.ttf", 22)
        tw = int(d.textlength(paradox_badge, font=f))
        pw = min(W - 88, tw + 56)
        px0 = (W - pw) // 2
        py0 = 338
        a_fill = int(218 * vis)
        a_txt = int(255 * vis)
        d.rounded_rectangle((px0, py0, px0 + pw, py0 + 50), radius=12,
                            fill=(36, 10, 18, a_fill),
                            outline=(flash_color[0], flash_color[1], flash_color[2], a_txt), width=2)
        # Blinking live LED dot
        dot_a = int(a_txt * (0.55 + 0.45 * math.sin(t_local * 14.0)))
        d.ellipse((px0 + 16, py0 + 19, px0 + 28, py0 + 31),
                  fill=(flash_color[0], flash_color[1], flash_color[2], dot_a))
        d.text((px0 + 38, py0 + 12), paradox_badge, font=f, fill=(255, 240, 242, a_txt))
        out = Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")
    return out


# ==============================================================================
# GLASSMORPHISM UI PRIMITIVES
# ==============================================================================
def draw_glass_card(img_rgb, box, radius=20, fill=C_PANEL,
                    outline=C_BORDER, outline_w=2, blur_px=8):
    """True frosted-glass hardware panel over real photography."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(img_rgb.size[0], x1), min(img_rgb.size[1], y1)
    if x1 <= x0 or y1 <= y0:
        return img_rgb
    out = img_rgb.copy()
    roi = out.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(blur_px)).convert("RGBA")
    tint = Image.new("RGBA", roi.size, fill)
    comp = Image.alpha_composite(roi, tint)
    mask = Image.new("L", roi.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), radius=radius, fill=255)
    out.paste(comp.convert("RGB"), (x0, y0), mask)
    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((x0, y0, x1, y1), radius=radius, outline=outline, width=outline_w)
    od.line([(x0 + radius, y0 + 2), (x1 - radius, y0 + 2)], fill=(255, 255, 255, 38), width=1)
    return Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")


def draw_pill(draw, x, y, text, font, bg=(11, 18, 30, 224),
              fg=C_WHITE, border=C_CYAN, pad_x=12, pad_y=6, radius=8):
    tw = int(draw.textlength(text, font=font))
    bbox = draw.textbbox((0, 0), text, font=font)
    th = bbox[3] - bbox[1]
    x0, y0 = int(x), int(y)
    x1, y1 = x0 + tw + pad_x * 2, y0 + th + pad_y * 2 + 2
    bcol = border if len(border) == 4 else (*border, 225)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=bg, outline=bcol, width=2)
    draw.text((x0 + pad_x, y0 + pad_y - bbox[1]), text, font=font, fill=fg)
    return (x0, y0, x1, y1)


def draw_arrow(draw, p0, p1, color, width=3, head_len=14, head_w=6):
    x0, y0 = p0
    x1, y1 = p1
    draw.line([(x0, y0), (x1, y1)], fill=color, width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    ca, sa = math.cos(ang), math.sin(ang)
    bx, by = x1 - head_len * ca, y1 - head_len * sa
    px, py = -sa * head_w, ca * head_w
    draw.polygon([(x1, y1), (bx + px, by + py), (bx - px, by - py)], fill=color)


def draw_cursor(draw, x, y, clicking=0.0, scale=1.08):
    """Crisp laboratory interactive pointer with cyan click ripple."""
    x, y = int(round(x)), int(round(y))
    if clicking > 0.02:
        r = int(12 + 26 * (1.0 - clicking))
        a = int(225 * clicking)
        draw.ellipse((x - r, y - r, x + r, y + r), outline=(56, 189, 248, a), width=3)
    pts = [(0, 0), (0, 26), (7, 20), (12, 30), (16, 28), (11, 18), (19, 18)]
    s = scale * (1.0 - 0.10 * clicking)
    sh = [(x + int(px * s) + 2, y + int(py * s) + 3) for px, py in pts]
    po = [(x + int(px * s), y + int(py * s)) for px, py in pts]
    draw.polygon(sh, fill=(0, 0, 0, 150))
    draw.polygon(po, fill=(255, 255, 255, 250), outline=(12, 18, 30, 255))


def draw_slider_row(draw, x0, y0, w, label, val_text, frac, color,
                    active=False, knob_r=11):
    f_lbl = F("JetBrainsMono-Bold.ttf", 18)
    draw.text((x0, y0), label, font=f_lbl, fill=C_WHITE if active else C_MUTED)
    vw = int(draw.textlength(val_text, font=f_lbl))
    draw.text((x0 + w - vw, y0), val_text, font=f_lbl, fill=color)
    ty = y0 + 30
    draw.rounded_rectangle((x0, ty - 5, x0 + w, ty + 5), radius=5,
                           fill=(26, 38, 58, 235), outline=(72, 92, 122, 160), width=1)
    fw = max(10, int(w * clamp(frac)))
    draw.rounded_rectangle((x0, ty - 5, x0 + fw, ty + 5), radius=5, fill=color)
    kx = x0 + int(w * clamp(frac))
    r = knob_r + (2 if active else 0)
    if active:
        draw.ellipse((kx - r - 6, ty - r - 6, kx + r + 6, ty + r + 6),
                     fill=(color[0], color[1], color[2], 78))
    draw.ellipse((kx - r, ty - r, kx + r, ty + r),
                 fill=C_WHITE, outline=color, width=3)
    return (kx, ty)


def draw_scorecard(img, box, title, badge_text, badge_col, rows):
    """
    3-metric engineering scorecard.
    rows = [(label, value_str, frac_0_1, bar_color), ...]
    """
    img = draw_glass_card(img, box, radius=18, fill=(10, 16, 28, 224),
                          outline=(badge_col[0], badge_col[1], badge_col[2], 145), outline_w=2)
    x0, y0, x1, y1 = box
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_hdr = F("JetBrainsMono-Bold.ttf", 17)
    f_row = F("JetBrainsMono-Bold.ttf", 18)
    d.text((x0 + 20, y0 + 14), title, font=f_hdr, fill=C_MUTED)
    bw = int(d.textlength(badge_text, font=f_hdr)) + 22
    d.rounded_rectangle((x1 - bw - 18, y0 + 10, x1 - 18, y0 + 38), radius=8,
                        fill=(badge_col[0], badge_col[1], badge_col[2], 42),
                        outline=(badge_col[0], badge_col[1], badge_col[2], 220), width=2)
    d.text((x1 - bw - 7, y0 + 14), badge_text, font=f_hdr, fill=badge_col)
    d.line([(x0 + 18, y0 + 46), (x1 - 18, y0 + 46)], fill=(65, 86, 118, 120), width=1)

    avail_h = (y1 - y0) - 58
    row_step = avail_h / max(1, len(rows))
    for i, (lbl, val, frac, col) in enumerate(rows):
        ry = int(y0 + 56 + i * row_step)
        d.text((x0 + 20, ry), lbl, font=f_row, fill=C_WHITE)
        vw = int(d.textlength(val, font=f_row))
        d.text((x1 - 20 - vw, ry), val, font=f_row, fill=col)
        by = ry + 26
        bw_full = (x1 - x0) - 40
        d.rounded_rectangle((x0 + 20, by, x0 + 20 + bw_full, by + 10), radius=5,
                            fill=(26, 38, 58, 225))
        fill_w = max(8, int(bw_full * clamp(frac)))
        d.rounded_rectangle((x0 + 20, by, x0 + 20 + fill_w, by + 10), radius=5, fill=col)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_optical_loupe(base_rgb, src_rgb, src_cx, src_cy, dst_cx, dst_cy,
                       radius=112, mag=2.2, ring_col=C_CYAN, label=""):
    """Crisp circular optical magnifying loupe with calibrated rim and callout line."""
    iw, ih = src_rgb.size
    half = radius / mag
    sx0 = clamp(src_cx - half, 0, iw - 2 * half)
    sy0 = clamp(src_cy - half, 0, ih - 2 * half)
    crop = src_rgb.crop((sx0, sy0, sx0 + 2 * half, sy0 + 2 * half)).resize(
        (radius * 2, radius * 2), Image.Resampling.LANCZOS
    )
    crop = ImageEnhance.Sharpness(crop).enhance(1.30)
    mask = Image.new("L", (radius * 2, radius * 2), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, radius * 2 - 1, radius * 2 - 1), fill=255)
    out = base_rgb.copy()
    out.paste(crop, (int(dst_cx - radius), int(dst_cy - radius)), mask)

    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.line([(int(src_cx), int(src_cy)), (int(dst_cx), int(dst_cy))],
           fill=(*ring_col, 195), width=2)
    d.ellipse((int(src_cx - 10), int(src_cy - 10), int(src_cx + 10), int(src_cy + 10)),
              outline=(*ring_col, 235), width=2)
    d.ellipse((int(dst_cx - radius - 4), int(dst_cy - radius - 4),
               int(dst_cx + radius + 4), int(dst_cy + radius + 4)),
              outline=(8, 12, 20, 235), width=7)
    d.ellipse((int(dst_cx - radius), int(dst_cy - radius),
               int(dst_cx + radius), int(dst_cy + radius)),
              outline=(*ring_col, 255), width=4)
    if label:
        f = F("JetBrainsMono-Bold.ttf", 17)
        tw = int(d.textlength(label, font=f))
        lx = int(dst_cx - tw // 2 - 10)
        ly = int(dst_cy + radius - 16)
        draw_pill(d, lx, ly, label, f, bg=(10, 16, 28, 240), fg=ring_col,
                  border=ring_col, pad_x=10, pad_y=4)
    return Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")


# ==============================================================================
# A2. ACT-1 REAL MEASUREMENT INSTRUMENT PROBES (5 MODES — ZERO REPETITION!)
# ==============================================================================
def draw_probe_tool(img_rgb, mode, px, py, reading_text="", accent=C_CYAN,
                    radius=96, aux_plate=None, t=0.0):
    """
    Renders a real laboratory inspection instrument moving over the hardware plate:
      - mode="flir"       : Thermal reticle + calibrated live spot temperature window
      - mode="hprobe"     : Copper near-field EMC H-loop probe + pulsing magnetic ring
      - mode="tdr"        : High-speed micro-coax TDR/VNA needle probe + Z0 echo pulse
      - mode="axi"        : 3D AXI X-Ray inspection lens (shows aux_plate or inverted X-ray)
      - mode="microscope" : Optical microscope objective barrel with calibrated um reticle
    """
    px, py = int(px), int(py)
    out = img_rgb.copy()

    # Optional circular live-view lens (AXI X-Ray / FLIR window / Microscope high-mag)
    if aux_plate is not None and mode in ("axi", "flir", "microscope"):
        mag = 1.65 if mode == "microscope" else 1.0
        out = draw_optical_loupe(
            out, aux_plate, px, py, px, py, radius=radius, mag=mag,
            ring_col=accent, label=""
        )

    ov = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pulse = 0.5 + 0.5 * math.sin(t * 7.5)

    if mode == "flir":
        # Thermal camera crosshair reticle
        d.ellipse((px - radius, py - radius, px + radius, py + radius),
                  outline=(*accent, 235), width=3)
        for ang in (0, 90, 180, 270):
            rad = math.radians(ang)
            r0, r1 = 18, radius + 14
            d.line([(px + math.cos(rad) * r0, py + math.sin(rad) * r0),
                    (px + math.cos(rad) * r1, py + math.sin(rad) * r1)],
                   fill=(*accent, 220), width=2)
        d.ellipse((px - 10, py - 10, px + 10, py + 10), outline=(255, 255, 255, 240), width=2)

    elif mode == "hprobe":
        # Semi-rigid copper coax wand + circular near-field H-loop
        d.line([(px + 34, py - 34), (px + 230, py - 230)], fill=(195, 118, 64, 245), width=12)
        d.line([(px + 34, py - 34), (px + 230, py - 230)], fill=(252, 204, 152, 210), width=3)
        d.ellipse((px - 44, py - 44, px + 44, py + 44), outline=(218, 134, 72, 255), width=8)
        d.ellipse((px - 44, py - 44, px + 44, py + 44), outline=(255, 225, 185, 200), width=2)
        rr = int(52 + 24 * pulse)
        d.ellipse((px - rr, py - rr, px + rr, py + rr),
                  outline=(*accent, int(190 * (1.0 - 0.5 * pulse))), width=3)

    elif mode == "tdr":
        # Precision microwave GSG needle probe + concentric impedance echo wave
        d.line([(px + 18, py - 16), (px + 240, py - 190)], fill=(45, 58, 78, 250), width=14)
        d.line([(px + 18, py - 16), (px + 240, py - 190)], fill=(165, 185, 215, 220), width=3)
        d.line([(px, py), (px + 26, py - 22)], fill=(251, 191, 36, 255), width=4)
        for k in range(2):
            ph = (t * 1.4 + k * 0.5) % 1.0
            rr = int(14 + ph * 88)
            d.ellipse((px - rr, py - rr, px + rr, py + rr),
                      outline=(*accent, int(210 * (1.0 - ph))), width=3)

    elif mode == "axi":
        # 3D X-Ray inspection frame with corner brackets
        r = radius
        d.ellipse((px - r, py - r, px + r, py + r), outline=(*accent, 235), width=3)
        d.line([(px - r + 14, py), (px + r - 14, py)], fill=(*accent, 110), width=1)
        d.line([(px, py - r + 14), (px, py + r - 14)], fill=(*accent, 110), width=1)
        # Scanning horizontal beam inside X-ray circle
        sy = int(py + math.sin(t * 3.8) * (r * 0.65))
        dx = int(math.sqrt(max(0, r * r - (sy - py) ** 2)))
        d.line([(px - dx + 4, sy), (px + dx - 4, sy)], fill=(*C_CYAN, 210), width=3)

    elif mode == "microscope":
        # Optical reticle with calibrated tick marks
        r = radius
        d.ellipse((px - r, py - r, px + r, py + r), outline=(*accent, 250), width=4)
        for k in range(-4, 5):
            tx = px + k * 16
            th = 10 if k % 2 == 0 else 5
            d.line([(tx, py - th), (tx, py + th)], fill=(255, 255, 255, 175), width=1)
        d.line([(px - 72, py), (px + 72, py)], fill=(255, 255, 255, 150), width=1)

    if reading_text:
        f = F("JetBrainsMono-Bold.ttf", 19)
        tw = int(d.textlength(reading_text, font=f))
        lx = clamp(px - tw // 2 - 12, 54, W - tw - 80)
        ly = clamp(py + radius + 14, 240, H - 290)
        draw_pill(d, lx, ly, reading_text, f, bg=(10, 16, 28, 238),
                  fg=accent, border=accent, pad_x=12, pad_y=6)

    return Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")


# ==============================================================================
# A3. ACT-2 REAL BENCH SPLIT LAB INSTRUMENTS (OSCILLOSCOPE, VNA, PAM4 EYE)
# ==============================================================================
def render_oscilloscope(img, box, t_ns, v_wave, v_min, v_max,
                        title="CH1 · TIME DOMAIN", badge_text="", badge_col=C_CYAN,
                        wave_col=C_CYAN, limit_val=None, limit_label="",
                        ref_val=None, ref_label="", footer_items=None):
    """Photo-realistic dark laboratory oscilloscope trace panel (Format B lower half)."""
    x0, y0, x1, y1 = box
    img = draw_glass_card(img, box, radius=18, fill=(7, 12, 22, 238),
                          outline=(badge_col[0], badge_col[1], badge_col[2], 140), outline_w=2)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_hdr = F("JetBrainsMono-Bold.ttf", 16)
    f_ax = F("JetBrainsMono-Medium.ttf", 14)

    d.text((x0 + 18, y0 + 10), title, font=f_hdr, fill=C_CYAN)
    if badge_text:
        bw = int(d.textlength(badge_text, font=f_hdr)) + 20
        d.rounded_rectangle((x1 - bw - 16, y0 + 7, x1 - 16, y0 + 32), radius=7,
                            fill=(*badge_col, 40), outline=(*badge_col, 225), width=2)
        d.text((x1 - bw - 6, y0 + 10), badge_text, font=f_hdr, fill=badge_col)

    gx0, gy0, gx1, gy1 = x0 + 62, y0 + 42, x1 - 20, y1 - 38
    gw, gh = gx1 - gx0, gy1 - gy0
    d.rectangle((gx0, gy0, gx1, gy1), fill=(5, 9, 16, 235), outline=(45, 65, 95, 165), width=1)
    for k in range(1, 10):
        xx = int(gx0 + gw * k / 10.0)
        d.line([(xx, gy0), (xx, gy1)], fill=(28, 42, 64, 130), width=1)
    for k in range(1, 6):
        yy = int(gy0 + gh * k / 6.0)
        d.line([(gx0, yy), (gx1, yy)], fill=(28, 42, 64, 130), width=1)

    def y_of(v):
        return int(gy1 - clamp((v - v_min) / max(1e-6, v_max - v_min), -0.05, 1.05) * gh)

    # Y-axis labels
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        v = v_min + (v_max - v_min) * frac
        yy = y_of(v)
        d.text((x0 + 8, yy - 8), f"{v:.0f}", font=f_ax, fill=C_DIM)

    if ref_val is not None:
        ry = y_of(ref_val)
        d.line([(gx0, ry), (gx1, ry)], fill=(*C_MUTED, 110), width=1)
        if ref_label:
            d.text((gx0 + 8, ry - 18), ref_label, font=f_ax, fill=C_MUTED)

    if limit_val is not None:
        ly = y_of(limit_val)
        for xx in range(gx0, gx1, 16):
            d.line([(xx, ly), (min(gx1, xx + 9), ly)], fill=(*C_RED, 200), width=2)
        if limit_label:
            d.text((gx0 + 8, max(gy0 + 4, ly - 18)), limit_label, font=f_ax, fill=C_RED)

    # Trace polygon
    n = len(v_wave)
    pts = []
    for i in range(n):
        px = gx0 + gw * (i / max(1, n - 1))
        py = y_of(float(v_wave[i]))
        pts.append((px, py))

    # Glow trace
    d.line(pts, fill=(*wave_col, 90), width=8)
    d.line(pts, fill=(*wave_col, 255), width=3)

    if footer_items:
        f_ft = F("JetBrainsMono-Bold.ttf", 15)
        fx = x0 + 18
        for txt, col in footer_items:
            d.text((fx, y1 - 28), txt, font=f_ft, fill=col)
            fx += int(d.textlength(txt, font=f_ft)) + 28

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def render_vna_spectrum(img, box, freqs_ghz, mag_db, db_min=-40.0, db_max=5.0,
                        title="VNA S21 / SPECTRUM", badge_text="", badge_col=C_CYAN,
                        trace_col=C_CYAN, limit_db=None, limit_label="",
                        marker_idx=None, marker_label="", x_unit="GHz"):
    """Photo-realistic VNA S21/S11 or CISPR 32 EMI spectrum analyzer panel."""
    x0, y0, x1, y1 = box
    img = draw_glass_card(img, box, radius=18, fill=(7, 12, 22, 238),
                          outline=(badge_col[0], badge_col[1], badge_col[2], 145), outline_w=2)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_hdr = F("JetBrainsMono-Bold.ttf", 16)
    f_ax = F("JetBrainsMono-Medium.ttf", 14)

    d.text((x0 + 18, y0 + 10), title, font=f_hdr, fill=C_CYAN)
    if badge_text:
        bw = int(d.textlength(badge_text, font=f_hdr)) + 20
        d.rounded_rectangle((x1 - bw - 16, y0 + 7, x1 - 16, y0 + 32), radius=7,
                            fill=(*badge_col, 42), outline=(*badge_col, 225), width=2)
        d.text((x1 - bw - 6, y0 + 10), badge_text, font=f_hdr, fill=badge_col)

    gx0, gy0, gx1, gy1 = x0 + 66, y0 + 42, x1 - 20, y1 - 36
    gw, gh = gx1 - gx0, gy1 - gy0
    d.rectangle((gx0, gy0, gx1, gy1), fill=(5, 9, 16, 235), outline=(45, 65, 95, 165), width=1)
    for k in range(1, 8):
        xx = int(gx0 + gw * k / 8.0)
        d.line([(xx, gy0), (xx, gy1)], fill=(28, 42, 64, 130), width=1)
    for k in range(1, 5):
        yy = int(gy0 + gh * k / 5.0)
        d.line([(gx0, yy), (gx1, yy)], fill=(28, 42, 64, 130), width=1)

    def y_of(db):
        return int(gy1 - clamp((db - db_min) / max(1e-6, db_max - db_min), 0.0, 1.0) * gh)

    for frac in (0.0, 0.5, 1.0):
        val = db_min + (db_max - db_min) * frac
        d.text((x0 + 8, y_of(val) - 8), f"{val:+.0f}", font=f_ax, fill=C_DIM)

    f0, f1 = float(freqs_ghz[0]), float(freqs_ghz[-1])
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        fv = f0 + (f1 - f0) * frac
        xx = int(gx0 + gw * frac)
        lbl = f"{fv:.0f} {x_unit}"
        tw = int(d.textlength(lbl, font=f_ax))
        d.text((clamp(xx - tw // 2, gx0, gx1 - tw), gy1 + 6), lbl, font=f_ax, fill=C_MUTED)

    if limit_db is not None:
        ly = y_of(limit_db)
        for xx in range(gx0, gx1, 14):
            d.line([(xx, ly), (min(gx1, xx + 8), ly)], fill=(*C_RED, 200), width=2)
        if limit_label:
            d.text((gx0 + 8, max(gy0 + 4, ly - 18)), limit_label, font=f_ax, fill=C_RED)

    pts = []
    n = len(mag_db)
    for i in range(n):
        px = gx0 + gw * (i / max(1, n - 1))
        py = y_of(float(mag_db[i]))
        pts.append((px, py))
    d.line(pts, fill=(*trace_col, 95), width=8)
    d.line(pts, fill=(*trace_col, 255), width=3)

    if marker_idx is not None and 0 <= marker_idx < n:
        mx, my = pts[marker_idx]
        d.ellipse((mx - 8, my - 8, mx + 8, my + 8), fill=badge_col, outline=C_WHITE, width=2)
        if marker_label:
            mw = int(d.textlength(marker_label, font=f_ax))
            tx = clamp(mx - mw // 2, gx0 + 6, gx1 - mw - 6)
            ty = my - 26 if my > gy0 + 36 else my + 14
            d.text((tx, ty), marker_label, font=f_ax, fill=badge_col)

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def render_pam4_eye(img, box, eye_open=0.85, pam4=False,
                    title="REAL-TIME EYE DIAGRAM", badge_text="", badge_col=C_GREEN,
                    seed=7):
    """Photo-realistic persistence eye diagram (NRZ or 4-level PAM4) for SI reels."""
    x0, y0, x1, y1 = box
    img = draw_glass_card(img, box, radius=18, fill=(7, 12, 22, 238),
                          outline=(badge_col[0], badge_col[1], badge_col[2], 145), outline_w=2)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_hdr = F("JetBrainsMono-Bold.ttf", 16)
    d.text((x0 + 18, y0 + 10), title, font=f_hdr, fill=C_CYAN)
    if badge_text:
        bw = int(d.textlength(badge_text, font=f_hdr)) + 20
        d.rounded_rectangle((x1 - bw - 16, y0 + 7, x1 - 16, y0 + 32), radius=7,
                            fill=(*badge_col, 42), outline=(*badge_col, 225), width=2)
        d.text((x1 - bw - 6, y0 + 10), badge_text, font=f_hdr, fill=badge_col)

    gx0, gy0, gx1, gy1 = x0 + 28, y0 + 42, x1 - 28, y1 - 24
    gw, gh = gx1 - gx0, gy1 - gy0
    d.rectangle((gx0, gy0, gx1, gy1), fill=(4, 8, 15, 240), outline=(45, 65, 95, 165), width=1)
    rng = np.random.default_rng(seed)
    levels = [-0.82, -0.27, 0.27, 0.82] if pam4 else [-0.72, 0.72]
    jitter = (1.0 - clamp(eye_open)) * 0.26
    isi_amp = (1.0 - clamp(eye_open)) * 0.42
    xs = np.linspace(0.0, 2.0, 90)
    col = C_GREEN if eye_open > 0.58 else (C_AMBER if eye_open > 0.30 else C_RED)
    n_traces = 34 if pam4 else 28
    for _ in range(n_traces):
        s0, s1, s2 = rng.choice(levels, size=3)
        ph = rng.normal(0.0, jitter * 0.45)
        ring_f = rng.uniform(2.5, 4.5)
        ys = []
        for u in xs:
            uu = u + ph
            if uu < 1.0:
                t = smoothstep(0.18, 0.82, uu)
                v = lerp(s0, s1, t)
            else:
                t = smoothstep(1.18, 1.82, uu)
                v = lerp(s1, s2, t)
            v += isi_amp * math.sin(uu * math.pi * ring_f + rng.uniform(0, 0.4)) * 0.35
            v += rng.normal(0.0, isi_amp * 0.14)
            px = gx0 + (u / 2.0) * gw
            py = gy0 + gh * (0.5 - clamp(v, -1.0, 1.0) * 0.46)
            ys.append((px, py))
        d.line(ys, fill=(*col, 72), width=2)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ==============================================================================
# A3/A4. SCIENTIFIC MICROSCOPY, FLIR COLORBAR & FORENSIC TURRET OVERLAYS
# ==============================================================================
def render_flir_colorbar(img, x, y0, y1, t_min_c, t_max_c, width=22):
    """Calibrated vertical FLIR Ironbow temperature scale bar."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    h = max(20, int(y1 - y0))
    for i in range(h):
        frac = 1.0 - i / max(1, h - 1)
        r, g, b = ironbow_rgb(frac)
        d.line([(x, y0 + i), (x + width, y0 + i)], fill=(r, g, b, 245), width=1)
    d.rectangle((x - 1, y0 - 1, x + width + 1, y1 + 1), outline=(240, 246, 255, 220), width=2)
    f = F("JetBrainsMono-Bold.ttf", 16)
    draw_pill(d, x - 34, y0 - 30, f"{t_max_c:.0f} C", f, bg=(12, 16, 26, 230),
              fg=C_GOLD, border=C_RED, pad_x=8, pad_y=3)
    draw_pill(d, x - 34, y1 + 8, f"{t_min_c:.0f} C", f, bg=(12, 16, 26, 230),
              fg=C_CYAN, border=C_BLUE, pad_x=8, pad_y=3)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def render_microscope_scalebar(img, x0, y0, px_len=140, label="100 um", mag_label="500x SEM"):
    """Authentic optical / SEM calibrated scale bar."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = F("JetBrainsMono-Bold.ttf", 16)
    d.rounded_rectangle((x0 - 12, y0 - 34, x0 + px_len + 12, y0 + 18), radius=8,
                        fill=(8, 12, 20, 215), outline=(148, 163, 184, 150), width=1)
    d.line([(x0, y0), (x0 + px_len, y0)], fill=C_WHITE, width=4)
    d.line([(x0, y0 - 6), (x0, y0 + 6)], fill=C_WHITE, width=3)
    d.line([(x0 + px_len, y0 - 6), (x0 + px_len, y0 + 6)], fill=C_WHITE, width=3)
    d.text((x0, y0 - 26), f"{mag_label}  ·  {label}", font=f, fill=C_WHITE)
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def draw_forensic_objective_bar(img, box, active_idx, tabs, header_text="FAILURE ANALYSIS TURRET (50x -> 200x -> 500x)"):
    """Act-3 Microscope / Lab Forensic turret bar switching evidence views."""
    img = draw_glass_card(img, box, radius=18, fill=(10, 16, 28, 224),
                          outline=(244, 63, 94, 140), outline_w=2)
    x0, y0, x1, y1 = box
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_h = F("JetBrainsMono-Bold.ttf", 16)
    f_t = F("JetBrainsMono-Bold.ttf", 17)
    d.text((x0 + 18, y0 + 12), header_text, font=f_h, fill=C_MUTED)
    n = max(1, len(tabs))
    gap = 12
    tw = (x1 - x0 - 36 - gap * (n - 1)) // n
    centers = []
    for i, label in enumerate(tabs):
        tx0 = x0 + 18 + i * (tw + gap)
        ty0 = y0 + 44
        tx1, ty1 = tx0 + tw, y1 - 14
        act = (i == active_idx)
        bg = (244, 63, 94, 228) if act else (20, 30, 48, 220)
        bd = (255, 220, 225, 240) if act else (68, 88, 118, 150)
        fg = C_WHITE if act else C_MUTED
        d.rounded_rectangle((tx0, ty0, tx1, ty1), radius=11, fill=bg, outline=bd, width=2)
        lw = int(d.textlength(label, font=f_t))
        d.text((tx0 + (tw - lw) // 2, ty0 + (ty1 - ty0 - 20) // 2), label, font=f_t, fill=fg)
        centers.append(((tx0 + tx1) // 2, (ty0 + ty1) // 2))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), centers


# ==============================================================================
# A5. ACT-4 PIXEL-LOCKED HARDWARE SPLIT-CALIPER (< SLIDE >)
# ==============================================================================
def render_split_caliper(before_rgb, after_rgb, split_x, y_top=250, y_bot=1680,
                         before_badge="BEFORE: FAIL", after_badge="AFTER: PASS",
                         cursor_y=None, clicking=0.0):
    """Reusable pixel-locked BEFORE/AFTER hardware Split-Caliper wipe."""
    sx = int(clamp(split_x, 0, W))
    out = after_rgb.copy()
    if sx > 0:
        out.paste(before_rgb.crop((0, 0, sx, H)), (0, 0))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.line([(sx, y_top), (sx, y_bot)], fill=(*C_CYAN, 255), width=4)
    d.line([(sx - 2, y_top), (sx - 2, y_bot)], fill=(*C_CYAN, 70), width=10)

    cy = int(cursor_y if cursor_y is not None else (y_top + y_bot) * 0.5)
    f_b = F("JetBrainsMono-Bold.ttf", 17)
    draw_pill(d, clamp(sx - 56, 20, W - 130), cy - 18, "< SLIDE >", f_b,
              bg=(14, 165, 233, 240), fg=C_WHITE, border=C_WHITE, pad_x=10, pad_y=6)
    if sx > 230 and before_badge:
        draw_pill(d, 58, y_top + 14, before_badge, f_b,
                  bg=(48, 12, 22, 230), fg=C_RED, border=C_RED, pad_x=10, pad_y=5)
    if sx < W - 260 and after_badge:
        bw = int(d.textlength(after_badge, font=f_b)) + 24
        draw_pill(d, W - bw - 58, y_top + 14, after_badge, f_b,
                  bg=(8, 40, 30, 230), fg=C_GREEN, border=C_GREEN, pad_x=10, pad_y=5)
    if cursor_y is not None:
        draw_cursor(d, sx + 14, cy + 16, clicking=clicking)
    return Image.alpha_composite(out.convert("RGBA"), ov).convert("RGB")


# ==============================================================================
# A6. ACT-5 BOOKMARK ENGINEERING CHEATSHEET TABLE (SAVE / SCREENSHOT TRIGGER)
# ==============================================================================
def render_cheatsheet_table(img, box, title, rows, toolkit_module="", t_local=0.0, preset_label=""):
    """
    A6. Bookmark Trigger: Compact high-value engineering limit table that engineers
    pause and screenshot for their team Slack/Wiki.
    rows = [(param, safe_limit, danger_zone, rule_note), ...]
    preset_label = Exact Reel Preset code shown in PCB Engineering Toolkit 3D v10.0
                   (e.g., "Reel #07 - 24V Buck 48V Hot Loop  |  ?reel=07")
    """
    img = draw_glass_card(img, box, radius=22, fill=(9, 15, 27, 232),
                          outline=(251, 191, 36, 170), outline_w=2)
    x0, y0, x1, y1 = box
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    f_hdr = F("JetBrainsMono-Bold.ttf", 20)
    f_col = F("JetBrainsMono-Bold.ttf", 15)
    f_p   = F("Inter-Bold.ttf", 20)
    f_s   = F("JetBrainsMono-Bold.ttf", 19)
    f_n   = F("Inter-Medium.ttf", 16)

    # Header + SAVE badge
    d.text((x0 + 24, y0 + 20), title, font=f_hdr, fill=C_GOLD)
    save_txt = "SAVE / SCREENSHOT"
    sw = int(d.textlength(save_txt, font=f_col)) + 20
    d.rounded_rectangle((x1 - sw - 20, y0 + 16, x1 - 20, y0 + 44), radius=8,
                        fill=(251, 191, 36, 36), outline=(251, 191, 36, 220), width=2)
    d.text((x1 - sw - 10, y0 + 21), save_txt, font=f_col, fill=C_GOLD)

    # Table column header bar
    hy = y0 + 62
    d.rectangle((x0 + 18, hy, x1 - 18, hy + 30), fill=(22, 34, 54, 215))
    c1, c2, c3 = x0 + 28, x0 + 365, x0 + 650
    d.text((c1, hy + 6), "PARAMETER / RULE", font=f_col, fill=C_MUTED)
    d.text((c2, hy + 6), "SAFE TARGET", font=f_col, fill=C_GREEN)
    d.text((c3, hy + 6), "DANGER ZONE", font=f_col, fill=C_RED)

    footer_h = 84 if preset_label else (54 if toolkit_module else 20)
    avail_h = (y1 - footer_h) - (hy + 38)
    step = avail_h / max(1, len(rows))
    for i, (param, safe_v, danger_v, note) in enumerate(rows):
        vis = smoothstep(0.25 + i * 0.85, 0.85 + i * 0.85, t_local)
        if vis <= 0.02:
            continue
        ry = int(hy + 40 + i * step)
        a = int(255 * vis)
        if i % 2 == 1:
            d.rectangle((x0 + 18, ry - 6, x1 - 18, ry + int(step) - 10),
                        fill=(16, 25, 42, int(130 * vis)))
        d.text((c1, ry), param, font=f_p, fill=(*C_WHITE, a))
        d.text((c2, ry + 2), safe_v, font=f_s, fill=(*C_GREEN, a))
        d.text((c3, ry + 2), danger_v, font=f_s, fill=(*C_RED, a))
        if note:
            d.text((c1, ry + 28), note, font=f_n, fill=(*C_MUTED, a))

    # Toolkit Product-Loop footer bar (Module + 1-Click Reel Preset callout)
    if toolkit_module or preset_label:
        fy = y1 - footer_h + 4
        d.line([(x0 + 18, fy), (x1 - 18, fy)], fill=(65, 86, 118, 130), width=1)
        f_tk = F("JetBrainsMono-Bold.ttf", 16)
        if toolkit_module:
            tk_txt = f"PCB Engineering Toolkit 3D v10.0  |  Module: {toolkit_module}"
            d.text((x0 + 24, fy + 10), tk_txt, font=f_tk, fill=C_CYAN)
        if preset_label:
            py = fy + (38 if toolkit_module else 14)
            badge_txt = "LOAD PRESET"
            bw = int(d.textlength(badge_txt, font=f_col)) + 16
            d.rounded_rectangle((x0 + 24, py, x0 + 24 + bw, py + 28), radius=6,
                                fill=(251, 191, 36, 42), outline=(251, 191, 36, 225), width=2)
            d.text((x0 + 32, py + 5), badge_txt, font=f_col, fill=C_GOLD)
            d.text((x0 + 36 + bw, py + 4), preset_label, font=f_tk, fill=C_WHITE)

    # Periodic studio glass sheen sweep across the cheatsheet card
    sweep_u = (t_local * 0.22) % 1.0
    if sweep_u < 0.35:
        sx = int(lerp(x0 - 120, x1 + 120, sweep_u / 0.35))
        d.polygon([(sx, y0), (sx + 80, y0), (sx - 40, y1), (sx - 120, y1)],
                  fill=(255, 255, 255, 16))

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


# ==============================================================================
# OPTICAL FOCUS-RACK TRANSITIONS (ZERO HARD CUTS)
# ==============================================================================
def blend_transition_optical(img_a, img_b, u, style="dolly_dive"):
    """Quintic optical focus-rack cinema transition between two scenes."""
    u = clamp(u)
    p = smootherstep(0.0, 1.0, u)
    bell = math.sin(u * math.pi)

    if style == "dolly_dive":
        ia = zoom_pan(img_a, 1.0 + 0.08 * p, dy=-22 * p)
        ib = zoom_pan(img_b, 1.08 - 0.08 * p, dy=22 * (1.0 - p))
    elif style == "pull_glide":
        ia = zoom_pan(img_a, 1.04 - 0.04 * p, dx=-34 * p)
        ib = zoom_pan(img_b, 1.0 + 0.04 * (1.0 - p), dx=34 * (1.0 - p))
    elif style == "tilt_bloom":
        ia = zoom_pan(img_a, 1.0 + 0.05 * p, dy=30 * p)
        ib = zoom_pan(img_b, 1.05 - 0.05 * p, dy=-30 * (1.0 - p))
    else:  # focus_zoom
        ia = zoom_pan(img_a, 1.0 + 0.06 * p)
        ib = zoom_pan(img_b, 1.06 - 0.06 * p)

    if bell > 0.08:
        rad = 3.2 * bell
        ia = ia.filter(ImageFilter.GaussianBlur(rad))
        ib = ib.filter(ImageFilter.GaussianBlur(rad))

    comp = Image.blend(ia, ib, p)
    if bell > 0.05:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        yc = int(lerp(H * 0.25, H * 0.75, p))
        a = int(34 * bell)
        d.rectangle((0, yc - 95, W, yc + 95), fill=(56, 189, 248, a))
        d.rectangle((0, yc - 18, W, yc + 18), fill=(255, 255, 255, int(a * 0.9)))
        comp = Image.alpha_composite(comp.convert("RGBA"), ov).convert("RGB")
    return comp


# ==============================================================================
# GLOBAL CHROME & GOLDEN ANAMORPHIC SONAR OUTRO
# ==============================================================================
def composite_chrome(img, t, total_dur, reel_label, shot_meta, captions, shots,
                     tr_dip=0.0):
    """Top telemetry header, segmented act progress bar, and crisp pill subtitles."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Top dark vignette gradient for crisp title contrast
    grad = np.zeros((220, W, 4), dtype=np.uint8)
    alpha_col = (np.linspace(235, 0, 220) ** 1.0).astype(np.uint8)
    grad[:, :, 0] = 6
    grad[:, :, 1] = 10
    grad[:, :, 2] = 18
    grad[:, :, 3] = alpha_col[:, None]
    ov.paste(Image.fromarray(grad, "RGBA"), (0, 0))

    # Bottom gradient for captions
    grad_b = np.zeros((250, W, 4), dtype=np.uint8)
    grad_b[:, :, 0] = 6
    grad_b[:, :, 1] = 10
    grad_b[:, :, 2] = 18
    grad_b[:, :, 3] = np.linspace(0, 232, 250).astype(np.uint8)[:, None]
    ov.paste(Image.fromarray(grad_b, "RGBA"), (0, H - 250))

    # Dip alpha slightly during optical transitions so header swaps smoothly
    vis = clamp(1.0 - 0.85 * tr_dip)
    a_txt = int(255 * vis)

    f_kicker = F("JetBrainsMono-Bold.ttf", 18)
    f_title = F("Inter-Bold.ttf", 38)
    f_act = F("JetBrainsMono-Bold.ttf", 17)

    d.text((48, 38), reel_label, font=f_kicker, fill=(*C_CYAN, a_txt))
    act_tag = shot_meta.get("act_tag", "")
    act_col = shot_meta.get("act_col", C_CYAN)
    if act_tag:
        aw = int(d.textlength(act_tag, font=f_act)) + 26
        d.rounded_rectangle((W - 48 - aw, 32, W - 48, 66), radius=10,
                            fill=(*act_col, int(44 * vis)),
                            outline=(*act_col, a_txt), width=2)
        d.text((W - 48 - aw + 13, 39), act_tag, font=f_act, fill=(*act_col, a_txt))

    title = shot_meta.get("title", "")
    if title:
        d.text((48, 72), title, font=f_title, fill=(*C_WHITE, a_txt))

    # Segmented Cinema Progress Bar with Act ticks
    bx0, bx1, by = 48, W - 48, 134
    bw = bx1 - bx0
    d.rounded_rectangle((bx0, by, bx1, by + 6), radius=3, fill=(32, 46, 70, 210))
    frac = clamp(t / max(0.001, total_dur))
    d.rounded_rectangle((bx0, by, bx0 + max(8, int(bw * frac)), by + 6),
                        radius=3, fill=(*act_col, 240))
    for s in shots[1:]:
        tx = bx0 + int(bw * clamp(s["t0"] / max(0.001, total_dur)))
        d.line([(tx, by - 2), (tx, by + 8)], fill=(8, 12, 20, 240), width=2)

    # Bottom pill caption (auto-faded at entry/exit)
    cap_txt = None
    cap_alpha = 0.0
    for c0, c1, txt in captions:
        if c0 <= t <= c1:
            cap_txt = txt
            cap_alpha = smoothstep(c0, c0 + 0.16, t) * (1.0 - smoothstep(c1 - 0.16, c1, t))
            break
    if cap_txt and cap_alpha > 0.03:
        f_cap = F("Inter-Bold.ttf", 27)
        tw = int(d.textlength(cap_txt, font=f_cap))
        pw = min(W - 72, tw + 56)
        px0 = (W - pw) // 2
        py0 = H - 152
        d.rounded_rectangle((px0, py0, px0 + pw, py0 + 68), radius=18,
                            fill=(9, 15, 27, int(226 * cap_alpha)),
                            outline=(*C_CYAN, int(135 * cap_alpha)), width=2)
        d.text((px0 + (pw - tw) // 2, py0 + 18), cap_txt, font=f_cap,
               fill=(*C_WHITE, int(255 * cap_alpha)))

    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def render_outro_sonar(t_local, dur=5.5, lab_subtitle="HARDWARE ENGINEERING PHYSICS"):
    """Signature SMTInsider Golden Anamorphic Sonar Outro."""
    u = clamp(t_local / max(0.01, dur))
    base = Image.new("RGB", (W, H), (5, 7, 13))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx, cy = W // 2, H // 2 - 20

    # Expanding golden sonar rings
    for k in range(5):
        ph = (t_local * 0.42 + k * 0.22) % 1.0
        r = int(80 + ph * 460)
        a = int(165 * (1.0 - ph) * smoothstep(0.0, 0.35, t_local))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*C_GOLD, a), width=3)

    # Anamorphic horizontal golden flare line
    fl_w = int(W * 0.46 * smoothstep(0.0, 0.9, t_local))
    d.line([(cx - fl_w, cy), (cx + fl_w, cy)], fill=(*C_GOLD, 160), width=4)
    d.line([(cx - fl_w // 2, cy), (cx + fl_w // 2, cy)], fill=(255, 245, 200, 220), width=2)

    # Center typography
    fade_in = smoothstep(0.15, 0.85, t_local)
    fade_out = 1.0 - smoothstep(dur - 0.85, dur, t_local)
    vis = clamp(fade_in * fade_out)
    a = int(255 * vis)
    f_brand = F("Inter-Bold.ttf", 72)
    f_sub = F("JetBrainsMono-Bold.ttf", 22)
    f_lab = F("JetBrainsMono-Medium.ttf", 18)

    bw = int(d.textlength("SMTINSIDER", font=f_brand))
    d.text((cx - bw // 2, cy - 42), "SMTINSIDER", font=f_brand, fill=(255, 248, 226, a))
    sw = int(d.textlength("HARDWARE ENGINEERING PHYSICS", font=f_sub))
    d.text((cx - sw // 2, cy + 44), "HARDWARE ENGINEERING PHYSICS", font=f_sub,
           fill=(*C_GOLD, int(a * 0.92)))
    lw = int(d.textlength(lab_subtitle, font=f_lab))
    d.text((cx - lw // 2, cy + 80), lab_subtitle, font=f_lab,
           fill=(*C_MUTED, int(a * 0.86)))

    comp = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
    if fade_out < 0.99:
        comp = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), comp, fade_out)
    return comp


# ==============================================================================
# B. CINEMA AUDIO ENGINE + THEMATIC PHYSICAL FOLEY (NaN-FREE 48 kHz)
# ==============================================================================
def _read_wav_mono(path, target_sr=SR):
    """Reads any WAV, converts cleanly to float32 mono at target_sr via ffmpeg if needed."""
    tmp = path + ".48k.tmp.wav"
    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", path,
        "-ar", str(target_sr), "-ac", "1", "-c:a", "pcm_s16le", tmp,
    ], check=True)
    try:
        with wave.open(tmp, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return arr


def _synth_foley(kind, sr=SR, amp=0.22):
    """Synthesizes clean physical laboratory Foley effects (zero NaN)."""
    rng = np.random.default_rng(abs(hash(kind)) % 100000 + 13)
    if kind == "whoosh":
        dur = 0.65
        t = np.linspace(0.0, dur, int(sr * dur), dtype=np.float32)
        u = t / dur
        env = np.maximum(0.0, np.sin(u * np.pi)) ** 1.8 * amp
        noise = rng.normal(0.0, 1.0, len(t)).astype(np.float32)
        # Simple low-pass running average sweep
        k = np.ones(18, dtype=np.float32) / 18.0
        lp = np.convolve(noise, k, mode="same")
        tone = np.sin(2.0 * np.pi * (95.0 + 180.0 * u) * t) * 0.35
        return (lp * 0.75 + tone) * env

    if kind == "ui_click":
        dur = 0.065
        t = np.linspace(0.0, dur, int(sr * dur), dtype=np.float32)
        env = np.exp(-t * 68.0) * amp
        return (np.sin(2 * np.pi * 1950 * t) * 0.6 + np.sin(2 * np.pi * 3650 * t) * 0.4) * env

    if kind == "microscope_turret":
        # Crisp mechanical dual-detent metallic turret click
        dur = 0.16
        t = np.linspace(0.0, dur, int(sr * dur), dtype=np.float32)
        e1 = np.exp(-t * 95.0)
        e2 = np.where(t > 0.055, np.exp(-(t - 0.055) * 85.0), 0.0)
        sig = (
            (np.sin(2 * np.pi * 920 * t) + 0.5 * np.sin(2 * np.pi * 2480 * t)) * e1 * 0.55
            + (np.sin(2 * np.pi * 1480 * t) + 0.6 * np.sin(2 * np.pi * 4100 * t)) * e2 * 0.90
        )
        return sig.astype(np.float32) * amp

    if kind == "hv_corona":
        # High-voltage corona crackle & arc snap
        dur = 0.55
        t = np.linspace(0.0, dur, int(sr * dur), dtype=np.float32)
        u = t / dur
        env = np.maximum(0.0, np.sin(u * np.pi)) ** 1.2 * amp
        crackle = (rng.uniform(0, 1, len(t)) > 0.992).astype(np.float32) * rng.normal(0, 1.8, len(t))
        buzz = np.sin(2 * np.pi * 120 * t) * 0.18 + np.sin(2 * np.pi * 360 * t) * 0.10
        hiss = rng.normal(0, 0.28, len(t))
        return (crackle + buzz + hiss).astype(np.float32) * env

    if kind == "magnetic_whine":
        # High-frequency ferrite core switching harmonic hum
        dur = 0.70
        t = np.linspace(0.0, dur, int(sr * dur), dtype=np.float32)
        u = t / dur
        env = np.maximum(0.0, np.sin(u * np.pi)) ** 1.6 * amp * 0.75
        sig = (
            np.sin(2 * np.pi * (1850 + 420 * u) * t) * 0.55
            + np.sin(2 * np.pi * (3700 + 840 * u) * t) * 0.30
            + np.sin(2 * np.pi * 140 * t) * 0.45
        )
        return sig.astype(np.float32) * env

    if kind == "i2t_pop":
        # Sub-bass fusing vaporize thump + short metallic arc spark
        dur = 0.38
        t = np.linspace(0.0, dur, int(sr * dur), dtype=np.float32)
        sub = np.sin(2 * np.pi * (130 * np.exp(-t * 9.0) + 42) * t) * np.exp(-t * 11.0)
        spark = rng.normal(0, 0.65, len(t)) * np.exp(-t * 36.0)
        return (sub * 0.95 + spark * 0.55).astype(np.float32) * amp

    if kind == "vna_ping":
        # Clean laboratory VNA / TDR frequency sweep ping
        dur = 0.28
        t = np.linspace(0.0, dur, int(sr * dur), dtype=np.float32)
        u = t / dur
        f_inst = 620.0 + 1880.0 * (u ** 1.5)
        phase = 2.0 * np.pi * np.cumsum(f_inst) / sr
        env = np.maximum(0.0, np.sin(u * np.pi)) ** 1.4 * amp
        return (np.sin(phase) * 0.75 + np.sin(phase * 2.0) * 0.22).astype(np.float32) * env

    return np.zeros(int(sr * 0.1), dtype=np.float32)


def build_audio_master(total_dur, vo_tracks, foley_events, out_raw_wav, out_norm_wav,
                       outro_t0=None, pad_root_hz=65.41):
    """
    Mixes voiceover stems + warm dark-ambient sidechain-ducked synth pad +
    thematic Foley SFX + signature Golden Sonar major-9th outro chord.
    NaN-safe, zero-click, broadcast loudnorm (-14.0 LUFS, TP <= -1.8 dBFS).
    """
    n_tot = int(round(total_dur * SR))
    vo_buf = np.zeros(n_tot, dtype=np.float32)
    for t_start, wav_path in vo_tracks:
        if not os.path.exists(wav_path):
            raise FileNotFoundError(f"Missing voiceover stem: {wav_path}")
        mono = _read_wav_mono(wav_path, SR)
        idx = int(round(t_start * SR))
        end = min(n_tot, idx + len(mono))
        if end > idx:
            vo_buf[idx:end] += mono[:end - idx]

    # Smooth sidechain speech envelope for musical ducking
    env_abs = np.abs(vo_buf)
    k_win = int(SR * 0.18)
    env_smooth = np.convolve(env_abs, np.ones(k_win, dtype=np.float32) / k_win, mode="same")
    duck = np.clip(1.0 - env_smooth * 5.8, 0.24, 1.0)

    # Dark atmospheric hardware R&D synth bed (root + 5th + warm 9th, zero harshness)
    t_arr = np.arange(n_tot, dtype=np.float32) / SR
    lfo = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.11 * t_arr)
    bed_l = (
        np.sin(2 * np.pi * pad_root_hz * t_arr) * 0.42
        + np.sin(2 * np.pi * (pad_root_hz * 1.498) * t_arr + 0.3) * 0.28
        + np.sin(2 * np.pi * (pad_root_hz * 2.245) * t_arr + 0.8) * 0.16
    ) * 0.055 * lfo * duck
    bed_r = (
        np.sin(2 * np.pi * pad_root_hz * t_arr + 0.15) * 0.42
        + np.sin(2 * np.pi * (pad_root_hz * 1.502) * t_arr + 0.7) * 0.28
        + np.sin(2 * np.pi * (pad_root_hz * 2.250) * t_arr + 1.2) * 0.16
    ) * 0.055 * lfo * duck

    # Add thematic physical Foley events: [(t_sec, kind, amp), ...]
    sfx_l = np.zeros(n_tot, dtype=np.float32)
    sfx_r = np.zeros(n_tot, dtype=np.float32)
    for ev in foley_events:
        t_ev, kind = ev[0], ev[1]
        amp = ev[2] if len(ev) > 2 else 0.20
        pan = ev[3] if len(ev) > 3 else 0.0  # -1..+1
        clip = _synth_foley(kind, SR, amp)
        idx = int(round(t_ev * SR))
        if 0 <= idx < n_tot:
            end = min(n_tot, idx + len(clip))
            gl = math.sqrt(0.5 * (1.0 - clamp(pan, -1.0, 1.0)))
            gr = math.sqrt(0.5 * (1.0 + clamp(pan, -1.0, 1.0)))
            sfx_l[idx:end] += clip[:end - idx] * gl
            sfx_r[idx:end] += clip[:end - idx] * gr

    # Signature Golden Anamorphic Sonar Outro crystalline major-9th chord
    if outro_t0 is not None and outro_t0 < total_dur:
        o_idx = int(round(outro_t0 * SR))
        o_len = n_tot - o_idx
        ot = np.arange(o_len, dtype=np.float32) / SR
        o_env = np.minimum(1.0, ot / 0.35) * np.exp(-ot * 0.62) * 0.14
        chord_freqs = [130.81, 196.00, 246.94, 293.66, 329.63]
        ch_l = np.zeros(o_len, dtype=np.float32)
        ch_r = np.zeros(o_len, dtype=np.float32)
        for i, cf in enumerate(chord_freqs):
            ch_l += np.sin(2 * np.pi * cf * ot + i * 0.3) * (0.32 if i < 2 else 0.18)
            ch_r += np.sin(2 * np.pi * (cf * 1.002) * ot + i * 0.7) * (0.32 if i < 2 else 0.18)
        sfx_l[o_idx:] += ch_l * o_env
        sfx_r[o_idx:] += ch_r * o_env

    mix_l = np.nan_to_num(vo_buf * 0.94 + bed_l + sfx_l, nan=0.0, posinf=0.0, neginf=0.0)
    mix_r = np.nan_to_num(vo_buf * 0.94 + bed_r + sfx_r, nan=0.0, posinf=0.0, neginf=0.0)

    # Fade last 0.25s cleanly to zero
    tail = min(n_tot, int(SR * 0.25))
    fade = np.linspace(1.0, 0.0, tail, dtype=np.float32)
    mix_l[-tail:] *= fade
    mix_r[-tail:] *= fade

    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    if peak > 0.92:
        mix_l *= 0.92 / peak
        mix_r *= 0.92 / peak

    stereo = np.stack([mix_l, mix_r], axis=1)
    assert np.isfinite(stereo).all(), "Audio master contains non-finite values!"

    os.makedirs(os.path.dirname(out_raw_wav), exist_ok=True)
    with wave.open(out_raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16).tobytes())

    # Broadcast loudness master (-14.0 LUFS, True Peak <= -1.8 dBFS)
    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", out_raw_wav,
        "-af", "loudnorm=I=-14.0:TP=-1.8:LRA=4.0,alimiter=limit=0.79:attack=0.5:release=50:level=disabled",
        "-ar", str(SR), "-ac", "2", out_norm_wav,
    ], check=True)
    return out_norm_wav


# ==============================================================================
# UNIFIED STUDIO PIPELINE RUNNER (PREVIEW + RENDER + QA + SHORTS + THUMB + SRT)
# ==============================================================================
_WORKER_FN = None


def _pool_init(fn):
    global _WORKER_FN
    _WORKER_FN = fn


def _pool_render_frame(f_idx):
    return _WORKER_FN(f_idx).tobytes()


def render_preview_sheets(render_frame_fn, preview_times, out_prefix):
    """Renders 12-16 key frames (including optical mid-transitions) into 2 contact sheets."""
    thumbs = []
    for ts in preview_times:
        f_idx = int(round(ts * FPS))
        im = render_frame_fn(f_idx).resize((540, 960), Image.Resampling.LANCZOS)
        thumbs.append(im)
    paths = []
    for sheet_i in range(0, len(thumbs), 8):
        chunk = thumbs[sheet_i:sheet_i + 8]
        cols = 4
        rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * 550 - 10, rows * 970 - 10), (10, 14, 22))
        for j, im in enumerate(chunk):
            r, c = divmod(j, cols)
            sheet.paste(im, (c * 550, r * 970))
        out_p = f"{out_prefix}_{sheet_i // 8 + 1}.jpg"
        sheet.save(out_p, quality=92)
        paths.append(out_p)
    return paths


def render_master_mp4(render_frame_fn, total_dur, norm_wav, out_mp4, workers=None):
    """High-speed multiprocessing renderer piped directly to H.264 High CRF 16 + AAC 192k."""
    n_frames = int(round(total_dur * FPS))
    workers = workers or max(2, os.cpu_count() or 2)
    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", norm_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-aac_coder", "twoloop",
        "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        "-shortest", out_mp4,
    ]
    print(f"[RENDER] Starting {n_frames} frames ({total_dur:.2f}s) with {workers} worker(s)...", flush=True)
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        with Pool(processes=workers, initializer=_pool_init, initargs=(render_frame_fn,)) as pool:
            for done, raw in enumerate(pool.imap(_pool_render_frame, range(n_frames), chunksize=8), 1):
                proc.stdin.write(raw)
                if done == 1 or done % 600 == 0 or done == n_frames:
                    el = max(0.01, time.time() - t0)
                    fps_cur = done / el
                    eta = (n_frames - done) / max(0.01, fps_cur)
                    print(f"[RENDER] {done:5d}/{n_frames} ({100*done/n_frames:5.1f}%) · {fps_cur:5.1f} fps · ETA {eta:5.0f}s", flush=True)
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg encode failed with code {ret}")
    except Exception:
        proc.kill()
        raise
    mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"[DONE] Rendered {out_mp4} ({mb:.2f} MiB) in {time.time() - t0:.1f}s", flush=True)
    return out_mp4
