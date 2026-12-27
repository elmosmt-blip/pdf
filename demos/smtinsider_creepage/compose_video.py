#!/usr/bin/env python3
"""
SMTInsider — IEC 60664-1 / 62368-1 High-Voltage Creepage, Clearance & Air Slots
110.00s (3,300 frames @ 1920x1080 Full HD 30fps) Razor-Sharp Broadcast Compositor.

Zero blurry cross-dissolves (100% hard-edge CAD iris, cyan/amber/emerald laser wipes,
real-viewport expand, and vertical center-split CAD shutter).
True 4K (3840x2160) UI master cropped with zoom <= 2.0x -> 1:1 native 1080p retina sharpness.
Encoded at H.264 High@L4.2 CRF 17 (preset slow) + 192kbps Stereo AAC (~28-31 MB).

Usage:
  python3 compose_video.py --preview /tmp/crp_prev_hd
  python3 compose_video.py --render  demos/smtinsider_creepage/smtinsider_creepage_explainer.mp4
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
DUR = 110.0
TOTAL_FRAMES = int(DUR * FPS)  # 3300

FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/crp_vid"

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
    """Expands directly out of the 3D HV Isolation Viewport rect (1107, 94, 1914, 848) -> full 1920x1080!"""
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
# 4K APP VIEW + SPOTLIGHT + SUB-PIXEL CALIBRATED VOLTAGE SWEEP OVERLAY
# ----------------------------------------------------------------------------
_APP_4K = None
_CACHE = {"key": None, "img": None}

# Verified Node calcExtIecCreepage voltageSweep table (Vrms -> reqCreepage mm, reqClearance mm)
V_SWEEP_PTS = [
    (50, 3.00, 3.00), (100, 3.00, 3.00), (150, 3.14, 3.00), (230, 4.60, 3.00),
    (320, 6.40, 3.00), (400, 8.00, 3.00), (500, 10.00, 3.00),
    (630, 12.60, 3.00), (800, 16.00, 3.00), (1000, 20.00, 3.00),
]


def interp_voltage_sweep(v_val):
    v_val = clamp(v_val, 50.0, 1000.0)
    for i in range(len(V_SWEEP_PTS) - 1):
        v0, c0, cl0 = V_SWEEP_PTS[i]
        v1, c1, cl1 = V_SWEEP_PTS[i + 1]
        if v0 <= v_val <= v1:
            t = (v_val - v0) / max(1e-6, v1 - v0)
            return lerp(c0, c1, t), lerp(cl0, cl1, t)
    return V_SWEEP_PTS[-1][1], V_SWEEP_PTS[-1][2]


def get_app_4k():
    global _APP_4K
    if _APP_4K is None:
        _APP_4K = Image.open(os.path.join(WORKDIR, "app_4k.png")).convert("RGBA")
    return _APP_4K


def render_app_4k_view(highlights=None, focus_dim=0.0, sweep_v=None):
    hl_key = tuple((r, c, round(a, 2)) for (r, c, a) in highlights) if highlights else None
    sw_key = None if sweep_v is None else round(sweep_v, 1)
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

    # Exact sub-pixel live voltage sweep crosshair locked onto our 4K chart axes!
    # px0=604 (50V), px1=2044 (1000V), py_bot=2028 (0mm), py_top=1672 (20mm)
    if sweep_v is not None:
        vv = clamp(sweep_v, 50.0, 1000.0)
        crp_req, clr_req = interp_voltage_sweep(vv)
        ov4 = Image.new("RGBA", (UI_W, UI_H), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(ov4, "RGBA")
        x_pt = int(round(604.0 + (vv - 50.0) * (2044.0 - 604.0) / 950.0))
        y_crp = int(round(2028.0 - (crp_req / 20.0) * (2028.0 - 1672.0)))
        y_clr = int(round(2028.0 - (clr_req / 20.0) * (2028.0 - 1672.0)))

        d4.line((x_pt, 1666, x_pt, 2032), fill=CYAN + (215,), width=4)
        d4.ellipse((x_pt - 14, y_crp - 14, x_pt + 14, y_crp + 14), fill=AMBER + (255,), outline=WHITE + (255,), width=4)
        d4.ellipse((x_pt - 12, y_clr - 12, x_pt + 12, y_clr + 12), fill=CYAN + (255,), outline=WHITE + (255,), width=4)

        is_des = (abs(vv - 400.0) < 18.0)
        is_ev = (abs(vv - 800.0) < 25.0)
        if is_des:
            tag, tcol = "400V DESIGN PT · SLOT PASS (+2.23mm)!", GREEN
        elif is_ev:
            tag, tcol = "800V EV CLASS · 16.0mm REINF CREEPAGE", AMBER
        elif crp_req <= 10.23:
            tag, tcol = f"SLOT MARGIN: +{10.23 - crp_req:.2f} mm (PASS)", TEAL
        else:
            tag, tcol = f"EXCEEDS 10.23mm SLOT — LONGER SLOT/RIB", ORANGE

        bw, bh = 520, 124
        bx = x_pt + 24 if x_pt < 1460 else (x_pt - bw - 24)
        by = 1690
        d4.rounded_rectangle((bx + 5, by + 6, bx + bw + 5, by + bh + 6), radius=14, fill=(2, 4, 8, 200))
        d4.rounded_rectangle((bx, by, bx + bw, by + bh), radius=14, fill=(7, 12, 20, 250), outline=tcol + (255,), width=4)
        d4.text((bx + 18, by + 11), f"Working Voltage = {vv:5.0f} Vrms", font=F4K(FONT_MONO_B, 24), fill=WHITE + (255,))
        d4.text((bx + 18, by + 45), f"Req Crp = {crp_req:5.2f} mm  |  Clr = {clr_req:.2f} mm", font=F4K(FONT_MONO_B, 22), fill=AMBER + (255,))
        d4.text((bx + 18, by + 81), tag, font=F4K(FONT_MONO_B, 19), fill=tcol + (255,))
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


def draw_safety_matrix_overlay(overlay, prog, t_local):
    """Scene 3 OPAQUE 6-Card IEC Safety & High-Altitude Reference Matrix."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dy = int(round(48 * (1.0 - prog)))
    x0, y0, x1, y1 = 46, 486 + dy, 1234, 694 + dy
    a_bg = int(252 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    draw_rr(draw, (x0 + 4, y0 + 5, x1 + 4, y1 + 5), radius=14, fill=(2, 4, 8, int(210 * prog)))
    draw_rr(draw, (x0, y0, x1, y1), radius=14, fill=(7, 11, 19, a_bg), outline=CYAN + (a_tx,), width=2)
    draw.text((x0 + 22, y0 + 13), "ONE HIGH-VOLTAGE SOLVER  ·  EVERY IEC SAFETY STANDARD, ALTITUDE & BARRIER VERIFIED",
              font=F(FONT_MONO_B, 15), fill=CYAN + (a_tx,))

    items = [
        ("230V EU Mains (Reinforced)",  "U_imp 4kV · Clr 5.0 / Crp 10.23mm ✓", GREEN),
        ("Telecom PSU @ 5,000m",        "62368-1 · k_alt 1.48× · Clr 5.33mm ✓", CYAN),
        ("800V DC EV Inverter",         "OVC III · CTI I · Clr/Crp 6.27mm ✓",  GOLD),
        ("400V Industrial Drive PD3",   "GPO-3 Rib · Crp 12.68 / 12.60mm ✓",   TEAL),
        ("IEC Groove Width Rule X",     "PD1 0.25 · PD2 1.0 · PD3 1.5 mm",     AMBER),
        ("LPI Solder Mask Trap",        "Excluded! Use 60664-3 Coat -> PD1",   ORANGE),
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
    """Scene 4 top-right live High-Voltage Isolation Telemetry Card."""
    if prog <= 0.02:
        return
    draw = ScaledDraw(overlay, S)
    dx = int(round(24 * (1.0 - prog)))
    x0, y0, x1, y1 = 834 + dx, 20, 1254 + dx, 184
    a_bg = int(248 * min(1.0, prog * 1.4))
    a_tx = int(255 * min(1.0, prog * 1.4))

    if board_idx == 0:
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=CRIMSON + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 11), "BARE PCB GAP · 400 Vrms REINFORCED", font=F(FONT_MONO_B, 14), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 16, y0 + 38), "CREEPAGE FAIL  (-3.00 mm!)", font=F(FONT_MONO_B, 17), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 16, y0 + 70), "Air Clearance:   5.00 / 3.00 mm  PASS", font=F(FONT_MONO, 13), fill=CYAN + (a_tx,))
        draw.text((x0 + 16, y0 + 94), "Surf. Creepage:  5.00 / 8.00 mm  FAIL", font=F(FONT_MONO_B, 13), fill=ORANGE + (a_tx,))
        draw.text((x0 + 16, y0 + 126), "Surface Tracking & Carbonization Risk", font=F(FONT_MONO_B, 13), fill=(255, 165, 150, a_tx))

    elif board_idx == 1:
        u_s = u_local - 9.0
        is_cut = (u_s >= 2.2)
        col = GREEN if is_cut else AMBER
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=col + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 11), "CNC MILLED AIR SLOT (1.5 × 14 mm)", font=F(FONT_MONO_B, 14), fill=col + (a_tx,))
        if not is_cut:
            draw.text((x0 + 16, y0 + 40), "ROUTING THROUGH-BOARD SLOT...", font=F(FONT_MONO_B, 16), fill=AMBER + (a_tx,))
            draw.text((x0 + 16, y0 + 72), "Slot Width W = 1.50 mm >= X (1.00mm)", font=F(FONT_MONO, 13), fill=WHITE + (a_tx,))
            draw.text((x0 + 16, y0 + 98), "Breaking FR-4 Surface Path...", font=F(FONT_MONO, 13), fill=GOLD + (a_tx,))
        else:
            draw.text((x0 + 16, y0 + 38), "CERTIFIED PASS  (+2.23 mm!)", font=F(FONT_MONO_B, 17), fill=GREEN + (a_tx,))
            draw.text((x0 + 16, y0 + 70), "Air Clearance:   5.00 / 3.00 mm  PASS", font=F(FONT_MONO, 13), fill=CYAN + (a_tx,))
            draw.text((x0 + 16, y0 + 94), "Slot Creepage:  10.23 / 8.00 mm  PASS", font=F(FONT_MONO_B, 13), fill=GREEN + (a_tx,))
            draw.text((x0 + 16, y0 + 126), "✓ +5.23 mm Detour · Compact 5mm Pitch", font=F(FONT_MONO_B, 13), fill=TEAL + (a_tx,))

    else:
        draw_rr(draw, (x0, y0, x1, y1), radius=12, fill=(8, 13, 21, a_bg), outline=TEAL + (a_tx,), width=2)
        draw.text((x0 + 16, y0 + 11), "3.0 mm GPO-3 INSULATING BARRIER RIB", font=F(FONT_MONO_B, 14), fill=TEAL + (a_tx,))
        draw.text((x0 + 16, y0 + 36), "5,000 m ALTITUDE (k_alt = 1.48×) PASS!", font=F(FONT_MONO_B, 13), fill=GREEN + (a_tx,))
        # Crisp vector cross-section showing BOTH cyan Clearance & amber Creepage over vertical wall!
        draw.rectangle((x0 + 24, y0 + 132, x1 - 24, y0 + 144), fill=(42, 132, 78, a_tx))  # PCB
        draw.rectangle((x0 + 32, y0 + 122, x0 + 112, y0 + 132), fill=GOLD + (a_tx,))       # +HV pad
        draw.rectangle((x1 - 112, y0 + 122, x1 - 32, y0 + 132), fill=GOLD + (a_tx,))       # SELV pad
        mx = (x0 + x1) // 2
        draw.rectangle((mx - 10, y0 + 70, mx + 10, y0 + 132), fill=(226, 206, 152, a_tx))  # GPO-3 Wall
        draw.line([(x0 + 112, y0 + 122), (mx, y0 + 62), (x1 - 112, y0 + 122)], fill=CYAN + (a_tx,), width=3)
        draw.text((x0 + 24, y0 + 66), "Clr 8.45mm", font=F(FONT_MONO_B, 12), fill=CYAN + (a_tx,))
        draw.text((x1 - 118, y0 + 66), "Crp 10.23mm", font=F(FONT_MONO_B, 12), fill=AMBER + (a_tx,))
        draw.text((x0 + 24, y0 + 148), "Both Air & Surface Forced Over Wall", font=F(FONT_MONO, 11), fill=WHITE + (a_tx,))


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

    t1 = "SMTInsider — IEC HV Creepage & Air Slots"
    w1 = int(draw.textlength(t1, font=F(FONT_SANS_B, 34)))
    draw.text(((HUD_LOG_W - w1) // 2, 268 + int(10 * (1 - a1))), t1, font=F(FONT_SANS_B, 34), fill=WHITE + (int(255 * a1),))

    t2 = "IEC 60664-1  ·  IEC 62368-1  ·  ALTITUDE DERATING  ·  3D ISOLATION LAB"
    w2 = int(draw.textlength(t2, font=F(FONT_MONO_B, 16)))
    draw.text(((HUD_LOG_W - w2) // 2, 328 + int(10 * (1 - a2))), t2, font=F(FONT_MONO_B, 16), fill=TEAL + (int(255 * a2),))

    tb = "Launch IEC HV Creepage & Slots"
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

    tfoot = "✓ 31 Engineering Modules   ·   ✓ UL / TUV / CE Pre-Check   ·   ✓ Runs Locally in Browser"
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
# MASTER 110.00s NATIVE 1080p FRAME COMPOSER
# ----------------------------------------------------------------------------
def compose_frame(t, s1_reader, s4_reader):
    # ==================== SCENE 1: 3D HV ARC HOOK + TITLE CARD + TAB ENTRY (0.0 .. 15.5s) ====================
    if t < 15.5:
        if t < 8.5:
            base = s1_reader.get_frame(int(t * FPS)).copy()
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)

            # Left Cyan Callout -> Air Clearance Arc (5.00 mm >= 3.00 mm!)
            w_p = snap_ease(1.0, 1.28, t) * (1.0 - snap_ease(8.20, 8.45, t))
            if w_p > 0.02:
                wx, wy, ww, wh = 56, int(62 - 16 * (1.0 - w_p)), 436, 74
                a_w = int(255 * min(1.0, w_p * 1.4))
                draw.line((wx + ww - 36, wy + wh, 628, 286), fill=CYAN + (a_w,), width=3)
                draw.ellipse((621, 279, 635, 293), fill=CYAN + (a_w,), outline=WHITE + (a_w,), width=2)
                draw_rr(draw, (wx, wy, wx + ww, wy + wh), radius=14,
                        fill=(8, 18, 28, int(250 * min(1.0, w_p * 1.4))),
                        outline=CYAN + (a_w,), width=3)
                draw.text((wx + 18, wy + 11), "AIR CLEARANCE · 5.00 / 3.00 mm", font=F(FONT_MONO_B, 17), fill=CYAN + (a_w,))
                draw.text((wx + 18, wy + 41), "U_IMP = 4.0 kVpk · REINFORCED ISOLATION", font=F(FONT_MONO_B, 13), fill=WHITE + (a_w,))

            # Right Amber Callout -> Milled Air Slot Creepage Detour (10.23 mm >= 8.00 mm!)
            r_p = snap_ease(2.4, 2.68, t) * (1.0 - snap_ease(8.20, 8.45, t))
            if r_p > 0.02:
                rx, ry, rw, rh = 780, int(62 - 16 * (1.0 - r_p)), 444, 74
                a_r = int(255 * min(1.0, r_p * 1.4))
                draw.line((rx + 42, ry + rh, 718, 496), fill=AMBER + (a_r,), width=3)
                draw.ellipse((711, 489, 725, 503), fill=AMBER + (a_r,), outline=WHITE + (a_r,), width=2)
                draw_rr(draw, (rx, ry, rx + rw, ry + rh), radius=14,
                        fill=(26, 16, 8, int(250 * min(1.0, r_p * 1.4))),
                        outline=AMBER + (a_r,), width=2)
                draw.text((rx + 18, ry + 11), "SLOT CREEPAGE · 10.23 / 8.00 mm", font=F(FONT_MONO_B, 17), fill=AMBER + (a_r,))
                draw.text((rx + 18, ry + 41), "1.5 mm MILLED AIR SLOT RESCUES 5 mm PITCH", font=F(FONT_MONO_B, 13), fill=(255, 206, 148, a_r))

            o1 = snap_ease(0.45, 0.72, t) * (1.0 - snap_ease(8.20, 8.45, t))
            draw_matte_pill(ov, 44, 616, "SMTInsider · IEC High-Voltage Creepage & Air Slot Solver",
                            "UL / TUV / CE Pre-Compliance · IEC 60664-1 & IEC 62368-1", accent=CYAN, prog=o1)
            base = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
            if t < 0.25:
                base = wipe_iris_open(base, snap_ease(0.0, 0.25, t), accent=CYAN)
            return base
        else:
            u = t - 8.5  # 0.0 .. 7.0s
            z_tab = snap_ease(3.75, 4.35, u)
            hl = [((824, 58, 1114, 108), CYAN, z_tab), ((1293, 118, 2546, 166), AMBER, z_tab)] if z_tab > 0.05 else None
            ui4 = render_app_4k_view(highlights=hl, focus_dim=0.40 * z_tab)
            cx = lerp(UI_W * 0.5, 1650.0, z_tab)
            cy = lerp(UI_H * 0.5, 440.0, z_tab)
            zm = lerp(1.0, 1.42, z_tab)
            frame = camera_crop_4k(ui4, cx, cy, zm)

            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ScaledDraw(ov, S)
            tc_p = snap_ease(0.20, 0.44, u) * (1.0 - snap_ease(3.45, 3.72, u))
            if tc_p > 0.02:
                dy = int(round(22 * (1.0 - tc_p)))
                tx0, ty0, tx1, ty1 = 128, 224 + dy, 1152, 470 + dy
                a_bg = int(252 * min(1.0, tc_p * 1.4))
                a_tx = int(255 * min(1.0, tc_p * 1.4))
                draw_rr(draw, (tx0 + 5, ty0 + 6, tx1 + 5, ty1 + 6), radius=20, fill=(2, 4, 8, int(210 * tc_p)))
                draw_rr(draw, (tx0, ty0, tx1, ty1), radius=20, fill=(8, 13, 21, a_bg), outline=CYAN + (a_tx,), width=3)
                draw_rr(draw, (tx0 + 28, ty0 + 28, tx0 + 36, ty1 - 28), radius=4, fill=AMBER + (a_tx,))
                draw.text((tx0 + 58, ty0 + 30), "SMTINSIDER HIGH-VOLTAGE SAFETY SUITE",
                          font=F(FONT_MONO_B, 17), fill=CYAN + (a_tx,))
                draw.text((tx0 + 58, ty0 + 66), "IEC HV CREEPAGE & AIR SLOTS",
                          font=F(FONT_SANS_B, 40), fill=WHITE + (a_tx,))
                draw.text((tx0 + 58, ty0 + 128), "IEC 60664-1 · IEC 62368-1 · Altitude Derating · 3D Isolation Lab",
                          font=F(FONT_SANS, 22), fill=(255, 206, 128, a_tx))
                draw.text((tx0 + 58, ty0 + 180), "230V Mains · 5000m Telecom PSU · 800V EV Inverter · Industrial PD3 Drives",
                          font=F(FONT_MONO, 15), fill=SLATE_LT + (a_tx,))

            tb_p = snap_ease(4.25, 4.52, u) * (1.0 - snap_ease(6.72, 6.98, u))
            draw_matte_pill(ov, 640, 594, "Safety, HV & EMI  →  IEC HV Creepage & Slots",
                            "Deterministic IEC 60664-1 & 62368-1 Solver · Synchronized 3D Air Slot & Rib",
                            accent=CYAN, prog=tb_p, align="center")
            frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
            if u < 0.28:
                frame = wipe_laser_h(s1_reader.get_frame(254), frame, snap_ease(0.0, 0.28, u), accent=CYAN)
            return frame

    # ==================== SCENE 2: PRESETS, CLEARANCE/CREEPAGE & SOLDER MASK RULE (15.5 .. 38.0s) ====================
    if t < 38.0:
        u = t - 15.5  # 0.0 .. 22.5s
        if u < 6.4:
            a = snap_ease(0.20, 0.50, u) * (1.0 - snap_ease(6.10, 6.40, u))
            hl = [((486, 188, 2192, 300), TEAL, a)]
            k = snap_ease(0.0, 0.55, u)
            cx = lerp(1650.0, 1340.0, k)
            cy = lerp(440.0, 490.0, k)
            zm = lerp(1.42, 1.92, k)
        elif u < 16.4:
            k = snap_ease(6.4, 6.95, u)
            cx = 1340.0
            cy = lerp(490.0, 590.0, k)
            zm = 1.92
            a = snap_ease(6.55, 6.85, u) * (1.0 - snap_ease(16.10, 16.40, u))
            hl = [((486, 316, 2192, 728), CYAN, a)]
            if u >= 10.2:
                hl.append(((506, 580, 2172, 720), GREEN, a))
        else:
            k = snap_ease(16.4, 16.95, u)
            cx = 1340.0
            cy = lerp(590.0, 740.0, k)
            zm = 1.92
            a = snap_ease(16.6, 16.90, u) * (1.0 - snap_ease(22.15, 22.48, u))
            hl = [((504, 730, 2174, 808), AMBER, a)]

        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.44)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ScaledDraw(ov, S)
        if 1.1 <= u <= 3.1:
            kc = snap_ease(1.1, 1.85, u)
            mx, my = int(lerp(720, 240, kc)), int(lerp(420, 148, kc))
            cp = clamp((u - 1.95) / 0.45) if u >= 1.95 else 0.0
            draw_cursor(draw, mx, my, cp)

        if u < 6.35:
            p = snap_ease(0.55, 0.82, u) * (1.0 - snap_ease(6.05, 6.32, u))
            draw_matte_pill(ov, 640, 610, "4 Certified Application Presets: Mains, 5000m Telecom, 800V EV & PD3",
                            "Instant IEC 60664-1 / 62368-1 Coordination Tables (F.1, F.2, F.4 & A.2)",
                            accent=TEAL, prog=p, align="center")
        elif u < 16.35:
            p = snap_ease(6.90, 7.18, u) * (1.0 - snap_ease(16.05, 16.32, u))
            draw_matte_pill(ov, 640, 610, "400 Vrms Reinforced (PD2): U_imp Steps to 4.0 kVpk!",
                            "Demands 3.00 mm Air Clearance (Act 5.00 mm) & 8.00 mm Creepage (2× Basic)",
                            accent=GREEN, prog=p, align="center")
        else:
            p = snap_ease(16.95, 17.22, u) * (1.0 - snap_ease(22.18, 22.45, u))
            draw_matte_pill(ov, 640, 610, "Critical Safety Trap: LPI Solder Mask Does NOT Count as Insulation!",
                            "Only Qualified IEC 60664-3 Conformal Coating Reduces PD2 → PD1 (3.00 mm)",
                            accent=AMBER, prog=p, align="center")

        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 3: SLOT X-RULE, LIVE VOLTAGE SWEEP & ALTITUDE (38.0 .. 63.5s) ====================
    if t < 63.5:
        u = t - 38.0  # 0.0 .. 25.5s
        if u < 11.4:
            k = snap_ease(0.0, 0.58, u)
            cx = 1340.0
            cy = lerp(740.0, 1050.0, k)
            zm = 1.92
            a = snap_ease(0.25, 0.55, u) * (1.0 - snap_ease(11.10, 11.40, u))
            if u < 5.8:
                hl = [((506, 906, 1276, 1234), GREEN, a), ((486, 842, 2192, 1252), CYAN, 0.45 * a)]
            else:
                hl = [((1290, 906, 2172, 1234), AMBER, a), ((506, 906, 1276, 1234), TEAL, 0.45 * a)]
            sw_v = None
        elif u < 20.4:
            # LIVE SUB-PIXEL VOLTAGE SWEEP CROSSHAIR (50V -> pause 400V Design Pt -> 800V EV -> 1000V)!
            u_c = u - 11.4  # 0.0 .. 9.0s
            if u_c < 0.5:
                sw_v = 50.0
            elif u_c < 2.6:
                sw_v = lerp(50.0, 400.0, smoother(0.5, 2.2, u_c))
            elif u_c < 4.2:
                sw_v = 400.0  # Hold right on 400 Vrms Design Pt (8.00 mm vs 10.23 mm Slot!)
            elif u_c < 6.8:
                sw_v = lerp(400.0, 800.0, smoother(4.2, 6.2, u_c))
            elif u_c < 7.8:
                sw_v = 800.0  # Highlight 800V EV (16.00 mm!)
            else:
                sw_v = lerp(800.0, 1000.0, smoother(7.8, 8.8, u_c))

            k = snap_ease(11.4, 11.98, u)
            cx = 1340.0
            cy = lerp(1050.0, 1730.0, k)
            zm = lerp(1.92, 1.88, k)
            hl = [((486, 1562, 2192, 2092), AMBER, snap_ease(11.6, 11.95, u))]
        else:
            # Phase C: Altitude Table A.2 spotlight + Opaque 6-Card Safety Reference Matrix!
            sw_v = None
            k = snap_ease(20.4, 20.95, u)
            cx = 1340.0
            cy = lerp(1730.0, 1460.0, k)
            zm = lerp(1.88, 1.76, k)
            hl = [((486, 1268, 2192, 1546), CYAN, snap_ease(20.55, 20.90, u))]

        ui4 = render_app_4k_view(highlights=hl, focus_dim=0.44, sweep_v=sw_v)
        frame = camera_crop_4k(ui4, cx, cy, zm)

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if u < 5.8:
            p = snap_ease(0.55, 0.82, u) * (1.0 - snap_ease(5.52, 5.78, u))
            draw_matte_pill(ov, 640, 610, "Milled Air Slot (1.5 × 14 mm): 5.00 mm Gap → 10.23 mm Creepage!",
                            "Passes 8.00 mm Reinforced Spec with +2.23 mm Margin · W >= X (1.00 mm) ✓",
                            accent=GREEN, prog=p, align="center")
        elif u < 11.35:
            p = snap_ease(5.85, 6.12, u) * (1.0 - snap_ease(11.05, 11.32, u))
            draw_matte_pill(ov, 640, 610, "IEC Groove Rule X: Slots Narrower Than 1.0 mm Are Ignored!",
                            "0.80 mm Narrow Slot Bridged by Dust (5.00 mm FAIL) vs. Valid 1.50 mm Slot (PASS)",
                            accent=CRIMSON, prog=p, align="center")
        elif u < 20.35:
            p = snap_ease(11.95, 12.22, u) * (1.0 - snap_ease(20.05, 20.32, u))
            draw_matte_pill(ov, 46, 22, "Live Voltage Sweep: Reinforced Creepage Climbs to 16.0 mm @ 800 Vrms",
                            "Design Pt 400 V (8.00 mm <= 10.23 mm Slot PASS)  →  800 V EV (16.00 mm)",
                            accent=AMBER, prog=p, slide_y=-18)
        else:
            p = snap_ease(20.55, 20.82, u) * (1.0 - snap_ease(25.18, 25.45, u))
            draw_matte_pill(ov, 46, 22, "High-Altitude Derating (IEC Table A.2): Thin Air Multiplies Clearance!",
                            "<= 2,000 m (1.00×)  →  3,000 m (1.14×)  →  5,000 m (1.48×)  →  8,000 m (2.25×)",
                            accent=CYAN, prog=p, slide_y=-18)

        mat_p = snap_ease(20.60, 20.95, u) * (1.0 - snap_ease(25.18, 25.45, u))
        draw_safety_matrix_overlay(ov, mat_p, max(0.0, u - 20.60))
        return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 4: FULL-SCREEN 3D HIGH-VOLTAGE ISOLATION LAB (63.5 .. 92.0s) ====================
    if t < 92.0:
        u = t - 63.5  # 0.0 .. 28.5s (855 frames)
        idx = int(u * FPS)
        base = s4_reader.get_frame(idx).copy()

        # Hard-edge expanding 3D Viewport reveal straight out of the 4K app's 3D Viewport!
        if u < 0.30:
            ui_full = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_viewport_expand(ui_full, base, snap_ease(0.0, 0.30, u), accent=CYAN)

        # Crisp internal 0.24s laser wipes right at the 3D Act cuts (9.0s & 19.0s)!
        if 9.00 <= u < 9.24:
            base = wipe_laser_h(s4_reader.get_frame(269), base, snap_ease(9.00, 9.24, u), accent=CYAN)
        elif 19.00 <= u < 19.24:
            base = wipe_laser_h(s4_reader.get_frame(569), base, snap_ease(19.00, 19.24, u), accent=AMBER)

        board_idx = 0 if u < 9.0 else (1 if u < 19.0 else 2)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hud_p = snap_ease(0.32, 0.58, u) * (1.0 - snap_ease(28.20, 28.48, u))

        draw_matte_pill(ov, 36, 22, "3D High-Voltage PCB Isolation Lab",
                        "Real-Time Bare Failure · CNC Milled Air Slot · GPO-3 Barrier Rib",
                        accent=CYAN, prog=hud_p, slide_y=-18)
        draw_s4_mini_card(ov, board_idx, u, hud_p)

        if board_idx == 0:
            p = snap_ease(0.45, 0.72, u) * (1.0 - snap_ease(8.72, 8.98, u))
            draw_matte_pill(ov, 36, 616, "Act 1 · Bare 5.0 mm PCB Gap Fails 8.0 mm Reinforced Creepage!",
                            "Exposed FR-4 Surface Invites Carbon Tracking Across Primary-to-SELV Gap (-3.00 mm)",
                            accent=CRIMSON, prog=p)
        elif board_idx == 1:
            is_cut = ((u - 9.0) >= 2.2)
            p = snap_ease(9.22, 9.48, u) * (1.0 - snap_ease(18.72, 18.98, u))
            if not is_cut:
                draw_matte_pill(ov, 36, 616, "Act 2 · CNC-Milling 1.5 × 14.0 mm Through-Board Air Slot...",
                                "Slot Width W = 1.50 mm Exceeds IEC Dimension X (1.00 mm at PD2)",
                                accent=AMBER, prog=p)
            else:
                draw_matte_pill(ov, 36, 616, "Act 2 · Air Slot Stretches Creepage to 10.23 mm — Instant PASS!",
                                "Cyan Air Clearance Direct (5.00 mm) · Golden Creepage Detours Around Slot Ends (+2.23 mm)",
                                accent=GREEN, prog=p)
        else:
            p = snap_ease(19.22, 19.48, u) * (1.0 - snap_ease(28.18, 28.46, u))
            draw_matte_pill(ov, 36, 616, "Act 3 · Raised 3.0 mm GPO-3 Insulating Barrier Rib (High-Altitude PASS)",
                            "Forces Both Clearance (8.45 mm) & Creepage (10.23 mm) Up & Over Wall for EV & 5000m PSUs",
                            accent=TEAL, prog=p)

        return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")

    # ==================== SCENE 5: VERIFICATION, AUDIT READINESS & CLOSING CTA (92.0 .. 110.0s) ====================
    u = t - 92.0  # 0.0 .. 18.0s
    if u >= 13.0:
        ec_t = u - 13.0  # 0.0 .. 5.0s
        ec = draw_end_card(ec_t)
        if ec_t < 0.32:
            full_ui = camera_crop_4k(render_app_4k_view(), UI_W * 0.5, UI_H * 0.5, 1.0)
            return wipe_center_split(full_ui, ec, snap_ease(0.0, 0.32, ec_t), accent=CYAN)
        return ec

    if u < 7.8:
        a = snap_ease(0.20, 0.50, u) * (1.0 - snap_ease(7.50, 7.80, u))
        hl = [((2214, 1712, 3828, 2092), GREEN, a)]
        k = snap_ease(0.0, 0.45, u)
        cx = lerp(2960.0, 2900.0, k)
        cy = lerp(1760.0, 1720.0, k)
        zm = 1.88
        fdim = 0.44
    else:
        k = snap_ease(7.8, 8.70, u)
        hl = None
        cx = lerp(2900.0, UI_W * 0.5, k)
        cy = lerp(1720.0, UI_H * 0.5, k)
        zm = lerp(1.88, 1.0, k)
        fdim = 0.44 * (1.0 - k)

    ui4 = render_app_4k_view(highlights=hl, focus_dim=fdim)
    frame = camera_crop_4k(ui4, cx, cy, zm)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if u < 7.75:
        a1 = snap_ease(0.65, 0.92, u) * (1.0 - snap_ease(7.45, 7.72, u))
        a2 = snap_ease(2.80, 3.08, u) * (1.0 - snap_ease(7.45, 7.72, u))
        draw_matte_pill(ov, 36, 22, "✓ CERTIFIED PASS · Clr 5.00 · Crp 10.23 mm",
                        "IEC 60664-1 / 62368-1 Reinforced · U_imp 4.0 kV · W >= X OK",
                        accent=GREEN, prog=a1, slide_y=-18)
        draw_matte_pill(ov, 1244, 22, "✓ UL / TUV / CE Lab-Ready Isolation",
                        "Altitude Derating & Solder Mask Rule Verified Pre-Fab",
                        accent=CYAN, prog=a2, align="right", slide_y=-18)
    else:
        p = snap_ease(8.70, 8.98, u) * (1.0 - snap_ease(12.72, 12.98, u))
        draw_matte_pill(ov, 640, 602, "SMTInsider · 31 Engineering Modules · Runs Locally in Browser",
                        "IEC HV Safety, Stackup, SI/PI, Thermal, RF & DFM — Free & Local",
                        accent=GREEN, prog=p, align="center")

    frame = Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")
    if u < 0.28:
        frame = wipe_laser_h(s4_reader.get_frame(854), frame, snap_ease(0.0, 0.28, u), accent=GREEN, reverse=True)
    return frame


def run_preview(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    s1 = VideoFrameReader(os.path.join(WORKDIR, "scene1_3d.mp4"), 255)
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 855)
    shots = [
        ("kf01_s1_hook.jpg", 3.5),
        ("kf02_s1_title.jpg", 10.5),
        ("kf03_s1_tabs.jpg", 13.8),
        ("kf04_s2_params.jpg", 27.5),
        ("kf05_s2_mask.jpg", 34.8),
        ("kf06_s3_slot_x.jpg", 45.5),
        ("kf07_s3_sweep_400v.jpg", 52.8),   # Right on 400 Vrms Design Pt (8.00 mm)!
        ("kf08_s3_matrix.jpg", 60.8),       # Altitude Table A.2 + Opaque 6-Card Matrix
        ("kf09_trans_expand.jpg", 63.62),   # Expanding 3D Viewport reveal!
        ("kf10_s4_bare_fail.jpg", 68.0),
        ("kf11_s4_slot_pass.jpg", 77.5),
        ("kf12_s4_rib_pass.jpg", 87.5),
        ("kf13_s5_verify.jpg", 96.2),
        ("kf14_s5_endcard.jpg", 108.0),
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
    s4 = VideoFrameReader(os.path.join(WORKDIR, "scene4_3d.mp4"), 855)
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
            print(f"[crp_compose_1080p] {f + 1}/{TOTAL_FRAMES} frames ({100.0 * (f + 1) / TOTAL_FRAMES:.1f}%)",
                  file=sys.stderr, flush=True)
    enc.stdin.close()
    ret = enc.wait()
    s1.close()
    s4.close()
    if ret != 0:
        raise RuntimeError(f"ffmpeg exited with code {ret}")
    print(f"[crp_compose_1080p] Done -> {out_mp4}")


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
