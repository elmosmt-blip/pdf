#!/usr/bin/env python3
"""
SMTinsider PCB Thermal Management — 90.00s (2,700 frames @ 1920x1080 Full HD 30fps)
Razor-Sharp 4K->1080p UI Master Canvas, Hard-Edge CAD Transitions & Native 1080p 3D Compositor.

Zero blurry cross-dissolves, zero bilinear upscaling, zero semi-transparent text ghosting.

Usage:
  python3 compose_video.py --preview /tmp/thermal_prev_hd
  python3 compose_video.py --render  demos/smtinsider_thermal/smtinsider_thermal_explainer.mp4
"""
import argparse
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
UI_W, UI_H = 3840, 2160          # True 4K UI canvas -> 1:1 native 1080p even at 2.0x zoom!
UI_LOG_W, UI_LOG_H = 2560, 1440  # Logical UI coordinate system (scaled by 1.5x -> 3840x2160)
HUD_LOG_W, HUD_LOG_H = 1280, 720 # Logical HUD coordinate system (scaled by 1.5x -> 1920x1080)
S = 1.5                          # Exact 1.5x crisp native scaling factor

FPS = 30
DUR = 90.0
TOTAL_FRAMES = int(DUR * FPS)  # 2700

FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/thermal_vid"

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# Brand & Thermal Palette
BG_DARK = (15, 20, 28)       # #0F141C
BG_RAIL = (14, 20, 28)       # #0E141C
BG_CARD = (11, 17, 25)       # #0B1119
BG_DEEP = (8, 13, 20)        # #080D14
BORDER_SUB = (58, 76, 98)
CYAN = (0, 229, 255)         # #00E5FF
TEAL = (83, 209, 204)        # #53D1CC
AMBER = (255, 157, 0)        # #FF9D00
ORANGE = (255, 85, 0)        # #FF5500
CRIMSON = (217, 43, 43)      # #D92B2B
GREEN = (0, 230, 118)        # #00E676
PURPLE = (168, 118, 255)
WHITE = (242, 247, 252)
SLATE_LT = (196, 210, 226)
SLATE = (138, 158, 180)
SLATE_DK = (82, 98, 118)

_FONT_CACHE = {}


def F(path, size):
    """Returns a cached TrueType font scaled cleanly by S=1.5 for 4K UI / 1080p HUD."""
    px = max(1, int(round(size * S)))
    k = (path, px)
    if k not in _FONT_CACHE:
        _FONT_CACHE[k] = ImageFont.truetype(path, px)
    return _FONT_CACHE[k]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def smoother(a, b, x):
    t = clamp((x - a) / max(1e-6, b - a))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def snap_ease(a, b, x):
    """Snappy exponential ease-out (fast confident CAD movement -> instant razor-sharp lock!)."""
    t = clamp((x - a) / max(1e-6, b - a))
    return 1.0 - (1.0 - t) ** 4


def ease_out(a, b, x):
    t = clamp((x - a) / max(1e-6, b - a))
    return 1.0 - (1.0 - t) ** 3


def blend_bg(color, frac, base=BG_DEEP):
    return (
        int(base[0] * (1.0 - frac) + color[0] * frac),
        int(base[1] * (1.0 - frac) + color[1] * frac),
        int(base[2] * (1.0 - frac) + color[2] * frac),
        255,
    )


class ScaledDraw:
    """Native 1.5x vector drawing proxy: exact logical coords -> razor-sharp 4K UI / 1080p HUD pixels."""
    def __init__(self, img, scale=S):
        self._d = ImageDraw.Draw(img, "RGBA")
        self.s = scale

    def _box(self, box):
        s = self.s
        return (box[0] * s, box[1] * s, box[2] * s, box[3] * s)

    def _pts(self, pts):
        s = self.s
        return [(p[0] * s, p[1] * s) for p in pts]

    def rectangle(self, box, fill=None, outline=None, width=1):
        w = max(1, int(round(width * self.s)))
        self._d.rectangle(self._box(box), fill=fill, outline=outline, width=w)

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        w = max(1, int(round(width * self.s)))
        r = max(0, int(round(radius * self.s)))
        self._d.rounded_rectangle(self._box(box), radius=r, fill=fill, outline=outline, width=w)

    def ellipse(self, box, fill=None, outline=None, width=1):
        w = max(1, int(round(width * self.s)))
        self._d.ellipse(self._box(box), fill=fill, outline=outline, width=w)

    def line(self, xy, fill=None, width=1):
        w = max(1, int(round(width * self.s)))
        if len(xy) == 4 and not isinstance(xy[0], (tuple, list)):
            s = self.s
            self._d.line((xy[0] * s, xy[1] * s, xy[2] * s, xy[3] * s), fill=fill, width=w)
        else:
            self._d.line(self._pts(xy), fill=fill, width=w)

    def polygon(self, pts, fill=None, outline=None):
        self._d.polygon(self._pts(pts), fill=fill, outline=outline)

    def text(self, xy, text, font=None, fill=None):
        self._d.text((xy[0] * self.s, xy[1] * self.s), text, font=font, fill=fill)

    def textlength(self, text, font=None):
        """Returns logical width (already divided by S) so layout math matches exact logical units."""
        return self._d.textlength(text, font=font) / self.s


def draw_rr(draw, box, radius, fill=None, outline=None, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_smt_logo(draw, x, y, size):
    """Crisp vector SMTinsider PCB circuit emblem."""
    r = size / 2.0
    draw_rr(draw, (x, y, x + size, y + size), radius=int(size * 0.22),
            fill=(10, 28, 38, 255), outline=CYAN + (255,), width=max(2, size // 22))
    cx, cy = x + r, y + r
    s = size * 0.24
    draw_rr(draw, (cx - s, cy - s, cx + s, cy + s), radius=max(2, int(size * 0.06)),
            fill=(22, 62, 76, 255), outline=TEAL + (255,), width=max(2, size // 26))
    arm = size * 0.39
    lw = max(2, size // 24)
    vr = max(3, size // 16)
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        x0, y0 = cx + dx * s, cy + dy * s
        x1, y1 = cx + dx * arm, cy + dy * arm
        draw.line((x0, y0, x1, y1), fill=CYAN + (255,), width=lw)
        draw.ellipse((x1 - vr, y1 - vr, x1 + vr, y1 + vr),
                     fill=AMBER + (255,), outline=WHITE + (255,), width=max(1, lw // 2))


def draw_thermometer_icon(draw, cx, cy, scale, color):
    r = 11 * scale
    sw = 5 * scale
    sh = 24 * scale
    draw_rr(draw, (cx - sw, cy - sh, cx + sw, cy + 2), radius=sw,
            fill=(38, 16, 18, 255), outline=color, width=max(2, int(2.5 * scale)))
    draw.ellipse((cx - r, cy - r + 8 * scale, cx + r, cy + r + 8 * scale),
                 fill=color, outline=(255, 220, 200, 255), width=max(2, int(2 * scale)))
    draw.rectangle((cx - 2.5 * scale, cy - 18 * scale, cx + 2.5 * scale, cy + 8 * scale), fill=color)


# ----------------------------------------------------------------------------
# RAZOR-SHARP HARD-EDGE CAD GRAPHIC TRANSITIONS (ZERO Image.blend GHOSTING!)
# ----------------------------------------------------------------------------
def wipe_laser_h(img_a, img_b, k, accent=CYAN, reverse=False):
    """Hard-edge crisp horizontal laser scanline reveal (100% opaque on both sides, ZERO blur)."""
    k = clamp(k)
    if k <= 0.001:
        return img_a
    if k >= 0.999:
        return img_b
    a = np.asarray(img_a)
    b = np.asarray(img_b)
    out = a.copy()
    cut = int(round(W * (1.0 - k if reverse else k)))
    if not reverse:
        if cut > 0:
            out[:, :cut] = b[:, :cut]
    else:
        if cut < W:
            out[:, cut:] = b[:, cut:]
    # Crisp 4px CAD laser seam + tight 12px sharp directional edge glow (never foggy!)
    lo = max(0, cut - 3)
    hi = min(W, cut + 3)
    out[:, lo:hi] = accent
    # Bright 2px white-hot center hairline
    lo2 = max(0, cut - 1)
    hi2 = min(W, cut + 1)
    out[:, lo2:hi2] = (235, 252, 255)
    return Image.fromarray(out, "RGB")


def wipe_iris_open(img_b, k, accent=CYAN):
    """Crisp 0.25s horizontal center-out CAD aperture open from studio dark slate."""
    k = clamp(k)
    if k >= 0.999:
        return img_b
    b = np.asarray(img_b)
    out = np.full_like(b, (6, 10, 16))
    half = int(round((W * 0.5) * k))
    x0 = max(0, W // 2 - half)
    x1 = min(W, W // 2 + half)
    if x1 > x0:
        out[:, x0:x1] = b[:, x0:x1]
        out[:, max(0, x0 - 2):min(W, x0 + 2)] = accent
        out[:, max(0, x1 - 2):min(W, x1 + 2)] = accent
    return Image.fromarray(out, "RGB")


def wipe_center_split(img_a, img_b, k, accent=CYAN):
    """Razor-sharp vertical center-out CAD shutter reveal (for Closing Brand End Card)."""
    k = clamp(k)
    if k <= 0.001:
        return img_a
    if k >= 0.999:
        return img_b
    a = np.asarray(img_a)
    b = np.asarray(img_b)
    out = a.copy()
    half = int(round((H * 0.5) * k))
    y0 = max(0, H // 2 - half)
    y1 = min(H, H // 2 + half)
    if y1 > y0:
        out[y0:y1, :] = b[y0:y1, :]
        out[max(0, y0 - 2):min(H, y0 + 2), :] = accent
        out[max(0, y1 - 2):min(H, y1 + 2), :] = accent
    return Image.fromarray(out, "RGB")


def wipe_viewport_expand(ui_frame, s4_frame, k, accent=CYAN):
    """Hard-edge expanding 3D Viewport frame reveal: smoothly expands right-side CAD viewport -> full 1080p!"""
    k = clamp(k)
    if k <= 0.001:
        return ui_frame
    if k >= 0.999:
        return s4_frame
    # Starting rect matches the UI right-side 3D viewport on screen
    sx0, sy0, sx1, sy1 = 1275, 178, 1884, 553
    x0 = int(round(lerp(sx0, 0, k)))
    y0 = int(round(lerp(sy0, 0, k)))
    x1 = int(round(lerp(sx1, W, k)))
    y1 = int(round(lerp(sy1, H, k)))
    bw = max(4, x1 - x0)
    bh = max(4, y1 - y0)
    out = ui_frame.copy()
    fitted = s4_frame.resize((bw, bh), Image.Resampling.LANCZOS)
    out.paste(fitted, (x0, y0))
    d = ImageDraw.Draw(out)
    d.rectangle((x0, y0, x1 - 1, y1 - 1), outline=accent, width=4)
    return out


# ----------------------------------------------------------------------------
# MASTER 3840x2160 (4K) AUTHENTIC SMTinsider THERMAL MANAGEMENT UI RENDERER
# ----------------------------------------------------------------------------
_UI_THUMB_CACHE = None


def get_ui_thumb():
    global _UI_THUMB_CACHE
    if _UI_THUMB_CACHE is None:
        p = os.path.join(WORKDIR, "ui_thumb.png")
        # Native 1920x1080 3D render -> LANCZOS fit to 1218x750 inside 4K UI canvas (zero upscaling!)
        _UI_THUMB_CACHE = Image.open(p).convert("RGB").resize((int(812 * S), int(500 * S)), Image.Resampling.LANCZOS)
    return _UI_THUMB_CACHE


_UI_CANVAS_CACHE = {"key": None, "img": None}


def draw_ui_canvas(
    cooling_mode="Forced Air",
    heatsink_lit=False,
    waterfall_step=4,
    bar_prog=1.0,
    bottleneck_pulse=0.0,
    pass_pulse1=0.0,
    pass_pulse2=0.0,
    cutaway_on=True,
    highlights=None,
    focus_dim=0.0,
):
    """Renders TRUE 4K (3840x2160) SMTinsider Thermal Management UI with 1-slot state cache."""
    hl_key = tuple((r, c, round(a, 2)) for (r, c, a) in highlights) if highlights else None
    ckey = (cooling_mode, heatsink_lit, waterfall_step, round(bar_prog, 2),
            round(bottleneck_pulse, 2), round(pass_pulse1, 2), round(pass_pulse2, 2),
            cutaway_on, hl_key, round(focus_dim, 2))
    if _UI_CANVAS_CACHE["key"] == ckey and _UI_CANVAS_CACHE["img"] is not None:
        return _UI_CANVAS_CACHE["img"]

    img = Image.new("RGBA", (UI_W, UI_H), BG_DARK + (255,))
    draw = ScaledDraw(img, S)

    # Subtle crisp engineering grid (pre-blended dark slate so RGB conversion never goes neon!)
    grid_ui = blend_bg(WHITE, 0.04, BG_DARK)
    for gx in range(40, UI_LOG_W, 80):
        draw.line((gx, 108, gx, UI_LOG_H), fill=grid_ui, width=1)
    for gy in range(140, UI_LOG_H, 80):
        draw.line((0, gy, UI_LOG_W, gy), fill=grid_ui, width=1)

    # ==================== TOP NAVIGATION BAR (y: 0..104) ====================
    draw.rectangle((0, 0, UI_LOG_W, 104), fill=(9, 14, 22, 255))
    draw.line((0, 104, UI_LOG_W, 104), fill=(83, 209, 204, 100), width=2)
    draw_smt_logo(draw, 28, 22, 60)
    draw.text((104, 22), "SMTinsider", font=F(FONT_SANS_B, 34), fill=WHITE)
    draw.text((104, 62), "PCB STACKUP SI/PI TOOLKIT", font=F(FONT_MONO_B, 17), fill=TEAL)

    nav_items = [
        ("Signal Integrity", False),
        ("Impedance", False),
        ("Power & Thermal", True),
        ("Vias & Padstack", False),
        ("Manufacturing", False),
    ]
    nx = 560
    for label, active in nav_items:
        tw = int(draw.textlength(label, font=F(FONT_SANS_B, 20)))
        pw = tw + 34
        if active:
            draw_rr(draw, (nx, 25, nx + pw, 79), radius=12, fill=blend_bg(CYAN, 0.18), outline=CYAN + (245,), width=3)
            draw.text((nx + 17, 40), label, font=F(FONT_SANS_B, 20), fill=WHITE)
        else:
            draw_rr(draw, (nx, 25, nx + pw, 79), radius=12, fill=(16, 23, 34, 255), outline=(72, 90, 112, 255), width=2)
            draw.text((nx + 17, 40), label, font=F(FONT_SANS, 20), fill=SLATE)
        nx += pw + 14

    draw_rr(draw, (1728, 26, 2096, 78), radius=10, fill=blend_bg(AMBER, 0.16), outline=AMBER + (240,), width=2)
    draw.text((1752, 40), "TAB: Thermal Management", font=F(FONT_MONO_B, 19), fill=(255, 214, 130))

    draw_rr(draw, (2116, 26, 2532, 78), radius=10, fill=blend_bg(GREEN, 0.16), outline=GREEN + (240,), width=2)
    draw.ellipse((2138, 44, 2154, 60), fill=GREEN)
    draw.text((2166, 40), "PASS · Tj 90.8°C · Tb 60.4°C", font=F(FONT_MONO_B, 19), fill=(170, 255, 210))

    # ==================== LEFT COLUMN (x: 24..564) ====================
    draw_rr(draw, (24, 124, 564, 720), radius=16, fill=BG_RAIL + (255,), outline=BORDER_SUB + (255,), width=2)
    draw.text((48, 144), "GLOBAL OPTIONS", font=F(FONT_MONO_B, 22), fill=TEAL)
    draw.text((388, 146), "Cu: 2.10 mil", font=F(FONT_MONO_B, 19), fill=CYAN)
    draw.line((44, 182, 544, 182), fill=(58, 76, 98, 255), width=2)

    draw_rr(draw, (48, 198, 286, 248), radius=10, fill=blend_bg(TEAL, 0.20), outline=TEAL + (240,), width=2)
    draw.text((118, 211), "Imperial", font=F(FONT_SANS_B, 21), fill=WHITE)
    draw_rr(draw, (302, 198, 540, 248), radius=10, fill=BG_DEEP + (255,), outline=(76, 94, 116, 255), width=2)
    draw.text((382, 211), "Metric", font=F(FONT_SANS, 21), fill=SLATE)

    draw.text((48, 266), "SUBSTRATE MATERIAL", font=F(FONT_MONO_B, 17), fill=SLATE)
    draw_rr(draw, (48, 294, 540, 366), radius=10, fill=BG_DEEP + (255,), outline=(83, 209, 204, 180), width=2)
    draw.text((66, 306), "FR-4 STD, Tg 130°C", font=F(FONT_SANS_B, 23), fill=WHITE)
    draw.text((66, 338), "Er = 4.60  ·  k = 0.30 W/m·K  ·  62 mil", font=F(FONT_MONO, 17), fill=TEAL)

    draw.text((48, 386), "COPPER WEIGHTS (BASE / PLATING)", font=F(FONT_MONO_B, 17), fill=SLATE)
    draw_rr(draw, (48, 414, 286, 492), radius=10, fill=BG_DEEP + (255,), outline=(80, 98, 118, 190), width=2)
    draw.text((66, 424), "Base Foil", font=F(FONT_MONO, 16), fill=SLATE)
    draw.text((66, 450), "0.5 oz", font=F(FONT_MONO_B, 26), fill=AMBER)

    draw_rr(draw, (302, 414, 540, 492), radius=10, fill=BG_DEEP + (255,), outline=(83, 209, 204, 190), width=2)
    draw.text((320, 424), "Plating Cu", font=F(FONT_MONO, 16), fill=SLATE)
    draw.text((320, 450), "1.0 oz", font=F(FONT_MONO_B, 26), fill=CYAN)

    draw_rr(draw, (48, 512, 286, 588), radius=10, fill=BG_DEEP + (255,), outline=(80, 98, 118, 175), width=2)
    draw.text((66, 522), "Ambient Ta", font=F(FONT_MONO, 16), fill=SLATE)
    draw.text((66, 548), "22.0 °C", font=F(FONT_MONO_B, 24), fill=(125, 211, 252))

    draw_rr(draw, (302, 512, 540, 588), radius=10, fill=BG_DEEP + (255,), outline=(80, 98, 118, 175), width=2)
    draw.text((320, 522), "Stackup", font=F(FONT_MONO, 16), fill=SLATE)
    draw.text((320, 548), "4-Layer", font=F(FONT_MONO_B, 24), fill=WHITE)

    draw_rr(draw, (48, 614, 380, 692), radius=12, fill=(0, 185, 210, 255), outline=CYAN + (255,), width=2)
    draw.text((152, 638), "SOLVE !", font=F(FONT_SANS_B, 26), fill=(6, 16, 24))
    draw_rr(draw, (396, 614, 540, 692), radius=12, fill=(22, 32, 46, 255), outline=(100, 120, 145, 200), width=2)
    draw.text((434, 639), "Print", font=F(FONT_SANS_B, 23), fill=SLATE_LT)

    # Panel 2: LIVE TELEMETRY (y: 740..1416)
    draw_rr(draw, (24, 740, 564, 1416), radius=16, fill=BG_RAIL + (255,), outline=BORDER_SUB + (255,), width=2)
    draw.text((48, 760), "LIVE TELEMETRY", font=F(FONT_MONO_B, 22), fill=TEAL)
    draw.ellipse((460, 767, 474, 781), fill=GREEN)
    draw.text((482, 763), "LIVE", font=F(FONT_MONO_B, 17), fill=GREEN)
    draw.line((44, 798, 544, 798), fill=(58, 76, 98, 255), width=2)

    telem_tiles = [
        ("JUNCTION Tj", "90.8 °C", "Limit 125°C", (253, 224, 71), (255, 157, 0, 200)),
        ("COPPER PAD Tc", "80.3 °C", "Exposed pad", (255, 166, 94), (255, 85, 0, 200)),
        ("BOARD TEMP Tb", "60.4 °C", "Tg 130°C safe", (110, 220, 216), (0, 229, 255, 205)),
        ("TOTAL R_ja", "22.93", "°C / W net", WHITE, (120, 140, 165, 180)),
        ("MAX SAFE PWR", "4.49 W", "vs 3.00W load", GREEN, (0, 230, 118, 195)),
        ("VIA SAVINGS", "-25.7 °C", "16× vs 0 vias", GREEN, (0, 230, 118, 195)),
    ]
    for idx, (lbl, val, sub, vcol, bcol) in enumerate(telem_tiles):
        col_i = idx % 2
        row_i = idx // 2
        tx0 = 48 + col_i * 252
        ty0 = 818 + row_i * 158
        draw_rr(draw, (tx0, ty0, tx0 + 236, ty0 + 142), radius=12, fill=BG_DEEP + (255,), outline=bcol, width=2)
        draw.text((tx0 + 16, ty0 + 14), lbl, font=F(FONT_MONO_B, 16), fill=SLATE)
        draw.text((tx0 + 16, ty0 + 46), val, font=F(FONT_MONO_B, 34), fill=vcol)
        draw.text((tx0 + 16, ty0 + 104), sub, font=F(FONT_MONO, 16), fill=SLATE_LT)

    draw_rr(draw, (48, 1304, 540, 1392), radius=10, fill=(10, 22, 34, 255), outline=(83, 209, 204, 165), width=2)
    draw.text((66, 1318), "ACTIVE STACKUP · QFN-32 (3.00 W)", font=F(FONT_MONO_B, 17), fill=TEAL)
    draw.text((66, 1348), "FR-4 STD · 16 Thermal Vias · 12 mil drill", font=F(FONT_MONO, 17), fill=SLATE_LT)

    # ==================== CENTER COLUMN (x: 584..1656) ====================
    draw_rr(draw, (584, 124, 1656, 604), radius=16, fill=BG_CARD + (255,), outline=BORDER_SUB + (255,), width=2)
    draw.text((612, 144), "COOLING STRATEGY & THERMAL INPUTS", font=F(FONT_MONO_B, 22), fill=TEAL)
    draw.line((608, 182, 1632, 182), fill=(58, 76, 98, 255), width=2)

    cool_cards = [
        ("Natural Convection", "Natural Air", "Passive · 0 m/s", "Buoyancy + radiation"),
        ("Forced Air", "Forced Air (2 m/s)", "Active Fan · hc ∝ √v", "Laminar airflow sweep"),
        ("Heatsink", "Heatsink (Al Fins)", "Al Fins · 2.6×", "Extruded fins + TIM"),
    ]
    for ci, (cid, ctitle, cbadge, cdesc) in enumerate(cool_cards):
        cx0 = 612 + ci * 344
        cy0 = 198
        is_act = (cooling_mode == cid) or (cid == "Heatsink" and heatsink_lit)
        fill_c = blend_bg(CYAN, 0.17) if is_act else (10, 16, 24, 255)
        out_c = CYAN + (255,) if is_act else (74, 92, 114, 255)
        draw_rr(draw, (cx0, cy0, cx0 + 328, cy0 + 110), radius=12, fill=fill_c, outline=out_c, width=3 if is_act else 2)
        draw.ellipse((cx0 + 18, cy0 + 22, cx0 + 38, cy0 + 42),
                     fill=CYAN if is_act else (32, 44, 58), outline=CYAN if is_act else SLATE, width=2)
        draw.text((cx0 + 48, cy0 + 18), ctitle, font=F(FONT_SANS_B, 23), fill=WHITE if is_act else SLATE_LT)
        draw.text((cx0 + 18, cy0 + 56), cbadge, font=F(FONT_MONO_B, 17), fill=CYAN if is_act else SLATE)
        draw.text((cx0 + 18, cy0 + 82), cdesc, font=F(FONT_MONO, 15), fill=SLATE_LT if is_act else SLATE_DK)

    draw.text((612, 336), "PACKAGE:", font=F(FONT_MONO_B, 18), fill=SLATE)
    presets = [("QFN-32 · 3W", True), ("D2PAK FET · 6W", False), ("BGA SoC · 8W", False), ("SOT-223 · 1.5W", False)]
    px = 736
    for plbl, pact in presets:
        pw = int(draw.textlength(plbl, font=F(FONT_MONO_B, 19))) + 34
        draw_rr(draw, (px, 326, px + pw, 370), radius=8,
                fill=blend_bg(TEAL, 0.20) if pact else BG_DEEP + (255,),
                outline=TEAL + (245,) if pact else (78, 96, 118, 255), width=2)
        draw.text((px + 17, 336), plbl, font=F(FONT_MONO_B, 19), fill=WHITE if pact else SLATE)
        px += pw + 14

    params = [
        ("Power Dissipation", "3.00", "W", AMBER),
        ("Package Pad Area", "36.0", "mm²", WHITE),
        ("Board Spreader Area", "9.00", "in²", WHITE),
        ("Thermal Vias", "16", "vias", CYAN),
        ("Junction–Case (R_jc)", "3.50", "°C/W", WHITE),
        ("Solder / TIM (R_tim)", "0.60", "°C/W", PURPLE),
        ("Max Junction (Tj_max)", "125", "°C", (255, 130, 130)),
        ("Airflow Velocity", "2.0", "m/s", CYAN),
    ]
    for pi, (plbl, pval, punit, pcol) in enumerate(params):
        ci = pi % 4
        ri = pi // 4
        fx0 = 612 + ci * 258
        fy0 = 392 + ri * 98
        is_key = plbl in ("Power Dissipation", "Thermal Vias")
        draw_rr(draw, (fx0, fy0, fx0 + 244, fy0 + 84), radius=10, fill=BG_DEEP + (255,),
                outline=(pcol + (210,) if is_key else (78, 96, 118, 175)), width=2)
        draw.text((fx0 + 14, fy0 + 10), plbl, font=F(FONT_SANS, 16), fill=SLATE)
        draw.text((fx0 + 14, fy0 + 38), pval, font=F(FONT_MONO_B, 28), fill=pcol)
        uw = int(draw.textlength(punit, font=F(FONT_MONO, 18)))
        draw.text((fx0 + 230 - uw, fy0 + 46), punit, font=F(FONT_MONO, 18), fill=SLATE)

    # Panel 2: THERMAL NETWORK, ΔT WATERFALL & READOUTS (y: 624..1416)
    draw_rr(draw, (584, 624, 1656, 1416), radius=16, fill=BG_CARD + (255,), outline=BORDER_SUB + (255,), width=2)
    draw.text((612, 644), "Thermal Network, ΔT Waterfall & Readouts", font=F(FONT_SANS_B, 24), fill=WHITE)
    draw.text((1306, 650), "HEAT FLOW: 3.00 W  |  R_ja 22.93 °C/W", font=F(FONT_MONO_B, 17), fill=CYAN)
    draw.line((608, 684, 1632, 684), fill=(58, 76, 98, 255), width=2)

    draw_rr(draw, (608, 698, 1632, 1236), radius=12, fill=BG_DEEP + (255,), outline=(88, 108, 132, 180), width=2)
    draw.text((630, 712), "HEAT FLOW PATH · 3.00 W → 22.93 °C/W", font=F(FONT_MONO_B, 18), fill=SLATE_LT)
    draw.text((1170, 712), "Top ↑58% (1.75W) · Vias ↓42% (1.25W)", font=F(FONT_MONO, 18), fill=SLATE)

    nodes = [
        ("1 · DIE Tj", "90.8°C", "3.00 W source", (253, 224, 71), (58, 28, 14), AMBER),
        ("2 · PAD Tc", "80.3°C", "−10.5° (R_jc)", WHITE, (38, 26, 16), ORANGE),
        ("3 · PCB Tb", "60.4°C", "−19.9° (PCB)", (110, 220, 216), (14, 34, 44), TEAL),
        ("4 · AMB Ta", "22.0°C", "−38.4° (Air)", (165, 224, 255), (12, 26, 48), (56, 189, 248)),
    ]
    for ni, (ntitle, nval, nsub, vcol, bgc, acc) in enumerate(nodes):
        nx0 = 630 + ni * 248
        ny0 = 746
        lit = (ni < waterfall_step)
        is_cur = (ni == waterfall_step - 1) and (waterfall_step < 5)
        draw_rr(draw, (nx0, ny0, nx0 + 230, ny0 + 126), radius=12,
                fill=bgc + (255,) if lit else (12, 18, 28, 255),
                outline=(acc + (255,) if is_cur else acc + (205 if lit else 95,)),
                width=4 if is_cur else 2)
        draw.text((nx0 + 16, ny0 + 12), ntitle, font=F(FONT_MONO_B, 17), fill=acc)
        if ni < 3:
            draw.text((nx0 + 200, ny0 + 10), "→", font=F(FONT_SANS_B, 22), fill=SLATE_LT)
        draw.text((nx0 + 16, ny0 + 42), nval, font=F(FONT_MONO_B, 38), fill=vcol if lit else SLATE)
        draw.text((nx0 + 16, ny0 + 94), nsub, font=F(FONT_MONO, 17), fill=SLATE_LT if lit else SLATE_DK)

    stages = [
        ("1", "Die → Case (R_jc)", "Package internal resistance", "3.50 °C/W", "+10.5°C", 15, AMBER, None),
        ("2", "Solder / TIM Bond", "Interface gap pad / solder", "0.60 °C/W", "+1.8°C", 3, PURPLE, None),
        ("3", "PCB Vias || Core", "16 Vias (9.48) || Core (145.8 °C/W)", "8.90 °C/W", "+18.1°C", 26, ORANGE, ("Vias save −25.7°C", GREEN)),
        ("4", "Board → Ambient", "Conv 53% (hc 6.7) || Rad 47% (hr 6.0)", "12.69 °C/W", "+38.4°C", 56, CYAN, ("#1 BOTTLENECK", AMBER)),
    ]
    for si, (step, title, form, rtxt, dtxt, pct, col, badge) in enumerate(stages):
        sy0 = 894 + si * 82
        is_bot = (si == 3)
        bp = bottleneck_pulse if is_bot else 0.0
        bg_row = (int(16 + 42 * bp), int(22 + 22 * bp), int(32 - 8 * bp), 255) if is_bot else (14, 21, 32, 255)
        out_row = (255, 178, 30, 255) if is_bot else (68, 86, 108, 255)
        draw_rr(draw, (630, sy0, 1610, sy0 + 72), radius=10, fill=bg_row, outline=out_row, width=4 if (is_bot and bp > 0.2) else 2)

        draw.ellipse((644, sy0 + 12, 674, sy0 + 42), fill=(26, 38, 52), outline=col, width=2)
        draw.text((654, sy0 + 16), step, font=F(FONT_MONO_B, 18), fill=WHITE)
        draw.text((686, sy0 + 12), title, font=F(FONT_SANS_B, 21), fill=col)

        if badge:
            btxt, bcol = badge
            tw = int(draw.textlength(title, font=F(FONT_SANS_B, 21)))
            bx = 686 + tw + 18
            bw = int(draw.textlength(btxt, font=F(FONT_MONO_B, 15))) + 24
            draw_rr(draw, (bx, sy0 + 12, bx + bw, sy0 + 38), radius=6,
                    fill=blend_bg(bcol, 0.22 + 0.14 * bp if is_bot else 0.18),
                    outline=bcol + (250,), width=2)
            draw.text((bx + 12, sy0 + 16), btxt, font=F(FONT_MONO_B, 15), fill=(255, 232, 150) if is_bot else (150, 255, 200))

        draw.text((1250, sy0 + 12), rtxt, font=F(FONT_MONO, 19), fill=SLATE_LT)
        draw.text((1396, sy0 + 11), dtxt, font=F(FONT_MONO_B, 20), fill=WHITE)
        draw.text((1534, sy0 + 11), f"{pct}%", font=F(FONT_MONO_B, 21), fill=AMBER if is_bot else SLATE_LT)

        draw.text((686, sy0 + 44), form, font=F(FONT_MONO, 16), fill=SLATE)
        bar_x0, bar_w = 1310, 280
        draw_rr(draw, (bar_x0, sy0 + 48, bar_x0 + bar_w, sy0 + 60), radius=6, fill=(24, 34, 48, 255))
        fill_w = max(10, int(bar_w * (pct / 100.0) * clamp(bar_prog)))
        draw_rr(draw, (bar_x0, sy0 + 48, bar_x0 + fill_w, sy0 + 60), radius=6, fill=col + (255,))

    # Tier 3: Segmented ΔT Waterfall Temperature Budget Bar (y: 1254..1396)
    draw_rr(draw, (608, 1254, 1632, 1396), radius=12, fill=BG_DEEP + (255,), outline=(88, 108, 132, 180), width=2)
    draw.text((630, 1270), "TEMPERATURE BUDGET (Ta → Tj): 90.8°C  (ΔT = +68.8°C)", font=F(FONT_MONO_B, 19), fill=(253, 224, 71))
    draw.text((1296, 1270), "Margin +34.2°C to 125°C", font=F(FONT_MONO_B, 19), fill=GREEN)

    bx0, by0, bw_tot, bh = 630, 1308, 980, 42
    draw_rr(draw, (bx0, by0, bx0 + bw_tot, by0 + bh), radius=8, fill=(18, 26, 38, 255), outline=(88, 108, 132, 200), width=2)
    scale_max = 131.25
    segs = [
        (22.0, (75, 92, 112), "Ta 22°"),
        (38.4 * clamp(bar_prog), TEAL, "Air +38.4°"),
        (18.1 * clamp(bar_prog), ORANGE, "PCB +18.1°"),
        (1.8 * clamp(bar_prog), PURPLE, ""),
        (10.5 * clamp(bar_prog), AMBER, "Rjc"),
    ]
    cx_bar = bx0 + 2
    for seg_val, scol, slbl in segs:
        sw = int((seg_val / scale_max) * (bw_tot - 4))
        if sw > 2:
            draw.rectangle((cx_bar, by0 + 2, cx_bar + sw, by0 + bh - 2), fill=scol + (255,))
            if slbl and sw > 58:
                draw.text((cx_bar + 8, by0 + 11), slbl, font=F(FONT_MONO_B, 16), fill=(8, 14, 20))
            cx_bar += sw
    tj_x = bx0 + int((125.0 / scale_max) * bw_tot)
    draw.line((tj_x, by0 - 6, tj_x, by0 + bh + 6), fill=CRIMSON, width=4)
    draw.text((tj_x - 84, by0 + bh + 4), "Tj_max 125°C", font=F(FONT_MONO_B, 15), fill=(255, 115, 125))

    # ==================== RIGHT COLUMN (x: 1676..2536) ====================
    draw_rr(draw, (1676, 124, 2536, 856), radius=16, fill=BG_CARD + (255,), outline=BORDER_SUB + (255,), width=2)
    draw.text((1704, 144), "3D PCB Thermal Studio & Via Array Cutaway", font=F(FONT_SANS_B, 23), fill=WHITE)

    toggles = [("Cutaway", cutaway_on, CYAN), ("FLIR Map", True, AMBER), ("Airflow 2m/s", True, TEAL)]
    tx = 1704
    for tlbl, ton, tcol in toggles:
        tw = int(draw.textlength(tlbl, font=F(FONT_MONO_B, 17))) + 30
        draw_rr(draw, (tx, 184, tx + tw, 220), radius=8,
                fill=blend_bg(tcol, 0.20) if ton else BG_DEEP + (255,),
                outline=tcol + (245,) if ton else (80, 98, 118, 255), width=2)
        draw.text((tx + 15, 192), tlbl, font=F(FONT_MONO_B, 17), fill=WHITE if ton else SLATE)
        tx += tw + 12

    thumb = get_ui_thumb()
    img.paste(thumb, (int(1700 * S), int(238 * S)))
    draw_rr(draw, (1700, 238, 2512, 738), radius=10, outline=(0, 229, 255, 185), width=2)

    draw.text((1704, 756), "FLIR SCALE:", font=F(FONT_MONO_B, 17), fill=SLATE_LT)
    gx0, gw = 1838, 490
    for i in range(gw):
        u = i / float(gw - 1)
        if u < 0.25:
            c = tuple(int(lerp(a, b, u / 0.25)) for a, b in zip((12, 42, 160), (0, 185, 220)))
        elif u < 0.50:
            c = tuple(int(lerp(a, b, (u - 0.25) / 0.25)) for a, b in zip((0, 185, 220), (16, 215, 110)))
        elif u < 0.75:
            c = tuple(int(lerp(a, b, (u - 0.50) / 0.25)) for a, b in zip((16, 215, 110), (255, 165, 0)))
        else:
            c = tuple(int(lerp(a, b, (u - 0.75) / 0.25)) for a, b in zip((255, 165, 0), (235, 38, 38)))
        draw.line((gx0 + i, 756, gx0 + i, 778), fill=c, width=1)
    draw.text((1838, 786), "22°C Ta", font=F(FONT_MONO, 16), fill=(125, 211, 252))
    draw.text((2046, 786), "60.4°C Tb", font=F(FONT_MONO_B, 16), fill=GREEN)
    draw.text((2238, 786), "90.8°C Tj", font=F(FONT_MONO_B, 16), fill=AMBER)
    draw.text((1704, 816), "16× Plated Copper Vias · QFN-32 · Forced Air 2 m/s", font=F(FONT_MONO, 16), fill=SLATE)

    # Panel 2: DESIGN VERIFICATION & ENGINEERING CHECKS (y: 876..1416)
    draw_rr(draw, (1676, 876, 2536, 1416), radius=16, fill=BG_CARD + (255,), outline=BORDER_SUB + (255,), width=2)
    draw.text((1704, 896), "DESIGN VERIFICATION & ENGINEERING CHECKS", font=F(FONT_MONO_B, 21), fill=GREEN)
    draw.line((1700, 934, 2512, 934), fill=(0, 230, 118, 120), width=2)

    checks = [
        ("PASS", GREEN, "Junction thermal margin healthy: Tj = 90.8°C (+34.2°C headroom)",
         "Max safe continuous power P_max = 4.49 W vs active 3.00 W (R_ja = 22.93 °C/W).", pass_pulse1),
        ("PASS", GREEN, "Laminate Tg margin safe: Tb = 60.4°C vs Tg 130°C",
         "69.6°C below IPC-4101 glass transition limit on FR-4 STD (k = 0.30 W/m·K).", pass_pulse2),
        ("INFO", CYAN, "#1 bottleneck: Board-to-Ambient Cooling (+38.4°C · 56% of ΔT)",
         "16× thermal vias (R_via = 9.48 °C/W) save −25.7°C vs bare FR-4 substrate.", 0.0),
    ]
    for ci, (lvl, lcol, title, det, pulse) in enumerate(checks):
        cy0 = 954 + ci * 148
        bg_chk = (int(10 + 18 * pulse), int(24 + 42 * pulse), int(20 + 22 * pulse), 255) if lvl == "PASS" else (10, 18, 28, 255)
        draw_rr(draw, (1700, cy0, 2512, cy0 + 132), radius=12, fill=bg_chk, outline=lcol + (255,), width=4 if pulse > 0.2 else 2)
        draw_rr(draw, (1718, cy0 + 18, 1796, cy0 + 50), radius=7, fill=blend_bg(lcol, 0.20), outline=lcol + (250,), width=2)
        draw.text((1730, cy0 + 23), lvl, font=F(FONT_MONO_B, 18), fill=lcol)
        draw.text((1810, cy0 + 22), title, font=F(FONT_SANS_B, 17), fill=WHITE)
        draw.text((1718, cy0 + 70), det, font=F(FONT_MONO, 15), fill=SLATE_LT)

    # Crisp spotlight mask + razor-sharp glowing CAD border around focused panel
    if highlights and focus_dim > 0.01:
        dim_layer = Image.new("RGBA", (UI_W, UI_H), (4, 8, 14, int(255 * focus_dim)))
        dim_draw = ScaledDraw(dim_layer, S)
        for (rect, hcol, halpha) in highlights:
            draw_rr(dim_draw, rect, radius=18, fill=(0, 0, 0, 0))
        img = Image.alpha_composite(img, dim_layer)
        glow_layer = Image.new("RGBA", (UI_W, UI_H), (0, 0, 0, 0))
        gdraw = ScaledDraw(glow_layer, S)
        for (rect, hcol, halpha) in highlights:
            x0, y0, x1, y1 = rect
            draw_rr(gdraw, (x0 - 3, y0 - 3, x1 + 3, y1 + 3), radius=19, outline=hcol + (int(110 * halpha),), width=8)
            draw_rr(gdraw, rect, radius=18, outline=hcol + (int(255 * halpha),), width=4)
        img = Image.alpha_composite(img, glow_layer)

    res_rgb = img.convert("RGB")
    _UI_CANVAS_CACHE["key"] = ckey
    _UI_CANVAS_CACHE["img"] = res_rgb
    return res_rgb


def camera_crop(ui_4k, cx_log, cy_log, zoom):
    """Razor-sharp LANCZOS crop from TRUE 4K (3840x2160) -> 1920x1080 (capped at 2.0x = ZERO upscaling!)."""
    zoom = min(2.0, max(1.0, float(zoom)))
    cx = cx_log * S
    cy = cy_log * S
    vw = UI_W / zoom
    vh = UI_H / zoom
    x0 = clamp(cx - vw * 0.5, 0.0, UI_W - vw)
    y0 = clamp(cy - vh * 0.5, 0.0, UI_H - vh)
    box = (int(round(x0)), int(round(y0)), int(round(x0 + vw)), int(round(y0 + vh)))
    cropped = ui_4k.crop(box)
    if cropped.size == (W, H):
        return cropped
    return cropped.resize((W, H), Image.Resampling.LANCZOS)


def draw_cursor(draw, x, y, click_prog=0.0):
    """Crisp white-outlined dark cursor + tight cyan click ring (logical 1280x720 coords)."""
    if click_prog > 0.01:
        r = 10 + 34 * click_prog
        al = int(240 * (1.0 - click_prog))
        draw.ellipse((x - r, y - r, x + r, y + r), outline=CYAN + (al,), width=3)
    pts = [(x, y), (x, y + 26), (x + 7, y + 20), (x + 13, y + 31), (x + 17, y + 29), (x + 11, y + 18), (x + 20, y + 18)]
    draw.polygon(pts, fill=WHITE + (255,), outline=(12, 18, 28, 255))
    draw.line(pts + [pts[0]], fill=(12, 18, 28, 255), width=2)


def draw_matte_pill(overlay, x, y, title, subtitle=None, accent=CYAN, prog=1.0, align="left", slide_y=20):
    """Ultra-crisp OPAQUE matte studio callout card with fast slide-in (ZERO blurry ghosting / bleed-through!)."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    ft = F(FONT_SANS_B, 21)
    fs = F(FONT_MONO, 15)
    tw = int(draw.textlength(title, font=ft))
    sw = int(draw.textlength(subtitle, font=fs)) if subtitle else 0
    pw = max(tw, sw) + 46
    ph = 68 if subtitle else 44
    if align == "center":
        x = int(x - pw // 2)
    elif align == "right":
        x = int(x - pw)
    # Crisp fast slide offset + hard opaque fill (alpha ramps fast to 248 -> never muddy!)
    y = int(round(y + slide_y * (1.0 - prog)))
    a_fill = int(248 * min(1.0, prog * 1.4))
    a_line = int(255 * min(1.0, prog * 1.4))
    # Subtle crisp outer shadow for figure-ground separation
    draw_rr(draw, (x + 3, y + 4, x + pw + 3, y + ph + 4), radius=12, fill=(2, 5, 10, int(170 * prog)))
    draw_rr(draw, (x, y, x + pw, y + ph), radius=12, fill=(8, 13, 21, a_fill), outline=accent + (a_line,), width=2)
    draw_rr(draw, (x + 6, y + 8, x + 12, y + ph - 8), radius=3, fill=accent + (a_line,))
    draw.text((x + 24, y + (10 if subtitle else 9)), title, font=ft, fill=WHITE + (a_line,))
    if subtitle:
        draw.text((x + 24, y + 39), subtitle, font=fs, fill=accent + (a_line,))


def draw_thermal_schematic_overlay(overlay, t_local, prog):
    """Scene 3 OPAQUE matte thermal resistance schematic (ZERO background bleed-through!)."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dy_slide = int(round(48 * (1.0 - prog)))
    x0, y0, x1, y1 = 56, 514 + dy_slide, 1224, 694 + dy_slide
    a_bg = int(252 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    draw_rr(draw, (x0 + 4, y0 + 5, x1 + 4, y1 + 5), radius=14, fill=(2, 4, 8, int(200 * prog)))
    draw_rr(draw, (x0, y0, x1, y1), radius=14, fill=(7, 11, 19, a_bg), outline=CYAN + (a_tx,), width=2)
    draw.text((x0 + 22, y0 + 14), "THERMAL RESISTANCE NETWORK  (Q = 3.00 W  |  R_ja = 22.93 °C/W)",
              font=F(FONT_MONO_B, 17), fill=CYAN + (a_tx,))

    cy = y0 + 106
    draw.line((x0 + 82, cy, x1 - 82, cy), fill=(108, 134, 160, a_tx), width=3)

    for k in range(8):
        u = ((t_local * 0.42 + k / 8.0) % 1.0)
        px = int(lerp(x0 + 95, x1 - 95, u))
        pcol = AMBER if u < 0.3 else (ORANGE if u < 0.65 else CYAN)
        draw.ellipse((px - 5, cy - 5, px + 5, cy + 5), fill=pcol + (a_tx,))

    draw.ellipse((x0 + 26, cy - 28, x0 + 82, cy + 28), fill=(86, 26, 12, a_bg), outline=AMBER + (a_tx,), width=3)
    draw.text((x0 + 38, cy - 17), "Tj", font=F(FONT_MONO_B, 17), fill=WHITE + (a_tx,))
    draw.text((x0 + 30, cy + 2), "90.8°", font=F(FONT_MONO_B, 14), fill=AMBER + (a_tx,))

    draw.ellipse((x1 - 82, cy - 28, x1 - 26, cy + 28), fill=(12, 34, 58, a_bg), outline=(56, 189, 248, a_tx), width=3)
    draw.text((x1 - 69, cy - 17), "Ta", font=F(FONT_MONO_B, 17), fill=WHITE + (a_tx,))
    draw.text((x1 - 76, cy + 2), "22.0°", font=F(FONT_MONO_B, 14), fill=(125, 211, 252, a_tx))

    draw_rr(draw, (x0 + 132, cy - 26, x0 + 286, cy + 26), radius=8, fill=(38, 28, 10, a_bg), outline=AMBER + (a_tx,), width=2)
    draw.text((x0 + 148, cy - 18), "R_jc  15%", font=F(FONT_MONO_B, 16), fill=AMBER + (a_tx,))
    draw.text((x0 + 148, cy + 2), "3.50 °C/W", font=F(FONT_MONO, 14), fill=SLATE_LT + (a_tx,))

    draw_rr(draw, (x0 + 324, cy - 26, x0 + 478, cy + 26), radius=8, fill=(30, 18, 48, a_bg), outline=PURPLE + (a_tx,), width=2)
    draw.text((x0 + 340, cy - 18), "R_tim  3%", font=F(FONT_MONO_B, 16), fill=PURPLE + (a_tx,))
    draw.text((x0 + 340, cy + 2), "0.60 °C/W", font=F(FONT_MONO, 14), fill=SLATE_LT + (a_tx,))

    bx0, bx1 = x0 + 528, x0 + 792
    draw.line((bx0 - 16, cy, bx0 - 16, cy - 34), fill=ORANGE + (a_tx,), width=3)
    draw.line((bx0 - 16, cy, bx0 - 16, cy + 34), fill=(120, 134, 150, a_tx), width=2)
    draw.line((bx1 + 16, cy - 34, bx1 + 16, cy + 34), fill=ORANGE + (a_tx,), width=3)
    draw.line((bx0 - 16, cy - 34, bx0, cy - 34), fill=ORANGE + (a_tx,), width=3)
    draw.line((bx1, cy - 34, bx1 + 16, cy - 34), fill=ORANGE + (a_tx,), width=3)
    draw.line((bx0 - 16, cy + 34, bx0, cy + 34), fill=(120, 134, 150, a_tx), width=2)
    draw.line((bx1, cy + 34, bx1 + 16, cy + 34), fill=(120, 134, 150, a_tx), width=2)

    draw_rr(draw, (bx0, cy - 56, bx1, cy - 10), radius=8, fill=(52, 24, 10, a_bg), outline=ORANGE + (a_tx,), width=2)
    draw.text((bx0 + 12, cy - 48), "16× R_vias = 9.48 °C/W", font=F(FONT_MONO_B, 15), fill=(255, 195, 120, a_tx))
    draw.text((bx0 + 12, cy - 28), "LOW-R BYPASS  (−25.7°C)", font=F(FONT_MONO_B, 13), fill=GREEN + (a_tx,))

    draw_rr(draw, (bx0, cy + 12, bx1, cy + 56), radius=8, fill=(20, 25, 34, a_bg), outline=(115, 130, 150, a_tx), width=2)
    draw.text((bx0 + 12, cy + 20), "FR-4 R_core = 145.8 °C/W", font=F(FONT_MONO, 14), fill=SLATE + (a_tx,))
    draw.text((bx0 + 12, cy + 38), "High thermal resistance", font=F(FONT_MONO, 12), fill=SLATE_DK + (a_tx,))

    pulse = 0.5 + 0.5 * math.sin(t_local * 6.5)
    draw_rr(draw, (x0 + 848, cy - 36, x0 + 1054, cy + 36), radius=10,
            fill=(int(42 + 28 * pulse), int(26 + 18 * pulse), 8, a_bg),
            outline=AMBER + (a_tx,), width=3)
    draw.text((x0 + 864, cy - 26), "R_conv   56%", font=F(FONT_MONO_B, 18), fill=AMBER + (a_tx,))
    draw.text((x0 + 864, cy - 2), "12.69 °C/W", font=F(FONT_MONO_B, 15), fill=WHITE + (a_tx,))
    draw.text((x0 + 864, cy + 16), "#1 BOTTLENECK", font=F(FONT_MONO_B, 13), fill=(255, 224, 130, a_tx))


def draw_flir_sidebar(overlay, prog):
    """Scene 4 right-side razor-sharp OPAQUE FLIR temperature colorbar."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dx_slide = int(round(36 * (1.0 - prog)))
    x0, y0, x1, y1 = 1138 + dx_slide, 124, 1254 + dx_slide, 594
    a_bg = int(246 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))
    draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=2)
    draw.text((x0 + 14, y0 + 12), "FLIR °C", font=F(FONT_MONO_B, 16), fill=CYAN + (a_tx,))
    bx, by, bw, bh = x0 + 18, y0 + 44, 22, 396
    for dy in range(bh):
        u = 1.0 - dy / float(bh - 1)
        if u < 0.25:
            c = tuple(int(lerp(a, b, u / 0.25)) for a, b in zip((10, 30, 140), (0, 178, 220)))
        elif u < 0.50:
            c = tuple(int(lerp(a, b, (u - 0.25) / 0.25)) for a, b in zip((0, 178, 220), (24, 210, 100)))
        elif u < 0.75:
            c = tuple(int(lerp(a, b, (u - 0.50) / 0.25)) for a, b in zip((24, 210, 100), (255, 162, 0)))
        else:
            c = tuple(int(lerp(a, b, (u - 0.75) / 0.25)) for a, b in zip((255, 162, 0), (230, 32, 32)))
        draw.line((bx, by + dy, bx + bw, by + dy), fill=c + (a_tx,), width=1)
    draw.rectangle((bx, by, bx + bw, by + bh), outline=(220, 235, 250, a_tx), width=1)
    ticks = [(0.96, "115°", CRIMSON), (0.78, "90.8°", AMBER), (0.66, "80.3°", ORANGE), (0.44, "60.4°", GREEN), (0.04, "22.0°", (125, 211, 252))]
    for u, lbl, col in ticks:
        ty = int(by + (1.0 - u) * bh)
        draw.line((bx + bw + 2, ty, bx + bw + 9, ty), fill=col + (a_tx,), width=2)
        draw.text((bx + bw + 12, ty - 8), lbl, font=F(FONT_MONO_B, 14), fill=col + (a_tx,))


def draw_end_card(t_end):
    """Razor-sharp 1920x1080 closing brand CTA card (85.5s .. 90.0s)."""
    img = Image.new("RGBA", (W, H), (8, 13, 21, 255))
    draw = ScaledDraw(img, S)
    grid_ec = blend_bg(CYAN, 0.11, (8, 13, 21))
    for gx in range(0, HUD_LOG_W, 64):
        draw.line((gx, 0, gx, HUD_LOG_H), fill=grid_ec, width=1)
    for gy in range(0, HUD_LOG_H, 64):
        draw.line((0, gy, HUD_LOG_W, gy), fill=grid_ec, width=1)

    # Fast crisp staggered entry (no sluggish 1.5s foggy fade!)
    a1 = snap_ease(0.0, 0.30, t_end)
    a2 = snap_ease(0.22, 0.55, t_end)
    a3 = snap_ease(0.45, 0.78, t_end)

    draw_rr(draw, (170, 118, 1110, 602), radius=24, fill=(10, 17, 28, 255), outline=CYAN + (255,), width=3)
    draw_smt_logo(draw, 586, 152, 108)

    t1 = "SMTinsider PCB Stackup SI/PI Toolkit"
    w1 = int(draw.textlength(t1, font=F(FONT_SANS_B, 38)))
    draw.text(((HUD_LOG_W - w1) // 2, 286 + int(10 * (1 - a1))), t1, font=F(FONT_SANS_B, 38), fill=WHITE + (int(255 * a1),))

    t2 = "THERMAL MANAGEMENT  ·  VIA ARRAY CUTAWAY  ·  INSTANT VERIFICATION"
    w2 = int(draw.textlength(t2, font=F(FONT_MONO_B, 17)))
    draw.text(((HUD_LOG_W - w2) // 2, 344 + int(10 * (1 - a2))), t2, font=F(FONT_MONO_B, 17), fill=TEAL + (int(255 * a2),))

    btn_w = 390
    bx = (HUD_LOG_W - btn_w) // 2
    by = 404 + int(12 * (1 - a2))
    draw_rr(draw, (bx, by, bx + btn_w, by + 64), radius=14,
            fill=(0, 210, 236, int(255 * a2)), outline=WHITE + (int(220 * a2),), width=2)
    tb = "Analyze Your PCB Today"
    wb = int(draw.textlength(tb, font=F(FONT_SANS_B, 25)))
    draw.text(((HUD_LOG_W - wb) // 2, by + 17), tb, font=F(FONT_SANS_B, 25), fill=(6, 16, 26, int(255 * a2)))

    turl = "www.smtinsider.com/tools"
    wurl = int(draw.textlength(turl, font=F(FONT_MONO_B, 26)))
    draw.text(((HUD_LOG_W - wurl) // 2, 508 + int(10 * (1 - a3))), turl, font=F(FONT_MONO_B, 26), fill=AMBER + (int(255 * a3),))

    tfoot = "✓ Tj = 90.8°C (+34.2°C Margin)   ·   ✓ Tb = 60.4°C (< 130°C Tg)   ·   ✓ 16 Thermal Vias (−25.7°C)"
    wf = int(draw.textlength(tfoot, font=F(FONT_MONO, 15)))
    draw.text(((HUD_LOG_W - wf) // 2, 558 + int(8 * (1 - a3))), tfoot, font=F(FONT_MONO, 15), fill=GREEN + (int(250 * a3),))

    return img.convert("RGB")


# ----------------------------------------------------------------------------
# STREAMING NATIVE 1920x1080 3D CLIP READER
# ----------------------------------------------------------------------------
class VideoFrameReader:
    def __init__(self, path, expected_frames):
        self.path = path
        self.expected = expected_frames
        self.proc = None
        self.cur_idx = -1
        self.cur_img = None

    def _open(self):
        cmd = [FFMPEG, "-v", "error", "-i", self.path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        self.cur_idx = -1

    def get_frame(self, idx):
        idx = max(0, min(self.expected - 1, int(idx)))
        if self.proc is None or idx < self.cur_idx:
            self.close()
            self._open()
        frame_bytes = W * H * 3
        while self.cur_idx < idx:
            raw = self.proc.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            self.cur_img = Image.frombytes("RGB", (W, H), raw)
            self.cur_idx += 1
        return self.cur_img if self.cur_img is not None else Image.new("RGB", (W, H), BG_DARK)

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdout.close()
                self.proc.wait(timeout=2)
            except Exception:
                self.proc.kill()
            self.proc = None


# ----------------------------------------------------------------------------
# MASTER NATIVE 1080p FRAME COMPOSER (ZERO Image.blend GHOSTING!)
# ----------------------------------------------------------------------------
def compose_frame(t, s1_reader, s4_reader):
    # ==================== SCENE 1: HOOK & PROBLEM STATEMENT (0.0 .. 16.0s) ====================
    if t < 16.0:
        if t < 8.5:
            base = s1_reader.get_frame(int(t * FPS)).copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)

            # Snappy warning pill "TJ > 115°C?" (0.22s slide-in, locked crisp until 8.22s)
            w_in = snap_ease(1.1, 1.35, t) * (1.0 - snap_ease(8.22, 8.45, t))
            if w_in > 0.02:
                pulse = 0.65 + 0.35 * math.sin(t * 7.5)
                wx, wy, ww, wh = 758, int(128 - 18 * (1.0 - w_in)), 304, 78
                a_w = int(255 * min(1.0, w_in * 1.4))
                draw.line((680, 290, wx + 18, wy + wh - 6), fill=CRIMSON + (a_w,), width=3)
                draw.ellipse((673, 283, 687, 297), fill=AMBER + (a_w,), outline=WHITE + (a_w,), width=2)
                draw_rr(draw, (wx, wy, wx + ww, wy + wh), radius=14,
                        fill=(40, 10, 12, int(248 * min(1.0, w_in * 1.4))),
                        outline=(255, int(68 + 50 * pulse), 48, a_w), width=3)
                draw_thermometer_icon(draw, wx + 36, wy + 36, 1.05, (255, 76, 48, a_w))
                draw.text((wx + 66, wy + 12), "TJ > 115°C?", font=F(FONT_MONO_B, 28), fill=(255, 226, 165, a_w))
                draw.text((wx + 66, wy + 47), "CRITICAL OVERHEAT RISK", font=F(FONT_MONO_B, 14), fill=(255, 110, 95, a_w))

            o1 = snap_ease(0.45, 0.70, t) * (1.0 - snap_ease(8.22, 8.45, t))
            draw_matte_pill(ov, 48, 594, "The Thermal Bottleneck Problem",
                            "Component Power vs. PCB Heat Dissipation", accent=ORANGE, prog=o1)
            base = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
            # Crisp 0.25s CAD aperture open at t=0
            if t < 0.25:
                base = wipe_iris_open(base, snap_ease(0.0, 0.25, t), accent=CYAN)
            return base
        else:
            # 8.5..16.0s: Crisp 0.28s cyan laser wipe -> Title Card -> Snappy lock onto Power & Thermal tab!
            u = t - 8.5  # 0.0 .. 7.5s
            z_tab = snap_ease(4.1, 4.75, u)
            hl = [((1040, 18, 1345, 86), CYAN, z_tab), ((1726, 20, 2100, 84), AMBER, z_tab)] if z_tab > 0.05 else None
            ui = draw_ui_canvas(cooling_mode="Natural Convection", waterfall_step=4, bar_prog=1.0,
                                highlights=hl, focus_dim=0.36 * z_tab)
            cx = lerp(UI_LOG_W * 0.5, 1510.0, z_tab)
            cy = lerp(UI_LOG_H * 0.5, 320.0, z_tab)
            zm = lerp(1.0, 1.92, z_tab)
            frame = camera_crop(ui, cx, cy, zm)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)

            # Crisp OPAQUE Title Card (u: 0.22..3.95s, fast 0.24s slide-in / slide-out)
            tc_p = snap_ease(0.22, 0.46, u) * (1.0 - snap_ease(3.72, 3.98, u))
            if tc_p > 0.02:
                dy = int(round(24 * (1.0 - tc_p)))
                tx0, ty0, tx1, ty1 = 152, 232 + dy, 1128, 466 + dy
                a_bg = int(250 * min(1.0, tc_p * 1.4))
                a_tx = int(255 * min(1.0, tc_p * 1.4))
                draw_rr(draw, (tx0 + 5, ty0 + 6, tx1 + 5, ty1 + 6), radius=20, fill=(2, 4, 8, int(200 * tc_p)))
                draw_rr(draw, (tx0, ty0, tx1, ty1), radius=20, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=3)
                draw_rr(draw, (tx0 + 28, ty0 + 28, tx0 + 36, ty1 - 28), radius=4, fill=AMBER + (a_tx,))
                draw.text((tx0 + 58, ty0 + 30), "SMTINSIDER PCB STACKUP SI/PI TOOLKIT",
                          font=F(FONT_MONO_B, 17), fill=CYAN + (a_tx,))
                draw.text((tx0 + 58, ty0 + 66), "PCB THERMAL MANAGEMENT",
                          font=F(FONT_SANS_B, 44), fill=WHITE + (a_tx,))
                draw.text((tx0 + 58, ty0 + 128), "Mastering Thermal Vias & Cooling Strategies",
                          font=F(FONT_SANS, 26), fill=(255, 206, 128, a_tx))
                draw.text((tx0 + 58, ty0 + 178), "QFN-32 (3.0 W)  ·  16 Thermal Vias  ·  True 3D FLIR Cutaway",
                          font=F(FONT_MONO, 17), fill=SLATE_LT + (a_tx,))

            tb_p = snap_ease(4.55, 4.82, u) * (1.0 - snap_ease(7.22, 7.48, u))
            draw_matte_pill(ov, 640, 588, "Power & Thermal  →  Thermal Management",
                            "Live 4-Layer FR-4 Thermal Solver & 3D Via Cutaway",
                            accent=CYAN, prog=tb_p, align="center")
            frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

            # Razor-sharp 0.28s cyan laser wipe from Scene 1 3D macro (ZERO ghosting!)
            if u < 0.28:
                prev3d = s1_reader.get_frame(254)
                frame = wipe_laser_h(prev3d, frame, snap_ease(0.0, 0.28, u), accent=CYAN)
            return frame

    # ==================== SCENE 2: BOUNDARY CONDITIONS (16.0 .. 34.0s) ====================
    if t < 34.0:
        u = t - 16.0  # 0.0 .. 18.0s
        cool_mode = "Forced Air" if u >= 6.6 else "Natural Convection"
        hs_lit = (u >= 9.3)

        hl = []
        if u < 5.1:
            a = snap_ease(0.25, 0.55, u) * (1.0 - snap_ease(4.8, 5.1, u))
            hl = [((42, 260, 546, 498), CYAN, a)]
        elif u < 12.1:
            a = snap_ease(5.2, 5.5, u) * (1.0 - snap_ease(11.8, 12.1, u))
            if u < 10.2:
                hl = [((604, 192, 1638, 316), CYAN, a), ((606, 386, 862, 482), AMBER, a)]
            else:
                hl = [((1380, 386, 1636, 482), CYAN, a), ((606, 386, 862, 482), AMBER, a)]
        else:
            a = snap_ease(12.2, 12.5, u) * (1.0 - snap_ease(17.7, 18.0, u))
            hl = [((42, 812, 544, 1126), CYAN, a)]

        ui = draw_ui_canvas(cooling_mode=cool_mode, heatsink_lit=hs_lit, waterfall_step=4,
                            bar_prog=1.0, highlights=hl, focus_dim=0.38)

        # Snappy 0.55s CAD precision camera glides -> 100% locked static crystal-clear holds! (zoom <= 2.00!)
        if u < 5.0:
            k = snap_ease(0.0, 0.55, u)
            cx = lerp(1510.0, 480.0, k)
            cy = lerp(320.0, 440.0, k)
            zm = lerp(1.92, 1.98, k)
        elif u < 12.2:
            k = snap_ease(5.0, 5.58, u)
            cx = lerp(480.0, 1120.0, k)
            cy = lerp(440.0, 390.0, k)
            zm = lerp(1.98, 1.88, k)
        else:
            k = snap_ease(12.2, 12.80, u)
            cx = lerp(1120.0, 450.0, k)
            cy = lerp(390.0, 1020.0, k)
            zm = lerp(1.88, 2.00, k)

        frame = camera_crop(ui, cx, cy, zm)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ScaledDraw(ov, S)

        if 5.6 <= u <= 11.0:
            if u < 7.5:
                kc = snap_ease(5.6, 6.45, u)
                mx, my = int(lerp(240, 640, kc)), int(lerp(560, 212, kc))
                cp = clamp((u - 6.6) / 0.45) if u >= 6.6 else 0.0
            else:
                kc = snap_ease(8.3, 9.15, u)
                mx, my = int(lerp(640, 962, kc)), int(lerp(212, 212, kc))
                cp = clamp((u - 9.3) / 0.45) if u >= 9.3 else 0.0
            draw_cursor(draw, mx, my, cp)

        if u < 5.05:
            p = snap_ease(0.55, 0.80, u) * (1.0 - snap_ease(4.78, 5.02, u))
            draw_matte_pill(ov, 1232, 588, "Input: QFN-32 @ 3W",
                            "FR-4 STD (Tg 130°C) · 0.5oz / 1oz Copper", accent=AMBER, prog=p, align="right")
        elif u < 12.15:
            p = snap_ease(5.60, 5.86, u) * (1.0 - snap_ease(11.88, 12.12, u))
            draw_matte_pill(ov, 640, 608, "Cooling: Forced Air (2 m/s) + 16 Thermal Vias",
                            "Al-Fin Heatsink Ready · 12 mil Plated Thermal Via Array", accent=CYAN, prog=p, align="center")
        else:
            p = snap_ease(12.75, 13.02, u) * (1.0 - snap_ease(17.72, 17.98, u))
            draw_matte_pill(ov, 1232, 588, "Live Telemetry: Immediate Junction & Pad Calculations",
                            "Die Tj = 90.8°C  ·  Copper Pad Tc = 80.3°C  ·  Board Tb = 60.4°C", accent=GREEN, prog=p, align="right")

        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 3: THERMAL WATERFALL NETWORK (34.0 .. 53.5s) ====================
    if t < 53.5:
        u = t - 34.0  # 0.0 .. 19.5s
        if u < 2.5:
            wstep = 0
        elif u < 4.3:
            wstep = 1
        elif u < 6.0:
            wstep = 2
        elif u < 7.8:
            wstep = 3
        elif u < 9.5:
            wstep = 4
        else:
            wstep = 5

        bprog = smoother(5.0, 10.2, u)
        bpulse = (0.5 + 0.5 * math.sin(u * 6.8)) * snap_ease(10.2, 10.8, u)
        hl = [((584, 624, 1656, 1416), AMBER if u > 10.5 else CYAN, snap_ease(0.2, 0.55, u))]

        ui = draw_ui_canvas(cooling_mode="Forced Air", heatsink_lit=True, waterfall_step=wstep,
                            bar_prog=bprog, bottleneck_pulse=bpulse, highlights=hl, focus_dim=0.45)

        k_in = snap_ease(0.0, 0.60, u)
        k_sch = snap_ease(11.55, 12.10, u)
        cx = lerp(450.0, 1120.0, k_in)
        cy = lerp(1020.0, 1018.0, k_in) + lerp(0.0, 96.0, k_sch)
        zm = lerp(2.00, 1.82, k_in) + lerp(0.0, -0.14, k_sch)
        frame = camera_crop(ui, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if u < 10.75:
            p1 = snap_ease(0.70, 0.96, u) * (1.0 - snap_ease(10.45, 10.72, u))
            draw_matte_pill(ov, 48, 26, "Heat Flow Path: 3.00W  |  Total R_ja: 22.93 °C/W",
                            "Die 90.8°C  →  Pad 80.3°C  →  PCB 60.4°C  →  Ambient 22.0°C", accent=CYAN, prog=p1, slide_y=-18)
        else:
            p2 = snap_ease(10.80, 11.06, u) * (1.0 - snap_ease(19.15, 19.45, u))
            draw_matte_pill(ov, 48, 22, "Thermal Bottleneck Identified: Board-to-Ambient (56%)",
                            "Thermal Vias Bypass FR-4 Resistance!  (Vias save −25.7°C)", accent=AMBER, prog=p2, slide_y=-18)

        sch_p = snap_ease(11.80, 12.12, u) * (1.0 - snap_ease(19.15, 19.45, u))
        draw_thermal_schematic_overlay(ov, u - 11.8, sch_p)

        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 4: 3D THERMAL STUDIO & CUTAWAY (53.5 .. 71.8s) ====================
    if t < 71.8:
        u = t - 53.5  # 0.0 .. 18.3s
        base = s4_reader.get_frame(int(u * FPS)).copy()

        # Razor-sharp 0.30s expanding CAD viewport frame reveal (ZERO Image.blend ghosting / upscaling!)
        if u < 0.30:
            ui = draw_ui_canvas(cooling_mode="Forced Air", heatsink_lit=True, waterfall_step=5, bar_prog=1.0)
            ui_full = camera_crop(ui, UI_LOG_W * 0.5, UI_LOG_H * 0.5, 1.0)
            return wipe_viewport_expand(ui_full, base, snap_ease(0.0, 0.30, u), accent=CYAN)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ScaledDraw(ov, S)

        hud_p = snap_ease(0.32, 0.58, u) * (1.0 - snap_ease(17.95, 18.25, u))
        draw_matte_pill(ov, 36, 26, "3D PCB Thermal Studio & Via Array Cutaway",
                        "QFN-32 (3.00 W)  ·  4-Layer FR-4  ·  16× Plated Thermal Vias", accent=CYAN, prog=hud_p, slide_y=-18)

        cut_on = (u >= 3.8)
        if hud_p > 0.02:
            dy = int(round(-16 * (1.0 - hud_p)))
            bx0, by0, bx1, by1 = 918, 28 + dy, 1246, 78 + dy
            c_col = CYAN if cut_on else SLATE
            a_bg = int(248 * min(1.0, hud_p * 1.4))
            a_tx = int(255 * min(1.0, hud_p * 1.4))
            fill_btn = (12, 34, 46, a_bg) if cut_on else (10, 16, 24, a_bg)
            draw_rr(draw, (bx0, by0, bx1, by1), radius=12, fill=fill_btn, outline=c_col + (a_tx,), width=2)
            draw.ellipse((bx0 + 18, by0 + 17, bx0 + 34, by0 + 33),
                         fill=(GREEN if cut_on else SLATE_DK) + (a_tx,))
            lbl = "CUTAWAY VIEW: ACTIVE" if cut_on else "CUTAWAY VIEW: OFF"
            draw.text((bx0 + 46, by0 + 15), lbl, font=F(FONT_MONO_B, 18), fill=WHITE + (a_tx,))

        if 2.8 <= u <= 4.5:
            kc = snap_ease(2.8, 3.65, u)
            mx, my = int(lerp(820, 1060, kc)), int(lerp(240, 54, kc))
            cp = clamp((u - 3.8) / 0.45) if u >= 3.8 else 0.0
            draw_cursor(draw, mx, my, cp)

        draw_flir_sidebar(ov, hud_p)

        if 4.2 <= u < 9.75:
            p = snap_ease(4.25, 4.52, u) * (1.0 - snap_ease(9.45, 9.72, u))
            draw_matte_pill(ov, 36, 614, "3D Via Array Cutaway",
                            "Low-R_th Copper Conduits Bridging Through FR-4 (k = 0.30 W/m·K)", accent=ORANGE, prog=p)
        elif 9.8 <= u < 18.0:
            p = snap_ease(9.85, 10.12, u) * (1.0 - snap_ease(17.70, 17.98, u))
            draw_matte_pill(ov, 36, 614, "FLIR Heat Mapping: Tj = 90.8°C  |  Tb = 60.4°C",
                            "3D Convection Vectors & 2 m/s Forced Air Streamlines", accent=AMBER, prog=p)

        return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 5: VERIFICATION & TAKEAWAYS (71.8 .. 90.0s) ====================
    u = t - 71.8  # 0.0 .. 18.2s
    if u >= 13.7:
        ec_t = u - 13.7
        ec = draw_end_card(ec_t)
        # Razor-sharp 0.32s vertical center-split CAD shutter reveal (ZERO muddy dissolve!)
        if ec_t < 0.32:
            ui_ov = draw_ui_canvas(cooling_mode="Forced Air", heatsink_lit=True, waterfall_step=5,
                                   bar_prog=1.0, pass_pulse1=0.8, pass_pulse2=0.8)
            full_ui = camera_crop(ui_ov, UI_LOG_W * 0.5, UI_LOG_H * 0.5, 1.0)
            return wipe_center_split(full_ui, ec, snap_ease(0.0, 0.32, ec_t), accent=CYAN)
        return ec

    p1 = (0.55 + 0.45 * math.sin(u * 5.8)) * snap_ease(1.0, 1.4, u)
    p2 = (0.55 + 0.45 * math.sin((u - 1.2) * 5.8)) * snap_ease(4.4, 4.8, u)
    hl = [((1676, 876, 2536, 1416), GREEN, snap_ease(0.2, 0.55, u) * (1.0 - snap_ease(10.0, 10.6, u)))]

    ui = draw_ui_canvas(cooling_mode="Forced Air", heatsink_lit=True, waterfall_step=5, bar_prog=1.0,
                        pass_pulse1=p1, pass_pulse2=p2, highlights=hl,
                        focus_dim=0.42 * (1.0 - snap_ease(10.0, 10.7, u)))

    if u < 10.0:
        # Locked immediately on Design Verification (zoom <= 2.00 = 1:1 native 1080p!)
        k_in = snap_ease(0.0, 0.50, u)
        cx = lerp(2100.0, 2080.0, k_in)
        cy = lerp(1030.0, 1070.0, k_in)
        zm = lerp(2.00, 1.98, k_in)
    else:
        # Crisp 0.85s pullback to full 4K->1080p supersampled overview!
        k_out = snap_ease(10.0, 10.85, u)
        cx = lerp(2080.0, UI_LOG_W * 0.5, k_out)
        cy = lerp(1070.0, UI_LOG_H * 0.5, k_out)
        zm = lerp(1.98, 1.0, k_out)

    frame = camera_crop(ui, cx, cy, zm)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if u < 9.95:
        a1 = snap_ease(0.95, 1.22, u) * (1.0 - snap_ease(9.65, 9.92, u))
        a2 = snap_ease(4.45, 4.72, u) * (1.0 - snap_ease(9.65, 9.92, u))
        draw_matte_pill(ov, 36, 18, "✓ Junction Margin: +34.2°C Safe",
                        "Tj = 90.8°C vs 125°C Max Spec · P_max = 4.49 W", accent=GREEN, prog=a1, slide_y=-18)
        draw_matte_pill(ov, 1244, 18, "✓ Laminate Temp: 60.4°C < 130°C Tg",
                        "69.6°C IPC-4101 Delamination Margin on FR-4 STD", accent=TEAL, prog=a2, align="right", slide_y=-18)
    else:
        sa = snap_ease(10.95, 11.22, u) * (1.0 - snap_ease(13.42, 13.68, u))
        draw_matte_pill(ov, 640, 594, "Design Verified  •  Safe Operating Margin",
                        "SMTinsider PCB Stackup SI/PI Toolkit  ·  Validate Before Routing a Single Trace",
                        accent=GREEN, prog=sa, align="center")

    frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # Crisp 0.28s emerald right-to-left laser wipe out of Scene 4 3D Cutaway (ZERO ghosting!)
    if u < 0.28:
        prev4 = s4_reader.get_frame(548)
        frame = wipe_laser_h(prev4, frame, snap_ease(0.0, 0.28, u), accent=GREEN, reverse=True)
    return frame


def run_preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s1 = VideoFrameReader(os.path.join(WORKDIR, "scene1_3d.mp4"), 255)
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 549)
    # 10 full-res 1920x1080 keyframes including MID-TRANSITION frames to verify ZERO blur/ghosting!
    shots = [
        ("kf01_s1_macro.jpg", 3.2),
        ("kf02_trans_laser1.jpg", 8.60),   # Mid cyan laser wipe S1 -> Title/UI
        ("kf03_s1_title.jpg", 10.6),
        ("kf04_s2_cooling.jpg", 23.2),
        ("kf05_s3_schematic.jpg", 47.8),
        ("kf06_trans_expand.jpg", 53.62),  # Mid expanding 3D viewport reveal S3 -> S4
        ("kf07_s4_cutaway.jpg", 66.5),
        ("kf08_trans_laser2.jpg", 71.90),  # Mid emerald laser wipe S4 -> S5
        ("kf09_s5_verify.jpg", 78.0),
        ("kf10_trans_shutter.jpg", 85.62), # Mid vertical split shutter S5 -> End Card
        ("kf11_s5_endcard.jpg", 88.0),
    ]
    for fn, ts in shots:
        im = compose_frame(ts, s1, s4)
        p = os.path.join(out_dir, fn)
        im.save(p, quality=96)
        print(f"  [preview 1080p] {p} (t={ts:.2f}s)")
    s1.close()
    s4.close()


def run_render(out_mp4):
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    s1 = VideoFrameReader(os.path.join(WORKDIR, "scene1_3d.mp4"), 255)
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 549)
    audio_wav = os.path.join(WORKDIR, "master_audio.wav")

    # Broadcast 1080p master encode: High Profile, CRF 15, aq-mode=3, deblock=-1,-1 (preserves razor-sharp UI text & CAD lines!)
    cmd = [
        FFMPEG, "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
        "-preset", "medium", "-crf", "15",
        "-x264-params", "aq-mode=3:deblock=-1,-1",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "224k", "-ar", "44100",
        "-movflags", "+faststart",
        "-shortest",
        out_mp4,
    ]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(TOTAL_FRAMES):
        t = f / float(FPS)
        im = compose_frame(t, s1, s4)
        enc.stdin.write(im.tobytes())
        if (f + 1) % 300 == 0 or f + 1 == TOTAL_FRAMES:
            print(f"[compose_video_1080p] {f + 1}/{TOTAL_FRAMES} frames ({100.0 * (f + 1) / TOTAL_FRAMES:.1f}%)",
                  file=sys.stderr, flush=True)
    enc.stdin.close()
    ret = enc.wait()
    s1.close()
    s4.close()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"[compose_video_1080p] Done -> {out_mp4}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", metavar="DIR")
    ap.add_argument("--render", metavar="MP4")
    args = ap.parse_args()
    if args.preview:
        run_preview(args.preview)
    elif args.render:
        run_render(args.render)
    else:
        ap.print_help()
