#!/usr/bin/env python3
"""
SMTInsider — Ohm's Law & Interactive 3D Circuit Lab
96.00s (2,880 frames @ 1920x1080 Full HD 30fps) Razor-Sharp Broadcast Compositor.

Combines:
  - Authentic 4K (3840x2160) real SMTInsider app capture (LANCZOS, zoom <= 2.0 -> 1:1 native 1080p!)
  - Native 1920x1080 C++17+OpenMP 3D Studio PBR Evaluation PCBs (LED Bias, R Parallel, 50-Ohm RF PI Atten)
  - Hard-edge CAD graphic transitions (ZERO blurry Image.blend cross-dissolves!)
  - Sub-pixel calibrated live animated chart sweep & opaque matte engineering HUD overlays.

Usage:
  python3 compose_video.py --preview /tmp/ohm_prev_hd
  python3 compose_video.py --render  demos/smtinsider_ohms_law/smtinsider_ohms_law_explainer.mp4
"""
import argparse
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
UI_W, UI_H = 3840, 2160
HUD_LOG_W, HUD_LOG_H = 1280, 720
S = 1.5  # Exact 1.5x scaling from 1280x720 logical HUD -> native 1920x1080

FPS = 30
DUR = 96.0
TOTAL_FRAMES = int(DUR * FPS)  # 2880

FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/ohm_vid"

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# Brand & Circuit Lab Palette
BG_DARK = (12, 16, 23)
CYAN = (0, 229, 255)
TEAL = (83, 209, 204)
AMBER = (255, 168, 20)
ORANGE = (255, 92, 24)
CRIMSON = (239, 68, 68)
GREEN = (34, 230, 128)
BLUE = (56, 189, 248)
PURPLE = (168, 118, 255)
WHITE = (244, 248, 252)
SLATE_LT = (196, 210, 226)
SLATE = (138, 158, 180)
SLATE_DK = (82, 98, 118)

_FONT_CACHE = {}


def F(path, size):
    px = max(1, int(round(size * S)))
    k = (path, px)
    if k not in _FONT_CACHE:
        _FONT_CACHE[k] = ImageFont.truetype(path, px)
    return _FONT_CACHE[k]


def F4K(path, size_4k):
    px = max(1, int(round(size_4k)))
    k = (path, px)
    if k not in _FONT_CACHE:
        _FONT_CACHE[k] = ImageFont.truetype(path, px)
    return _FONT_CACHE[k]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def snap_ease(a, b, x):
    """Fast confident exponential ease-out -> razor-sharp static lock."""
    t = clamp((x - a) / max(1e-6, b - a))
    return 1.0 - (1.0 - t) ** 4


def smoother(a, b, x):
    t = clamp((x - a) / max(1e-6, b - a))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def blend_bg(color, frac, base=(8, 13, 21)):
    return (
        int(base[0] * (1.0 - frac) + color[0] * frac),
        int(base[1] * (1.0 - frac) + color[1] * frac),
        int(base[2] * (1.0 - frac) + color[2] * frac),
        255,
    )


class ScaledDraw:
    """Native 1.5x drawing proxy (logical 1280x720 -> razor-sharp 1920x1080)."""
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
        self._d.rectangle(self._box(box), fill=fill, outline=outline, width=max(1, int(round(width * self.s))))

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        self._d.rounded_rectangle(self._box(box), radius=max(0, int(round(radius * self.s))),
                                  fill=fill, outline=outline, width=max(1, int(round(width * self.s))))

    def ellipse(self, box, fill=None, outline=None, width=1):
        self._d.ellipse(self._box(box), fill=fill, outline=outline, width=max(1, int(round(width * self.s))))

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
        return self._d.textlength(text, font=font) / self.s


def draw_rr(draw, box, radius, fill=None, outline=None, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_smt_logo(draw, x, y, size):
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


# ----------------------------------------------------------------------------
# RAZOR-SHARP HARD-EDGE CAD TRANSITIONS (ZERO Image.blend GHOSTING!)
# ----------------------------------------------------------------------------
def wipe_laser_h(img_a, img_b, k, accent=CYAN, reverse=False):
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
    out[:, max(0, cut - 3):min(W, cut + 3)] = accent
    out[:, max(0, cut - 1):min(W, cut + 1)] = (238, 253, 255)
    return Image.fromarray(out, "RGB")


def wipe_iris_open(img_b, k, accent=CYAN):
    k = clamp(k)
    if k >= 0.999:
        return img_b
    b = np.asarray(img_b)
    out = np.full_like(b, (6, 10, 16))
    half = int(round((W * 0.5) * k))
    x0, x1 = max(0, W // 2 - half), min(W, W // 2 + half)
    if x1 > x0:
        out[:, x0:x1] = b[:, x0:x1]
        out[:, max(0, x0 - 2):min(W, x0 + 2)] = accent
        out[:, max(0, x1 - 2):min(W, x1 + 2)] = accent
    return Image.fromarray(out, "RGB")


def wipe_center_split(img_a, img_b, k, accent=CYAN):
    k = clamp(k)
    if k <= 0.001:
        return img_a
    if k >= 0.999:
        return img_b
    a = np.asarray(img_a)
    b = np.asarray(img_b)
    out = a.copy()
    half = int(round((H * 0.5) * k))
    y0, y1 = max(0, H // 2 - half), min(H, H // 2 + half)
    if y1 > y0:
        out[y0:y1, :] = b[y0:y1, :]
        out[max(0, y0 - 2):min(H, y0 + 2), :] = accent
        out[max(0, y1 - 2):min(H, y1 + 2), :] = accent
    return Image.fromarray(out, "RGB")


def wipe_viewport_expand(ui_frame, s4_frame, k, accent=CYAN):
    """Expands directly out of the REAL 3D Viewport rect inside image-50.png -> full 1920x1080!"""
    k = clamp(k)
    if k <= 0.001:
        return ui_frame
    if k >= 0.999:
        return s4_frame
    # Exact 1080p screen coords of the 3D Ohm's Law viewport inside app_4k.png (2214,182..3832,1764 / 2)
    sx0, sy0, sx1, sy1 = 1107, 91, 1916, 882
    x0 = int(round(lerp(sx0, 0, k)))
    y0 = int(round(lerp(sy0, 0, k)))
    x1 = int(round(lerp(sx1, W, k)))
    y1 = int(round(lerp(sy1, H, k)))
    bw, bh = max(4, x1 - x0), max(4, y1 - y0)
    out = ui_frame.copy()
    out.paste(s4_frame.resize((bw, bh), Image.Resampling.LANCZOS), (x0, y0))
    ImageDraw.Draw(out).rectangle((x0, y0, x1 - 1, y1 - 1), outline=accent, width=4)
    return out


# ----------------------------------------------------------------------------
# REAL 4K APP SCREENSHOT + CRISP 4K SPOTLIGHT & ANIMATED CHART SWEEP OVERLAYS
# ----------------------------------------------------------------------------
_APP_4K_BASE = None
_SPOTLIGHT_CACHE = {"key": None, "img": None}


def get_app_4k():
    global _APP_4K_BASE
    if _APP_4K_BASE is None:
        _APP_4K_BASE = Image.open(os.path.join(WORKDIR, "app_4k.png")).convert("RGBA")
    return _APP_4K_BASE


def render_app_4k_view(highlights=None, focus_dim=0.0, chart_sweep_v=None):
    """Composites crisp 4K spotlights and/or sub-pixel live chart crosshair onto the REAL 4K app screenshot."""
    hl_key = tuple((r, c, round(a, 2)) for (r, c, a) in highlights) if highlights else None
    sw_key = None if chart_sweep_v is None else round(chart_sweep_v, 3)
    ckey = (hl_key, round(focus_dim, 2), sw_key)
    if _SPOTLIGHT_CACHE["key"] == ckey and _SPOTLIGHT_CACHE["img"] is not None:
        return _SPOTLIGHT_CACHE["img"]

    img = get_app_4k().copy()

    # Crisp spotlight dimming outside highlighted real UI panels
    if highlights and focus_dim > 0.01:
        dim_layer = Image.new("RGBA", (UI_W, UI_H), (3, 6, 12, int(255 * focus_dim)))
        dd = ImageDraw.Draw(dim_layer, "RGBA")
        for (rect, hcol, halpha) in highlights:
            dd.rounded_rectangle(rect, radius=24, fill=(0, 0, 0, 0))
        img = Image.alpha_composite(img, dim_layer)

        glow_layer = Image.new("RGBA", (UI_W, UI_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow_layer, "RGBA")
        for (rect, hcol, halpha) in highlights:
            x0, y0, x1, y1 = rect
            gd.rounded_rectangle((x0 - 5, y0 - 5, x1 + 5, y1 + 5), radius=26,
                                 outline=hcol + (int(110 * halpha),), width=12)
            gd.rounded_rectangle(rect, radius=24, outline=hcol + (int(255 * halpha),), width=6)
        img = Image.alpha_composite(img, glow_layer)

    # Sub-pixel calibrated live sweep crosshair riding the REAL plotted curves in app_4k.png!
    # Calibrated against app_4k.png: x(1.4V)=602, x(20.0V)=2036 (77.10 px/V),
    # y_bot=1983 (0 mA / 0 mW), 32.64 px/mA, 1.92 px/mW (250mW dashed line = y 1503!).
    if chart_sweep_v is not None:
        vs = clamp(chart_sweep_v, 1.4, 20.0)
        ov4 = Image.new("RGBA", (UI_W, UI_H), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(ov4, "RGBA")
        x_pt = int(round(602.0 + (vs - 1.4) * 77.10))
        i_ma = max(0.0, (vs - 2.0) / 1.0)            # R = 1000 Ohm, Vf = 2.0V
        p_mw = (max(0.0, vs - 2.0) ** 2) / 1.0       # mW
        y_i = int(round(1983.0 - i_ma * 32.64))
        y_p = int(round(1983.0 - p_mw * 1.92))

        # Highlight 0805 (125mW) horizontal marker line when approaching/passing 125mW
        y_0805 = int(round(1983.0 - 125.0 * 1.92))  # y = 1743
        if p_mw >= 110.0:
            d4.line((602, y_0805, 2036, y_0805), fill=AMBER + (185,), width=4)
            d4.rounded_rectangle((618, y_0805 - 44, 916, y_0805 - 6), radius=8,
                                 fill=(36, 22, 6, 248), outline=AMBER + (255,), width=3)
            d4.text((632, y_0805 - 38), "0805 Limit: 125 mW", font=F4K(FONT_MONO_B, 22), fill=AMBER + (255,))

        # Highlight 1206 (250mW) horizontal marker line at y=1503 when approaching/passing 250mW
        if p_mw >= 230.0:
            d4.line((602, 1503, 2036, 1503), fill=CRIMSON + (230,), width=5)
            d4.rounded_rectangle((618, 1454, 926, 1494), radius=8,
                                 fill=(46, 10, 12, 248), outline=CRIMSON + (255,), width=3)
            d4.text((632, 1461), "1206 Limit: 250 mW!", font=F4K(FONT_MONO_B, 22), fill=(255, 195, 195, 255))

        # Crisp vertical live sweep crosshair
        d4.line((x_pt, 1326, x_pt, 1986), fill=CYAN + (210,), width=4)

        # Glowing points locked onto the real cyan (Current) & gold (Power) curves!
        d4.ellipse((x_pt - 15, y_i - 15, x_pt + 15, y_i + 15), fill=CYAN + (255,), outline=WHITE + (255,), width=4)
        p_col = CRIMSON if p_mw >= 249.5 else (AMBER if p_mw >= 124.5 else (255, 190, 50))
        d4.ellipse((x_pt - 15, y_p - 15, x_pt + 15, y_p + 15), fill=p_col + (255,), outline=WHITE + (255,), width=4)

        # Opaque floating live telemetry readout pill pinned beside the crosshair
        if p_mw >= 249.5:
            tag, tcol = "EXCEEDS 1206 (250 mW)!", CRIMSON
        elif p_mw >= 124.5:
            tag, tcol = "EXCEEDS 0805 -> USE 1206", AMBER
        elif abs(vs - 12.0) < 0.7:
            tag, tcol = "DESIGN PT: 12V (2x SAFE)", GREEN
        else:
            tag, tcol = "SAFE OPERATING REGION", CYAN

        bw, bh = 415, 130
        bx = x_pt + 24 if x_pt < 1560 else (x_pt - bw - 24)
        by = max(1332, min(y_i, y_p) - 50)
        if by + bh > 1950:
            by = 1950 - bh
        d4.rounded_rectangle((bx + 5, by + 6, bx + bw + 5, by + bh + 6), radius=14, fill=(2, 4, 8, 200))
        d4.rounded_rectangle((bx, by, bx + bw, by + bh), radius=14, fill=(7, 12, 20, 250), outline=tcol + (255,), width=4)
        d4.text((bx + 18, by + 12), f"Supply +V = {vs:5.2f} V", font=F4K(FONT_MONO_B, 25), fill=WHITE + (255,))
        d4.text((bx + 18, by + 48), f"If = {i_ma:4.1f} mA  |  P = {p_mw:5.1f} mW", font=F4K(FONT_MONO_B, 22), fill=CYAN + (255,))
        d4.text((bx + 18, by + 84), tag, font=F4K(FONT_MONO_B, 21), fill=tcol + (255,))

        img = Image.alpha_composite(img, ov4)

    res = img.convert("RGB")
    _SPOTLIGHT_CACHE["key"] = ckey
    _SPOTLIGHT_CACHE["img"] = res
    return res


def camera_crop_4k(img_4k, cx, cy, zoom):
    """Razor-sharp LANCZOS crop from TRUE 4K (3840x2160) -> 1920x1080 (zoom <= 2.00 = ZERO upscaling!)."""
    zoom = min(2.0, max(1.0, float(zoom)))
    vw = UI_W / zoom
    vh = UI_H / zoom
    x0 = clamp(cx - vw * 0.5, 0.0, UI_W - vw)
    y0 = clamp(cy - vh * 0.5, 0.0, UI_H - vh)
    box = (int(round(x0)), int(round(y0)), int(round(x0 + vw)), int(round(y0 + vh)))
    cropped = img_4k.crop(box)
    if cropped.size == (W, H):
        return cropped
    return cropped.resize((W, H), Image.Resampling.LANCZOS)


# ----------------------------------------------------------------------------
# OPAQUE MATTE STUDIO HUD OVERLAYS (ZERO SEMI-TRANSPARENT TEXT BLEED-THROUGH!)
# ----------------------------------------------------------------------------
def draw_cursor(draw, x, y, click_prog=0.0):
    if click_prog > 0.01:
        r = 10 + 34 * click_prog
        al = int(240 * (1.0 - click_prog))
        draw.ellipse((x - r, y - r, x + r, y + r), outline=CYAN + (al,), width=3)
    pts = [(x, y), (x, y + 26), (x + 7, y + 20), (x + 13, y + 31), (x + 17, y + 29), (x + 11, y + 18), (x + 20, y + 18)]
    draw.polygon(pts, fill=WHITE + (255,), outline=(12, 18, 28, 255))
    draw.line(pts + [pts[0]], fill=(12, 18, 28, 255), width=2)


def draw_matte_pill(overlay, x, y, title, subtitle=None, accent=CYAN, prog=1.0, align="left", slide_y=18):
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
    y = int(round(y + slide_y * (1.0 - prog)))
    a_bg = int(250 * min(1.0, prog * 1.4))
    a_ln = int(255 * min(1.0, prog * 1.4))
    draw_rr(draw, (x + 3, y + 4, x + pw + 3, y + ph + 4), radius=12, fill=(2, 5, 10, int(185 * prog)))
    draw_rr(draw, (x, y, x + pw, y + ph), radius=12, fill=(8, 13, 21, a_bg), outline=accent + (a_ln,), width=2)
    draw_rr(draw, (x + 6, y + 8, x + 12, y + ph - 8), radius=3, fill=accent + (a_ln,))
    draw.text((x + 24, y + (10 if subtitle else 9)), title, font=ft, fill=WHITE + (a_ln,))
    if subtitle:
        draw.text((x + 24, y + 39), subtitle, font=fs, fill=accent + (a_ln,))


def draw_nine_topologies_overlay(overlay, prog, t_local):
    """Scene 3 OPAQUE 9-Topology Engineering Matrix (all verified calcOhmsLaw values!)."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dy = int(round(52 * (1.0 - prog)))
    x0, y0, x1, y1 = 46, 446 + dy, 1234, 694 + dy
    a_bg = int(252 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    draw_rr(draw, (x0 + 4, y0 + 5, x1 + 4, y1 + 5), radius=14, fill=(2, 4, 8, int(210 * prog)))
    draw_rr(draw, (x0, y0, x1, y1), radius=14, fill=(7, 11, 19, a_bg), outline=CYAN + (a_tx,), width=2)
    draw.text((x0 + 22, y0 + 14), "9 INTEGRATED CIRCUIT TOPOLOGIES  ·  LIVE MATH + DEDICATED 3D EVALUATION PCBs",
              font=F(FONT_MONO_B, 16), fill=CYAN + (a_tx,))

    items = [
        ("1 · LED Bias", "R = 1000 Ω (E24) · Min 1206", "6 LED dies (IR→White)", AMBER),
        ("2 · R Series", "R_tot = 1790.0 Ω · ΔV drops", "100 + 220 + 470 + 1000 Ω", ORANGE),
        ("3 · R Parallel", "R_par = 56.6 Ω · I splits", "Dual-bus Kirchhoff flow", ORANGE),
        ("4 · PI Atten (6 dB)", "R1 150 Ω || R2 37.4 Ω (E96)", "50 Ω RF · SMA · Vout 50.1%", CYAN),
        ("5 · T Atten (6 dB)", "R1 16.5 Ω · R2 66.5 Ω (E96)", "50 Ω RF matched network", CYAN),
        ("6 · C Series", "C_ser = 5.66 nF (10..100 nF)", "MLCC ceramic array", TEAL),
        ("7 · C Parallel", "C_par = 179.0 nF (10..100 nF)", "Dual-bus E-field view", TEAL),
        ("8 · L Series", "L_ser = 179.0 µH (10..100 µH)", "Helical Cu solenoids", PURPLE),
        ("9 · L Parallel", "L_par = 5.66 µH (10..100 µH)", "Dual-bus B-field view", PURPLE),
    ]
    active_idx = int((t_local * 1.45) % 9)
    cw, ch = 374, 58
    for idx, (title, val, sub, col) in enumerate(items):
        ci = idx % 3
        ri = idx // 3
        cx0 = x0 + 22 + ci * (cw + 12)
        cy0 = y0 + 46 + ri * (ch + 10)
        is_hi = (idx == active_idx)
        bgc = blend_bg(col, 0.22 if is_hi else 0.08, (9, 14, 22))
        draw_rr(draw, (cx0, cy0, cx0 + cw, cy0 + ch), radius=9,
                fill=(bgc[0], bgc[1], bgc[2], a_bg),
                outline=col + (a_tx if is_hi else int(155 * min(1.0, prog * 1.4)),),
                width=3 if is_hi else 2)
        draw.text((cx0 + 12, cy0 + 8), title, font=F(FONT_MONO_B, 15), fill=col + (a_tx,))
        draw.text((cx0 + 12, cy0 + 30), val, font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))


def draw_s4_mini_schematic(overlay, board_idx, u_local, prog):
    """Scene 4 top-right razor-sharp live mini schematic & telemetry badge matching the active 3D PCB!"""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dx = int(round(24 * (1.0 - prog)))
    x0, y0, x1, y1 = 852 + dx, 20, 1254 + dx, 168
    a_bg = int(248 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    if board_idx == 0:
        # Active LED color synced with render_3d.cpp evalScene4
        if u_local < 1.8:
            die_lbl, vf_lbl, dcol, r_lbl = "RED", "2.0V", CRIMSON, "1000 Ω (102)"
        elif u_local < 3.7:
            die_lbl, vf_lbl, dcol, r_lbl = "GREEN", "2.2V", GREEN, "980 Ω (E24 1k)"
        elif u_local < 5.6:
            die_lbl, vf_lbl, dcol, r_lbl = "BLUE", "3.1V", BLUE, "890 Ω (E24 910)"
        else:
            die_lbl, vf_lbl, dcol, r_lbl = "WHITE", "3.2V", WHITE, "880 Ω (E24 910)"

        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=dcol + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 12), f"SCHEMATIC · LED BIAS ({die_lbl})", font=F(FONT_MONO_B, 14), fill=dcol + (a_tx,))
        draw.text((x0 + 16, y0 + 34), f"Supply +12.0V  |  Target If = 10.0 mA", font=F(FONT_MONO, 13), fill=SLATE_LT + (a_tx,))
        # Crisp vector schematic: +12V -> [R 102] -> |>| LED -> GND
        cy = y0 + 88
        draw.line((x0 + 28, cy, x1 - 34, cy), fill=AMBER + (a_tx,), width=2)
        draw.text((x0 + 14, cy - 22), "+12V", font=F(FONT_MONO_B, 12), fill=CRIMSON + (a_tx,))
        draw_rr(draw, (x0 + 88, cy - 15, x0 + 186, cy + 15), radius=5, fill=(38, 26, 10, a_bg), outline=AMBER + (a_tx,), width=2)
        draw.text((x0 + 108, cy - 8), "R 102", font=F(FONT_MONO_B, 13), fill=AMBER + (a_tx,))
        # LED diode symbol
        draw.polygon([(x0 + 236, cy - 14), (x0 + 236, cy + 14), (x0 + 262, cy)], fill=dcol + (a_tx,), outline=WHITE + (a_tx,))
        draw.line((x0 + 264, cy - 14, x0 + 264, cy + 14), fill=WHITE + (a_tx,), width=3)
        draw.text((x1 - 54, cy - 22), "GND", font=F(FONT_MONO_B, 12), fill=BLUE + (a_tx,))
        draw.text((x0 + 16, y0 + 118), f"Die: {die_lbl} ({vf_lbl}) · R = {r_lbl}",
                  font=F(FONT_MONO_B, 13), fill=WHITE + (a_tx,))

    elif board_idx == 1:
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=ORANGE + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 12), "SCHEMATIC · R PARALLEL (4-BRANCH)", font=F(FONT_MONO_B, 14), fill=ORANGE + (a_tx,))
        draw.text((x0 + 16, y0 + 36), "R_par = 56.6 Ω  ·  I_tot = 212.1 mA", font=F(FONT_MONO_B, 14), fill=WHITE + (a_tx,))
        # Branch current breakdown bar list
        branches = [("R1 100 Ω (101)", "120 mA (56%)", AMBER), ("R2 220 Ω (221)", "54.5 mA (26%)", ORANGE),
                    ("R3 470 Ω (471)", "25.5 mA (12%)", CYAN), ("R4 1000 Ω (102)", "12.0 mA (6%)", TEAL)]
        for bi, (bl, iv, bc) in enumerate(branches):
            by = y0 + 64 + bi * 21
            draw.text((x0 + 16, by), bl, font=F(FONT_MONO, 13), fill=SLATE_LT + (a_tx,))
            draw.text((x0 + 186, by), iv, font=F(FONT_MONO_B, 13), fill=bc + (a_tx,))

    else:
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 12), "SCHEMATIC · 50 Ω RF PI ATTENUATOR", font=F(FONT_MONO_B, 14), fill=CYAN + (a_tx,))
        draw.text((x0 + 16, y0 + 36), "Atten = 6.0 dB  |  Z0 = 50 Ω  |  Vout = 50.1%", font=F(FONT_MONO_B, 13), fill=GREEN + (a_tx,))
        # Crisp PI resistor network diagram
        cy = y0 + 82
        draw.line((x0 + 30, cy, x1 - 30, cy), fill=CYAN + (a_tx,), width=2)
        draw.line((x0 + 95, cy, x0 + 95, cy + 44), fill=SLATE_LT + (a_tx,), width=2)
        draw.line((x0 + 275, cy, x0 + 275, cy + 44), fill=SLATE_LT + (a_tx,), width=2)
        draw.line((x0 + 75, cy + 44, x0 + 295, cy + 44), fill=SLATE + (a_tx,), width=2)
        draw_rr(draw, (x0 + 135, cy - 13, x0 + 235, cy + 13), radius=5, fill=(14, 34, 46, a_bg), outline=CYAN + (a_tx,), width=2)
        draw.text((x0 + 148, cy - 7), "R2 37R4", font=F(FONT_MONO_B, 13), fill=WHITE + (a_tx,))
        draw.text((x0 + 24, cy + 18), "R1 150Ω", font=F(FONT_MONO_B, 12), fill=AMBER + (a_tx,))
        draw.text((x0 + 286, cy + 18), "R1 150Ω", font=F(FONT_MONO_B, 12), fill=AMBER + (a_tx,))
        draw.text((x0 + 150, cy + 50), "RF GND BUS", font=F(FONT_MONO, 12), fill=SLATE + (a_tx,))


def draw_end_card(t_end):
    """Razor-sharp 1920x1080 closing brand CTA card (91.5s .. 96.0s)."""
    img = Image.new("RGBA", (W, H), (8, 13, 21, 255))
    draw = ScaledDraw(img, S)
    # Subtle pre-blended dark-slate CAD grid (never neon!)
    grid_ec = blend_bg(CYAN, 0.10, (8, 13, 21))
    for gx in range(0, HUD_LOG_W, 64):
        draw.line((gx, 0, gx, HUD_LOG_H), fill=grid_ec, width=1)
    for gy in range(0, HUD_LOG_H, 64):
        draw.line((0, gy, HUD_LOG_W, gy), fill=grid_ec, width=1)

    a1 = snap_ease(0.0, 0.30, t_end)
    a2 = snap_ease(0.22, 0.55, t_end)
    a3 = snap_ease(0.45, 0.78, t_end)

    draw_rr(draw, (148, 108, 1132, 612), radius=24, fill=(10, 17, 28, 255), outline=CYAN + (255,), width=3)
    draw_smt_logo(draw, 586, 140, 108)

    t1 = "SMTInsider — Ohm's Law & 3D Circuit Lab"
    w1 = int(draw.textlength(t1, font=F(FONT_SANS_B, 36)))
    draw.text(((HUD_LOG_W - w1) // 2, 274 + int(10 * (1 - a1))), t1, font=F(FONT_SANS_B, 36), fill=WHITE + (int(255 * a1),))

    t2 = "E·I·R·P SOLVER  ·  9 CIRCUIT TOPOLOGIES  ·  REAL-TIME 3D EVALUATION PCBs"
    w2 = int(draw.textlength(t2, font=F(FONT_MONO_B, 16)))
    draw.text(((HUD_LOG_W - w2) // 2, 334 + int(10 * (1 - a2))), t2, font=F(FONT_MONO_B, 16), fill=TEAL + (int(255 * a2),))

    btn_w = 472
    bx = (HUD_LOG_W - btn_w) // 2
    by = 396 + int(12 * (1 - a2))
    draw_rr(draw, (bx, by, bx + btn_w, by + 64), radius=14,
            fill=(0, 210, 236, int(255 * a2)), outline=WHITE + (int(220 * a2),), width=2)
    tb = "Launch Interactive Circuit Lab"
    wb = int(draw.textlength(tb, font=F(FONT_SANS_B, 24)))
    draw.text(((HUD_LOG_W - wb) // 2, by + 18), tb, font=F(FONT_SANS_B, 24), fill=(6, 16, 26, int(255 * a2)))

    turl = "www.smtinsider.com/tools"
    wurl = int(draw.textlength(turl, font=F(FONT_MONO_B, 26)))
    draw.text(((HUD_LOG_W - wurl) // 2, 498 + int(10 * (1 - a3))), turl, font=F(FONT_MONO_B, 26), fill=AMBER + (int(255 * a3),))

    tfoot = "✓ 31 Engineering Modules   ·   ✓ E24 / E96 Auto-Derating   ·   ✓ Runs Locally in Browser"
    wf = int(draw.textlength(tfoot, font=F(FONT_MONO, 15)))
    draw.text(((HUD_LOG_W - wf) // 2, 554 + int(8 * (1 - a3))), tfoot, font=F(FONT_MONO, 15), fill=GREEN + (int(250 * a3),))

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
# MASTER 96.00s NATIVE 1080p FRAME COMPOSER
# ----------------------------------------------------------------------------
def compose_frame(t, s1_reader, s4_reader):
    # ==================== SCENE 1: 3D HOOK + TITLE CARD + TAB ENTRY (0.0 .. 16.0s) ====================
    if t < 16.0:
        if t < 9.0:
            base = s1_reader.get_frame(int(t * FPS)).copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)

            # Razor-sharp callout pointing directly to the glowing 102 SMD Resistor!
            w_p = snap_ease(1.1, 1.38, t) * (1.0 - snap_ease(8.70, 8.95, t))
            if w_p > 0.02:
                pulse = 0.65 + 0.35 * math.sin(t * 7.2)
                wx, wy, ww, wh = 128, int(102 - 16 * (1.0 - w_p)), 372, 78
                a_w = int(255 * min(1.0, w_p * 1.4))
                # Leader line to 102 resistor
                draw.line((wx + ww - 22, wy + wh, 488, 345), fill=ORANGE + (a_w,), width=3)
                draw.ellipse((481, 338, 495, 352), fill=AMBER + (a_w,), outline=WHITE + (a_w,), width=2)
                draw_rr(draw, (wx, wy, wx + ww, wy + wh), radius=14,
                        fill=(34, 14, 10, int(250 * min(1.0, w_p * 1.4))),
                        outline=(255, int(110 + 55 * pulse), 28, a_w), width=3)
                draw.text((wx + 20, wy + 12), "102 SMD: 100 mW (83% HEAT!)", font=F(FONT_MONO_B, 20), fill=AMBER + (a_w,))
                draw.text((wx + 20, wy + 44), "UNDERRATED 0805 QUIETLY OVERHEATS", font=F(FONT_MONO_B, 14), fill=(255, 165, 140, a_w))

            # Right callout for glowing Red PLCC-2 LED (clear of all 3 red emission rings!)
            l_p = snap_ease(2.4, 2.68, t) * (1.0 - snap_ease(8.70, 8.95, t))
            if l_p > 0.02:
                lx, ly, lw, lh = 886, int(68 - 16 * (1.0 - l_p)), 356, 74
                a_l = int(255 * min(1.0, l_p * 1.4))
                draw.line((lx + 24, ly + lh, 876, 302), fill=CRIMSON + (a_l,), width=3)
                draw.ellipse((869, 295, 883, 309), fill=CRIMSON + (a_l,), outline=WHITE + (a_l,), width=2)
                draw_rr(draw, (lx, ly, lx + lw, ly + lh), radius=14,
                        fill=(26, 10, 14, int(250 * min(1.0, l_p * 1.4))),
                        outline=CRIMSON + (a_l,), width=2)
                draw.text((lx + 18, ly + 12), "RED LED · Vf 2.0V · 10.0 mA", font=F(FONT_MONO_B, 18), fill=WHITE + (a_l,))
                draw.text((lx + 18, ly + 42), "ONLY 17% OF +12V BECOMES LIGHT", font=F(FONT_MONO_B, 13), fill=(255, 140, 140, a_l))

            o1 = snap_ease(0.45, 0.72, t) * (1.0 - snap_ease(8.70, 8.95, t))
            draw_matte_pill(ov, 46, 608, "SMTInsider · Ohm's Law & Interactive 3D Circuit Lab",
                            "Stop Guessing SMD Resistor Values & Power Derating", accent=CYAN, prog=o1)
            base = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
            if t < 0.25:
                base = wipe_iris_open(base, snap_ease(0.0, 0.25, t), accent=CYAN)
            return base
        else:
            # 9.0..16.0s: Crisp cyan laser wipe -> Real 4K App + Opaque Title Card -> Tab spotlight!
            u = t - 9.0  # 0.0 .. 7.0s
            z_tab = snap_ease(3.85, 4.45, u)
            hl = [((1112, 58, 1312, 120), CYAN, z_tab), ((2556, 114, 3194, 172), AMBER, z_tab)] if z_tab > 0.05 else None
            ui4 = render_app_4k_view(highlights=hl, focus_dim=0.40 * z_tab)
            cx = lerp(UI_W * 0.5, 2060.0, z_tab)
            cy = lerp(UI_H * 0.5, 460.0, z_tab)
            zm = lerp(1.0, 1.48, z_tab)
            frame = camera_crop_4k(ui4, cx, cy, zm)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)

            tc_p = snap_ease(0.20, 0.44, u) * (1.0 - snap_ease(3.55, 3.80, u))
            if tc_p > 0.02:
                dy = int(round(22 * (1.0 - tc_p)))
                tx0, ty0, tx1, ty1 = 148, 224 + dy, 1132, 468 + dy
                a_bg = int(252 * min(1.0, tc_p * 1.4))
                a_tx = int(255 * min(1.0, tc_p * 1.4))
                draw_rr(draw, (tx0 + 5, ty0 + 6, tx1 + 5, ty1 + 6), radius=20, fill=(2, 4, 8, int(210 * tc_p)))
                draw_rr(draw, (tx0, ty0, tx1, ty1), radius=20, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=3)
                draw_rr(draw, (tx0 + 28, ty0 + 28, tx0 + 36, ty1 - 28), radius=4, fill=AMBER + (a_tx,))
                draw.text((tx0 + 58, ty0 + 30), "SMTINSIDER PCB STACKUP SI/PI TOOLKIT",
                          font=F(FONT_MONO_B, 17), fill=CYAN + (a_tx,))
                draw.text((tx0 + 58, ty0 + 66), "OHM'S LAW & 3D CIRCUIT LAB",
                          font=F(FONT_SANS_B, 42), fill=WHITE + (a_tx,))
                draw.text((tx0 + 58, ty0 + 128), "E·I·R·P Solver · 9 Circuit Topologies · Live 3D Evaluation PCBs",
                          font=F(FONT_SANS, 23), fill=(255, 206, 128, a_tx))
                draw.text((tx0 + 58, ty0 + 180), "E24 / E96 Resistor Auto-Select  ·  2× Power Derating  ·  50 Ω RF Attenuators",
                          font=F(FONT_MONO, 16), fill=SLATE_LT + (a_tx,))

            tb_p = snap_ease(4.35, 4.62, u) * (1.0 - snap_ease(6.72, 6.98, u))
            draw_matte_pill(ov, 640, 594, "RF & Circuits  →  Ohm's Law & Interactive 3D Circuit Lab",
                            "Real-Time Circuit Math Synchronized with FR-4 Stackup & 3D PCB View",
                            accent=CYAN, prog=tb_p, align="center")
            frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

            if u < 0.28:
                prev3d = s1_reader.get_frame(269)
                frame = wipe_laser_h(prev3d, frame, snap_ease(0.0, 0.28, u), accent=CYAN)
            return frame

    # ==================== SCENE 2: E·I·R·P SOLVER & LED BIAS (16.0 .. 37.0s) ====================
    if t < 37.0:
        u = t - 16.0  # 0.0 .. 21.0s
        # Phase A (0.0..7.2s): E·I·R·P Core Solver (12.0000 V, 1.0000 A, 12.0000 Ohm, 12.0000 W)
        # Phase B (7.2..21.0s): LED Bias (Red 2.0V, 83% Heat vs 17% Light bar, Ideal R 1000 Ohm, E24 1000 Ohm, Min 1206 1/4W)
        if u < 7.2:
            a = snap_ease(0.25, 0.55, u) * (1.0 - snap_ease(6.90, 7.20, u))
            hl = [((488, 198, 2190, 672), CYAN, a)]
            k = snap_ease(0.0, 0.55, u)
            cx = lerp(2060.0, 1340.0, k)
            cy = lerp(460.0, 485.0, k)
            zm = lerp(1.48, 1.92, k)
        else:
            k = snap_ease(7.2, 7.75, u)
            cx = 1340.0
            cy = lerp(485.0, 955.0, k)
            zm = 1.92
            if u < 12.0:
                a = snap_ease(7.35, 7.65, u)
                hl = [((488, 694, 2190, 1168), CYAN, a)]
            elif u < 16.4:
                # Spotlight the 83% Heat vs 17% Light voltage split bar!
                hl = [((504, 836, 2170, 916), AMBER, 1.0), ((488, 694, 2190, 1168), CYAN, 0.45)]
            else:
                # Spotlight Ideal R / E24 / Min 1206 (1/4W) row!
                a = 1.0 - snap_ease(20.65, 20.98, u)
                hl = [((504, 1014, 2170, 1110), GREEN, a), ((504, 836, 2170, 916), AMBER, 0.5 * a)]

        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.42)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ScaledDraw(ov, S)

        # Animated cursor clicking Solve Target & Red 2.0V preset
        if 1.0 <= u <= 3.2:
            kc = snap_ease(1.0, 1.8, u)
            mx, my = int(lerp(320, 722, kc)), int(lerp(520, 260, kc))
            cp = clamp((u - 1.9) / 0.45) if u >= 1.9 else 0.0
            draw_cursor(draw, mx, my, cp)
        elif 7.8 <= u <= 10.2:
            kc = snap_ease(7.8, 8.6, u)
            mx, my = int(lerp(722, 265, kc)), int(lerp(260, 260, kc))
            cp = clamp((u - 8.7) / 0.45) if u >= 8.7 else 0.0
            draw_cursor(draw, mx, my, cp)

        if u < 7.1:
            p = snap_ease(0.55, 0.82, u) * (1.0 - snap_ease(6.82, 7.08, u))
            draw_matte_pill(ov, 640, 608, "Live E·I·R·P Solver: Lock Any Two Parameters",
                            "1.00 A × 12.00 Ω  →  12.0000 V  &  12.0000 W  (Instant Formula Readout)",
                            accent=CYAN, prog=p, align="center")
        elif u < 16.3:
            p = snap_ease(7.75, 8.02, u) * (1.0 - snap_ease(16.02, 16.28, u))
            draw_matte_pill(ov, 640, 608, "LED Bias Energy Split: 10.00V Heat (83%) vs 2.00V Light (17%)",
                            "Red 2.0V Die @ 10 mA on +12V Rail → Ideal R = 1000.0 Ω (Exact E24: 1000 Ω)",
                            accent=AMBER, prog=p, align="center")
        else:
            p = snap_ease(16.35, 16.62, u) * (1.0 - snap_ease(20.68, 20.95, u))
            draw_matte_pill(ov, 640, 608, "Automatic 2× SMD Power Derating: Min 1206 (1/4W)",
                            "100.0 mW Dissipation → Rejects Marginal 0805 (125 mW) for Cool 1206 Reliability",
                            accent=GREEN, prog=p, align="center")

        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 3: DUAL-AXIS SWEEP CHART & 9 TOPOLOGIES (37.0 .. 58.0s) ====================
    if t < 58.0:
        u = t - 37.0  # 0.0 .. 21.0s
        # Live voltage sweep across the real chart (1.4V -> 12.0V -> 13.18V 0805 -> 17.81V 1206 -> 20.0V)
        if u < 0.8:
            sw_v = 2.0
        elif u < 4.8:
            sw_v = lerp(2.0, 12.0, smoother(0.8, 4.5, u))
        elif u < 6.0:
            sw_v = 12.0  # Clean hold right at 12.0V design point!
        elif u < 8.4:
            sw_v = lerp(12.0, 13.18, smoother(6.0, 7.6, u))  # Pause at 13.18V (0805 Limit 125mW!)
        elif u < 11.4:
            sw_v = lerp(13.18, 17.81, smoother(8.4, 10.6, u))  # Pause at 17.81V (1206 Limit 250mW!)
        elif u < 13.5:
            sw_v = lerp(17.81, 20.0, smoother(11.4, 13.0, u))
        else:
            sw_v = None  # Clear crosshair when 9-Topology Matrix slides cleanly into lower half!

        hl = [((488, 1188, 2190, 2076), CYAN if u < 13.5 else AMBER, snap_ease(0.2, 0.55, u))]
        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.45, chart_sweep_v=sw_v)

        k_in = snap_ease(0.0, 0.58, u)
        k_m = snap_ease(13.3, 13.85, u)
        cx = 1340.0
        cy = lerp(955.0, 1620.0, k_in) + lerp(0.0, -70.0, k_m)
        zm = lerp(1.92, 1.86, k_in) + lerp(0.0, -0.14, k_m)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if u < 13.4:
            p1 = snap_ease(0.65, 0.92, u) * (1.0 - snap_ease(13.10, 13.38, u))
            draw_matte_pill(ov, 46, 22, "Dual-Axis Sweep: Linear LED Current vs. Quadratic Resistor Power (P ∝ ΔV²)",
                            "0805 Limit (125 mW) @ 13.2V  ·  1206 Limit (250 mW) @ 17.8V  ·  R = 1000 Ω",
                            accent=CYAN, prog=p1, slide_y=-18)
        else:
            p2 = snap_ease(13.50, 13.78, u) * (1.0 - snap_ease(20.68, 20.95, u))
            draw_matte_pill(ov, 46, 22, "Beyond LEDs: 9 Sub-Tabs Solve Complete Passive & RF Networks",
                            "Instant E24 / E96 Component Synthesis · Series, Parallel, LC & 50 Ω RF Attenuators",
                            accent=AMBER, prog=p2, slide_y=-18)

        mat_p = snap_ease(13.55, 13.88, u) * (1.0 - snap_ease(20.68, 20.95, u))
        draw_nine_topologies_overlay(ov, mat_p, max(0.0, u - 13.55))

        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 4: FULL-SCREEN NATIVE 1080p 3D CIRCUIT LAB (58.0 .. 76.5s) ====================
    if t < 76.5:
        u = t - 58.0  # 0.0 .. 18.5s
        idx = int(u * FPS)
        base = s4_reader.get_frame(idx).copy()

        # Crisp 0.30s hard-edge expanding 3D Viewport reveal from REAL image-50.png!
        if u < 0.30:
            ui_full = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_viewport_expand(ui_full, base, snap_ease(0.0, 0.30, u), accent=CYAN)

        # Crisp internal 0.24s cyan laser wipes right between the 3 3D Evaluation PCBs!
        if 7.50 <= u < 7.74:
            prev_b = s4_reader.get_frame(224)
            base = wipe_laser_h(prev_b, base, snap_ease(7.50, 7.74, u), accent=ORANGE)
        elif 13.00 <= u < 13.24:
            prev_b = s4_reader.get_frame(389)
            base = wipe_laser_h(prev_b, base, snap_ease(13.00, 13.24, u), accent=CYAN)

        board_idx = 0 if u < 7.5 else (1 if u < 13.0 else 2)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hud_p = snap_ease(0.32, 0.58, u) * (1.0 - snap_ease(18.20, 18.48, u))

        draw_matte_pill(ov, 36, 24, "3D Ohm's Law & Interactive Circuit Lab",
                        "Real-Time 3D Evaluation PCBs · Live Current Vectors & Thermal Load",
                        accent=CYAN, prog=hud_p, slide_y=-18)
        draw_s4_mini_schematic(ov, board_idx, u, hud_p)

        # Bottom topology-synced callout strictly in lower negative space!
        if board_idx == 0:
            p = snap_ease(0.45, 0.72, u) * (1.0 - snap_ease(7.22, 7.48, u))
            draw_matte_pill(ov, 36, 614, "Topology 1 · Live LED Bias Multi-Die Simulator",
                            "Cycling Red (2.0V) → Green (2.2V) → Blue (3.1V) → White (3.2V) w/ Live Current Flow",
                            accent=AMBER, prog=p)
        elif board_idx == 1:
            p = snap_ease(7.72, 7.98, u) * (1.0 - snap_ease(12.72, 12.98, u))
            draw_matte_pill(ov, 36, 614, "Topology 3 · R Parallel Dual-Bus Array (R_par = 56.6 Ω)",
                            "Kirchhoff Branch Speeds ∝ 1/R · 100 Ω Branch Carries 56% of Current & Highest Heat",
                            accent=ORANGE, prog=p)
        else:
            p = snap_ease(13.22, 13.48, u) * (1.0 - snap_ease(18.18, 18.46, u))
            draw_matte_pill(ov, 36, 614, "Topology 4 · 50 Ω RF PI Attenuator (6 dB · SMA Edge-Launch)",
                            "150 Ω Shunt · 37.4 Ω Series (37R4) · 150 Ω Shunt → Live −6 dB (50% Vout) RF Wave",
                            accent=CYAN, prog=p)

        return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 5: DESIGN VERIFICATION, TELEMETRY & END CARD (76.5 .. 96.0s) ====================
    u = t - 76.5  # 0.0 .. 19.5s
    if u >= 15.0:
        ec_t = u - 15.0  # 0.0 .. 4.5s
        ec = draw_end_card(ec_t)
        if ec_t < 0.32:
            full_ui = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_center_split(full_ui, ec, snap_ease(0.0, 0.32, ec_t), accent=CYAN)
        return ec

    # 76.5..91.5s (u: 0.0..15.0s):
    #   Phase A (0.0..7.5s): Real 4K Design Verification (PRE-CHECK OK + PASS LED Bias + INFO Ohm's Law)
    #   Phase B (7.5..11.2s): Real 4K Left Sidebar (Live Telemetry + FR-4 STD Stackup Spec)
    #   Phase C (11.2..15.0s): Majestic crisp pullback to full 4K->1080p real SMTInsider workspace!
    if u < 7.5:
        a = snap_ease(0.20, 0.50, u) * (1.0 - snap_ease(7.20, 7.50, u))
        hl = [((2214, 1768, 3832, 2098), GREEN, a)]
        k = snap_ease(0.0, 0.45, u)
        cx = lerp(2960.0, 2900.0, k)
        cy = lerp(1760.0, 1720.0, k)
        zm = 1.88
        fdim = 0.44
    elif u < 11.2:
        a = snap_ease(7.55, 7.85, u) * (1.0 - snap_ease(10.90, 11.20, u))
        hl = [((8, 938, 464, 1650), CYAN, a)]
        k = snap_ease(7.5, 8.10, u)
        cx = lerp(2900.0, 960.0, k)
        cy = lerp(1720.0, 1280.0, k)
        zm = lerp(1.88, 1.84, k)
        fdim = 0.42
    else:
        k = snap_ease(11.2, 12.05, u)
        hl = None
        cx = lerp(960.0, UI_W * 0.5, k)
        cy = lerp(1280.0, UI_H * 0.5, k)
        zm = lerp(1.84, 1.0, k)
        fdim = 0.42 * (1.0 - k)

    ui4 = render_app_4k_view(highlights=hl, focus_dim=fdim)
    frame = camera_crop_4k(ui4, cx, cy, zm)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if u < 7.45:
        a1 = snap_ease(0.75, 1.02, u) * (1.0 - snap_ease(7.15, 7.42, u))
        a2 = snap_ease(3.40, 3.68, u) * (1.0 - snap_ease(7.15, 7.42, u))
        draw_matte_pill(ov, 36, 20, "✓ PASS · LED Bias R = 1000.0 Ω (E24: 1000 Ω)",
                        "Min Pkg: 1206 (1/4W) · 2× Power Derated · 100.0 mW Dissipation",
                        accent=GREEN, prog=a1, slide_y=-18)
        draw_matte_pill(ov, 1244, 20, "✓ PRE-CHECK OK · Active Sub-Circuit Verified",
                        "E = 12.000V · I = 1.0000A · R = 12.000Ω · P = 12.000W",
                        accent=CYAN, prog=a2, align="right", slide_y=-18)
    elif u < 11.15:
        p = snap_ease(7.90, 8.18, u) * (1.0 - snap_ease(10.85, 11.12, u))
        draw_matte_pill(ov, 1244, 598, "Synchronized Live Telemetry & FR-4 Stackup Spec",
                        "FR-4 STD (Er 4.60, Tg 130°C) · Cu 2.10 mils · R_ser 1790 Ω · R_par 56.6 Ω",
                        accent=CYAN, prog=p, align="right")
    else:
        p = snap_ease(12.05, 12.32, u) * (1.0 - snap_ease(14.70, 14.98, u))
        draw_matte_pill(ov, 640, 600, "SMTInsider · 31 Engineering Modules · Runs Locally in Browser",
                        "Zero Cloud Lock-In · Instant Circuit, SI/PI, Thermal & RF Verification",
                        accent=GREEN, prog=p, align="center")

    frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # Crisp 0.28s emerald right-to-left laser wipe out of Scene 4 3D RF PI Attenuator!
    if u < 0.28:
        prev4 = s4_reader.get_frame(554)
        frame = wipe_laser_h(prev4, frame, snap_ease(0.0, 0.28, u), accent=GREEN, reverse=True)
    return frame


def run_preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s1 = VideoFrameReader(os.path.join(WORKDIR, "scene1_3d.mp4"), 270)
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 555)
    shots = [
        ("kf01_s1_hook.jpg", 3.8),
        ("kf02_trans_laser1.jpg", 9.10),     # Mid cyan laser wipe S1 -> Real 4K App
        ("kf03_s1_title.jpg", 11.2),
        ("kf04_s2_eirp.jpg", 19.5),
        ("kf05_s2_led_bias.jpg", 30.0),
        ("kf06_s3_chart_sweep.jpg", 47.6),   # Live sweep right at 1206 Limit (17.8V / 250mW!)
        ("kf07_s3_nine_topo.jpg", 54.0),     # Opaque 9-Topology Matrix
        ("kf08_trans_expand.jpg", 58.12),    # Mid expanding 3D Viewport reveal from real screenshot!
        ("kf09_s4_led_blue.jpg", 62.6),
        ("kf10_s4_r_parallel.jpg", 68.0),
        ("kf11_s4_rf_pi.jpg", 73.8),
        ("kf12_s5_verify.jpg", 81.5),
        ("kf13_trans_shutter.jpg", 91.62),   # Mid vertical shutter S5 -> End Card
        ("kf14_s5_endcard.jpg", 94.0),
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
    s1 = VideoFrameReader(os.path.join(WORKDIR, "scene1_3d.mp4"), 270)
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 555)
    audio_wav = os.path.join(WORKDIR, "master_audio.wav")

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
            print(f"[ohm_compose_1080p] {f + 1}/{TOTAL_FRAMES} frames ({100.0 * (f + 1) / TOTAL_FRAMES:.1f}%)",
                  file=sys.stderr, flush=True)
    enc.stdin.close()
    ret = enc.wait()
    s1.close()
    s4.close()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"[ohm_compose_1080p] Done -> {out_mp4}")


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
