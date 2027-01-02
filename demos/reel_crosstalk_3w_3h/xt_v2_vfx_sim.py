#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 — Reel #13 v2 Visual Effects & Live Scopes
Topic : Crosstalk 3W vs 3H — Why S/H (Not S/W) Controls NEXT & FEXT (CASE-13)
Physics verified 1:1 against PCB Engineering Toolkit 3D v10.0 (`calcDifferentialPairs`):
  - Substrate: Er = 4.6, 1 oz + 0.5 oz = 2.1 mil Cu, L = 4.0 in, tr = 150 ps, V_agg = 3.3 V
  - Rev A  (W=5, S=10, H=12 -> 0.83H): NEXT = 355.9 mV (10.78%, -19.3 dB), FEXT = 368.9 mV (11.18%), Zdiff = 151.2R [FAIL]
  - ECO #1 (W=5, S=18, H=12 -> 1.50H): NEXT = 187.6 mV ( 5.69%, -24.9 dB), FEXT = 194.5 mV ( 5.89%), Zdiff = 167.9R [FAIL]
  - ECO #2 (W=7.5, S=10, H=4.5 -> 2.22H): NEXT = 93.8 mV ( 2.84%, -30.9 dB), FEXT = 101.9 mV ( 3.09%), Zdiff = 95.2R [PASS]
  - Rev B  (W=7.5, S=18, H=4.5 -> 4.00H): NEXT = 17.0 mV ( 0.52%, -45.7 dB), FEXT =  18.5 mV ( 0.56%), Zdiff = 99.8R [PASS]
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920

RED    = (255, 76, 98)
ORANGE = (255, 146, 52)
AMBER  = (248, 178, 46)
GOLD   = (250, 204, 68)
CYAN   = (56, 218, 255)
GREEN  = (34, 236, 152)
WHITE  = (244, 248, 255)

_FONT_CACHE = {}
_SCRIM_CACHE = {}


def F(name, size):
    key = (name, size)
    if key not in _FONT_CACHE:
        paths = {
            "sans_b": "/tmp/ttf/Inter-Bold.ttf",
            "sans":   "/tmp/ttf/Inter-Regular.ttf",
            "semi":   "/tmp/ttf/Inter-SemiBold.ttf",
            "mono_b": "/tmp/ttf/JetBrainsMono-Bold.ttf",
            "mono":   "/tmp/ttf/JetBrainsMono-Regular.ttf",
        }
        try:
            _FONT_CACHE[key] = ImageFont.truetype(paths[name], size)
        except Exception:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def text_wh(draw, text, font):
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0], bb[3] - bb[1]


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def load_plate(path):
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def apply_ken_burns(img, t_local, dur, z0=1.0, z1=1.045, pan_y0=0.0, pan_y1=0.0):
    u = smoothstep(0.0, max(1e-6, dur), t_local)
    z = lerp(z0, z1, u)
    dy = lerp(pan_y0, pan_y1, u) * H
    cw, ch = W / z, H / z
    x0 = max(0.0, min(W - cw, (W - cw) * 0.5))
    y0 = max(0.0, min(H - ch, (H - ch) * 0.5 + dy))
    return img.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR)


def apply_scrims(base_rgb, top_h=280, bot_h=520, top_alpha=185, bot_alpha=215):
    key = (top_h, bot_h, top_alpha, bot_alpha)
    scrim = _SCRIM_CACHE.get(key)
    if scrim is None:
        alpha = np.zeros((H, W), dtype=np.uint8)
        if top_h > 0:
            g = np.linspace(top_alpha, 0, top_h, dtype=np.float32).astype(np.uint8)
            alpha[:top_h, :] = g[:, None]
        if bot_h > 0:
            g = np.linspace(0, bot_alpha, bot_h, dtype=np.float32).astype(np.uint8)
            alpha[H - bot_h :, :] = np.maximum(alpha[H - bot_h :, :], g[:, None])
        rgba = np.zeros((H, W, 4), dtype=np.uint8)
        rgba[:, :, 0] = 6
        rgba[:, :, 1] = 10
        rgba[:, :, 2] = 18
        rgba[:, :, 3] = alpha
        scrim = Image.fromarray(rgba, "RGBA")
        _SCRIM_CACHE[key] = scrim
    out = base_rgb.copy()
    out.paste(scrim, (0, 0), scrim)
    return out


def _pill(draw, cx, cy, text, accent, fill=(10, 14, 24, 244), font_size=21, pad_x=16, pad_y=8):
    font = F("mono_b", font_size)
    lines = text.split("\n")
    bbs = [draw.textbbox((0, 0), ln, font=font) for ln in lines]
    ws = [b[2] - b[0] for b in bbs]
    hs = [b[3] - b[1] for b in bbs]
    tw = max(ws)
    th = sum(hs) + (len(lines) - 1) * 8
    x0, y0 = int(cx - tw / 2 - pad_x), int(cy - th / 2 - pad_y)
    x1, y1 = int(cx + tw / 2 + pad_x), int(cy + th / 2 + pad_y)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=fill, outline=(*accent, 238), width=2)
    yc = cy - th / 2
    for ln, bb, lw, lh in zip(lines, bbs, ws, hs):
        draw.text((int(cx - lw / 2 - bb[0]), int(yc - bb[1])), ln, font=font, fill=(*accent, 255))
        yc += lh + 8
    return (x0, y0, x1, y1)


def draw_top_bar(ov, left_txt, right_txt, left_col, right_col):
    draw = ImageDraw.Draw(ov)
    fl = F("mono_b", 21)
    lw, lh = text_wh(draw, left_txt, fl)
    draw.rounded_rectangle([46, 56, 46 + lw + 34, 56 + lh + 22], radius=14, fill=(10, 16, 28, 242), outline=(*left_col, 230), width=2)
    draw.text((63, 66), left_txt, font=fl, fill=(*left_col, 255))

    rw, rh = text_wh(draw, right_txt, fl)
    rx0 = W - 46 - rw - 34
    draw.rounded_rectangle([rx0, 56, W - 46, 56 + rh + 22], radius=14, fill=(10, 16, 28, 242), outline=(*right_col, 235), width=2)
    draw.text((rx0 + 17, 66), right_txt, font=fl, fill=(*right_col, 255))


def draw_title(ov, text, y=132, size=44):
    draw = ImageDraw.Draw(ov)
    font = F("sans_b", size)
    draw.text((48, y + 2), text, font=font, fill=(0, 0, 0, 195))
    draw.text((48, y), text, font=font, fill=(255, 255, 255, 255))


def draw_caption(ov, text, y=1815):
    if not text:
        return
    draw = ImageDraw.Draw(ov)
    font = F("semi", 29)
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if len(cand) <= 44:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    lines = lines[:2]
    ws = [text_wh(draw, ln, font)[0] for ln in lines]
    hs = [text_wh(draw, ln, font)[1] for ln in lines]
    bw = max(ws) + 52
    bh = sum(hs) + (len(lines) - 1) * 10 + 30
    x0 = int((W - bw) / 2)
    y0 = int(y - bh / 2)
    draw.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=18, fill=(8, 12, 22, 244), outline=(76, 108, 158, 215), width=2)
    yc = y0 + 14
    for ln, lw, lh in zip(lines, ws, hs):
        draw.text((int((W - lw) / 2), yc), ln, font=font, fill=(246, 250, 255, 255))
        yc += lh + 10


def _draw_arrow(draw, x0, y0, x1, y1, color, width=4, head=14):
    draw.line([(x0, y0), (x1, y1)], fill=(*color, 245), width=width)
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (2.55, -2.55):
        hx = x1 + head * math.cos(ang + da)
        hy = y1 + head * math.sin(ang + da)
        draw.line([(x1, y1), (hx, hy)], fill=(*color, 245), width=width)


def _xtalk_curves(next_mv, fext_mv, l_sat=0.52, l_max=4.0, n=120):
    ls = np.linspace(0.0, l_max, n)
    next_curve = next_mv * np.minimum(1.0, ls / max(0.05, l_sat))
    fext_curve = fext_mv * (ls / max(0.1, l_max))
    return ls, next_curve, fext_curve


def draw_xtalk_scope(
    ov,
    box,
    next_mv,
    fext_mv,
    accent,
    title_right,
    l_sat=0.52,
    compare_fail=False,
    stripline_mode=False,
    compact=False,
    anim_phase=0.0,
):
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(ov)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(8, 12, 22, 246), outline=(*accent, 210), width=2)

    hdr_f = F("mono_b", 18 if compact else 20)
    draw.text((x0 + 18, y0 + 11), "10 GHz XTALK SCOPE · NEXT & FEXT vs LENGTH L", font=hdr_f, fill=(*CYAN, 240))
    rw, _ = text_wh(draw, title_right, hdr_f)
    draw.text((x1 - 18 - rw, y0 + 11), title_right, font=hdr_f, fill=(*accent, 255))

    gx0, gy0 = x0 + 68, y0 + (40 if compact else 48)
    gx1, gy1 = x1 - 20, y1 - (30 if compact else 36)
    gw, gh = gx1 - gx0, gy1 - gy0

    y_max = 400.0
    def to_xy(l_in, mv):
        px = gx0 + (l_in / 4.0) * gw
        py = gy1 - (min(y_max, max(0.0, mv)) / y_max) * gh
        return (px, py)

    y_lim = to_xy(0, 165.0)[1]
    draw.rectangle([gx0, gy0, gx1, int(y_lim)], fill=(38, 14, 22, 245))
    draw.rectangle([gx0, int(y_lim), gx1, gy1], fill=(12, 18, 30, 245))

    ax_f = F("mono", 15 if compact else 17)
    for mv in (0, 100, 200, 300, 400):
        _, py = to_xy(0, mv)
        draw.line([(gx0, py), (gx1, py)], fill=(45, 58, 82, 200), width=1)
        lbl = f"{mv}mV"
        lw, lh = text_wh(draw, lbl, ax_f)
        draw.text((gx0 - lw - 8, int(py - lh / 2)), lbl, font=ax_f, fill=(175, 190, 215, 225))

    draw.line([(gx0, y_lim), (gx1, y_lim)], fill=(*AMBER, 195), width=2)

    for l_tick, lbl in ((0.0, "0\""), (l_sat, "L_sat 0.52\""), (2.0, "2.0\""), (4.0, "4.0\" BUS")):
        px, _ = to_xy(l_tick, 0)
        is_sat = abs(l_tick - l_sat) < 0.05
        col = (*GOLD, 185) if is_sat else (45, 58, 82, 180)
        draw.line([(px, gy0), (px, gy1)], fill=col, width=2 if is_sat else 1)
        lw, _ = text_wh(draw, lbl, ax_f)
        lx = int(min(gx1 - lw, max(gx0, px - lw / 2)))
        draw.text((lx, gy1 + 4), lbl, font=ax_f, fill=(*GOLD, 240) if is_sat else (175, 190, 215, 220))

    draw.rectangle([gx0, gy0, gx1, gy1], outline=(70, 90, 125, 210), width=1)

    ls, nxt, fxt = _xtalk_curves(next_mv, fext_mv, l_sat=l_sat)

    if compare_fail:
        _, fn_c, ff_c = _xtalk_curves(355.9, 368.9, l_sat=0.52)
        draw.line([to_xy(l, v) for l, v in zip(ls, fn_c)], fill=(*RED, 220), width=3)
        draw.line([to_xy(l, v) for l, v in zip(ls, ff_c)], fill=(*ORANGE, 220), width=3)

    pts_n = [to_xy(l, v) for l, v in zip(ls, nxt)]
    pts_f = [to_xy(l, v) for l, v in zip(ls, fxt)]

    col_n = GREEN if next_mv < 100 else (AMBER if next_mv < 200 else RED)
    col_f = CYAN if fext_mv < 110 else ORANGE
    if stripline_mode:
        pts_f = [to_xy(l, 0.2) for l in ls]
        col_f = GREEN

    draw.line(pts_n, fill=(*col_n, 255), width=4)
    draw.line(pts_f, fill=(*col_f, 255), width=4)

    idx = int(((anim_phase * 0.45) % 1.0) * (len(ls) - 1))
    px_d, py_d = pts_f[idx]
    draw.ellipse([px_d - 6, py_d - 6, px_d + 6, py_d + 6], fill=(*col_f, 255), outline=(255, 255, 255, 255), width=2)

    if not compact:
        if compare_fail and not stripline_mode:
            _pill(draw, gx0 + gw * 0.67, gy0 + gh * 0.24, "REV A (0.83H): 369 mV FAIL", RED, font_size=16, pad_x=10, pad_y=4)
            _pill(draw, gx0 + gw * 0.67, gy0 + gh * 0.79, "REV B (4.0H): 17-18 mV PASS!", GREEN, font_size=16, pad_x=10, pad_y=4)
        elif stripline_mode:
            _pill(draw, gx0 + gw * 0.66, gy0 + gh * 0.28, "MICROSTRIP FEXT: 369 mV!", ORANGE, font_size=16, pad_x=10, pad_y=4)
            _pill(draw, gx0 + gw * 0.66, gy0 + gh * 0.80, "STRIPLINE FEXT: ~0 mV (-108 dB)", GREEN, font_size=16, pad_x=10, pad_y=4)
        else:
            lbl_n = f"NEXT: {next_mv:.1f} mV (SAT @ 0.52\")"
            lbl_f = f"FEXT: {fext_mv:.1f} mV (LINEAR x L)"
            _pill(draw, gx0 + gw * 0.42, gy0 + gh * 0.24 if next_mv > 160 else gy0 + gh * 0.62, lbl_n, col_n, font_size=16, pad_x=10, pad_y=4)
            _pill(draw, gx0 + gw * 0.70, gy0 + gh * 0.52 if fext_mv > 160 else gy0 + gh * 0.82, lbl_f, col_f, font_size=16, pad_x=10, pad_y=4)


# ---------------------------------------------------------------------------
# S1 — ACT 1: 10 GHz ACTIVE PROBE MACRO -> NEAR-FIELD E-FIELD SCAN (0 - 60.5s)
# ---------------------------------------------------------------------------
def render_s1_hook(plate_macro, plate_efield, t_local, dur, caption):
    ef_blend = smoothstep(23.2, 24.4, t_local)
    base_macro = apply_ken_burns(plate_macro, t_local, dur, z0=1.00, z1=1.045, pan_y0=0.0, pan_y1=-0.008)
    if ef_blend <= 0.001:
        frame = base_macro
    elif ef_blend >= 0.999:
        frame = apply_ken_burns(plate_efield, t_local, dur, z0=1.00, z1=1.045, pan_y0=0.0, pan_y1=-0.008)
    else:
        base_ef = apply_ken_burns(plate_efield, t_local, dur, z0=1.00, z1=1.045, pan_y0=0.0, pan_y1=-0.008)
        frame = Image.blend(base_macro, base_ef, ef_blend)

    frame = apply_scrims(frame, top_h=330, bot_h=470, top_alpha=185, bot_alpha=215)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    mode_ef = ef_blend > 0.5
    accent = RED if mode_ef else AMBER
    draw_top_bar(
        ov,
        "10 GHz ACTIVE PROBE BENCH · 3.3V BUS" if not mode_ef else "NEAR-FIELD E-FIELD SCAN · 3W RULE FAIL",
        "CASE-13 · 3W vs 3H",
        accent,
        GOLD,
    )
    draw_title(ov, "Green 3W DRC — Yet 369 mV Crosstalk!", y=132, size=44)

    tx0, ty0, tx1, ty1 = 170, 206, 910, 266
    draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=30, fill=(10, 15, 26, 238), outline=(70, 92, 130, 210), width=2)
    mid_x = (tx0 + tx1) // 2
    if not mode_ef:
        draw.rounded_rectangle([tx0 + 6, ty0 + 6, mid_x - 4, ty1 - 6], radius=24, fill=(120, 72, 18, 240), outline=(*AMBER, 255), width=2)
    else:
        draw.rounded_rectangle([mid_x + 4, ty0 + 6, tx1 - 6, ty1 - 6], radius=24, fill=(140, 26, 46, 240), outline=(*RED, 255), width=2)
    ft = F("mono_b", 21)
    draw.text((tx0 + 44, ty0 + 18), "OPTICAL PROBE BENCH", font=ft, fill=(255, 255, 255, 255) if not mode_ef else (150, 165, 190, 200))
    draw.text((mid_x + 42, ty0 + 18), "E-FIELD XTALK SCAN", font=ft, fill=(255, 255, 255, 255) if mode_ef else (150, 165, 190, 200))

    if mode_ef:
        pulse = 0.5 + 0.5 * math.sin(t_local * 5.0)
        r_ring = int(52 + 16 * pulse)
        draw.ellipse([506 - r_ring, 1225 - r_ring, 506 + r_ring, 1225 + r_ring], outline=(*RED, int(190 + 60 * pulse)), width=4)
        _pill(draw, 290, 960, "NEXT: 355.9 mV (-19.3 dB)!", RED, font_size=21)
        _draw_arrow(draw, 330, 990, 484, 1195, RED, width=4)
        _pill(draw, 780, 960, "FEXT: 368.9 mV (11.2%)!", ORANGE, font_size=21)
        _draw_arrow(draw, 735, 990, 528, 1195, ORANGE, width=4)
    elif t_local > 3.5:
        _pill(draw, 285, 965, "AGGRESSOR: 3.3V · 150 ps", AMBER, font_size=20)
        _draw_arrow(draw, 330, 994, 485, 1205, AMBER, width=4)
        _pill(draw, 790, 965, "QUIET VICTIM: S = 10 mil", CYAN, font_size=20)
        _draw_arrow(draw, 745, 994, 522, 1205, CYAN, width=4)

    cx0, cy0, cx1, cy1 = 48, 1438, 1032, 1732
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=(10, 14, 24, 245), outline=(*accent, 230), width=3)
    draw.text((cx0 + 26, cy0 + 20), "REV A · W=5m · S=10m (3W RULE) · H=12m -> 0.83H!", font=F("mono_b", 20), fill=(*GOLD, 240))
    _pill(draw, cx1 - 150, cy0 + 32, "FAIL · 11.2% XTALK", RED, fill=(70, 14, 24, 245), font_size=18, pad_x=14, pad_y=7)

    cards = [
        ("NEXT (SAT)", "355.9 mV", "-19.3 dB (10.8%)", RED),
        ("FEXT (4\" BUS)", "368.9 mV", "-19.0 dB (11.2%)", ORANGE),
        ("RATIO S / H", "0.83 H", "Zdiff 151.2R FAIL", AMBER),
    ]
    cw = (cx1 - cx0 - 80) // 3
    for i, (lbl, val, sub, col) in enumerate(cards):
        bx0 = cx0 + 22 + i * (cw + 18)
        bx1 = bx0 + cw
        draw.rounded_rectangle([bx0, cy0 + 68, bx1, cy1 - 22], radius=16, fill=(14, 20, 34, 248), outline=(*col, 195), width=2)
        draw.text((bx0 + 16, cy0 + 82), lbl, font=F("mono", 18), fill=(175, 192, 218, 235))
        draw.text((bx0 + 16, cy0 + 118), val, font=F("mono_b", 34), fill=(*col, 255))
        draw.text((bx0 + 16, cy0 + 174), sub, font=F("mono_b", 18), fill=(225, 234, 248, 235))

    draw_caption(ov, caption, y=1815)
    frame.paste(ov, (0, 0), ov)
    return frame


# ---------------------------------------------------------------------------
# S2 — ACT 2: 200x IPC-TM-650 TALL 12 mil CROSS-SECTION + NEXT/FEXT PHYSICS
# ---------------------------------------------------------------------------
def render_s2_physics(plate_xsec_tall, t_local, dur, caption):
    frame = plate_xsec_tall.copy()
    frame = apply_scrims(frame, top_h=280, bot_h=560, top_alpha=175, bot_alpha=210)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    draw_top_bar(ov, "200x IPC-TM-650 METALLOGRAPHY · H = 12 mil", "S / H = 0.83H!", RED, GOLD)
    draw_title(ov, "Your Neighbor Is Closer Than Ground!", y=132, size=44)

    _pill(draw, 290, 502, "AGGRESSOR (W=5m)", RED, font_size=20)
    _pill(draw, 790, 502, "VICTIM (W=5m)", CYAN, font_size=20)

    draw.line([(456, 560), (615, 560)], fill=(*ORANGE, 255), width=4)
    draw.line([(456, 546), (456, 574)], fill=(*ORANGE, 255), width=3)
    draw.line([(615, 546), (615, 574)], fill=(*ORANGE, 255), width=3)
    _pill(draw, 536, 434, "GAP S = 10 mil (CLOSER!)", ORANGE, font_size=19)
    _draw_arrow(draw, 536, 460, 536, 550, ORANGE, width=3, head=10)

    draw.line([(118, 660), (118, 1216)], fill=(*RED, 255), width=5)
    draw.line([(98, 660), (144, 660)], fill=(*RED, 255), width=4)
    draw.line([(98, 1216), (144, 1216)], fill=(*RED, 255), width=4)
    _pill(draw, 286, 940, "H = 12.0 mil (TOO TALL!)", RED, font_size=20)

    pulse = 0.5 + 0.5 * math.sin(t_local * 4.5)
    for k, (dy_top, rad_col) in enumerate([(0, RED), (36, ORANGE), (82, AMBER)]):
        pts = []
        for s in np.linspace(0.0, 1.0, 20):
            px = 445 + s * 182
            py = 615 + dy_top + math.sin(s * math.pi) * (35 + k * 28)
            pts.append((px, py))
        draw.line(pts, fill=(*rad_col, int(185 + 65 * pulse)), width=4)
        bi = int(((t_local * 1.4 + k * 0.31) % 1.0) * (len(pts) - 1))
        bx, by = pts[bi]
        draw.ellipse([bx - 7, by - 7, bx + 7, by + 7], fill=(255, 240, 180, 255), outline=(*rad_col, 255), width=2)

    for fx in (250, 314, 380):
        for seg in range(0, 520, 48):
            draw.line([(fx, 668 + seg), (fx, min(1210, 668 + seg + 24))], fill=(*CYAN, 125), width=3)

    _pill(draw, 760, 940, "FRINGE FIELD -> VICTIM!", ORANGE, font_size=20)
    _pill(draw, 540, 1262, "L2 SOLID COPPER GND PLANE (12 mil DOWN)", GOLD, fill=(18, 16, 12, 238), font_size=19)

    draw_xtalk_scope(
        ov,
        (46, 1380, 1034, 1732),
        next_mv=355.9,
        fext_mv=368.9,
        accent=RED,
        title_right="FEXT 369 mV > NEXT 356 mV!",
        l_sat=0.52,
        anim_phase=t_local,
    )

    draw_caption(ov, caption, y=1815)
    frame.paste(ov, (0, 0), ov)
    return frame


# ---------------------------------------------------------------------------
# S3 — ACT 3: 3 CROSSTALK TRAPS THAT BREAK BOARDS (139.0 - 219.0s)
# ---------------------------------------------------------------------------
def render_s3_traps(plate_xsec_tall, plate_guard, t_local, dur, caption):
    if t_local < 24.7:
        trap = 1
        frame = apply_ken_burns(plate_xsec_tall, t_local, 24.7, z0=1.01, z1=1.055)
    elif t_local < 49.0:
        trap = 2
        frame = apply_ken_burns(plate_xsec_tall, t_local - 24.7, 24.3, z0=1.04, z1=1.00)
    else:
        trap = 3
        frame = apply_ken_burns(plate_guard, t_local - 49.0, max(1.0, dur - 49.0), z0=1.00, z1=1.06)

    frame = apply_scrims(frame, top_h=320, bot_h=520, top_alpha=185, bot_alpha=215)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    draw_top_bar(ov, "IPC-2141A CROSSTALK AUTOPSY · 3 TRAPS", f"TRAP {trap} / 3", RED, GOLD)
    draw_title(ov, "3 Crosstalk Traps That Break Boards", y=132, size=44)

    tabs = [("1. 3W MYTH", 1), ("2. MICROSTRIP FEXT", 2), ("3. GUARD TRACE", 3)]
    tw = 308
    for i, (lbl, idx) in enumerate(tabs):
        bx0 = 56 + i * (tw + 22)
        bx1 = bx0 + tw
        active = (trap == idx)
        fill = (128, 22, 42, 245) if active else (16, 22, 36, 235)
        out = (*RED, 255) if active else (65, 82, 115, 180)
        draw.rounded_rectangle([bx0, 206, bx1, 258], radius=14, fill=fill, outline=out, width=2)
        ft = F("mono_b", 20)
        lw, _ = text_wh(draw, lbl, ft)
        draw.text((int((bx0 + bx1 - lw) / 2), 220), lbl, font=ft, fill=(255, 255, 255, 255) if active else (160, 175, 200, 210))

    if trap == 1:
        draw.rounded_rectangle([140, 520, 940, 1320], radius=24, fill=(18, 8, 12, 65), outline=(*RED, 230), width=4)
        _pill(draw, 540, 480, "XTALK ~ 1 / (1 + (S / H)^2)  NOT  S / W!", GOLD, font_size=22)
        _pill(draw, 540, 930, "3W ON H=12 mil = ONLY 0.83H -> 10.8% FAIL!", RED, font_size=22)

        cx0, cy0, cx1, cy1 = 48, 1405, 1032, 1732
        draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=(10, 14, 24, 246), outline=(*RED, 230), width=3)
        draw.text((cx0 + 26, cy0 + 18), "TRAP 1: THE 3W RULE MYTH (IGNORES HEIGHT H!)", font=F("sans_b", 27), fill=(255, 255, 255, 255))
        draw.text((cx0 + 26, cy0 + 56), "3W ONLY WORKS WHEN H <= W! ON TALL H=12m, 3W STILL COUPLES 10.8%!", font=F("mono_b", 19), fill=(*AMBER, 245))
        stats = [
            ("S/H = 0.83H", "10.8% NEXT", RED),
            ("S/H = 2.0H", "3.4% WARN", AMBER),
            ("S/H = 4.0H", "0.5% PASS!", GREEN),
        ]
        cw = (cx1 - cx0 - 80) // 3
        for i, (k, v, col) in enumerate(stats):
            bx0 = cx0 + 22 + i * (cw + 18)
            draw.rounded_rectangle([bx0, cy0 + 104, bx0 + cw, cy1 - 20], radius=16, fill=(14, 20, 34, 248), outline=(*col, 200), width=2)
            draw.text((bx0 + 18, cy0 + 124), k, font=F("mono", 20), fill=(185, 200, 224, 235))
            draw.text((bx0 + 18, cy0 + 168), v, font=F("mono_b", 30), fill=(*col, 255))

    elif trap == 2:
        _pill(draw, 540, 480, "AIR (Er=1) ABOVE + FR4 (Er=4.6) BELOW -> v_odd > v_even!", ORANGE, font_size=21)
        _pill(draw, 540, 950, "k_L > k_C -> FEXT GROWS LINEARLY x LENGTH & 1 / tr!", RED, font_size=21)
        draw_xtalk_scope(
            ov,
            (46, 1380, 1034, 1732),
            next_mv=355.9,
            fext_mv=368.9,
            accent=ORANGE,
            title_right="STRIPLINE KILLS FEXT -> 0 mV!",
            l_sat=0.52,
            compare_fail=True,
            stripline_mode=True,
            anim_phase=t_local,
        )

    else:
        pulse = 0.5 + 0.5 * math.sin(t_local * 6.0)
        draw.rounded_rectangle([420, 450, 660, 1340], radius=22, fill=(50, 12, 18, 55), outline=(*RED, int(190 + 60 * pulse)), width=4)
        pts = []
        for s in np.linspace(0.0, 1.0, 60):
            py = 470 + s * 850
            px = 540 + math.sin(s * math.pi) * math.sin(t_local * 7.0) * 58
            pts.append((px, py))
        draw.line(pts, fill=(*AMBER, 235), width=5)

        _pill(draw, 540, 412, "FLOATING GUARD TRACE = LAMBDA/2 ANTENNA!", RED, font_size=21)
        _pill(draw, 225, 840, "ZERO GND VIAS\nALONG MIDDLE!", ORANGE, font_size=19)
        _draw_arrow(draw, 330, 840, 520, 840, ORANGE, width=4)
        _pill(draw, 855, 1020, "+3 to +6 dB\nWORSE XTALK!", RED, font_size=19)
        _draw_arrow(draw, 745, 1020, 560, 1020, RED, width=4)

        cx0, cy0, cx1, cy1 = 48, 1405, 1032, 1732
        draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=(10, 14, 24, 246), outline=(*RED, 230), width=3)
        draw.text((cx0 + 26, cy0 + 18), "TRAP 3: UN-STITCHED GUARD TRACE BOOMERANG", font=F("sans_b", 27), fill=(255, 255, 255, 255))
        draw.text((cx0 + 26, cy0 + 56), "VIAS ONLY AT ENDS -> PARASITIC RESONATOR COUPLES ENERGY RIGHT OVER!", font=F("mono_b", 19), fill=(*AMBER, 245))
        stats = [
            ("STITCH PITCH", "END VIAS ONLY", RED),
            ("XTALK PENALTY", "+3 TO +6 dB!", ORANGE),
            ("TRUE FIX", "3H-4H OR <=lam/10", GREEN),
        ]
        cw = (cx1 - cx0 - 80) // 3
        for i, (k, v, col) in enumerate(stats):
            bx0 = cx0 + 22 + i * (cw + 18)
            draw.rounded_rectangle([bx0, cy0 + 104, bx0 + cw, cy1 - 20], radius=16, fill=(14, 20, 34, 248), outline=(*col, 200), width=2)
            draw.text((bx0 + 16, cy0 + 124), k, font=F("mono", 18), fill=(185, 200, 224, 235))
            draw.text((bx0 + 16, cy0 + 168), v, font=F("mono_b", 24), fill=(*col, 255))

    draw_caption(ov, caption, y=1815)
    frame.paste(ov, (0, 0), ov)
    return frame


# ---------------------------------------------------------------------------
# S4 — ACT 4: LIVE 4-STEP ECO CONSOLE (Rev A -> ECO #1 -> ECO #2 -> Rev B)
# ---------------------------------------------------------------------------
ECO_STAGES = [
    {
        "tag": "REV A", "badge": "REV A · 0.83H FAIL", "accent": RED,
        "hdr": "W=5m · S=10m (3W) · H=12.0m -> S/H = 0.83H",
        "next_mv": 355.9, "next_sub": "-19.3 dB (10.8%)",
        "fext_mv": 368.9, "fext_sub": "-19.0 dB (11.2%)",
        "zdiff": "151.2R", "zdiff_sub": "+51.2% MISMATCH",
        "banner": "FAIL: 3W ON TALL H=12m -> 356 mV NEXT · 369 mV FEXT · 151R!",
        "pill": "REV A: TALL 12 mil PREPREG LEAKS FIELDS SIDEWAYS!",
        "use_thin": False,
    },
    {
        "tag": "ECO #1", "badge": "ECO #1 · STILL FAIL", "accent": ORANGE,
        "hdr": "WIDEN GAP ONLY: S=10->18m ON TALL H=12.0m -> 1.50H",
        "next_mv": 187.6, "next_sub": "-24.9 dB (5.69%)",
        "fext_mv": 194.5, "fext_sub": "-24.6 dB (5.89%)",
        "zdiff": "167.9R", "zdiff_sub": "+67.9% WORSE Z!",
        "banner": "FAIL: +80% ROUTING AREA BURNED, YET 195 mV FEXT & 168R MISMATCH!",
        "pill": "ECO #1: WIDENING GAP ON TALL H WASTES SPACE & RUINS Zdiff!",
        "use_thin": False,
    },
    {
        "tag": "ECO #2", "badge": "ECO #2 · 4x DROP!", "accent": CYAN,
        "hdr": "CRUSH H=12->4.5m + W=7.5m (SAME TIGHT S=10m -> 2.22H)",
        "next_mv": 93.8, "next_sub": "-30.9 dB (2.84%)",
        "fext_mv": 101.9, "fext_sub": "-30.2 dB (3.09%)",
        "zdiff": "95.2R", "zdiff_sub": "-4.8% IN SPEC!",
        "banner": "3.8x QUIETER WITH ZERO EXTRA GAP! SHRINK H FIRST -> 95.2R PASS!",
        "pill": "ECO #2: THIN 4.5 mil PREPREG TRAPS FIELDS STRAIGHT TO GND!",
        "use_thin": True,
    },
    {
        "tag": "REV B", "badge": "REV B · FULL PASS", "accent": GREEN,
        "hdr": "H=4.5m + S=18m (4.0H!) + W=7.5m -> BULLSEYE 100R!",
        "next_mv": 17.0, "next_sub": "-45.7 dB (21x DROP!)",
        "fext_mv": 18.5, "fext_sub": "-45.0 dB (20x DROP!)",
        "zdiff": "99.8R", "zdiff_sub": "-0.2% BULLSEYE!",
        "banner": "PASS: 21x QUIETER (-45.7 dB) · 99.8R Zdiff · 4.0H LOCKED!",
        "pill": "REV B: 4.5 mil PREPREG + 4.0H GAP -> 17 mV FLATLINE PASS!",
        "use_thin": True,
    },
]


def render_s4_eco(plate_tall, plate_thin, t_local, dur, caption):
    if t_local < 21.9:
        idx = 0
    elif t_local < 42.1:
        idx = 1
    elif t_local < 62.5:
        idx = 2
    else:
        idx = 3

    st = ECO_STAGES[idx]
    morph = smoothstep(41.7, 42.9, t_local)
    if morph <= 0.001:
        frame = plate_tall.copy()
    elif morph >= 0.999:
        frame = plate_thin.copy()
    else:
        frame = Image.blend(plate_tall, plate_thin, morph)

    frame = apply_scrims(frame, top_h=300, bot_h=640, top_alpha=180, bot_alpha=225)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    acc = st["accent"]
    draw_top_bar(ov, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO", st["badge"], acc, GOLD)
    draw_title(ov, "Shrink H First, Then Apply 3H-4H", y=132, size=44)

    sw = 232
    for i, s_item in enumerate(ECO_STAGES):
        bx0 = 46 + i * (sw + 20)
        bx1 = bx0 + sw
        active = (i == idx)
        done = (i < idx)
        fill = (16, 48, 36, 245) if (active and acc == GREEN) else (
               (16, 42, 62, 245) if (active and acc == CYAN) else (
               (75, 36, 14, 245) if (active and acc == ORANGE) else (
               (88, 18, 30, 245) if active else (14, 20, 34, 235))))
        out = (*acc, 255) if active else ((*GREEN, 200) if done else (60, 76, 108, 175))
        draw.rounded_rectangle([bx0, 206, bx1, 258], radius=14, fill=fill, outline=out, width=2)
        draw.text((bx0 + 18, 220), s_item["tag"], font=F("mono_b", 21), fill=(255, 255, 255, 255) if (active or done) else (150, 168, 196, 200))
        dot_col = acc if active else (GREEN if done else (75, 92, 122))
        draw.ellipse([bx1 - 36, 220, bx1 - 14, 242], fill=(*dot_col, 255))

    _pill(draw, 540, 352, st["pill"], acc, font_size=21)

    if st["use_thin"]:
        pulse = 0.5 + 0.5 * math.sin(t_local * 5.0)
        for tx in (140, 210, 280, 800, 870, 940):
            draw.line([(tx, 662), (tx, 870)], fill=(*GREEN, int(175 + 70 * pulse)), width=4)
        _pill(draw, 540, 765, "H = 4.5 mil! FIELDS LOCKED TO L2 GND!", GREEN, font_size=21)

    cx0, cy0, cx1, cy1 = 44, 1242, 1036, 1742
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=(10, 14, 24, 248), outline=(*acc, 235), width=3)
    draw.text((cx0 + 24, cy0 + 16), st["hdr"], font=F("mono_b", 20), fill=(*GOLD, 245))

    cards = [
        ("NEXT (SAT)", f"{st['next_mv']:.1f} mV", st["next_sub"], acc),
        ("FEXT (4\" BUS)", f"{st['fext_mv']:.1f} mV", st["fext_sub"], GREEN if st["fext_mv"] < 110 else ORANGE),
        ("DIFF Z_diff", st["zdiff"], st["zdiff_sub"], GREEN if idx >= 2 else RED),
    ]
    cw = (cx1 - cx0 - 76) // 3
    for i, (lbl, val, sub, col) in enumerate(cards):
        bx0 = cx0 + 20 + i * (cw + 18)
        bx1 = bx0 + cw
        draw.rounded_rectangle([bx0, cy0 + 54, bx1, cy0 + 204], radius=14, fill=(14, 20, 34, 248), outline=(*col, 195), width=2)
        draw.text((bx0 + 14, cy0 + 66), lbl, font=F("mono", 17), fill=(175, 192, 218, 235))
        draw.text((bx0 + 14, cy0 + 98), val, font=F("mono_b", 34), fill=(*col, 255))
        draw.text((bx0 + 14, cy0 + 156), sub, font=F("mono_b", 17), fill=(228, 236, 248, 235))

    b_fill = (12, 42, 30, 248) if acc == GREEN else ((12, 34, 52, 248) if acc == CYAN else (48, 16, 24, 248))
    draw.rounded_rectangle([cx0 + 20, cy0 + 216, cx1 - 20, cy0 + 266], radius=12, fill=b_fill, outline=(*acc, 225), width=2)
    draw.text((cx0 + 36, cy0 + 230), st["banner"], font=F("mono_b", 19), fill=(*acc, 255))

    draw_xtalk_scope(
        ov,
        (cx0 + 20, cy0 + 278, cx1 - 20, cy1 - 14),
        next_mv=st["next_mv"],
        fext_mv=st["fext_mv"],
        accent=acc,
        title_right=f"NEXT {st['next_mv']:.1f}mV · FEXT {st['fext_mv']:.1f}mV",
        l_sat=0.50 if st["use_thin"] else 0.52,
        compact=True,
        anim_phase=t_local,
    )

    draw_caption(ov, caption, y=1815)
    frame.paste(ov, (0, 0), ov)
    return frame


# ---------------------------------------------------------------------------
# S5 — ACT 5: 200x PIXEL-LOCKED SPLIT-CALIPER (12 mil 0.83H vs 4.5 mil 4.0H)
# ---------------------------------------------------------------------------
def render_s5_caliper(plate_tall, plate_thin, t_local, dur, caption):
    p = t_local / max(0.01, dur)
    split_x = int(W * (0.50 + 0.34 * math.sin(p * math.pi * 2.0 - 0.35)))
    split_x = max(140, min(W - 140, split_x))

    frame = plate_thin.copy()
    frame.paste(plate_tall.crop((0, 0, split_x, H)), (0, 0))
    frame = apply_scrims(frame, top_h=270, bot_h=550, top_alpha=175, bot_alpha=210)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    draw_top_bar(ov, "200x IPC-TM-650 PROOF · SIDE BY SIDE", "21x QUIETER!", GREEN, GOLD)
    draw_title(ov, "12 mil 3W Fail vs 4.5 mil 4H Pass", y=132, size=44)

    draw.line([(split_x, 220), (split_x, 1365)], fill=(*GOLD, 255), width=6)
    draw.line([(split_x, 220), (split_x, 1365)], fill=(255, 255, 255, 190), width=2)
    draw.ellipse([split_x - 32, 920 - 32, split_x + 32, 920 + 32], fill=(14, 18, 28, 248), outline=(*GOLD, 255), width=4)
    fw, fh = text_wh(draw, "<->", F("mono_b", 22))
    draw.text((int(split_x - fw / 2), int(920 - fh / 2) - 1), "<->", font=F("mono_b", 22), fill=(*GOLD, 255))

    _pill(draw, 248, 252, "REV A: H=12m · 0.83H FAIL", RED, font_size=20)
    _pill(draw, 830, 252, "REV B: H=4.5m · 4.0H PASS", GREEN, font_size=20)

    draw_xtalk_scope(
        ov,
        (46, 1380, 1034, 1732),
        next_mv=17.0,
        fext_mv=18.5,
        accent=GREEN,
        title_right="XTALK: 369 -> 18.5 mV (-26 dB!)",
        l_sat=0.50,
        compare_fail=True,
        anim_phase=t_local,
    )

    draw_caption(ov, caption, y=1815)
    frame.paste(ov, (0, 0), ov)
    return frame


# ---------------------------------------------------------------------------
# S6 — ACT 6: 7 COPPER-CLAD CROSSTALK RULES + CASE-13 CTA (311.5 - 382.5s)
# ---------------------------------------------------------------------------
RULES = [
    ("Ditch 3W — enforce >= 3H edge-to-edge gap", "Use 4H-5H for clocks, resets & analog lines"),
    ("Shrink dielectric height H FIRST", "H 12 -> 4.5 mil cuts XTALK ~4x at same gap"),
    ("Route long fast buses on inner Stripline", "Homogeneous Dk matches v_e = v_o -> 0 FEXT"),
    ("Control driver slew rate at the source", "2x slower tr cuts FEXT in half & eases L_sat"),
    ("Never drop an un-stitched guard trace", "Stitch GND vias <= lam/10 or use open 4H gap"),
    ("Match diff Zdiff & separate neighbor pairs", "Hold 100R +/-5% & >= 3H-4H pair-to-pair gap"),
    ("Audit NEXT, FEXT, L_sat & Zdiff live", "PCB Engineering Toolkit 3D v10 -> CASE-13"),
]
RULE_CUES = [4.5, 15.5, 25.0, 35.0, 42.5, 51.8, 59.8]


def render_s6_rules(plate_hero, t_local, dur, caption):
    frame = apply_ken_burns(plate_hero, t_local, dur, z0=1.00, z1=1.06)
    frame = apply_scrims(frame, top_h=240, bot_h=420, top_alpha=185, bot_alpha=215)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    draw_top_bar(ov, "HIGH-SPEED XTALK CHECKLIST · IPC-2141A", "SAVE THIS", GOLD, GOLD)
    draw_title(ov, "7 Copper-Clad Crosstalk Rules", y=132, size=46)

    y_cur = 224
    row_h = 152
    gap_y = 18
    for i, (line1, line2) in enumerate(RULES):
        unlocked = t_local >= RULE_CUES[i]
        is_current = unlocked and (i == len(RULES) - 1 or t_local < RULE_CUES[i + 1])
        bg = (12, 42, 34, 245) if is_current else (10, 16, 28, 242)
        out = (*GREEN, 255) if is_current else ((62, 86, 120, 215) if unlocked else (42, 54, 78, 170))
        draw.rounded_rectangle([46, y_cur, 1034, y_cur + row_h], radius=18, fill=bg, outline=out, width=3 if is_current else 2)

        bx0, by0, bx1, by1 = 68, y_cur + 28, 150, y_cur + row_h - 28
        if unlocked:
            draw.rounded_rectangle([bx0, by0, bx1, by1], radius=14, fill=(14, 152, 92, 255))
            draw.text((bx0 + 18, by0 + 28), "OK", font=F("mono_b", 32), fill=(255, 255, 255, 255))
        else:
            draw.rounded_rectangle([bx0, by0, bx1, by1], radius=14, fill=(20, 28, 46, 248), outline=(72, 90, 122, 210), width=2)
            draw.text((bx0 + 20, by0 + 28), f"0{i+1}", font=F("mono_b", 30), fill=(150, 168, 198, 215))

        fg1 = (255, 255, 255, 255) if unlocked else (175, 190, 215, 200)
        fg2 = (210, 232, 248, 245) if unlocked else (130, 148, 176, 180)
        draw.text((178, y_cur + 30), line1, font=F("sans_b", 30), fill=fg1)
        draw.text((178, y_cur + 84), line2, font=F("sans", 27), fill=fg2)
        y_cur += row_h + gap_y

    cx0, cy0, cx1, cy1 = 46, 1455, 1034, 1735
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=22, fill=(8, 16, 30, 248), outline=(*CYAN, 235), width=3)
    draw.text((cx0 + 28, cy0 + 20), "RUN THIS EXACT CASE LIVE IN 3D:", font=F("mono_b", 21), fill=(*CYAN, 245))
    draw.text((cx0 + 28, cy0 + 62), "PCB Engineering Toolkit 3D v10.0", font=F("sans_b", 40), fill=(255, 255, 255, 255))
    draw.text((cx0 + 28, cy0 + 124), "CASE-13 · Crosstalk 3W vs 3H (IPC-2141A)", font=F("mono_b", 23), fill=(*GOLD, 250))

    _pill(draw, cx0 + 255, cy0 + 216, "NEXT: 356 -> 17 mV (-46 dB)", GREEN, font_size=20)
    _pill(draw, cx1 - 245, cy0 + 216, "Zdiff: 151 -> 99.8R PASS", CYAN, font_size=20)

    draw_caption(ov, caption, y=1815)
    frame.paste(ov, (0, 0), ov)
    return frame
