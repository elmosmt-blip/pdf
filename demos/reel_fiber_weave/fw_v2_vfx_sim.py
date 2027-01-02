"""
SMTInsider Reel #17 v2 — 1080 E-Glass Fiber Weave Intra-Pair Skew on PCIe Gen5 / PAM4
Cinema-Interactive v6.0 Real-Lab Optical & Analytical VFX Helpers (Zero 2D Cartoons).

Synced 1:1 to PCB Engineering Toolkit 3D v10.0 · CASE-17 (src/engine/calculators/ext_fiber_weave.js):
  Baseline: 8.0 in channel · 4.5 mil W / 5.5 mil S (10.0 mil pair pitch) · PCIe Gen5 (32 GT/s NRZ, UI = 31.25 ps)
  Target <= 4.0 ps · Max 8.0 ps
    - Rev A  (1080 @ 0 deg, 1-ply)  : dDk = 0.737 | 15.44 ps/in | 123.53 ps (395% UI) | 96% DSE -> CRITICAL
    - Trap 1 (7628 @ 0 deg, 1-ply)  : dDk = 0.996 | 20.87 ps/in | 166.97 ps (534% UI) | 97% DSE -> CRITICAL
    - ECO #1 (1080 @ 10 deg, 2-ply) : dDk = 0.501 |  0.84 ps/in |   6.72 ps ( 21% UI) |  0% DSE -> WARN (>4 ps)
    - ECO #2 (1067 @ 10 deg, 1-ply) : dDk = 0.107 |  0.18 ps/in |   1.43 ps (  5% UI) |  0% DSE -> PASS
    - Rev B  (1067 @ 10 deg, 2-ply) : dDk = 0.073 |  0.12 ps/in |   0.97 ps (  3% UI) |  0% DSE -> VERIFIED PASS
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FONT_DIR = "/tmp/ttf"
FONT_B = os.path.join(FONT_DIR, "Inter-Bold.ttf")
FONT_R = os.path.join(FONT_DIR, "Inter-Regular.ttf")
MONO_B = os.path.join(FONT_DIR, "JetBrainsMono-Bold.ttf")
MONO_R = os.path.join(FONT_DIR, "JetBrainsMono-Regular.ttf")

BG = (7, 11, 18)
CARD = (10, 16, 26)
BORDER = (46, 68, 98)
CYAN = (56, 214, 255)
GREEN = (32, 224, 144)
RED = (255, 76, 94)
AMBER = (255, 184, 56)
GOLD = (245, 200, 92)
WHITE = (244, 248, 255)
SLATE = (146, 168, 196)

_FC = {}

def F(path, size):
    k = (path, size)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, size)
    return _FC[k]

def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else (hi if x > hi else x)

def lerp(a, b, t):
    return a + (b - a) * t

def smoothstep(e0, e1, x):
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    u = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)

def draw_pill(d, x, y, text, bg, fg, outline=None, font=None, pad_x=12, pad_y=5):
    font = font or F(MONO_B, 15)
    bb = d.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.rounded_rectangle((x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y),
                        radius=9, fill=bg, outline=outline or fg, width=2)
    d.text((x + pad_x, y + pad_y - 1), text, font=font, fill=fg)
    return x + tw + 2 * pad_x

def draw_plate_badge(im, x, y, text, col, anchor="la"):
    d = ImageDraw.Draw(im, "RGBA")
    ft = F(MONO_B, 15)
    bb = d.textbbox((0, 0), text, font=ft)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 12, 6
    x0 = x - (tw + 2 * px) if anchor == "ra" else x
    d.rounded_rectangle((x0, y, x0 + tw + 2 * px, y + th + 2 * py),
                        radius=8, fill=(8, 13, 22, 226), outline=(*col, 235), width=2)
    d.text((x0 + px, y + py - 1), text, font=ft, fill=col)

def fit_plate(plate_rgb, bw, bh, zoom=1.0, pan_x=0.0, pan_y=0.0):
    pw, ph = plate_rgb.size
    sc = max(bw / pw, bh / ph) * zoom
    nw, nh = int(round(pw * sc)), int(round(ph * sc))
    r = plate_rgb.resize((nw, nh), Image.LANCZOS)
    cx = int(clamp((nw - bw) * (0.5 + pan_x), 0, max(0, nw - bw)))
    cy = int(clamp((nh - bh) * (0.5 + pan_y), 0, max(0, nh - bh)))
    return r.crop((cx, cy, cx + bw, cy + bh))

def paste_rounded(dst, crop_rgb, box, radius=16, border_col=BORDER, border_w=2):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=radius, fill=255)
    dst.paste(crop_rgb, (x0, y0), mask)
    ImageDraw.Draw(dst).rounded_rectangle(box, radius=radius, outline=border_col, width=border_w)

def draw_optical_loupe(dst_rgb, src_crop, src_xy, dst_xy, radius=122, mag=2.2,
                       ring_col=RED, label="2.2x MAG", vp_origin=(0, 0)):
    """Circular optical microscope magnifying loupe with hairline crosshair & connector."""
    sx, sy = src_xy
    dx, dy = dst_xy
    sw, sh = src_crop.size
    rad_src = max(16, int(round(radius / mag)))
    cx = int(clamp(sx, rad_src, max(rad_src, sw - rad_src)))
    cy = int(clamp(sy, rad_src, max(rad_src, sh - rad_src)))
    patch = src_crop.crop((cx - rad_src, cy - rad_src, cx + rad_src, cy + rad_src))
    zoomed = patch.resize((radius * 2, radius * 2), Image.LANCZOS)

    # Connector line from target point on viewport to loupe center
    d = ImageDraw.Draw(dst_rgb)
    tx, ty = vp_origin[0] + sx, vp_origin[1] + sy
    d.ellipse((tx - 14, ty - 14, tx + 14, ty + 14), outline=ring_col, width=3)
    d.line((tx, ty, dx, dy), fill=ring_col, width=3)

    # Paste circular magnified optics
    mask = Image.new("L", (radius * 2, radius * 2), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, radius * 2 - 1, radius * 2 - 1), fill=255)
    dst_rgb.paste(zoomed, (dx - radius, dy - radius), mask)

    # Bezel & subtle optical crosshair
    d = ImageDraw.Draw(dst_rgb)
    d.ellipse((dx - radius, dy - radius, dx + radius, dy + radius), outline=ring_col, width=5)
    d.ellipse((dx - radius - 4, dy - radius - 4, dx + radius + 4, dy + radius + 4), outline=(10, 16, 26), width=3)
    d.line((dx - 16, dy, dx + 16, dy), fill=ring_col, width=2)
    d.line((dx, dy - 16, dx, dy + 16), fill=ring_col, width=2)

    # Label pill below loupe
    ft = F(MONO_B, 14)
    bb = d.textbbox((0, 0), label, font=ft)
    tw = bb[2] - bb[0]
    lx = dx - tw // 2 - 10
    ly = dy + radius + 8
    draw_pill(d, lx, ly, label, bg=(8, 13, 22), fg=ring_col, outline=ring_col, font=ft, pad_x=10, pad_y=4)


def draw_pcie5_eye_inset(im, box, skew_ps, t_anim=0.0, title="32 GT/s PCIe5 EYE"):
    """Physics-accurate 32 GT/s NRZ PCIe Gen5 eye diagram inset."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle(box, radius=14, fill=(7, 12, 20, 236), outline=(*BORDER, 240), width=2)

    if skew_ps <= 4.0:
        col = GREEN
        badge = f"OPEN · {skew_ps:.2f} ps"
    elif skew_ps <= 8.0:
        col = AMBER
        badge = f"WARN · {skew_ps:.2f} ps"
    else:
        col = RED
        badge = f"CLOSED · {skew_ps:.1f} ps"

    d.text((x0 + 14, y0 + 10), title, font=F(MONO_B, 13), fill=CYAN)
    bb = d.textbbox((0, 0), badge, font=F(MONO_B, 13))
    d.text((x1 - 14 - (bb[2] - bb[0]), y0 + 10), badge, font=F(MONO_B, 13), fill=col)

    px0, py0, px1, py1 = x0 + 14, y0 + 34, x1 - 14, y1 - 28
    pw, ph = px1 - px0, py1 - py0
    d.rectangle((px0, py0, px1, py1), fill=(4, 8, 14, 245), outline=(34, 50, 72, 220), width=1)
    for k in range(1, 4):
        d.line((px0 + pw * k // 4, py0, px0 + pw * k // 4, py1), fill=(26, 42, 62, 120), width=1)
        d.line((px0, py0 + ph * k // 4, px1, py0 + ph * k // 4), fill=(26, 42, 62, 120), width=1)

    closure = smoothstep(0.8, 18.0, skew_ps)
    jitter = 0.03 + 0.34 * closure
    cy = (py0 + py1) * 0.5
    amp_max = ph * 0.37
    xs = np.linspace(0.0, 1.0, 68)

    for k in range(16):
        phase = ((k * 0.37 + t_anim * 0.85) % 1.0) - 0.5
        shift = phase * jitter
        sgn = 1.0 if (k % 2 == 0) else -1.0
        mode = k % 3
        pts = []
        for u in xs:
            if mode == 2:
                val = sgn * (0.94 - 0.32 * closure) + 0.06 * math.sin(u * 16.0 + k + t_anim * 4.0) * (0.25 + closure)
            else:
                e1 = math.tanh((u - (0.18 + shift)) / (0.075 + 0.08 * closure))
                e2 = math.tanh((u - (0.82 - shift)) / (0.075 + 0.08 * closure))
                env = 0.5 * (e1 - e2)
                val = sgn * (2.0 * env - 1.0) * (1.0 - 0.68 * closure)
                val += 0.14 * closure * math.sin(u * 26.0 + k * 2.1 + t_anim * 5.0)
            pts.append((int(px0 + u * pw), int(cy - clamp(val, -1.05, 1.05) * amp_max)))
        d.line(pts, fill=(*col, 105 if k % 3 else 168), width=2)

    # Compliance mask diamond
    mx, my = (px0 + px1) // 2, int(cy)
    rx, ry = int(pw * 0.14), int(ph * 0.17)
    d.polygon([(mx, my - ry), (mx + rx, my), (mx, my + ry), (mx - rx, my)],
              fill=(*col, 36), outline=(*col, 220))

    ui_pct = (skew_ps / 31.25) * 100.0
    fl = f"Skew: {skew_ps:.2f} ps ({ui_pct:.0f}% UI)" if skew_ps < 10 else f"Skew: {skew_ps:.1f} ps ({ui_pct:.0f}% UI)"
    fr = "MASK PASS" if skew_ps <= 4.0 else ("MARGIN WARN" if skew_ps <= 8.0 else "EYE COLLAPSE!")
    d.text((px0 + 2, py1 + 6), fl, font=F(MONO_B, 12), fill=SLATE)
    fb = d.textbbox((0, 0), fr, font=F(MONO_B, 12))
    d.text((px1 - 2 - (fb[2] - fb[0]), py1 + 6), fr, font=F(MONO_B, 12), fill=col)


def draw_pn_skew_and_scd21_bench(im, box, skew_ps, delta_dk, t_anim=0.0):
    """Dual-trace oscilloscope (P glass slow vs N resin fast + CM spike) + Scd21(f) 0..24 GHz."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle(box, radius=16, fill=(7, 12, 20, 240), outline=(*BORDER, 240), width=2)

    col = RED if skew_ps > 8.0 else (AMBER if skew_ps > 4.0 else GREEN)
    d.text((x0 + 18, y0 + 10), "LIVE 32 GT/s P/N SKEW WAVEFORM & Scd21 MODE CONVERSION",
           font=F(MONO_B, 15), fill=CYAN)
    st = f"dDk={delta_dk:.2f} | SKEW {skew_ps:.1f} ps" if skew_ps >= 10 else f"dDk={delta_dk:.3f} | SKEW {skew_ps:.2f} ps"
    sb = d.textbbox((0, 0), st, font=F(MONO_B, 15))
    d.text((x1 - 18 - (sb[2] - sb[0]), y0 + 10), st, font=F(MONO_B, 15), fill=col)

    mid_y = y0 + int((y1 - y0) * 0.54)

    # Top: P vs N + CM spike
    tx0, ty0, tx1, ty1 = x0 + 18, y0 + 36, x1 - 18, mid_y - 8
    tw, th = tx1 - tx0, ty1 - ty0
    d.rectangle((tx0, ty0, tx1, ty1), fill=(4, 8, 14, 245), outline=(34, 50, 72, 220), width=1)
    for k in range(1, 6):
        d.line((tx0 + tw * k // 6, ty0, tx0 + tw * k // 6, ty1), fill=(26, 42, 62, 110), width=1)
    cy = ty0 + th // 2
    d.line((tx0, cy, tx1, cy), fill=(44, 66, 92, 160), width=1)

    dt_norm = clamp(skew_ps / 150.0, 0.004, 0.34)
    tc = 0.42 + 0.03 * math.sin(t_anim * 1.4)
    xs = np.linspace(0.0, 1.0, 130)
    pts_n, pts_p, pts_cm = [], [], []
    amp = th * 0.34
    for u in xs:
        vn = math.tanh((u - (tc - dt_norm * 0.5)) / 0.032)
        vp = -math.tanh((u - (tc + dt_norm * 0.5)) / 0.032)
        vcm = 0.65 * (vn + vp)
        px = int(tx0 + u * tw)
        pts_n.append((px, int(cy - vn * amp)))
        pts_p.append((px, int(cy - vp * amp)))
        pts_cm.append((px, int(cy - vcm * amp * 1.15)))

    if dt_norm > 0.015:
        sx0 = int(tx0 + (tc - dt_norm * 0.5) * tw)
        sx1 = int(tx0 + (tc + dt_norm * 0.5) * tw)
        d.rectangle((sx0, ty0 + 2, sx1, ty1 - 2), fill=(*col, 36))
        d.line((sx0, ty0 + 2, sx0, ty1 - 2), fill=(*CYAN, 160), width=1)
        d.line((sx1, ty0 + 2, sx1, ty1 - 2), fill=(*AMBER, 160), width=1)

    d.line(pts_n, fill=(*CYAN, 238), width=3)
    d.line(pts_p, fill=(*AMBER, 238), width=3)
    d.line(pts_cm, fill=(*col, 244), width=3)

    d.text((tx0 + 10, ty0 + 6), "N (Resin · Fast)", font=F(MONO_B, 13), fill=CYAN)
    d.text((tx0 + 178, ty0 + 6), "P (Glass · Slow)", font=F(MONO_B, 13), fill=AMBER)
    cb = d.textbbox((0, 0), "CM Spike (P+N)", font=F(MONO_B, 13))
    d.text((tx1 - 10 - (cb[2] - cb[0]), ty0 + 6), "CM Spike (P+N)", font=F(MONO_B, 13), fill=col)

    # Bottom: Scd21(f) 0..24 GHz
    bx0, by0, bx1, by1 = x0 + 18, mid_y + 6, x1 - 18, y1 - 26
    bw, bh = bx1 - bx0, by1 - by0
    d.rectangle((bx0, by0, bx1, by1), fill=(4, 8, 14, 245), outline=(34, 50, 72, 220), width=1)
    for db in (-10, -20, -30):
        gy = by0 + int((0.0 - db) / 42.0 * bh)
        d.line((bx0, gy, bx1, gy), fill=(28, 44, 66, 125), width=1)
        d.text((bx0 + 6, gy - 13), f"{db} dB", font=F(MONO_R, 11), fill=SLATE)

    lim_y = by0 + int(15.0 / 42.0 * bh)
    d.line((bx0, lim_y, bx1, lim_y), fill=(*AMBER, 185), width=2)
    lb = d.textbbox((0, 0), "PCIe5 Scd21 LIMIT (-15 dB)", font=F(MONO_B, 11))
    d.text((bx1 - 8 - (lb[2] - lb[0]), lim_y - 15), "PCIe5 Scd21 LIMIT (-15 dB)", font=F(MONO_B, 11), fill=AMBER)

    nyq_x = bx0 + int((16.0 / 24.0) * bw)
    d.line((nyq_x, by0, nyq_x, by1), fill=(*CYAN, 115), width=1)

    freqs = np.linspace(0.4, 24.0, 170)
    pts_scd = []
    peak_db = -41.0
    peak_f = 16.0
    for fg in freqs:
        val = abs(math.sin(math.pi * fg * (skew_ps * 1e-3)))
        db = clamp(20.0 * math.log10(max(val, 0.01)), -41.0, -0.5)
        if 4.0 <= fg <= 18.0 and db > peak_db:
            peak_db = db
            peak_f = fg
        pts_scd.append((int(bx0 + (fg / 24.0) * bw), int(by0 + (0.0 - db) / 42.0 * bh)))
    d.line(pts_scd, fill=(*col, 245), width=3)

    # Highlight peak in-band Scd21 (4..18 GHz) so huge mode-conversion spikes are unmistakable
    mk_x = bx0 + int((peak_f / 24.0) * bw)
    mk_y = int(by0 + (0.0 - clamp(peak_db, -41.0, -0.5)) / 42.0 * bh)
    d.ellipse((mk_x - 6, mk_y - 6, mk_x + 6, mk_y + 6), fill=(*col, 255), outline=WHITE, width=2)
    lbl_mk = f"PEAK {peak_f:.1f}G: {peak_db:.1f} dB"
    mb = d.textbbox((0, 0), lbl_mk, font=F(MONO_B, 13))
    tx_mk = min(bx1 - (mb[2] - mb[0]) - 10, mk_x + 12)
    d.text((tx_mk, max(by0 + 4, mk_y - 6)), lbl_mk, font=F(MONO_B, 13), fill=col)

    for fg in (4, 8, 12, 16, 20):
        fx = bx0 + int((fg / 24.0) * bw)
        tb = d.textbbox((0, 0), f"{fg}G", font=F(MONO_B, 11))
        d.text((fx - (tb[2] - tb[0]) // 2, by1 + 4), f"{fg}G", font=F(MONO_B, 11),
               fill=CYAN if fg == 16 else SLATE)


def draw_pitch_resonance_overlay(im, box, yarn_pitch_mils=21.3, t_anim=0.0):
    """Translucent caliper & animated slow-P / fast-N RF wave packets on 200x 1080 weave."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    d = ImageDraw.Draw(im, "RGBA")

    y_p = y0 + int(bh * 0.425)
    y_n = y0 + int(bh * 0.585)
    x_fast = x0 + int(((t_anim * 0.36) % 1.0) * bw)
    x_slow = x0 + int(((t_anim * 0.36 - 0.19) % 1.0) * bw)

    for r in (26, 16, 9):
        a = int(65 + (26 - r) * 6)
        d.ellipse((x_slow - r, y_p - r // 2, x_slow + r, y_p + r // 2), fill=(*AMBER, a))
        d.ellipse((x_fast - r, y_n - r // 2, x_fast + r, y_n + r // 2), fill=(*CYAN, a))

    cx = x0 + int(bw * 0.10)
    d.line((cx, y_p, cx, y_n), fill=(*RED, 240), width=4)
    d.line((cx - 12, y_p, cx + 12, y_p), fill=(*RED, 240), width=3)
    d.line((cx - 12, y_n, cx + 12, y_n), fill=(*RED, 240), width=3)

    d.rounded_rectangle((cx + 18, y_p - 54, cx + 388, y_p - 20), radius=8,
                        fill=(10, 16, 26, 234), outline=(*AMBER, 235), width=2)
    d.text((cx + 28, y_p - 45), "TRACE P: ON GLASS YARN (Dk 4.47 · SLOW)", font=F(MONO_B, 13), fill=AMBER)

    d.rounded_rectangle((cx + 18, y_n + 22, cx + 392, y_n + 56), radius=8,
                        fill=(10, 16, 26, 234), outline=(*CYAN, 235), width=2)
    d.text((cx + 28, y_n + 31), "TRACE N: OVER RESIN GAP (Dk 3.73 · FAST)", font=F(MONO_B, 13), fill=CYAN)

    pb = (x1 - 404, y0 + 16, x1 - 16, y0 + 54)
    d.rounded_rectangle(pb, radius=9, fill=(36, 10, 16, 235), outline=(*RED, 235), width=2)
    d.text((pb[0] + 12, pb[1] + 10), f"10.0 / {yarn_pitch_mils:.1f} mil = 0.47x HALF-PITCH LOCK!",
           font=F(MONO_B, 13), fill=RED)


def draw_xsec_callouts(im, box, is_spread=False, alpha_u=1.0):
    """Subtle non-overlapping callout pills directly below the 500x cross-section traces."""
    x0, y0, x1, y1 = box
    bh = y1 - y0
    yg = y0 + int(bh * 0.72)
    d = ImageDraw.Draw(im, "RGBA")
    a = int(235 * clamp(alpha_u, 0.25, 1.0))

    if not is_spread:
        d.rounded_rectangle((x0 + 18, yg, x0 + 344, yg + 40), radius=9,
                            fill=(12, 18, 28, a), outline=(*AMBER, a), width=2)
        d.text((x0 + 30, yg + 11), "P: 1080 GLASS BUNDLE (Dk 6.1)", font=F(MONO_B, 14), fill=(*AMBER, a))
        d.rounded_rectangle((x1 - 356, yg, x1 - 18, yg + 40), radius=9,
                            fill=(32, 10, 14, a), outline=(*RED, a), width=2)
        d.text((x1 - 344, yg + 11), "N: PURE RESIN POCKET (Dk 3.1)", font=F(MONO_B, 14), fill=(*RED, a))
    else:
        txt = "2-PLY SPREAD 1067: UNIFORM Dk 4.10 UNDER BOTH P & N (dDk 0.073)"
        bb = d.textbbox((0, 0), txt, font=F(MONO_B, 14))
        tw = bb[2] - bb[0]
        cx = (x0 + x1) // 2
        d.rounded_rectangle((cx - tw // 2 - 16, yg, cx + tw // 2 + 16, yg + 40), radius=9,
                            fill=(8, 28, 22, a), outline=(*GREEN, a), width=2)
        d.text((cx - tw // 2, yg + 11), txt, font=F(MONO_B, 14), fill=(*GREEN, a))


def draw_split_caliper(im, left_rgb, right_rgb, box, split_frac,
                       left_label="REV A: 1080 LUMP (123.5 ps)",
                       right_label="REV B: 2x1067 SPREAD (0.97 ps)"):
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    sx = int(clamp(split_frac, 0.08, 0.92) * bw)

    comp = left_rgb.copy()
    comp.paste(right_rgb.crop((sx, 0, bw, bh)), (sx, 0))
    paste_rounded(im, comp, box, radius=16, border_col=GREEN, border_w=2)

    d = ImageDraw.Draw(im)
    gx = x0 + sx
    d.line((gx, y0 + 2, gx, y1 - 2), fill=CYAN, width=5)

    # Caliper handle pill
    my = (y0 + y1) // 2
    d.rounded_rectangle((gx - 54, my - 22, gx + 54, my + 22), radius=12,
                        fill=(10, 18, 30), outline=CYAN, width=3)
    d.text((gx - 38, my - 9), "< SLIDE >", font=F(MONO_B, 14), fill=WHITE)

    draw_plate_badge(im, x0 + 16, y0 + 16, left_label, RED, anchor="la")
    draw_plate_badge(im, x1 - 16, y0 + 16, right_label, GREEN, anchor="ra")
