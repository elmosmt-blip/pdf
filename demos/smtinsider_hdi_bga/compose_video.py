#!/usr/bin/env python3
"""
SMTInsider — HDI Microvia Reliability & Fine-Pitch BGA Fanout (ext-hdi-bga)
106.00s (3,180 frames @ 1920x1080 Full HD 30fps) Razor-Sharp Broadcast Compositor.

Zero blurry cross-dissolves (100% hard-edge CAD iris, cyan/amber/emerald laser wipes,
real-viewport expand, and vertical center-split CAD shutter).
True 4K (3840x2160) UI master cropped with zoom <= 2.0x -> 1:1 native 1080p retina sharpness.
Encoded at H.264 High@L4.2 CRF 17 (preset slow) + 192kbps Stereo AAC (<= 34 MB Drive-safe).

Usage:
  python3 compose_video.py --preview /tmp/hdi_prev_hd
  python3 compose_video.py --render  demos/smtinsider_hdi_bga/smtinsider_hdi_bga_explainer.mp4
"""
import argparse
import os
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
UI_W, UI_H = 3840, 2160
HUD_LOG_W, HUD_LOG_H = 1280, 720
S = 1.5

FPS = 30
DUR = 106.0
TOTAL_FRAMES = int(DUR * FPS)  # 3180

FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/hdi_vid"

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

BG_DARK = (10, 14, 21)
CYAN = (0, 229, 255)
TEAL = (83, 209, 204)
AMBER = (255, 174, 34)
GOLD = (221, 187, 131)
ORANGE = (255, 100, 32)
CRIMSON = (239, 68, 68)
GREEN = (34, 228, 128)
WHITE = (244, 248, 252)
SLATE_LT = (194, 208, 224)
SLATE = (138, 156, 178)

_FC = {}


def F(path, size):
    px = max(1, int(round(size * S)))
    k = (path, px)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, px)
    return _FC[k]


def F4K(path, size_4k):
    px = max(1, int(round(size_4k)))
    k = (path, px)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, px)
    return _FC[k]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def snap_ease(a, b, x):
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
# HARD-EDGE CAD TRANSITIONS (ZERO BLURRY CROSS-DISSOLVES!)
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
    """Expands directly out of the 3D HDI Viewport rect (1107, 94, 1914, 848) -> full 1920x1080!"""
    k = clamp(k)
    if k <= 0.001:
        return ui_frame
    if k >= 0.999:
        return s4_frame
    sx0, sy0, sx1, sy1 = 1107, 94, 1914, 848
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
# 4K APP VIEW + SPOTLIGHT + SUB-PIXEL CALIBRATED AR SWEEP OVERLAY
# ----------------------------------------------------------------------------
_APP_4K = None
_CACHE = {"key": None, "img": None}

# Verified Node calcExtHdiBga arReliabilitySweep table: (AR, 3T_Stacked, 2T_Stacked, Staggered)
AR_SWEEP_PTS = [
    (0.40, 29.7, 17.5, 12.3), (0.45, 29.7, 17.5, 12.3), (0.50, 29.7, 17.5, 12.3),
    (0.55, 29.7, 17.5, 12.3), (0.60, 29.7, 17.5, 12.3), (0.65, 29.7, 17.5, 12.3),
    (0.70, 29.7, 17.5, 12.3), (0.75, 29.7, 17.5, 12.3), (0.80, 30.2, 17.8, 12.5),
    (0.85, 31.5, 18.6, 13.1), (0.90, 33.4, 19.7, 13.9), (0.95, 35.9, 21.2, 14.9),
    (1.00, 39.0, 23.0, 16.2), (1.05, 42.6, 25.1, 17.7), (1.10, 46.8, 27.6, 19.4),
    (1.15, 51.4, 30.3, 21.3), (1.20, 56.5, 33.3, 23.4),
]


def interp_ar_sweep(ar_val):
    ar_val = clamp(ar_val, 0.40, 1.20)
    for i in range(len(AR_SWEEP_PTS) - 1):
        a0, s30, s20, st0 = AR_SWEEP_PTS[i]
        a1, s31, s21, st1 = AR_SWEEP_PTS[i + 1]
        if a0 <= ar_val <= a1:
            t = (ar_val - a0) / max(1e-6, a1 - a0)
            return lerp(s30, s31, t), lerp(s20, s21, t), lerp(st0, st1, t)
    _, s3, s2, st = AR_SWEEP_PTS[-1]
    return s3, s2, st


def get_app_4k():
    global _APP_4K
    if _APP_4K is None:
        _APP_4K = Image.open(os.path.join(WORKDIR, "app_4k.png")).convert("RGBA")
    return _APP_4K


def render_app_4k_view(highlights=None, focus_dim=0.0, sweep_ar=None):
    hl_key = tuple((r, c, round(a, 2)) for (r, c, a) in highlights) if highlights else None
    sw_key = None if sweep_ar is None else round(sweep_ar, 3)
    ckey = (hl_key, round(focus_dim, 2), sw_key)
    if _CACHE["key"] == ckey and _CACHE["img"] is not None:
        return _CACHE["img"]

    img = get_app_4k().copy()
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
                                 outline=hcol + (int(115 * halpha),), width=12)
            gd.rounded_rectangle(rect, radius=24, outline=hcol + (int(255 * halpha),), width=6)
        img = Image.alpha_composite(img, glow_layer)

    # Exact sub-pixel live Aspect Ratio sweep crosshair locked onto our 4K chart axes!
    # px0=604 (AR=0.40), px1=2044 (AR=1.20), py_bot=2028 (Risk=0), py_top=1672 (Risk=60)
    if sweep_ar is not None:
        ar = clamp(sweep_ar, 0.40, 1.20)
        s3, s2, st = interp_ar_sweep(ar)
        ov4 = Image.new("RGBA", (UI_W, UI_H), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(ov4, "RGBA")
        x_pt = int(round(604.0 + (ar - 0.40) * (2044.0 - 604.0) / 0.80))
        y_s3 = int(round(2028.0 - (s3 / 60.0) * (2028.0 - 1672.0)))
        y_s2 = int(round(2028.0 - (s2 / 60.0) * (2028.0 - 1672.0)))
        y_st = int(round(2028.0 - (st / 60.0) * (2028.0 - 1672.0)))

        d4.line((x_pt, 1666, x_pt, 2032), fill=CYAN + (215,), width=4)
        d4.ellipse((x_pt - 13, y_s3 - 13, x_pt + 13, y_s3 + 13), fill=CRIMSON + (255,), outline=WHITE + (255,), width=4)
        d4.ellipse((x_pt - 13, y_s2 - 13, x_pt + 13, y_s2 + 13), fill=AMBER + (255,), outline=WHITE + (255,), width=4)
        d4.ellipse((x_pt - 12, y_st - 12, x_pt + 12, y_st + 12), fill=CYAN + (255,), outline=WHITE + (255,), width=4)

        if abs(ar - 0.75) < 0.025:
            tag, tcol = "0.75:1 SWEET SPOT · SOLID CU FILL PASS!", GREEN
        elif ar > 1.005:
            tag, tcol = "CRITICAL: AR > 1.0 · PLATING VOIDS LIKELY!", CRIMSON
        elif ar >= 0.97:
            tag, tcol = "1.00:1 IPC-2226A HARD CEILING!", ORANGE
        elif ar > 0.80:
            tag, tcol = "ABOVE 0.80 SWEET SPOT · VERIFY IST COUPON", AMBER
        else:
            tag, tcol = "SOLID ELECTROLYTIC CU FILL ENVELOPE", TEAL

        bw, bh = 556, 128
        bx = x_pt + 24 if x_pt < 1420 else (x_pt - bw - 24)
        by = 1712
        d4.rounded_rectangle((bx + 5, by + 6, bx + bw + 5, by + bh + 6), radius=14, fill=(2, 4, 8, 205))
        d4.rounded_rectangle((bx, by, bx + bw, by + bh), radius=14, fill=(7, 12, 20, 250), outline=tcol + (255,), width=4)
        d4.text((bx + 18, by + 11), f"Microvia Aspect Ratio = {ar:.2f} : 1", font=F4K(FONT_MONO_B, 24), fill=WHITE + (255,))
        d4.text((bx + 18, by + 46), f"3T: {s3:4.1f}  |  2T: {s2:4.1f}  |  Stag: {st:4.1f}", font=F4K(FONT_MONO_B, 22), fill=AMBER + (255,))
        d4.text((bx + 18, by + 84), tag, font=F4K(FONT_MONO_B, 18), fill=tcol + (255,))
        img = Image.alpha_composite(img, ov4)

    res = img.convert("RGB")
    _CACHE["key"] = ckey
    _CACHE["img"] = res
    return res


def camera_crop_4k(img_4k, cx, cy, zoom):
    zoom = min(2.0, max(1.0, float(zoom)))
    vw = UI_W / zoom
    vh = UI_H / zoom
    x0 = clamp(cx - vw * 0.5, 0.0, UI_W - vw)
    y0 = clamp(cy - vh * 0.5, 0.0, UI_H - vh)
    box = (int(round(x0)), int(round(y0)), int(round(x0 + vw)), int(round(y0 + vh)))
    cropped = img_4k.crop(box)
    return cropped if cropped.size == (W, H) else cropped.resize((W, H), Image.Resampling.LANCZOS)


# ----------------------------------------------------------------------------
# OPAQUE MATTE STUDIO HUD OVERLAYS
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


def draw_hdi_matrix_overlay(overlay, prog, t_local):
    """Scene 3 OPAQUE 6-Card HDI Microvia & BGA Reliability Reference Matrix."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dy = int(round(48 * (1.0 - prog)))
    x0, y0, x1, y1 = 46, 486 + dy, 1234, 694 + dy
    a_bg = int(252 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    draw_rr(draw, (x0 + 4, y0 + 5, x1 + 4, y1 + 5), radius=14, fill=(2, 4, 8, int(210 * prog)))
    draw_rr(draw, (x0, y0, x1, y1), radius=14, fill=(7, 11, 19, a_bg), outline=CYAN + (a_tx,), width=2)
    draw.text((x0 + 22, y0 + 13), "ONE HDI & BGA SOLVER  ·  EVERY PITCH, ESCAPE STACKUP & IPC-WP-023 RULE VERIFIED",
              font=F(FONT_MONO_B, 15), fill=CYAN + (a_tx,))

    items = [
        ("0.50 mm BGA (16×16)",       "VIPPO Type VII · 3 Sig / 6L · 1.78× ✓", GREEN),
        ("0.40 mm Ultra-Fine (20×20)", "3+N+3 Staggered · 4 Sig · AR 0.80 ✓",   CYAN),
        ("0.35 mm CSP / Mobile",       "Any-Layer ELIC · 5 Lam · 3.15× Cost",   GOLD),
        ("IPC-WP-023 3-Tier Rule",     "Stacked CRIT (29.7) -> Stag (13.8) ✓",  TEAL),
        ("Microvia Aspect Ratio",      "<= 0.75 Sweet Spot · > 1.0 Voids!",     AMBER),
        ("IPC-6012E Annular Ring",     "Capture >= 50 µm (Active: 60 µm) ✓",    ORANGE),
    ]
    active = int((t_local * 1.4) % 6)
    cw, ch = 374, 66
    for idx, (tit, val, col) in enumerate(items):
        ci, ri = idx % 3, idx // 3
        cx0 = x0 + 22 + ci * (cw + 12)
        cy0 = y0 + 44 + ri * (ch + 12)
        is_hi = (idx == active)
        bgc = blend_bg(col, 0.22 if is_hi else 0.08, (9, 14, 22))
        draw_rr(draw, (cx0, cy0, cx0 + cw, cy0 + ch), radius=9,
                fill=(bgc[0], bgc[1], bgc[2], a_bg),
                outline=col + (a_tx if is_hi else int(155 * min(1.0, prog * 1.4)),),
                width=3 if is_hi else 2)
        draw.text((cx0 + 13, cy0 + 9), tit, font=F(FONT_MONO_B, 15), fill=col + (a_tx,))
        draw.text((cx0 + 13, cy0 + 34), val, font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))


def draw_s4_mini_card(overlay, act_idx, u_local, prog):
    """Scene 4 top-right live HDI Microvia & Reflow Strain Telemetry Card."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dx = int(round(24 * (1.0 - prog)))
    x0, y0, x1, y1 = 824 + dx, 20, 1254 + dx, 184
    a_bg = int(248 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    if act_idx == 0:
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=CRIMSON + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 11), "3-TIER STACKED MICROVIAS · 3× 260°C", font=F(FONT_MONO_B, 14), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 16, y0 + 38), "CRITICAL · IPC-WP-023 ALERT!", font=F(FONT_MONO_B, 17), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 16, y0 + 70), "WP-023 Risk:    29.7 / 100  HIGH RISK", font=F(FONT_MONO_B, 13), fill=ORANGE + (a_tx,))
        draw.text((x0 + 16, y0 + 94), "Z-CTE Strain:   0.45% / reflow (55ppm)", font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
        draw.text((x0 + 16, y0 + 126), "Latent Weak-Interface Separation Risk!", font=F(FONT_MONO_B, 13), fill=(255, 165, 150, a_tx))

    elif act_idx == 1:
        u_s = u_local - 9.0
        is_stag = (u_s >= 2.2)
        col = GREEN if is_stag else AMBER
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=col + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 11), "3-TIER STAGGERED COPPER-FILLED", font=F(FONT_MONO_B, 14), fill=col + (a_tx,))
        if not is_stag:
            draw.text((x0 + 16, y0 + 40), "OFFSETTING LASER VIA TIERS...", font=F(FONT_MONO_B, 16), fill=AMBER + (a_tx,))
            draw.text((x0 + 16, y0 + 72), "Adding Lateral Copper Stagger Bridges", font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
            draw.text((x0 + 16, y0 + 98), "Decoupling Z-Axis Reflow Expansion...", font=F(FONT_MONO, 13), fill=GOLD + (a_tx,))
        else:
            draw.text((x0 + 16, y0 + 38), "QUALIFIED PASS · RISK 13.8!", font=F(FONT_MONO_B, 17), fill=GREEN + (a_tx,))
            draw.text((x0 + 16, y0 + 70), "WP-023 Risk:    29.7 -> 13.8 (-53%!)", font=F(FONT_MONO_B, 13), fill=GREEN + (a_tx,))
            draw.text((x0 + 16, y0 + 94), "Aspect Ratio:   0.75:1 (100µm / 75µm)", font=F(FONT_MONO, 13), fill=CYAN + (a_tx,))
            draw.text((x0 + 16, y0 + 126), "✓ Zero Stacked Weak-Interface Failures", font=F(FONT_MONO_B, 13), fill=TEAL + (a_tx,))

    else:
        # Act 3: Side-by-Side AR 1.15:1 Plating Void (LEFT) vs AR 0.75:1 Solid Cu (RIGHT)!
        # Clean top-left & top-right cards in open navy sky — 100% ZERO overlap with either solder ball!
        lx0, ly0, lx1, ly1 = 28, 18, 474, 118
        rx0, ry0, rx1, ry1 = 806, 18, 1252, 118
        draw_rr(draw, (lx0, ly0, lx1, ly1), radius=12, fill=(24, 10, 14, a_bg), outline=CRIMSON + (a_tx,), width=2)
        draw.text((lx0 + 16, ly0 + 10), "LEFT: AR = 1.15 : 1 (CRITICAL > 1.0!)", font=F(FONT_MONO_B, 15), fill=CRIMSON + (a_tx,))
        draw.text((lx0 + 16, ly0 + 38), "115 µm Diel / 100 µm Laser Drill", font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
        draw.text((lx0 + 16, ly0 + 64), "✗ Deep Cone -> Plating Void @ Target Pad", font=F(FONT_MONO_B, 13), fill=(255, 165, 150, a_tx))

        draw_rr(draw, (rx0, ry0, rx1, ry1), radius=12, fill=(8, 22, 18, a_bg), outline=GREEN + (a_tx,), width=2)
        draw.text((rx0 + 16, ry0 + 10), "RIGHT: AR = 0.75 : 1 (SWEET SPOT ✓)", font=F(FONT_MONO_B, 15), fill=GREEN + (a_tx,))
        draw.text((rx0 + 16, ry0 + 38), "75 µm Diel / 100 µm Drill · 60 µm Ring", font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
        draw.text((rx0 + 16, ry0 + 64), "✓ 100% Solid Void-Free Electrolytic Cu", font=F(FONT_MONO_B, 13), fill=TEAL + (a_tx,))


def draw_end_card(t_end):
    img = Image.new("RGBA", (W, H), (8, 13, 21, 255))
    draw = ScaledDraw(img, S)
    grid_ec = blend_bg(CYAN, 0.10, (8, 13, 21))
    for gx in range(0, HUD_LOG_W, 64):
        draw.line((gx, 0, gx, HUD_LOG_H), fill=grid_ec, width=1)
    for gy in range(0, HUD_LOG_H, 64):
        draw.line((0, gy, HUD_LOG_W, gy), fill=grid_ec, width=1)

    a1 = snap_ease(0.0, 0.30, t_end)
    a2 = snap_ease(0.22, 0.55, t_end)
    a3 = snap_ease(0.45, 0.78, t_end)

    draw_rr(draw, (144, 104, 1136, 616), radius=24, fill=(10, 17, 28, 255), outline=CYAN + (255,), width=3)
    draw_smt_logo(draw, 586, 134, 108)

    t1 = "SMTInsider — HDI Microvia & BGA Fanout"
    w1 = int(draw.textlength(t1, font=F(FONT_SANS_B, 34)))
    draw.text(((HUD_LOG_W - w1) // 2, 268 + int(10 * (1 - a1))), t1, font=F(FONT_SANS_B, 34), fill=WHITE + (int(255 * a1),))

    t2 = "IPC-2226A  ·  IPC-6012E  ·  IPC-4761 VIPPO  ·  IPC-WP-023 3D LAB"
    w2 = int(draw.textlength(t2, font=F(FONT_MONO_B, 16)))
    draw.text(((HUD_LOG_W - w2) // 2, 328 + int(10 * (1 - a2))), t2, font=F(FONT_MONO_B, 16), fill=TEAL + (int(255 * a2),))

    tb = "Launch HDI Microvia & BGA"
    wb = int(draw.textlength(tb, font=F(FONT_SANS_B, 22)))
    btn_w = wb + 80
    bx = (HUD_LOG_W - btn_w) // 2
    by = 392 + int(12 * (1 - a2))
    draw_rr(draw, (bx, by, bx + btn_w, by + 64), radius=14,
            fill=(0, 210, 236, int(255 * a2)), outline=WHITE + (int(220 * a2),), width=2)
    draw.text(((HUD_LOG_W - wb) // 2, by + 19), tb, font=F(FONT_SANS_B, 22), fill=(6, 16, 26, int(255 * a2)))

    turl = "www.smtinsider.com/tools"
    wurl = int(draw.textlength(turl, font=F(FONT_MONO_B, 26)))
    draw.text(((HUD_LOG_W - wurl) // 2, 496 + int(10 * (1 - a3))), turl, font=F(FONT_MONO_B, 26), fill=AMBER + (int(255 * a3),))

    tfoot = "✓ 31 Engineering Modules   ·   ✓ IPC-2226A / WP-023 Pre-Check   ·   ✓ Runs Locally in Browser"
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
# MASTER 106.00s NATIVE 1080p FRAME COMPOSER
# ----------------------------------------------------------------------------
def compose_frame(t, s1_reader, s4_reader):
    # ==================== SCENE 1: 3D BGA/HDI HOOK + TITLE CARD + TAB ENTRY (0.0 .. 15.2s) ====================
    if t < 15.2:
        if t < 8.5:
            base = s1_reader.get_frame(int(t * FPS)).copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)

            # Left Cyan Callout -> 0.50 mm BGA Solder Ball & VIPPO Pad!
            w_p = snap_ease(1.0, 1.28, t) * (1.0 - snap_ease(8.20, 8.45, t))
            if w_p > 0.02:
                wx, wy, ww, wh = 48, int(44 - 16 * (1.0 - w_p)), 436, 74
                a_w = int(255 * min(1.0, w_p * 1.4))
                draw.line((wx + ww - 44, wy + wh, 548, 252), fill=CYAN + (a_w,), width=3)
                draw.ellipse((541, 245, 555, 259), fill=CYAN + (a_w,), outline=WHITE + (a_w,), width=2)
                draw_rr(draw, (wx, wy, wx + ww, wy + wh), radius=14,
                        fill=(8, 18, 28, int(250 * min(1.0, w_p * 1.4))),
                        outline=CYAN + (a_w,), width=3)
                draw.text((wx + 18, wy + 11), "0.50 mm BGA · VIPPO TYPE VII", font=F(FONT_MONO_B, 17), fill=CYAN + (a_w,))
                draw.text((wx + 18, wy + 41), "16×16 MATRIX · 3 ESCAPE SIGNAL LAYERS", font=F(FONT_MONO_B, 13), fill=WHITE + (a_w,))

            # Right Amber Callout -> Copper-Filled Laser Microvia Cone (AR 0.75:1)!
            r_p = snap_ease(2.3, 2.58, t) * (1.0 - snap_ease(8.20, 8.45, t))
            if r_p > 0.02:
                rx, ry, rw, rh = 788, int(44 - 16 * (1.0 - r_p)), 444, 74
                a_r = int(255 * min(1.0, r_p * 1.4))
                draw.line((rx + 42, ry + rh, 758, 362), fill=AMBER + (a_r,), width=3)
                draw.ellipse((751, 355, 765, 369), fill=AMBER + (a_r,), outline=WHITE + (a_r,), width=2)
                draw_rr(draw, (rx, ry, rx + rw, ry + rh), radius=14,
                        fill=(26, 16, 8, int(250 * min(1.0, r_p * 1.4))),
                        outline=AMBER + (a_r,), width=2)
                draw.text((rx + 18, ry + 11), "LASER MICROVIA · Ø100 µm · AR 0.75", font=F(FONT_MONO_B, 17), fill=AMBER + (a_r,))
                draw.text((rx + 18, ry + 41), "2+N+2 CU-FILLED · IPC-WP-023 QUALIFIED", font=F(FONT_MONO_B, 13), fill=(255, 206, 148, a_r))

            o1 = snap_ease(0.45, 0.72, t) * (1.0 - snap_ease(8.20, 8.45, t))
            draw_matte_pill(ov, 44, 618, "SMTInsider · HDI Microvia Reliability & BGA Fanout",
                            "IPC-2226A · IPC-6012E · IPC-4761 Type VII VIPPO · IPC-WP-023", accent=CYAN, prog=o1)
            base = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
            if t < 0.25:
                base = wipe_iris_open(base, snap_ease(0.0, 0.25, t), accent=CYAN)
            return base
        else:
            u = t - 8.5  # 0.0 .. 6.7s
            z_tab = snap_ease(3.55, 4.15, u)
            hl = [((312, 58, 599, 108), CYAN, z_tab), ((2881, 118, 3818, 166), AMBER, z_tab)] if z_tab > 0.05 else None
            ui4 = render_app_4k_view(highlights=hl, focus_dim=0.40 * z_tab)
            cx = UI_W * 0.5
            cy = lerp(UI_H * 0.5, 940.0, z_tab)
            zm = lerp(1.0, 1.08, z_tab)
            frame = camera_crop_4k(ui4, cx, cy, zm)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)
            tc_p = snap_ease(0.20, 0.44, u) * (1.0 - snap_ease(3.25, 3.52, u))
            if tc_p > 0.02:
                dy = int(round(22 * (1.0 - tc_p)))
                tx0, ty0, tx1, ty1 = 128, 224 + dy, 1152, 470 + dy
                a_bg = int(252 * min(1.0, tc_p * 1.4))
                a_tx = int(255 * min(1.0, tc_p * 1.4))
                draw_rr(draw, (tx0 + 5, ty0 + 6, tx1 + 5, ty1 + 6), radius=20, fill=(2, 4, 8, int(210 * tc_p)))
                draw_rr(draw, (tx0, ty0, tx1, ty1), radius=20, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=3)
                draw_rr(draw, (tx0 + 28, ty0 + 28, tx0 + 36, ty1 - 28), radius=4, fill=AMBER + (a_tx,))
                draw.text((tx0 + 58, ty0 + 30), "SMTINSIDER HDI & ADVANCED PACKAGING SUITE",
                          font=F(FONT_MONO_B, 17), fill=CYAN + (a_tx,))
                draw.text((tx0 + 58, ty0 + 66), "HDI MICROVIA & BGA FANOUT",
                          font=F(FONT_SANS_B, 40), fill=WHITE + (a_tx,))
                draw.text((tx0 + 58, ty0 + 128), "IPC-2226A · IPC-6012E · VIPPO Type VII · IPC-WP-023 3D Lab",
                          font=F(FONT_SANS, 22), fill=(255, 206, 128, a_tx))
                draw.text((tx0 + 58, ty0 + 180), "0.35–1.00 mm BGA Escape · Stacked vs Staggered · Aspect Ratio Sweep",
                          font=F(FONT_MONO, 15), fill=SLATE_LT + (a_tx,))

            tb_p = snap_ease(4.05, 4.32, u) * (1.0 - snap_ease(6.42, 6.68, u))
            draw_matte_pill(ov, 640, 594, "Vias, HDI & BGA  →  HDI Microvia & BGA",
                            "Deterministic IPC-2226A & WP-023 Solver · Live 3D BGA Microvia Cutaway",
                            accent=CYAN, prog=tb_p, align="center")
            frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
            if u < 0.28:
                frame = wipe_laser_h(s1_reader.get_frame(254), frame, snap_ease(0.0, 0.28, u), accent=CYAN)
            return frame

    # ==================== SCENE 2: BGA PRESETS, ESCAPE LAYERS & VIPPO RULE (15.2 .. 37.5s) ====================
    if t < 37.5:
        u = t - 15.2  # 0.0 .. 22.3s
        if u < 5.8:
            a = snap_ease(0.20, 0.50, u) * (1.0 - snap_ease(5.50, 5.80, u))
            hl = [((486, 188, 2192, 300), TEAL, a)]
            k = snap_ease(0.0, 0.55, u)
            cx = lerp(UI_W * 0.5, 1340.0, k)
            cy = lerp(940.0, 490.0, k)
            zm = lerp(1.08, 1.92, k)
        elif u < 15.8:
            k = snap_ease(5.8, 6.35, u)
            cx = 1340.0
            cy = lerp(490.0, 590.0, k)
            zm = 1.92
            a = snap_ease(5.95, 6.25, u) * (1.0 - snap_ease(15.50, 15.80, u))
            hl = [((486, 316, 2192, 724), CYAN, a)]
            if u >= 9.6:
                hl.append(((506, 578, 2174, 720), GREEN, a))
        else:
            k = snap_ease(15.8, 16.35, u)
            cx = 1340.0
            cy = lerp(590.0, 740.0, k)
            zm = 1.92
            a = snap_ease(16.0, 16.30, u) * (1.0 - snap_ease(21.95, 22.28, u))
            hl = [((508, 730, 2172, 810), AMBER, a)]

        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.44)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ScaledDraw(ov, S)
        if 1.1 <= u <= 3.0:
            kc = snap_ease(1.1, 1.85, u)
            mx, my = int(lerp(820, 575, kc)), int(lerp(420, 178, kc))
            cp = clamp((u - 1.95) / 0.45) if u >= 1.95 else 0.0
            draw_cursor(draw, mx, my, cp)

        if u < 5.75:
            p = snap_ease(0.55, 0.82, u) * (1.0 - snap_ease(5.45, 5.72, u))
            draw_matte_pill(ov, 640, 610, "6 BGA Pitch Presets: 1.00 mm Standard → 0.35 mm Any-Layer ELIC",
                            "Auto-Scales Pad Ø, Trace/Space, Laser Drill Ø & Fanout Strategy",
                            accent=TEAL, prog=p, align="center")
        elif u < 15.75:
            p = snap_ease(6.30, 6.58, u) * (1.0 - snap_ease(15.45, 15.72, u))
            draw_matte_pill(ov, 640, 610, "0.50 mm BGA (16×16): 3 Escape Signal Layers on 6L 2+N+2 Stack!",
                            "Aspect Ratio 0.75:1 (75µm / 100µm) · Capture Annular Ring 60 µm (>= 50 µm ✓)",
                            accent=GREEN, prog=p, align="center")
        else:
            p = snap_ease(16.35, 16.62, u) * (1.0 - snap_ease(21.98, 22.25, u))
            draw_matte_pill(ov, 640, 610, "Dogbone Check: 0.50 mm Pitch Fails Clearance → VIPPO Mandatory!",
                            "Electrolytic Copper-Fill (IPC-4761 Type VII) Eliminates Solder-Wicking Voids",
                            accent=AMBER, prog=p, align="center")

        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 3: WP-023 STACKING, LIVE AR SWEEP & COST LADDER (37.5 .. 62.0s) ====================
    if t < 62.0:
        u = t - 37.5  # 0.0 .. 24.5s
        if u < 10.6:
            k = snap_ease(0.0, 0.58, u)
            cx = 1340.0
            cy = lerp(740.0, 1050.0, k)
            zm = 1.92
            a = snap_ease(0.25, 0.55, u) * (1.0 - snap_ease(10.30, 10.60, u))
            if u < 5.0:
                hl = [((1294, 910, 2170, 1234), CRIMSON, a), ((486, 842, 2192, 1252), CYAN, 0.45 * a)]
            else:
                hl = [((1294, 910, 2170, 1234), GREEN, a), ((510, 910, 1276, 1234), TEAL, 0.50 * a)]
            sw_ar = None
        elif u < 19.6:
            # LIVE SUB-PIXEL ASPECT RATIO SWEEP (0.40 -> pause 0.75 Sweet Spot -> 1.00 Ceiling -> 1.15 Void!)
            u_c = u - 10.6  # 0.0 .. 9.0s
            if u_c < 0.5:
                sw_ar = 0.40
            elif u_c < 2.5:
                sw_ar = lerp(0.40, 0.75, smoother(0.5, 2.2, u_c))
            elif u_c < 4.2:
                sw_ar = 0.75  # Hold right on 0.75:1 Fab Sweet Spot!
            elif u_c < 6.4:
                sw_ar = lerp(0.75, 1.00, smoother(4.2, 6.0, u_c))
            elif u_c < 7.4:
                sw_ar = 1.00  # Pause on 1.00:1 IPC-2226A Hard Ceiling!
            else:
                sw_ar = lerp(1.00, 1.15, smoother(7.4, 8.7, u_c))

            k = snap_ease(10.6, 11.18, u)
            cx = 1340.0
            cy = lerp(1050.0, 1730.0, k)
            zm = lerp(1.92, 1.88, k)
            hl = [((486, 1562, 2192, 2092), AMBER, snap_ease(10.8, 11.15, u))]
        else:
            sw_ar = None
            k = snap_ease(19.6, 20.15, u)
            cx = 1340.0
            cy = lerp(1730.0, 1460.0, k)
            zm = lerp(1.88, 1.76, k)
            hl = [((486, 1268, 2192, 1546), CYAN, snap_ease(19.75, 20.10, u))]

        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.44, sweep_ar=sw_ar)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if u < 5.0:
            p = snap_ease(0.55, 0.82, u) * (1.0 - snap_ease(4.72, 4.98, u))
            draw_matte_pill(ov, 640, 610, "IPC-WP-023 Alert: 3-Tier Stacked Microvias Risk Latent Opens!",
                            "Z-Axis Laminate Expansion During 260°C Reflow Strains Target Pad Interfaces",
                            accent=CRIMSON, prog=p, align="center")
        elif u < 10.55:
            p = snap_ease(5.05, 5.32, u) * (1.0 - snap_ease(10.25, 10.52, u))
            draw_matte_pill(ov, 640, 610, "Staggered 3-Tier Copper-Filled: Risk Drops 29.7 → 13.8 (-53%!)",
                            "2-Tier Stacked Cu (17.5) Passes · Epoxy VIPPO Stacked Triggers Warning (28.9)",
                            accent=GREEN, prog=p, align="center")
        elif u < 19.55:
            p = snap_ease(11.15, 11.42, u) * (1.0 - snap_ease(19.25, 19.52, u))
            draw_matte_pill(ov, 46, 22, "Live Aspect Ratio Sweep (0.40 → 1.20 : 1): Respect the 1.0:1 Ceiling!",
                            "<= 0.75:1 Void-Free Solid Cu Fill  ·  > 1.00:1 Critical Plating Void Zone",
                            accent=AMBER, prog=p, slide_y=-18)
        else:
            p = snap_ease(19.75, 20.02, u) * (1.0 - snap_ease(24.18, 24.45, u))
            draw_matte_pill(ov, 46, 22, "HDI Cost Ladder: Sequential Lamination Cycles Multiply Fab Cost!",
                            "0+N+0 (1.00×) → 1+N+1 (1.35×) → 2+N+2 (1.78×) → 3+N+3 (2.30×) → ELIC (3.15×)",
                            accent=CYAN, prog=p, slide_y=-18)

        mat_p = snap_ease(19.80, 20.15, u) * (1.0 - snap_ease(24.18, 24.45, u))
        draw_hdi_matrix_overlay(ov, mat_p, max(0.0, u - 19.80))
        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 4: FULL-SCREEN 3D HDI MICROVIA LAB (62.0 .. 90.0s) ====================
    if t < 90.0:
        u = t - 62.0  # 0.0 .. 28.0s (840 frames)
        idx = int(u * FPS)
        base = s4_reader.get_frame(idx).copy()

        # Hard-edge expanding 3D Viewport reveal straight out of the 4K app's 3D Viewport!
        if u < 0.30:
            ui_full = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_viewport_expand(ui_full, base, snap_ease(0.0, 0.30, u), accent=CYAN)

        # Crisp internal 0.24s laser wipes right at Act 2 (9.0s) & Act 3 (19.0s)!
        if 9.00 <= u < 9.24:
            base = wipe_laser_h(s4_reader.get_frame(269), base, snap_ease(9.00, 9.24, u), accent=CYAN)
        elif 19.00 <= u < 19.24:
            base = wipe_laser_h(s4_reader.get_frame(569), base, snap_ease(19.00, 19.24, u), accent=AMBER)

        act_idx = 0 if u < 9.0 else (1 if u < 19.0 else 2)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hud_p = snap_ease(0.32, 0.58, u) * (1.0 - snap_ease(27.70, 27.98, u))

        if act_idx < 2:
            draw_matte_pill(ov, 36, 22, "3D HDI Microvia & BGA Reflow Strain Lab",
                            "3-Tier Stacked WP-023 · Staggered Escape · AR 1.15 vs 0.75 Microsection",
                            accent=CYAN, prog=hud_p, slide_y=-18)
        draw_s4_mini_card(ov, act_idx, u, hud_p)

        if act_idx == 0:
            p = snap_ease(0.45, 0.72, u) * (1.0 - snap_ease(8.72, 8.98, u))
            draw_matte_pill(ov, 36, 618, "Act 1 · 3-Tier Stacked Laser Microvias Trigger IPC-WP-023 Critical Alert!",
                            "Vertical Z-CTE Expansion Concentrates Reflow Strain at Every Stacked Target Pad (29.7)",
                            accent=CRIMSON, prog=p)
        elif act_idx == 1:
            is_stag = ((u - 9.0) >= 2.2)
            p = snap_ease(9.22, 9.48, u) * (1.0 - snap_ease(18.72, 18.98, u))
            if not is_stag:
                draw_matte_pill(ov, 36, 618, "Act 2 · Stepping Laser Microvia Tiers Laterally with Copper Bridges...",
                                "Breaking the Vertical Stress Column Across All 3 HDI Build-Up Layers",
                                accent=AMBER, prog=p)
            else:
                draw_matte_pill(ov, 36, 618, "Act 2 · 3-Tier Staggered Copper-Filled Stack — Qualified PASS!",
                                "WP-023 Risk Drops from 29.7 (CRITICAL) → 13.8 (LOW RISK) · Escape Traces Clean",
                                accent=GREEN, prog=p)
        else:
            p = snap_ease(19.22, 19.48, u) * (1.0 - snap_ease(27.68, 27.96, u))
            draw_matte_pill(ov, 36, 618, "Act 3 · Side-by-Side Microsection: AR 1.15:1 Void vs. AR 0.75:1 Solid Cu",
                            "Stay <= 0.75:1 for Void-Free Electrolytic Plating & Reliable Target Pad Interfaces",
                            accent=TEAL, prog=p)

        return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 5: VERIFICATION & CLOSING CTA (90.0 .. 106.0s) ====================
    u = t - 90.0  # 0.0 .. 16.0s
    if u >= 11.0:
        ec_t = u - 11.0  # 0.0 .. 5.0s
        ec = draw_end_card(ec_t)
        if ec_t < 0.32:
            full_ui = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_center_split(full_ui, ec, snap_ease(0.0, 0.32, ec_t), accent=CYAN)
        return ec

    if u < 6.8:
        a = snap_ease(0.20, 0.50, u) * (1.0 - snap_ease(6.50, 6.80, u))
        hl = [((2214, 1712, 3828, 2092), GREEN, a)]
        k = snap_ease(0.0, 0.45, u)
        cx = lerp(2960.0, 2900.0, k)
        cy = lerp(1760.0, 1720.0, k)
        zm = 1.88
        fdim = 0.44
    else:
        k = snap_ease(6.8, 7.70, u)
        hl = None
        cx = lerp(2900.0, UI_W * 0.5, k)
        cy = lerp(1720.0, UI_H * 0.5, k)
        zm = lerp(1.88, 1.0, k)
        fdim = 0.44 * (1.0 - k)

    ui4 = render_app_4k_view(highlights=hl, focus_dim=fdim)
    frame = camera_crop_4k(ui4, cx, cy, zm)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if u < 6.75:
        a1 = snap_ease(0.65, 0.92, u) * (1.0 - snap_ease(6.45, 6.72, u))
        a2 = snap_ease(2.40, 2.68, u) * (1.0 - snap_ease(6.45, 6.72, u))
        draw_matte_pill(ov, 36, 22, "✓ PRE-CHECK OK · AR 0.75:1 · Risk 17.5/100",
                        "VIPPO Type VII · 3 Escape Sig Layers (6L 2+N+2) · 60 µm Ring",
                        accent=GREEN, prog=a1, slide_y=-18)
        draw_matte_pill(ov, 1244, 22, "✓ Fab-Ready Before Sequential Lamination",
                        "IPC-2226A, IPC-6012E & IPC-WP-023 Verified Pre-Fab",
                        accent=CYAN, prog=a2, align="right", slide_y=-18)
    else:
        p = snap_ease(7.70, 7.98, u) * (1.0 - snap_ease(10.72, 10.98, u))
        draw_matte_pill(ov, 640, 602, "SMTInsider · 31 Engineering Modules · Runs Locally in Browser",
                        "HDI/BGA, Stackup, SI/PI, HV Safety, Thermal, RF & DFM — Free & Local",
                        accent=GREEN, prog=p, align="center")

    frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
    if u < 0.28:
        frame = wipe_laser_h(s4_reader.get_frame(839), frame, snap_ease(0.0, 0.28, u), accent=GREEN, reverse=True)
    return frame


def run_preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s1 = VideoFrameReader(os.path.join(WORKDIR, "scene1_3d.mp4"), 255)
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 840)
    shots = [
        ("kf01_s1_hook.jpg", 3.5),
        ("kf02_s1_title.jpg", 10.3),
        ("kf03_s1_tabs.jpg", 13.5),
        ("kf04_s2_params.jpg", 27.0),
        ("kf05_s2_vippo.jpg", 34.0),
        ("kf06_s3_wp023.jpg", 44.5),
        ("kf07_s3_sweep_075.jpg", 51.5),    # Right on 0.75:1 Sweet Spot!
        ("kf08_s3_sweep_115.jpg", 56.8),    # In > 1.00:1 Plating Void Danger!
        ("kf09_s3_matrix.jpg", 59.5),       # Cost Ladder + Opaque 6-Card Matrix
        ("kf10_trans_expand.jpg", 62.12),   # Expanding 3D Viewport reveal!
        ("kf11_s4_stacked_crit.jpg", 66.5),
        ("kf12_s4_staggered_pass.jpg", 76.5),
        ("kf13_s4_ar_microsec.jpg", 85.5),  # Side-by-Side AR 1.15 Void vs AR 0.75 Solid Cu!
        ("kf14_s5_verify.jpg", 94.0),
        ("kf15_s5_endcard.jpg", 104.0),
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
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 840)
    audio_wav = os.path.join(WORKDIR, "master_audio.wav")

    cmd = [
        FFMPEG, "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", audio_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
        "-preset", "slow", "-crf", "17",
        "-x264-params", "aq-mode=3:deblock=-1,-1",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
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
            print(f"[hdi_compose_1080p] {f + 1}/{TOTAL_FRAMES} frames ({100.0 * (f + 1) / TOTAL_FRAMES:.1f}%)",
                  file=sys.stderr, flush=True)
    enc.stdin.close()
    ret = enc.wait()
    s1.close()
    s4.close()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"[hdi_compose_1080p] Done -> {out_mp4}")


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
