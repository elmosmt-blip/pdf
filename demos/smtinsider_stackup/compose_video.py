#!/usr/bin/env python3
"""
SMTInsider — PCB Stackup & Impedance Planner
101.00s (3,030 frames @ 1920x1080 Full HD 30fps) Razor-Sharp Broadcast Compositor.

Zero blurry cross-dissolves (100% hard-edge CAD iris, cyan/orange/emerald laser wipes,
real-viewport expand, and vertical center-split CAD shutter).
True 4K (3840x2160) UI master cropped with zoom <= 2.0x -> 1:1 native 1080p retina sharpness.

Usage:
  python3 compose_video.py --preview /tmp/stk_prev_hd
  python3 compose_video.py --render  demos/smtinsider_stackup/smtinsider_stackup_explainer.mp4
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
S = 1.5

FPS = 30
DUR = 101.0
TOTAL_FRAMES = int(DUR * FPS)  # 3030

FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/stk_vid"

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
    """Expands directly out of the 3D Stackup Viewport rect (1107, 94, 1914, 848) -> full 1920x1080!"""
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
# 4K APP VIEW + SPOTLIGHT + SUB-PIXEL CALIBRATED PREPREG H SWEEP OVERLAY
# ----------------------------------------------------------------------------
_APP_4K = None
_CACHE = {"key": None, "img": None}

# Verified Node calcExtStackupPlanner curve table (H mil -> W mil, Er_eff)
SWEEP_PTS = [
    (2.5, 4.46, 2.739), (3.5, 5.97, 2.763), (4.5, 7.28, 2.773),
    (4.8, 7.64, 2.774), (5.5, 8.45, 2.777), (7.0, 10.03, 2.778),
    (9.0, 11.96, 2.778), (12.0, 14.63, 2.777), (16.0, 18.00, 2.776),
]


def interp_sweep(h_val):
    h_val = clamp(h_val, 2.5, 16.0)
    for i in range(len(SWEEP_PTS) - 1):
        h0, w0, e0 = SWEEP_PTS[i]
        h1, w1, e1 = SWEEP_PTS[i + 1]
        if h0 <= h_val <= h1:
            t = (h_val - h0) / max(1e-6, h1 - h0)
            return lerp(w0, w1, t), lerp(e0, e1, t)
    return SWEEP_PTS[-1][1], SWEEP_PTS[-1][2]


def get_app_4k():
    global _APP_4K
    if _APP_4K is None:
        _APP_4K = Image.open(os.path.join(WORKDIR, "app_4k.png")).convert("RGBA")
    return _APP_4K


def render_app_4k_view(highlights=None, focus_dim=0.0, sweep_h=None):
    hl_key = tuple((r, c, round(a, 2)) for (r, c, a) in highlights) if highlights else None
    sw_key = None if sweep_h is None else round(sweep_h, 3)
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

    # Exact sub-pixel live sweep crosshair locked onto our 4K chart axes!
    # px0=604 (H=2.5), px1=2044 (H=16.0), py_bot=2028 (W=0 / Er=2.70), py_top=1744 (W=20 / Er=2.80)
    if sweep_h is not None:
        hv = clamp(sweep_h, 2.5, 16.0)
        wv, ev = interp_sweep(hv)
        ov4 = Image.new("RGBA", (UI_W, UI_H), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(ov4, "RGBA")
        x_pt = int(round(604.0 + (hv - 2.5) * (2044.0 - 604.0) / 13.5))
        y_w = int(round(2028.0 - (wv / 20.0) * (2028.0 - 1744.0)))
        y_e = int(round(2028.0 - ((ev - 2.70) / 0.10) * (2028.0 - 1744.0)))

        d4.line((x_pt, 1736, x_pt, 2032), fill=CYAN + (215,), width=4)
        d4.ellipse((x_pt - 14, y_w - 14, x_pt + 14, y_w + 14), fill=TEAL + (255,), outline=WHITE + (255,), width=4)
        d4.ellipse((x_pt - 14, y_e - 14, x_pt + 14, y_e + 14), fill=AMBER + (255,), outline=WHITE + (255,), width=4)

        is_des = (abs(hv - 4.8) < 0.30)
        tag = "JLCPCB 4L-3313 DESIGN PT!" if is_des else ("ULTRA-THIN HDI PREPREG" if hv < 3.6 else "THICK PREPREG (WIDE W)")
        tcol = GREEN if is_des else (CYAN if hv < 8.5 else AMBER)
        bw, bh = 420, 122
        bx = x_pt + 24 if x_pt < 1560 else (x_pt - bw - 24)
        by = 1756
        d4.rounded_rectangle((bx + 5, by + 6, bx + bw + 5, by + bh + 6), radius=14, fill=(2, 4, 8, 200))
        d4.rounded_rectangle((bx, by, bx + bw, by + bh), radius=14, fill=(7, 12, 20, 250), outline=tcol + (255,), width=4)
        d4.text((bx + 18, by + 11), f"Prepreg H = {hv:4.2f} mil", font=F4K(FONT_MONO_B, 24), fill=WHITE + (255,))
        d4.text((bx + 18, by + 45), f"W = {wv:5.2f} mil  |  Er = {ev:.3f}", font=F4K(FONT_MONO_B, 22), fill=TEAL + (255,))
        d4.text((bx + 18, by + 80), tag, font=F4K(FONT_MONO_B, 20), fill=tcol + (255,))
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


def draw_standards_matrix_overlay(overlay, prog, t_local):
    """Scene 3 OPAQUE 6-Card Multi-Standard Stackup & Fab Verification Reference Matrix."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dy = int(round(48 * (1.0 - prog)))
    x0, y0, x1, y1 = 46, 486 + dy, 1234, 694 + dy
    a_bg = int(252 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    draw_rr(draw, (x0 + 4, y0 + 5, x1 + 4, y1 + 5), radius=14, fill=(2, 4, 8, int(210 * prog)))
    draw_rr(draw, (x0, y0, x1, y1), radius=14, fill=(7, 11, 19, a_bg), outline=CYAN + (a_tx,), width=2)
    draw.text((x0 + 22, y0 + 13), "ONE STACKUP PLANNER  ·  EVERY HIGH-SPEED INTERFACE & FAB TOLERANCE VERIFIED",
              font=F(FONT_MONO_B, 15), fill=CYAN + (a_tx,))

    items = [
        ("50 Ω Single-Ended RF/Clk", "W = 9.47 mil · 3σ: 45.7–54.3 Ω", TEAL),
        ("90 Ω USB 2.0 / 3.2 Diff",  "W = 9.25 mil · S = 7.00 mil",    GOLD),
        ("100 Ω PCIe / Eth / HDMI",  "W = 7.64 mil · S = 7.00 mil",    GREEN),
        ("6L 100 Ω Buried Stripline","W = 3.62 mil · Er_eff = 3.920",  CYAN),
        ("Trapezoidal Etch (EF 2.5)","W_bot 8.39 / W_top 7.27 (+4.92Ω)", ORANGE),
        ("3σ Fab Tolerance (RSS)",   "92.80–107.20 Ω (±7.2% PASS ±10%)", GREEN),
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


def draw_s4_mini_card(overlay, board_idx, u_local, prog):
    """Scene 4 top-right razor-sharp live cross-section / symmetry telemetry card."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dx = int(round(24 * (1.0 - prog)))
    x0, y0, x1, y1 = 842 + dx, 20, 1254 + dx, 182
    a_bg = int(248 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    if board_idx == 0:
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 11), "4-LAYER STACK · 62.0 mil (1.57 mm)", font=F(FONT_MONO_B, 14), fill=CYAN + (a_tx,))
        rows = [
            ("L1 Signal (D+/D-)", "1.0 oz · W 7.64m", (232, 138, 56)),
            ("Prepreg 1-2 (3313)", "4.80 mil · Er 3.87", (158, 178, 96)),
            ("L2 GND Reference", "0.5 oz · Return Path", (196, 102, 42)),
            ("Core 2-3 (FR-4)", "48.2 mil · Er 4.03", (112, 142, 74)),
            ("L3 PWR / PP34 / L4", "Symmetric 0% Skew", GREEN),
        ]
        for ri, (rl, rv, rc) in enumerate(rows):
            ry = y0 + 38 + ri * 23
            draw_rr(draw, (x0 + 16, ry + 3, x0 + 28, ry + 15), radius=3, fill=rc + (a_tx,))
            draw.text((x0 + 36, ry), rl, font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
            draw.text((x0 + 216, ry), rv, font=F(FONT_MONO_B, 12), fill=rc + (a_tx,))

    elif board_idx == 1:
        # Synced with render_3d.cpp evalScene4 (6.5..13.5s -> u_w 0..7.0s, kFix snaps at 0.46..0.64 -> 3.2..4.5s)
        u_w = u_local - 6.5
        is_fixed = (u_w >= 3.85)
        col = GREEN if is_fixed else CRIMSON
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=col + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 12), "245°C REFLOW SYMMETRY MONITOR", font=F(FONT_MONO_B, 14), fill=col + (a_tx,))
        if not is_fixed:
            draw.text((x0 + 16, y0 + 40), "WARP RISK: HIGH  (25% SKEW!)", font=F(FONT_MONO_B, 16), fill=CRIMSON + (a_tx,))
            draw.text((x0 + 16, y0 + 70), "Top Cu: 2.5 oz  vs  Bot Cu: 1.5 oz", font=F(FONT_MONO, 13), fill=AMBER + (a_tx,))
            draw.text((x0 + 16, y0 + 94), "Top PP: 10.0m   vs  Bot PP: 4.8m", font=F(FONT_MONO, 13), fill=AMBER + (a_tx,))
            draw.text((x0 + 16, y0 + 124), "⚠ BGA Solder-Ball Crack & Bow Risk", font=F(FONT_MONO_B, 13), fill=(255, 165, 150, a_tx))
        else:
            draw.text((x0 + 16, y0 + 40), "WARP RISK: LOW   (0.0% SKEW)", font=F(FONT_MONO_B, 16), fill=GREEN + (a_tx,))
            draw.text((x0 + 16, y0 + 70), "Top Cu: 1.5 oz  ==  Bot Cu: 1.5 oz", font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
            draw.text((x0 + 16, y0 + 94), "Top PP: 4.80m   ==  Bot PP: 4.80m", font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
            draw.text((x0 + 16, y0 + 124), "✓ Flat Through 245°C Lead-Free Reflow", font=F(FONT_MONO_B, 13), fill=GREEN + (a_tx,))

    else:
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=TEAL + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 11), "6L BURIED DIFF STRIPLINE (100 Ω)", font=F(FONT_MONO_B, 14), fill=TEAL + (a_tx,))
        draw.text((x0 + 16, y0 + 36), "W = 3.62 mil  |  S = 7.00 mil  |  Er = 3.92", font=F(FONT_MONO_B, 13), fill=WHITE + (a_tx,))
        # Crisp vector stripline cross-section: L2 GND above, [D+] [D-] between, L5 GND below
        draw.rectangle((x0 + 22, y0 + 68, x1 - 22, y0 + 76), fill=(196, 102, 42, a_tx))
        draw.text((x0 + 24, y0 + 54), "L2 GND SHIELD", font=F(FONT_MONO, 11), fill=GOLD + (a_tx,))
        draw.rectangle((x0 + 132, y0 + 94, x0 + 186, y0 + 108), fill=CYAN + (a_tx,))
        draw.rectangle((x0 + 226, y0 + 94, x0 + 280, y0 + 108), fill=AMBER + (a_tx,))
        draw.text((x0 + 148, y0 + 112), "D+", font=F(FONT_MONO_B, 12), fill=CYAN + (a_tx,))
        draw.text((x0 + 242, y0 + 112), "D-", font=F(FONT_MONO_B, 12), fill=AMBER + (a_tx,))
        draw.rectangle((x0 + 22, y0 + 134, x1 - 22, y0 + 142), fill=(196, 102, 42, a_tx))
        draw.text((x0 + 24, y0 + 144), "L5 GND SHIELD  ·  Zero EMI Radiation", font=F(FONT_MONO, 11), fill=GREEN + (a_tx,))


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

    draw_rr(draw, (148, 104, 1132, 616), radius=24, fill=(10, 17, 28, 255), outline=CYAN + (255,), width=3)
    draw_smt_logo(draw, 586, 134, 108)

    t1 = "SMTInsider — PCB Stackup & Impedance Planner"
    w1 = int(draw.textlength(t1, font=F(FONT_SANS_B, 34)))
    draw.text(((HUD_LOG_W - w1) // 2, 268 + int(10 * (1 - a1))), t1, font=F(FONT_SANS_B, 34), fill=WHITE + (int(255 * a1),))

    t2 = "FAB PRESETS  ·  INVERSE W/S/H SOLVER  ·  3σ TOLERANCE  ·  3D STACKUP LAB"
    w2 = int(draw.textlength(t2, font=F(FONT_MONO_B, 16)))
    draw.text(((HUD_LOG_W - w2) // 2, 328 + int(10 * (1 - a2))), t2, font=F(FONT_MONO_B, 16), fill=TEAL + (int(255 * a2),))

    tb = "Launch Stackup & Impedance Planner"
    wb = int(draw.textlength(tb, font=F(FONT_SANS_B, 22)))
    btn_w = wb + 76
    bx = (HUD_LOG_W - btn_w) // 2
    by = 392 + int(12 * (1 - a2))
    draw_rr(draw, (bx, by, bx + btn_w, by + 64), radius=14,
            fill=(0, 210, 236, int(255 * a2)), outline=WHITE + (int(220 * a2),), width=2)
    draw.text(((HUD_LOG_W - wb) // 2, by + 19), tb, font=F(FONT_SANS_B, 22), fill=(6, 16, 26, int(255 * a2)))

    turl = "www.smtinsider.com/tools"
    wurl = int(draw.textlength(turl, font=F(FONT_MONO_B, 26)))
    draw.text(((HUD_LOG_W - wurl) // 2, 496 + int(10 * (1 - a3))), turl, font=F(FONT_MONO_B, 26), fill=AMBER + (int(255 * a3),))

    tfoot = "✓ 31 Engineering Modules   ·   ✓ Altium / KiCad Export   ·   ✓ Runs Locally in Browser"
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
# MASTER 101.00s NATIVE 1080p FRAME COMPOSER
# ----------------------------------------------------------------------------
def compose_frame(t, s1_reader, s4_reader):
    # ==================== SCENE 1: 3D STACKUP HOOK + TITLE CARD + TAB ENTRY (0.0 .. 16.0s) ====================
    if t < 16.0:
        if t < 9.0:
            base = s1_reader.get_frame(int(t * FPS)).copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)

            # Left callout pointing to Trapezoidal Differential Microstrip Pair (D+ / D-)!
            w_p = snap_ease(1.1, 1.38, t) * (1.0 - snap_ease(8.70, 8.95, t))
            if w_p > 0.02:
                wx, wy, ww, wh = 56, int(68 - 16 * (1.0 - w_p)), 448, 74
                a_w = int(255 * min(1.0, w_p * 1.4))
                draw.line((wx + ww - 24, wy + wh, 488, 250), fill=CYAN + (a_w,), width=3)
                draw.ellipse((481, 243, 495, 257), fill=CYAN + (a_w,), outline=WHITE + (a_w,), width=2)
                draw_rr(draw, (wx, wy, wx + ww, wy + wh), radius=14,
                        fill=(8, 18, 28, int(250 * min(1.0, w_p * 1.4))),
                        outline=CYAN + (a_w,), width=3)
                draw.text((wx + 18, wy + 11), "100.00 Ω DIFF PAIR · W=7.64m · S=7.0m", font=F(FONT_MONO_B, 17), fill=CYAN + (a_w,))
                draw.text((wx + 18, wy + 41), "GUESSING H OR W BREAKS EYE DIAGRAMS", font=F(FONT_MONO_B, 13), fill=WHITE + (a_w,))

            # Right callout pointing to Balanced 7-Layer Stackup!
            r_p = snap_ease(2.6, 2.88, t) * (1.0 - snap_ease(8.70, 8.95, t))
            if r_p > 0.02:
                rx, ry, rw, rh = 816, int(68 - 16 * (1.0 - r_p)), 404, 74
                a_r = int(255 * min(1.0, r_p * 1.4))
                draw.line((rx + 28, ry + rh, 892, 345), fill=AMBER + (a_r,), width=3)
                draw.ellipse((885, 338, 899, 352), fill=AMBER + (a_r,), outline=WHITE + (a_r,), width=2)
                draw_rr(draw, (rx, ry, rx + rw, ry + rh), radius=14,
                        fill=(26, 16, 8, int(250 * min(1.0, r_p * 1.4))),
                        outline=AMBER + (a_r,), width=2)
                draw.text((rx + 18, ry + 11), "4L 62.0 mil · SYMMETRIC STACKUP", font=F(FONT_MONO_B, 17), fill=AMBER + (a_r,))
                draw.text((rx + 18, ry + 41), "ASYMMETRIC COPPER WARPS IN 245°C REFLOW", font=F(FONT_MONO_B, 13), fill=(255, 206, 148, a_r))

            o1 = snap_ease(0.45, 0.72, t) * (1.0 - snap_ease(8.70, 8.95, t))
            draw_matte_pill(ov, 44, 616, "SMTInsider · PCB Stackup & Impedance Planner",
                            "Day-One Foundation for Every High-Speed Multi-Layer PCB", accent=CYAN, prog=o1)
            base = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
            if t < 0.25:
                base = wipe_iris_open(base, snap_ease(0.0, 0.25, t), accent=CYAN)
            return base
        else:
            u = t - 9.0  # 0.0 .. 7.0s
            z_tab = snap_ease(3.75, 4.35, u)
            hl = [((22, 58, 315, 108), CYAN, z_tab), ((1927, 118, 2548, 166), AMBER, z_tab)] if z_tab > 0.05 else None
            ui4 = render_app_4k_view(highlights=hl, focus_dim=0.40 * z_tab)
            cx = lerp(UI_W * 0.5, 1320.0, z_tab)
            cy = lerp(UI_H * 0.5, 440.0, z_tab)
            zm = lerp(1.0, 1.42, z_tab)
            frame = camera_crop_4k(ui4, cx, cy, zm)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)
            tc_p = snap_ease(0.20, 0.44, u) * (1.0 - snap_ease(3.45, 3.72, u))
            if tc_p > 0.02:
                dy = int(round(22 * (1.0 - tc_p)))
                tx0, ty0, tx1, ty1 = 136, 224 + dy, 1144, 470 + dy
                a_bg = int(252 * min(1.0, tc_p * 1.4))
                a_tx = int(255 * min(1.0, tc_p * 1.4))
                draw_rr(draw, (tx0 + 5, ty0 + 6, tx1 + 5, ty1 + 6), radius=20, fill=(2, 4, 8, int(210 * tc_p)))
                draw_rr(draw, (tx0, ty0, tx1, ty1), radius=20, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=3)
                draw_rr(draw, (tx0 + 28, ty0 + 28, tx0 + 36, ty1 - 28), radius=4, fill=AMBER + (a_tx,))
                draw.text((tx0 + 58, ty0 + 30), "SMTINSIDER PCB STACKUP SI/PI TOOLKIT",
                          font=F(FONT_MONO_B, 17), fill=CYAN + (a_tx,))
                draw.text((tx0 + 58, ty0 + 66), "STACKUP & IMPEDANCE PLANNER",
                          font=F(FONT_SANS_B, 40), fill=WHITE + (a_tx,))
                draw.text((tx0 + 58, ty0 + 128), "Fab Presets · Inverse W/S/H Solver · 3σ Tolerance · 3D Cutaway",
                          font=F(FONT_SANS, 22), fill=(255, 206, 128, a_tx))
                draw.text((tx0 + 58, ty0 + 180), "JLCPCB · PCBWay · Eurocircuits · IPC Class 3 Isola 370HR  ·  Altium / KiCad Export",
                          font=F(FONT_MONO, 15), fill=SLATE_LT + (a_tx,))

            tb_p = snap_ease(4.25, 4.52, u) * (1.0 - snap_ease(6.72, 6.98, u))
            draw_matte_pill(ov, 640, 594, "SI & High-Speed  →  Stackup & Impedance Planner",
                            "IPC-2141 / Wadell / Hammerstad-Jensen · Live 3D Stackup Synchronization",
                            accent=CYAN, prog=tb_p, align="center")
            frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
            if u < 0.28:
                frame = wipe_laser_h(s1_reader.get_frame(269), frame, snap_ease(0.0, 0.28, u), accent=CYAN)
            return frame

    # ==================== SCENE 2: FAB PRESETS, SOLVER & LAYER EDITOR (16.0 .. 39.0s) ====================
    if t < 39.0:
        u = t - 16.0  # 0.0 .. 23.0s
        if u < 6.4:
            # Phase A: Verified Fabricator Presets + EDA Export Strip
            a = snap_ease(0.20, 0.50, u) * (1.0 - snap_ease(6.10, 6.40, u))
            hl = [((486, 188, 2192, 320), TEAL, a)]
            k = snap_ease(0.0, 0.55, u)
            cx = lerp(1320.0, 1340.0, k)
            cy = lerp(440.0, 490.0, k)
            zm = lerp(1.42, 1.92, k)
        elif u < 15.8:
            # Phase B: Impedance Synthesis Target & Inverse Solver Results (100.00 Ohm · W=7.64 mil!)
            k = snap_ease(6.4, 6.95, u)
            cx = 1340.0
            cy = lerp(490.0, 590.0, k)
            zm = 1.92
            a = snap_ease(6.55, 6.85, u) * (1.0 - snap_ease(15.50, 15.80, u))
            hl = [((486, 334, 2192, 800), CYAN, a)]
            if u >= 10.2:
                hl.append(((506, 550, 2172, 792), GREEN, a))
        else:
            # Phase C: 7-Layer Stackup Editor Table (L1..L4, 62.0 mil)
            k = snap_ease(15.8, 16.38, u)
            cx = 1340.0
            cy = lerp(590.0, 1390.0, k)
            zm = 1.92
            a = snap_ease(16.0, 16.30, u) * (1.0 - snap_ease(22.65, 22.98, u))
            hl = [((486, 1238, 2192, 1628), GOLD, a)]

        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.42)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ScaledDraw(ov, S)

        # Animated cursor clicking JLCPCB 4L-3313 preset & Apply Solved W/S/H
        if 1.1 <= u <= 3.1:
            kc = snap_ease(1.1, 1.85, u)
            mx, my = int(lerp(680, 228, kc)), int(lerp(420, 135, kc))
            cp = clamp((u - 1.95) / 0.45) if u >= 1.95 else 0.0
            draw_cursor(draw, mx, my, cp)
        elif 8.8 <= u <= 10.8:
            kc = snap_ease(8.8, 9.55, u)
            mx, my = int(lerp(560, 1080, kc)), int(lerp(360, 212, kc))
            cp = clamp((u - 9.65) / 0.45) if u >= 9.65 else 0.0
            draw_cursor(draw, mx, my, cp)

        if u < 6.35:
            p = snap_ease(0.55, 0.82, u) * (1.0 - snap_ease(6.05, 6.32, u))
            draw_matte_pill(ov, 640, 610, "Verified Fabricator Presets: JLCPCB, PCBWay, Eurocircuits & IPC Class 3",
                            "One-Click 2L to 16L Presets with Real Prepreg Er, Core Thickness & Free POFV",
                            accent=TEAL, prog=p, align="center")
        elif u < 15.75:
            p = snap_ease(6.90, 7.18, u) * (1.0 - snap_ease(15.45, 15.72, u))
            draw_matte_pill(ov, 640, 610, "Bisection Inverse Solver: 100.00 Ω Locked (+0.00% Error)",
                            "4L 62 mil Stack (H = 4.80 mil) → Solved W = 7.64 mil, S = 7.00 mil · Z0 = 56.31 Ω",
                            accent=GREEN, prog=p, align="center")
        else:
            p = snap_ease(16.35, 16.62, u) * (1.0 - snap_ease(22.68, 22.95, u))
            draw_matte_pill(ov, 640, 610, "Full 7-Layer Stackup Table · Instant Multi-Interface Synthesis",
                            "Same 4L Stack: 50 Ω SE = 9.47 mil  ·  90 Ω USB = 9.25 mil  ·  100 Ω Diff = 7.64 mil",
                            accent=GOLD, prog=p, align="center")

        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 3: ETCH, 3-SIGMA TOLERANCE & LIVE SWEEP CHART (39.0 .. 62.0s) ====================
    if t < 62.0:
        u = t - 39.0  # 0.0 .. 23.0s
        if u < 11.2:
            # Phase A: Trapezoidal Etch (+4.92 Ohm) + 3-Sigma Band (92.8-107.2 Ohm) + RSS Sensitivity Bars
            k = snap_ease(0.0, 0.58, u)
            cx = 1340.0
            cy = lerp(1390.0, 1020.0, k)
            zm = 1.92
            a = snap_ease(0.25, 0.55, u) * (1.0 - snap_ease(10.90, 11.20, u))
            if u < 5.6:
                hl = [((506, 880, 1304, 1204), ORANGE, a), ((486, 816, 2192, 1222), CYAN, 0.45 * a)]
            else:
                hl = [((1316, 880, 2172, 1204), CYAN, a), ((506, 880, 1304, 1204), GREEN, 0.55 * a)]
            sw_h = None
        else:
            # Phase B: Dual-Axis Prepreg H Sweep Chart (11.2..23.0s) w/ LIVE SUB-PIXEL CROSSHAIR!
            u_c = u - 11.2  # 0.0 .. 11.8s
            if u_c < 0.6:
                sw_h = 2.5
            elif u_c < 2.8:
                sw_h = lerp(2.5, 4.8, smoother(0.6, 2.3, u_c))  # Pause cleanly at 4.80 mil Design Pt!
            elif u_c < 4.2:
                sw_h = 4.80
            elif u_c < 6.8:
                sw_h = lerp(4.8, 16.0, smoother(4.2, 6.4, u_c))
            else:
                sw_h = None  # Clear crosshair as Opaque Multi-Standard Matrix slides in cleanly!

            k = snap_ease(11.2, 11.78, u)
            k_m = snap_ease(17.8, 18.35, u)
            cx = 1340.0
            cy = lerp(1020.0, 1740.0, k) + lerp(0.0, -90.0, k_m)
            zm = lerp(1.92, 1.88, k) + lerp(0.0, -0.14, k_m)
            hl = [((486, 1644, 2192, 2092), TEAL if sw_h is not None else GOLD, snap_ease(11.4, 11.75, u))]

        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.44, sweep_h=sw_h)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if u < 5.6:
            p = snap_ease(0.55, 0.82, u) * (1.0 - snap_ease(5.32, 5.58, u))
            draw_matte_pill(ov, 640, 610, "Real Copper Etches Trapezoidally: +4.92 Ω Shift at EF = 2.5!",
                            "W_bot = 8.39 mil vs W_top = 7.27 mil → Auto-Compensated Before Tape-Out",
                            accent=ORANGE, prog=p, align="center")
        elif u < 11.15:
            p = snap_ease(5.65, 5.92, u) * (1.0 - snap_ease(10.85, 11.12, u))
            draw_matte_pill(ov, 640, 610, "3σ Process Tolerance: 92.80 – 107.20 Ω (±7.20% · PASS ±10%)",
                            "RSS Drivers: Trace Width W (55.5%) · Prepreg H (31.0%) · Dk (7.8%) · Spacing S (5.5%)",
                            accent=GREEN, prog=p, align="center")
        elif u < 17.95:
            p = snap_ease(11.75, 12.02, u) * (1.0 - snap_ease(17.68, 17.92, u))
            draw_matte_pill(ov, 46, 22, "Live Prepreg Sweep: Synthesized Trace Width W & Er_eff vs. Dielectric H",
                            "H = 2.5 mil (W 4.46m)  →  Design Pt H = 4.8 mil (W 7.64m)  →  H = 16.0 mil (W 18.00m)",
                            accent=TEAL, prog=p, slide_y=-18)
        else:
            p = snap_ease(18.05, 18.32, u) * (1.0 - snap_ease(22.68, 22.95, u))
            draw_matte_pill(ov, 46, 22, "Complete High-Speed Stackup Synthesis & Tolerance Sign-Off",
                            "50 Ω RF · 90 Ω USB · 100 Ω PCIe/Ethernet · 6L Stripline · Etch & 3σ Verified",
                            accent=GOLD, prog=p, slide_y=-18)

        mat_p = snap_ease(18.05, 18.40, u) * (1.0 - snap_ease(22.68, 22.95, u))
        draw_standards_matrix_overlay(ov, mat_p, max(0.0, u - 18.05))
        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 4: FULL-SCREEN 3D STACKUP, WARPAGE & 6L STRIPLINE LAB (62.0 .. 83.0s) ====================
    if t < 83.0:
        u = t - 62.0  # 0.0 .. 21.0s
        idx = int(u * FPS)
        base = s4_reader.get_frame(idx).copy()

        # Hard-edge expanding 3D Viewport reveal straight out of the 4K app's 3D Viewport!
        if u < 0.30:
            ui_full = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_viewport_expand(ui_full, base, snap_ease(0.0, 0.30, u), accent=CYAN)

        # Crisp internal 0.24s laser wipes right at the 3D scene cuts (6.5s & 13.5s)!
        if 6.50 <= u < 6.74:
            base = wipe_laser_h(s4_reader.get_frame(194), base, snap_ease(6.50, 6.74, u), accent=ORANGE)
        elif 13.50 <= u < 13.74:
            base = wipe_laser_h(s4_reader.get_frame(404), base, snap_ease(13.50, 13.74, u), accent=CYAN)

        board_idx = 0 if u < 6.5 else (1 if u < 13.5 else 2)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hud_p = snap_ease(0.32, 0.58, u) * (1.0 - snap_ease(20.70, 20.98, u))

        draw_matte_pill(ov, 36, 22, "3D Multi-Layer Stackup & Impedance Lab",
                        "Real-Time Exploded Cutaway · Reflow Warpage · Shielded Stripline",
                        accent=CYAN, prog=hud_p, slide_y=-18)
        draw_s4_mini_card(ov, board_idx, u, hud_p)

        if board_idx == 0:
            p = snap_ease(0.45, 0.72, u) * (1.0 - snap_ease(6.22, 6.48, u))
            draw_matte_pill(ov, 36, 616, "View 1 · 4-Layer 62-mil Exploded Stackup & Odd-Mode Coupling",
                            "Trapezoidal D+/D- Pair (100 Ω) Over Solid L2 GND Reference Plane · 7 Solid Slabs",
                            accent=CYAN, prog=p)
        elif board_idx == 1:
            is_fixed = ((u - 6.5) >= 3.85)
            p = snap_ease(6.72, 6.98, u) * (1.0 - snap_ease(13.22, 13.48, u))
            if not is_fixed:
                draw_matte_pill(ov, 36, 616, "View 2 · Asymmetric Stackup Warps in 245°C Lead-Free Reflow!",
                                "2 oz Top Cu + 10 mil Top PP vs 1 oz Bot + 4.8 mil PP → 25% Skew · WARP RISK: HIGH",
                                accent=CRIMSON, prog=p)
            else:
                draw_matte_pill(ov, 36, 616, "View 2 · Balanced Symmetric Stackup Stays Razor-Flat!",
                                "Matched 1.5 oz Top/Bot Copper & 4.8 mil Prepregs → 0.0% Skew · WARP RISK: LOW",
                                accent=GREEN, prog=p)
        else:
            p = snap_ease(13.72, 13.98, u) * (1.0 - snap_ease(20.68, 20.96, u))
            draw_matte_pill(ov, 36, 616, "View 3 · 6-Layer High-Speed Buried Diff Stripline (100 Ω)",
                            "L3 Pair (W = 3.62 mil, Er_eff = 3.92) Fully Shielded Between L2 & L5 GND Planes",
                            accent=TEAL, prog=p)

        return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 5: VERIFICATION, EDA EXPORT & CLOSING CTA (83.0 .. 101.0s) ====================
    u = t - 83.0  # 0.0 .. 18.0s
    if u >= 13.0:
        ec_t = u - 13.0  # 0.0 .. 5.0s
        ec = draw_end_card(ec_t)
        if ec_t < 0.32:
            full_ui = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_center_split(full_ui, ec, snap_ease(0.0, 0.32, ec_t), accent=CYAN)
        return ec

    if u < 6.4:
        a = snap_ease(0.20, 0.50, u) * (1.0 - snap_ease(6.10, 6.40, u))
        hl = [((2214, 1712, 3828, 2092), GREEN, a)]
        k = snap_ease(0.0, 0.45, u)
        cx = lerp(2960.0, 2900.0, k)
        cy = lerp(1760.0, 1720.0, k)
        zm = 1.88
        fdim = 0.44
    elif u < 10.0:
        a = snap_ease(6.45, 6.75, u) * (1.0 - snap_ease(9.70, 10.00, u))
        hl = [((486, 272, 2192, 322), GOLD, a), ((486, 188, 2192, 322), TEAL, 0.55 * a)]
        k = snap_ease(6.4, 7.00, u)
        cx = lerp(2900.0, 1340.0, k)
        cy = lerp(1720.0, 480.0, k)
        zm = lerp(1.88, 1.86, k)
        fdim = 0.42
    else:
        k = snap_ease(10.0, 10.85, u)
        hl = None
        cx = lerp(1340.0, UI_W * 0.5, k)
        cy = lerp(480.0, UI_H * 0.5, k)
        zm = lerp(1.86, 1.0, k)
        fdim = 0.42 * (1.0 - k)

    ui4 = render_app_4k_view(highlights=hl, focus_dim=fdim)
    frame = camera_crop_4k(ui4, cx, cy, zm)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if u < 6.35:
        a1 = snap_ease(0.65, 0.92, u) * (1.0 - snap_ease(6.05, 6.32, u))
        a2 = snap_ease(2.60, 2.88, u) * (1.0 - snap_ease(6.05, 6.32, u))
        draw_matte_pill(ov, 36, 22, "✓ PRE-CHECK OK · 100.00 Ω · 3σ PASS",
                        "Bisection Converged (+0.00%) · 3σ 92.8–107.2 Ω · Etch Comp.",
                        accent=GREEN, prog=a1, slide_y=-18)
        draw_matte_pill(ov, 1244, 22, "✓ WARP RISK: LOW · 0.0% Skew",
                        "Symmetric Core 2-3 · Flat Through 245°C Reflow",
                        accent=CYAN, prog=a2, align="right", slide_y=-18)
    elif u < 9.95:
        p = snap_ease(6.95, 7.22, u) * (1.0 - snap_ease(9.65, 9.92, u))
        draw_matte_pill(ov, 640, 606, "One-Click Direct EDA Export & Fabricator Sign-Off Sheet",
                        "Altium Stackup (.csv) · KiCad Rules (.json) · Cadence (.xml) · Printable Fab PDF",
                        accent=GOLD, prog=p, align="center")
    else:
        p = snap_ease(10.85, 11.12, u) * (1.0 - snap_ease(12.72, 12.98, u))
        draw_matte_pill(ov, 640, 602, "SMTInsider · 31 Engineering Modules · Runs Locally in Browser",
                        "Zero Cloud Lock-In · Stackup, SI/PI, Thermal, RF & DFM Unified",
                        accent=GREEN, prog=p, align="center")

    frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
    if u < 0.28:
        frame = wipe_laser_h(s4_reader.get_frame(629), frame, snap_ease(0.0, 0.28, u), accent=GREEN, reverse=True)
    return frame


def run_preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s1 = VideoFrameReader(os.path.join(WORKDIR, "scene1_3d.mp4"), 270)
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 630)
    shots = [
        ("kf01_s1_hook.jpg", 3.6),
        ("kf02_trans_laser1.jpg", 9.10),
        ("kf03_s1_title.jpg", 11.0),
        ("kf04_s2_solver.jpg", 27.5),
        ("kf05_s2_table.jpg", 35.0),
        ("kf06_s3_etch_3sig.jpg", 45.5),
        ("kf07_s3_sweep.jpg", 53.6),         # Live sweep right at H = 4.80 mil Design Pt!
        ("kf08_s3_matrix.jpg", 59.5),        # Opaque 6-card Standards Matrix
        ("kf09_trans_expand.jpg", 62.12),    # Expanding 3D Viewport reveal!
        ("kf10_s4_exploded.jpg", 65.2),
        ("kf11_s4_warp_high.jpg", 70.2),
        ("kf12_s4_warp_flat.jpg", 74.0),
        ("kf13_s4_6l_strip.jpg", 79.2),
        ("kf14_s5_verify.jpg", 86.5),
        ("kf15_s5_endcard.jpg", 99.0),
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
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 630)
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
            print(f"[stk_compose_1080p] {f + 1}/{TOTAL_FRAMES} frames ({100.0 * (f + 1) / TOTAL_FRAMES:.1f}%)",
                  file=sys.stderr, flush=True)
    enc.stdin.close()
    ret = enc.wait()
    s1.close()
    s4.close()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"[stk_compose_1080p] Done -> {out_mp4}")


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
