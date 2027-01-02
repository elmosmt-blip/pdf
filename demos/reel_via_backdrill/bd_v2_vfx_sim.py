"""
Cinema-Interactive v6.0 Real-Lab VFX, 40 GHz VNA S21(f) Scope & HUD Engine
Reel #03 v2 — 62 mil Via Stub Quarter-Wave Resonance & Controlled-Depth Backdrilling (CASE-03)
100% synced to src/engine/calculators/ext_via_stitching.js
(93 mil / 2.36 mm 16-Layer Backplane, Er=4.6, f_op=14 GHz = 28 Gbps NRZ / 56G PAM4 Nyquist,
 8 mil Hole, 16 mil Pad, 62 mil Raw Stub:
  Rev A:  62 mil Stub, AP=32 mil, 2 GND Vias @ 42 mil -> f_stub=22.19 GHz (-15.4 dB!), L_ret=0.273 nH, dZ=11.99 Ohm, CRITICAL RED
  ECO #1: Rough 20 mil Backdrill, AP=32 mil -> f_stub=68.79 GHz, AP 32 < 38 mil DFM FAIL (18 mil bit!), RED
  ECO #2: 8 mil Controlled-Depth Backdrill + AP=38 mil DFM PASS -> f_stub=171.97 GHz (7.75x!), stitch > lam/10, RED
  Rev B:  8 mil Backdrill + AP=38 mil + 4 GND Vias @ 19.6 mil (<= lam/20=19.65 mil) -> L_ret=0.163 nH (-45%!), dZ=7.18 Ohm, FULL GREEN PASS).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920

C_BG_CARD  = (10, 16, 30, 236)
C_BG_PILL  = (12, 20, 36, 240)
C_BORDER   = (58, 92, 140, 195)
C_WHITE    = (244, 248, 255)
C_MUTED    = (168, 186, 214)
C_CYAN     = (56, 218, 255)
C_GOLD     = (250, 204, 68)
C_AMBER    = (248, 164, 42)
C_RED      = (255, 76, 98)
C_GREEN    = (34, 236, 152)

_FONT_CACHE = {}
_SCRIM_CACHE = {}


def fnt(name, size):
    key = (name, size)
    if key not in _FONT_CACHE:
        paths = {
            "bold":  "/tmp/ttf/Inter-Bold.ttf",
            "semi":  "/tmp/ttf/Inter-SemiBold.ttf",
            "reg":   "/tmp/ttf/Inter-Regular.ttf",
            "mbold": "/tmp/ttf/JetBrainsMono-Bold.ttf",
            "mreg":  "/tmp/ttf/JetBrainsMono-Regular.ttf",
        }
        try:
            _FONT_CACHE[key] = ImageFont.truetype(paths[name], size)
        except Exception:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def load_plate(path):
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def ken_burns(img, t_norm, z0=1.0, z1=1.04, dx0=0.0, dx1=0.0, dy0=0.0, dy1=0.0):
    z = lerp(z0, z1, ease_in_out(t_norm))
    dx = lerp(dx0, dx1, ease_in_out(t_norm))
    dy = lerp(dy0, dy1, ease_in_out(t_norm))
    cw = W / z
    ch = H / z
    cx = W * 0.5 + dx
    cy = H * 0.5 + dy
    x0 = max(0.0, min(W - cw, cx - cw * 0.5))
    y0 = max(0.0, min(H - ch, cy - ch * 0.5))
    return img.transform((W, H), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR)


def add_cinematic_scrim(base_rgb, top_h=270, bot_h=530, top_a=0.76, bot_a=0.88):
    key = (top_h, bot_h, round(top_a, 3), round(bot_a, 3))
    scrim = _SCRIM_CACHE.get(key)
    if scrim is None:
        alpha = np.zeros((H, W), dtype=np.uint8)
        if top_h > 0:
            g = (np.linspace(top_a, 0.0, top_h, dtype=np.float32) * 255.0).astype(np.uint8)
            alpha[:top_h, :] = g[:, None]
        if bot_h > 0:
            g = (np.linspace(0.0, bot_a, bot_h, dtype=np.float32) * 255.0).astype(np.uint8)
            alpha[H - bot_h:, :] = g[:, None]
        scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        scrim.putalpha(Image.fromarray(alpha, "L"))
        _SCRIM_CACHE[key] = scrim
    out = base_rgb.copy()
    out.paste(scrim, (0, 0), scrim)
    return out


def composite_ov(frame_rgb, ov_rgba):
    frame_rgb.paste(ov_rgba, (0, 0), ov_rgba)
    return frame_rgb


def rrect(draw, box, r=18, fill=C_BG_CARD, outline=C_BORDER, width=2):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def pill(draw, cx, cy, text, font, fg=C_WHITE, bg=C_BG_PILL, border=C_CYAN, px=20, py=9, radius=14, width=2):
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x0 = int(cx - tw / 2 - px)
    y0 = int(cy - th / 2 - py)
    x1 = int(cx + tw / 2 + px)
    y1 = int(cy + th / 2 + py)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=bg, outline=border, width=width)
    draw.text((x0 + px - bb[0], y0 + py - bb[1]), text, font=font, fill=fg)
    return (x0, y0, x1, y1)


def draw_top_header(draw, kicker, title, badge_text, badge_color=C_CYAN):
    f_k = fnt("mbold", 22)
    bb = draw.textbbox((0, 0), kicker, font=f_k)
    kw = bb[2] - bb[0]
    draw.rounded_rectangle((46, 68, 46 + kw + 34, 114), radius=12,
                           fill=(10, 20, 38, 236), outline=(*badge_color, 215), width=2)
    draw.text((63, 78), kicker, font=f_k, fill=badge_color)

    f_b = fnt("mbold", 21)
    bb2 = draw.textbbox((0, 0), badge_text, font=f_b)
    bw = bb2[2] - bb2[0]
    draw.rounded_rectangle((W - 46 - bw - 32, 68, W - 46, 114), radius=12,
                           fill=(14, 22, 38, 236), outline=(*C_GOLD, 205), width=2)
    draw.text((W - 46 - bw - 16, 78), badge_text, font=f_b, fill=C_GOLD)

    draw.text((48, 128), title, font=fnt("bold", 42), fill=C_WHITE)


def draw_caption_bar(draw, text, y=1818):
    if not text:
        return
    f_c = fnt("semi", 30)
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

    lh = 38
    max_w = max(draw.textbbox((0, 0), ln, font=f_c)[2] for ln in lines)
    box_w = min(W - 64, max_w + 52)
    box_h = len(lines) * lh + 26
    x0 = (W - box_w) // 2
    y0 = y - box_h // 2
    draw.rounded_rectangle((x0, y0, x0 + box_w, y0 + box_h), radius=16,
                           fill=(6, 10, 20, 232), outline=(72, 114, 174, 185), width=2)
    for i, ln in enumerate(lines):
        bb = draw.textbbox((0, 0), ln, font=f_c)
        tw = bb[2] - bb[0]
        draw.text(((W - tw) // 2, y0 + 13 + i * lh - bb[1] // 2), ln, font=f_c, fill=C_WHITE)


# =============================================================================
# LIVE 40 GHz VNA S21(f) INSERTION LOSS SCOPE (QUARTER-WAVE VIA STUB NOTCH)
# =============================================================================
def _vna_s21_db(f_ghz, stub_mils, l_ret_nh):
    """Physically grounded open-stub transmission S21(f) in dB:
       f_res = 1375.8 / stub_mils (exact Er=4.6 -> 62 mil => 22.19 GHz, 20 mil => 68.79 GHz, 8 mil => 171.97 GHz).
       Includes inductive return-via roll-off + realistic Q-damped quarter-wave stub suckout."""
    f_res = 1375.76 / max(2.0, stub_mils)
    # Base dielectric + via inductance insertion roll-off
    base = -0.025 * f_ghz - 1.45 * (l_ret_nh * f_ghz / 14.0) ** 1.4
    # Quarter-wave stub resonance notch: tan(pi/2 * f/f_res) shunt admittance
    ratio = min(0.992, f_ghz / f_res)
    if stub_mils > 15.0:
        # Sharp realistic Lorentzian/tan notch peaking at -15.4 dB for 62 mil stub @ 22.19 GHz
        q_width = 0.095 * f_res
        notch = -15.2 / (1.0 + ((f_ghz - f_res) / q_width) ** 2)
    else:
        notch = -0.35 * (ratio ** 2)
    return max(-19.5, min(0.0, base + notch))


def draw_vna_scope(draw, box, t_sec, stub_mils=62.0, l_ret_nh=0.273, sweep_prog=1.0, show_compare=False):
    """Live 40 GHz VNA S21(f) Insertion Loss Scope showing 22.19 GHz stub suckout vs flat 8 mil backdrill."""
    x0, y0, x1, y1 = box
    rrect(draw, box, r=18, fill=(7, 12, 22, 244), outline=(58, 96, 148, 205), width=2)

    f_h = fnt("mbold", 19)
    f_s = fnt("mreg", 17)
    draw.text((x0 + 20, y0 + 12), "40 GHz VNA S21(f) · VIA STUB RESONANCE", font=f_h, fill=C_CYAN)

    f_res = 1375.76 / max(2.0, stub_mils)
    if show_compare:
        tag, tc = "NOTCH: -15.4 -> -0.6 dB!", C_GREEN
    elif stub_mils <= 10.0 and l_ret_nh <= 0.18:
        tag, tc = f"f_stub {f_res:.0f} GHz · PASS", C_GREEN
    elif stub_mils <= 10.0:
        tag, tc = f"f_stub {f_res:.0f} GHz · L_ret HIGH", C_AMBER
    elif stub_mils <= 25.0:
        tag, tc = f"f_stub {f_res:.1f} GHz · AP FAIL!", C_AMBER
    else:
        tag, tc = f"NOTCH @ {f_res:.2f} GHz (-15 dB!)", C_RED
    bb = draw.textbbox((0, 0), tag, font=f_h)
    draw.text((x1 - 20 - (bb[2] - bb[0]), y0 + 12), tag, font=f_h, fill=tc)

    px0, py0, px1, py1 = x0 + 68, y0 + 46, x1 - 22, y1 - 34
    pw, ph = px1 - px0, py1 - py0

    # X: 0..36 GHz; Y: 0..-20 dB
    def fx(f):
        return px0 + (max(0.0, min(36.0, f)) / 36.0) * pw

    def sy(db):
        return py0 + (max(0.0, min(20.0, -db)) / 20.0) * ph

    # Green passband region (0..-3 dB) & crimson suckout danger (< -3 dB)
    y_3db = int(sy(-3.0))
    draw.rectangle((px0, py0, px1, y_3db), fill=(10, 28, 26, 246))
    draw.rectangle((px0, y_3db, px1, py1), fill=(32, 14, 22, 246))
    draw.line((px0, y_3db, px1, y_3db), fill=C_GREEN, width=2)

    # Vertical 14 GHz Nyquist reference line (28 Gbps NRZ / 56G PAM4)
    x_nyq = int(fx(14.0))
    draw.line((x_nyq, py0, x_nyq, py1), fill=(*C_GOLD, 165), width=2)

    for db in (0, -5, -10, -15, -20):
        gy = int(sy(db))
        draw.line((px0, gy, px1, gy), fill=(48, 70, 102, 145), width=1)
        draw.text((x0 + 6, gy - 9), f"{db:3d}dB", font=f_s, fill=C_MUTED)

    for fg in (0, 14, 22, 32):
        gx = int(fx(fg))
        draw.line((gx, py0, gx, py1), fill=(48, 70, 102, 125), width=1)
        lbl = "14G NYQ" if fg == 14 else f"{fg}G"
        draw.text((gx - (32 if fg == 14 else 14), py1 + 6), lbl, font=f_s,
                  fill=C_GOLD if fg == 14 else C_MUTED)

    draw.rectangle((px0, py0, px1, py1), outline=(74, 110, 160, 190), width=1)

    max_f = 36.0 * max(0.08, min(1.0, sweep_prog))
    if show_compare:
        pts_bad = [(fx(i * 0.6), sy(_vna_s21_db(i * 0.6, 62.0, 0.273))) for i in range(61)]
        pts_ok  = [(fx(i * 0.6), sy(_vna_s21_db(i * 0.6, 8.0,  0.163))) for i in range(61)]
        draw.line(pts_bad, fill=C_RED,   width=4, joint="curve")
        draw.line(pts_ok,  fill=C_GREEN, width=4, joint="curve")
        xn, yn = int(fx(22.19)), int(sy(-15.4))
        draw.ellipse((xn - 7, yn - 7, xn + 7, yn + 7), fill=C_RED, outline=C_WHITE, width=2)
        pill(draw, xn + 108, yn - 14, "62m: -15.4 dB FAIL", fnt("mbold", 15),
             fg=C_RED, bg=(52, 12, 20, 246), border=C_RED, px=9, py=4, radius=8, width=1)
        pill(draw, int(fx(26.0)), int(sy(-1.1)) + 26, "8m BACKDRILL: FLAT PASS", fnt("mbold", 15),
             fg=C_GREEN, bg=(8, 38, 26, 246), border=C_GREEN, px=9, py=4, radius=8, width=1)
    else:
        n_pts = max(2, int(60 * (max_f / 36.0)))
        pts = [(fx((i / 60.0) * 36.0), sy(_vna_s21_db((i / 60.0) * 36.0, stub_mils, l_ret_nh)))
               for i in range(n_pts + 1)]
        col = C_GREEN if (stub_mils <= 10.0 and l_ret_nh <= 0.18) else (C_AMBER if stub_mils <= 25.0 else C_RED)
        draw.line(pts, fill=col, width=4, joint="curve")
        if stub_mils > 50.0 and max_f >= 22.19:
            xn, yn = int(fx(22.19)), int(sy(-15.4))
            draw.ellipse((xn - 8, yn - 8, xn + 8, yn + 8), fill=C_RED, outline=C_WHITE, width=2)
            pill(draw, xn - 25, yn - 26, "22.19 GHz LAMBDA/4 NOTCH!", fnt("mbold", 15),
                 fg=C_WHITE, bg=(66, 12, 22, 246), border=C_RED, px=9, py=4, radius=8, width=1)


# =============================================================================
# SHOT 1 — ACT 1 HOOK: OPTICAL BENCH <-> 40 GHz VNA STANDING-WAVE SCAN
# =============================================================================
def render_s1_hook(plate_opt, plate_vna, t, dur, caption=""):
    switch_t = 19.2
    blend = ease_in_out((t - switch_t) / 1.0)
    kb_a = ken_burns(plate_opt, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    if blend <= 0.001:
        frame = kb_a
    elif blend >= 0.999:
        frame = ken_burns(plate_vna, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    else:
        kb_b = ken_burns(plate_vna, t / dur, 1.00, 1.04, 0, 0, 0, -10)
        frame = Image.blend(kb_a, kb_b, blend)

    frame = add_cinematic_scrim(frame, top_h=285, bot_h=550, top_a=0.78, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if blend > 0.15:
        a_tag = ease_out_cubic((t - 19.8) / 0.5)
        d.line((465, 1375, 325, 1110), fill=(*C_RED, int(245 * a_tag)), width=4)
        d.ellipse((457, 1367, 473, 1383), fill=(*C_GOLD, int(255 * a_tag)))
        pill(d, 315, 1068, "S21: -15 dB @ 22.19 GHz!", fnt("mbold", 19),
             fg=C_WHITE, bg=(74, 12, 24, int(246 * a_tag)), border=(*C_RED, int(245 * a_tag)), px=14, py=7)

        d.line((615, 1375, 755, 1110), fill=(*C_AMBER, int(245 * a_tag)), width=4)
        pill(d, 765, 1068, "62 mil DEAD VIA STUB!", fnt("mbold", 19),
             fg=C_GOLD, bg=(56, 26, 10, int(246 * a_tag)), border=(*C_AMBER, int(245 * a_tag)), px=14, py=7)

    draw_top_header(d, "40 GHz GSG VNA BENCH · 16-LAYER 93 mil",
                    "Green DRC — Yet 28G Eye Collapses!", "CASE-03 · 28G", C_RED if blend > 0.5 else C_CYAN)

    tx0, ty0, tx1, ty1 = 185, 206, 895, 266
    rrect(d, (tx0, ty0, tx1, ty1), r=30, fill=(10, 16, 28, 236), outline=(74, 108, 158, 195), width=2)
    thumb_x0 = int(lerp(tx0 + 6, (tx0 + tx1) // 2 + 4, blend))
    thumb_x1 = thumb_x0 + 342
    d.rounded_rectangle((thumb_x0, ty0 + 6, thumb_x1, ty1 - 6), radius=24,
                        fill=(18, 66, 98, 245) if blend < 0.5 else (112, 20, 38, 245),
                        outline=C_CYAN if blend < 0.5 else C_RED, width=2)
    d.text((tx0 + 52, ty0 + 17), "OPTICAL BENCH", font=fnt("mbold", 22), fill=C_WHITE if blend < 0.5 else C_MUTED)
    d.text(((tx0 + tx1) // 2 + 24, ty0 + 17), "40G VNA + TDR", font=fnt("mbold", 22), fill=C_WHITE if blend >= 0.5 else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 286), r=22, fill=C_BG_CARD,
          outline=(*C_RED, 225) if blend > 0.5 else C_BORDER, width=3 if blend > 0.5 else 2)
    d.text((74, cy0 + 20), "REV A · 93 mil 16L BACKPLANE · 62 mil FULL STUB", font=fnt("mbold", 19), fill=C_GOLD)
    st_lbl = "FAIL · -15 dB S21 NOTCH" if blend > 0.5 else "CAD DRC: 0 ERRORS"
    pill(d, W - 196, cy0 + 34, st_lbl, fnt("mbold", 18),
         fg=C_RED if blend > 0.5 else C_GREEN,
         bg=(56, 12, 22, 240) if blend > 0.5 else (8, 42, 30, 240),
         border=C_RED if blend > 0.5 else C_GREEN, px=14, py=6, radius=10)

    tiles = [
        ("STUB NOTCH", "22.19 GHz", "-15.4 dB S21!", C_RED),
        ("DEAD STUB",  "62.0 mil",  "L4 -> L16 OPEN", C_AMBER),
        ("L_ret / dZ", "0.273 nH",  "dZ 11.99 Ohm!", C_RED),
    ]
    tw = 304
    for i, (k, val, sub, col) in enumerate(tiles):
        bx = 72 + i * (tw + 14)
        by = cy0 + 76
        rrect(d, (bx, by, bx + tw, by + 178), r=16, fill=(12, 18, 32, 238), outline=(*col, 180), width=2)
        d.text((bx + 18, by + 16), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, by + 56), val, font=fnt("mbold", 37), fill=col)
        d.text((bx + 18, by + 124), sub, font=fnt("mbold", 18), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 2 — ACT 2: 200x IPC-TM-650 16-LAYER VIA STUB RESONANCE PHYSICS
# =============================================================================
def render_s2_xsec_physics(plate_stub, t, dur, caption=""):
    frame = ken_burns(plate_stub, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    frame = add_cinematic_scrim(frame, top_h=260, bot_h=545, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Cyan L1->L4 active signal span caliper on left (y=405..635)
    d.line((320, 405, 320, 635), fill=C_CYAN, width=5)
    d.line((300, 405, 340, 405), fill=C_CYAN, width=4)
    d.line((300, 635, 340, 635), fill=C_CYAN, width=4)
    pill(d, 175, 520, "ACTIVE: 31 mil", fnt("mbold", 19),
         fg=C_CYAN, bg=(10, 26, 44, 246), border=C_CYAN, px=12, py=6)

    # Active L4 horizontal signal exit callout on right (y=628)
    pill(d, 865, 575, "L4 ACTIVE SIGNAL EXIT", fnt("mbold", 19),
         fg=C_GREEN, bg=(8, 42, 30, 246), border=C_GREEN, px=14, py=6)

    # Crimson dead 62 mil stub caliper on left (y=645..1370)
    d.line((320, 648, 320, 1365), fill=C_RED, width=5)
    d.line((300, 648, 340, 648), fill=C_RED, width=4)
    d.line((300, 1365, 340, 1365), fill=C_RED, width=4)
    pill(d, 180, 1005, "DEAD STUB: 62 mil!", fnt("mbold", 19),
         fg=C_WHITE, bg=(74, 12, 24, 246), border=C_RED, px=12, py=7)

    # Animated bouncing 180-deg out-of-phase standing wave pulses inside stub
    phase = (t * 1.4) % 1.0
    wy_down = int(lerp(660, 1340, phase))
    wy_up   = int(lerp(1340, 660, phase))
    d.ellipse((525, wy_down - 12, 553, wy_down + 12), fill=(*C_AMBER, 220), outline=C_WHITE, width=2)
    d.ellipse((525, wy_up - 12,   553, wy_up + 12),   fill=(*C_RED, 235),   outline=C_GOLD,  width=2)
    pill(d, 835, 1005, "180 deg REFLECTION!", fnt("mbold", 19),
         fg=C_GOLD, bg=(62, 16, 20, 246), border=C_AMBER, px=14, py=7)

    draw_top_header(d, "200x IPC-TM-650 METALLOGRAPHY · 93 mil 16L",
                    "f_stub = v / (4 x L_stub) -> 22.19 GHz", "STUB = 62 mil", C_RED)

    sweep = ease_out_cubic(min(1.0, t / 9.0))
    draw_vna_scope(d, (46, 1392, W - 46, 1744), t, stub_mils=62.0, l_ret_nh=0.273, sweep_prog=sweep)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 3 — ACT 3: 3 DEADLY BACKDRILLING FAILURE TRAPS TURRET
# =============================================================================
def render_s3_traps(plates, t, dur, caption=""):
    """
    plates = (xsec_backdrilled_8mil, xsec_stub_62mil, overdrill_defect)
    Synced to vo_03_traps.wav pauses:
      - Trap 1 (0.0  .. 27.5s): 0 mil Stub Myth (±2 mil Z-tol + 130° cone -> 6-10 mil residual!)
      - Trap 2 (27.5 .. 48.5s): Oversized 18 mil Backdrill Bit vs Narrow 32 mil Anti-Pad (needs >=38 mil!)
      - Trap 3 (48.5 .. dur):   Z-Depth Over-Drill (+4 mil too deep severs active L4 trace!)
    """
    if t < 27.5:
        idx = 0
        lt = t / 27.5
        base = ken_burns(plates[0], lt, 1.06, 1.15, 0, 0, -140, -180)
        trap_title = "TRAP 1: THE '0 mil STUB' MYTH"
        trap_sub   = "+/-2 mil Z-TOL + 130 deg CONE -> 6-10 mil RESIDUAL!"
    elif t < 48.5:
        idx = 1
        lt = (t - 27.5) / 21.0
        base = ken_burns(plates[1], lt, 1.05, 1.14, 0, 0, 40, 80)
        trap_title = "TRAP 2: BACKDRILL BIT OVERSIZE SHORT"
        trap_sub   = "8 mil HOLE -> 18 mil BIT NEEDS >= 38 mil ANTI-PAD!"
    else:
        idx = 2
        lt = (t - 48.5) / max(1.0, dur - 48.5)
        base = ken_burns(plates[2], lt, 1.00, 1.08, 0, 0, -25, -55)
        trap_title = "TRAP 3: Z-DEPTH OVER-DRILL (DEAD OPEN!)"
        trap_sub   = "+4 mil TOO DEEP -> 130 deg CONE SEVERS L4 TRACE!"

    frame = add_cinematic_scrim(base, top_h=285, bot_h=550, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 9.0)
    if idx == 0:
        d.rounded_rectangle((360, 690, 720, 910), radius=18,
                            fill=(248, 164, 42, int(22 + 18 * pulse)), outline=C_AMBER, width=5)
        pill(d, 540, 640, "MUST-NOT-CUT MARGIN: 6-10 mil RESIDUAL!", fnt("mbold", 20),
             fg=C_GOLD, bg=(62, 26, 10, 246), border=C_AMBER, px=16, py=8)
    elif idx == 1:
        d.rounded_rectangle((310, 780, 770, 1140), radius=18,
                            fill=(255, 62, 82, int(22 + 20 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 735, "32 mil AP < 38 mil MIN -> PLANE SHORT RISK!", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 248), border=C_RED, px=16, py=8)
    else:
        d.rounded_rectangle((280, 620, 800, 920), radius=18,
                            fill=(255, 62, 82, int(26 + 22 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 575, "250x AUTOPSY: ACTIVE L4 TRACE SEVERED!", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 248), border=C_GOLD, px=16, py=8)

    draw_top_header(d, "IPC-6012F BACKDRILL AUTOPSY · 3 TRAPS",
                    "Why Naive Backdrilling Breaks Boards", f"TRAP {idx + 1} / 3", C_RED)

    for i, lbl in enumerate(["1. Z-TOL CONE", "2. AP SHORT", "3. OVER-DRILL"]):
        bx = 48 + i * 334
        act = (i == idx)
        rrect(d, (bx, 206, bx + 318, 254), r=12,
              fill=(72, 16, 28, 242) if act else (14, 22, 36, 214),
              outline=C_RED if act else (58, 78, 110, 160), width=3 if act else 1)
        d.text((bx + 36, 218), lbl, font=fnt("mbold", 21), fill=C_WHITE if act else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 296), r=22, fill=C_BG_CARD, outline=(*C_RED, 225), width=3)
    d.text((74, cy0 + 20), trap_title, font=fnt("bold", 32), fill=C_WHITE)
    d.text((74, cy0 + 66), trap_sub, font=fnt("mbold", 19), fill=C_GOLD)
    metrics = (
        [("Z-DEPTH TOL", "+/- 2 mil", C_AMBER), ("CONE ANGLE", "130 deg", C_GOLD), ("REAL STUB", "6-10 mil", C_GREEN)]
        if idx == 0 else
        ([("DRILL BIT", "18 mil BIT", C_AMBER), ("OLD AP", "32 mil FAIL", C_RED), ("REQ MIN AP", ">= 38 mil", C_GREEN)]
         if idx == 1 else
         [("OVERRUN", "+4.0 mil", C_RED), ("L4 TRACE", "OPEN FAIL", C_RED), ("SCRAP COST", "100% LOSS", C_AMBER)])
    )
    for i, (k, v, col) in enumerate(metrics):
        bx = 74 + i * 314
        rrect(d, (bx, cy0 + 112, bx + 298, cy0 + 266), r=16, fill=(12, 18, 32, 240), outline=(*col, 185), width=2)
        d.text((bx + 18, cy0 + 128), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, cy0 + 174), v, font=fnt("mbold", 33), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 4 — ACT 4A: LIVE 4-STEP BACKDRILL + RETURN-VIA ECO (1:1 CASE-03 SYNC)
# =============================================================================
ECO_STAGES = [
    {
        "t0": 0.0, "label": "REV A", "status": "22G NOTCH FAIL", "col": C_RED,
        "desc": "62 mil FULL STUB · AP 32 mil · 2 GND VIAS @ 42 mil",
        "stub": 62.0, "fstub": 22.19, "lret": 0.273, "dz": 11.99,
        "warn": "FAIL: 22.19 GHz NOTCH · AP 32<38 mil · PITCH > lam/10!",
        "blend": 0.0,
    },
    {
        "t0": 34.2, "label": "ECO #1", "status": "AP DFM FAIL", "col": C_AMBER,
        "desc": "ROUGH 20 mil BACKDRILL · AP 32 mil · 2 VIAS @ 42 mil",
        "stub": 20.0, "fstub": 68.79, "lret": 0.273, "dz": 11.99,
        "warn": "f_stub -> 68.8 GHz, BUT AP 32<38 mil (18 mil BIT SHORT!)",
        "blend": 0.55,
    },
    {
        "t0": 54.5, "label": "ECO #2", "status": "DFM OK / L HIGH", "col": C_AMBER,
        "desc": "8 mil BACKDRILL + AP 38 mil PASS · 2 VIAS @ 42 mil",
        "stub": 8.0, "fstub": 171.97, "lret": 0.294, "dz": 12.93,
        "warn": "f_stub -> 172 GHz & DFM PASS! STITCH STILL > lam/10!",
        "blend": 0.85,
    },
    {
        "t0": 70.0, "label": "REV B", "status": "FULL PASS", "col": C_GREEN,
        "desc": "8 mil BACKDRILL + AP 38 mil + 4 GND VIAS @ 19.6 mil",
        "stub": 8.0, "fstub": 171.97, "lret": 0.163, "dz": 7.18,
        "warn": "PASS: 172 GHz · DFM OK · <=lam/20 · L_ret -45% (7.18R)!",
        "blend": 1.0,
    },
]


def render_s4_eco_workstation(plate_stub, plate_bd, t, dur, caption=""):
    cur_idx = 0
    for i, st in enumerate(ECO_STAGES):
        if t >= st["t0"]:
            cur_idx = i
    st = ECO_STAGES[cur_idx]
    prev = ECO_STAGES[max(0, cur_idx - 1)]
    tr = ease_in_out((t - st["t0"]) / 1.3) if cur_idx > 0 else 1.0

    b_val = lerp(prev["blend"], st["blend"], tr)
    im_a = ken_burns(plate_stub, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    if b_val <= 0.001:
        frame = im_a
    elif b_val >= 0.999:
        frame = ken_burns(plate_bd, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    else:
        im_b = ken_burns(plate_bd, t / dur, 1.00, 1.03, 0, 0, 0, 0)
        frame = Image.blend(im_a, im_b, b_val)

    frame = add_cinematic_scrim(frame, top_h=300, bot_h=650, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if cur_idx == 1:
        pill(d, 540, 355, "ROUGH 20 mil BACKDRILL: AP 32 mil TOO TIGHT!", fnt("mbold", 20),
             fg=C_AMBER, bg=(48, 26, 10, 244), border=C_AMBER, px=16, py=8)
    elif cur_idx == 2:
        pill(d, 540, 355, "8 mil RESIDUAL + 38 mil AP -> IPC-6012F DFM PASS!", fnt("mbold", 20),
             fg=C_CYAN, bg=(10, 30, 48, 246), border=C_CYAN, px=16, py=8)
    elif cur_idx == 3:
        pill(d, 540, 355, "8 mil BACKDRILL + 4 GND VIAS <= lam/20 -> PASS!", fnt("mbold", 20),
             fg=C_GREEN, bg=(8, 42, 30, 246), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO",
                    "Backdrill + Return-Via Surgery", f"{st['label']} · {st['status']}", st["col"])

    for i, s_item in enumerate(ECO_STAGES):
        bx = 46 + i * 252
        is_cur = (i == cur_idx)
        is_done = (i < cur_idx)
        bg = (*s_item["col"], 55) if is_cur else ((16, 42, 32, 224) if is_done else (12, 18, 32, 220))
        bdr = s_item["col"] if is_cur else (C_GREEN if is_done else (58, 78, 110, 160))
        rrect(d, (bx, 206, bx + 236, 260), r=14, fill=bg, outline=bdr, width=3 if is_cur else 2)
        d.text((bx + 20, 219), s_item["label"], font=fnt("mbold", 22), fill=C_WHITE if (is_cur or is_done) else C_MUTED)
        dot_c = s_item["col"] if is_cur else (C_GREEN if is_done else (90, 110, 140))
        d.ellipse((bx + 196, 223, bx + 216, 243), fill=dot_c)

    cur_stub  = lerp(prev["stub"],  st["stub"],  tr)
    cur_fstub = lerp(prev["fstub"], st["fstub"], tr)
    cur_lret  = lerp(prev["lret"],  st["lret"],  tr)
    cur_dz    = lerp(prev["dz"],    st["dz"],    tr)

    cy0 = 1286
    rrect(d, (46, cy0, W - 46, cy0 + 462), r=24, fill=C_BG_CARD, outline=(*st["col"], 225), width=3)
    d.text((74, cy0 + 18), st["desc"], font=fnt("mbold", 20), fill=C_WHITE)

    kpis = [
        ("STUB NOTCH", f"{cur_fstub:.1f} GHz",
         "7.75x HIGHER!" if cur_idx >= 2 else ("SAFE (>2.5x)" if cur_idx == 1 else "IN-BAND FAIL!"),
         C_GREEN if cur_idx >= 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("DFM ANTI-PAD", "38 mil OK" if cur_idx >= 2 else "32 mil FAIL",
         "18m BIT CLEAR" if cur_idx >= 2 else "NEEDS >=38 mil",
         C_GREEN if cur_idx >= 2 else C_RED),
        ("L_ret / dZ", f"{cur_lret:.3f} nH",
         f"dZ {cur_dz:.2f}R (-45%)" if cur_idx == 3 else f"dZ {cur_dz:.2f} Ohm",
         C_GREEN if cur_idx == 3 else C_RED),
    ]
    for i, (k, val, sub, col) in enumerate(kpis):
        bx = 72 + i * 315
        by = cy0 + 58
        rrect(d, (bx, by, bx + 300, by + 144), r=16, fill=(10, 16, 28, 244), outline=(*col, 195), width=2)
        d.text((bx + 16, by + 12), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 16, by + 44), val, font=fnt("mbold", 34), fill=col)
        d.text((bx + 16, by + 104), sub, font=fnt("mbold", 18), fill=C_WHITE)

    wy0 = cy0 + 214
    rrect(d, (72, wy0, W - 72, wy0 + 48), r=12,
          fill=(10, 44, 32, 244) if cur_idx == 3 else ((58, 36, 10, 242) if cur_idx >= 1 else (62, 12, 22, 244)),
          outline=st["col"], width=2)
    d.text((92, wy0 + 12), st["warn"], font=fnt("mbold", 18), fill=st["col"])

    draw_vna_scope(d, (72, cy0 + 272, W - 72, cy0 + 444), t, stub_mils=cur_stub, l_ret_nh=cur_lret, sweep_prog=1.0)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 5 — ACT 4B: 200x PIXEL-LOCKED VIA BACKDRILL SPLIT-CALIPER PROOF
# =============================================================================
def render_s5_split_caliper(plate_stub, plate_bd, t, dur, caption=""):
    if t < 2.2:
        sx = lerp(0.24, 0.78, ease_in_out(t / 2.2))
    elif t < 13.0:
        sx = 0.50 + 0.28 * math.cos((t - 2.2) * 0.85)
    else:
        sx = lerp(0.50 + 0.28 * math.cos(10.8 * 0.85), 0.50, ease_in_out((t - 13.0) / 2.8))
    split_x = int(W * sx)

    im_l = ken_burns(plate_stub, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    im_r = ken_burns(plate_bd,   t / dur, 1.00, 1.03, 0, 0, 0, 0)
    comp = im_r.copy()
    comp.paste(im_l.crop((0, 0, split_x, H)), (0, 0))
    frame = add_cinematic_scrim(comp, top_h=275, bot_h=545, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.line((split_x, 210, split_x, 1380), fill=(*C_GOLD, 95), width=12)
    d.line((split_x, 210, split_x, 1380), fill=C_WHITE, width=4)
    hy = 980
    d.ellipse((split_x - 32, hy - 32, split_x + 32, hy + 32), fill=(12, 18, 32, 245), outline=C_GOLD, width=4)
    d.text((split_x - 19, hy - 14), "<->", font=fnt("mbold", 22), fill=C_GOLD)

    pill(d, 238, 246, "REV A: 62 mil STUB", fnt("mbold", 20),
         fg=C_RED, bg=(64, 12, 22, 244), border=C_RED, px=16, py=8)
    pill(d, W - 248, 246, "REV B: 8 mil BACKDRILL", fnt("mbold", 20),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "200x IPC-TM-650 PROOF · SIDE BY SIDE",
                    "62 mil Dead Stub vs 8 mil Backdrill", "22 -> 172 GHz!", C_GREEN)

    draw_vna_scope(d, (46, 1392, W - 46, 1744), t, show_compare=True)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 6 — ACT 5: 7 BACKDRILLING & HIGH-SPEED VIA DESIGN RULES + CASE-03 CTA
# =============================================================================
RULES_LIST = [
    ("01", "Keep unused stubs <= 10 mil for 25-56G links (f_stub > 2.5x Nyq)"),
    ("02", "Route high-speed pairs on lower inner layers to minimize natural stubs"),
    ("03", "Size backdrill anti-pads >= backdrill bit + 20 mil (>= 38 mil / 8m via)"),
    ("04", "Call out explicit Must-Not-Cut layer & 6-10 mil residual (no over-drill)"),
    ("05", "Backdrill alone != low L_ret — add 2-4 GND return vias within lam/20"),
    ("06", "Use non-conductive epoxy plug & cap near BGAs to prevent solder wick"),
    ("07", "Audit f_stub, anti-pad DFM & L_ret live in Toolkit 3D v10 -> CASE-03"),
]

# Synced to vo_05_rule.wav exact breath pauses (6.6, 16.3, 25.4, 35.8, 45.1, 53.3, 60.8)
RULE_CUES = [6.6, 16.3, 25.4, 35.8, 45.1, 53.3, 60.8]


def render_s6_rules(plate_hero, t, dur, caption=""):
    frame = ken_burns(plate_hero, t / dur, 1.00, 1.06, 0, 0, 0, -15)
    frame = frame.point(lambda v: int(v * 0.40))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    draw_top_header(d, "HIGH-SPEED VIA CHECKLIST · IPC-6012F",
                    "7 Controlled-Depth Backdrill Rules", "SAVE THIS", C_GOLD)

    y = 224
    row_h = 172
    for i, (num, txt) in enumerate(RULES_LIST):
        cue = RULE_CUES[i]
        active = t >= cue
        is_latest = active and (i == len(RULES_LIST) - 1 or t < RULE_CUES[i + 1])
        prog = ease_out_cubic((t - cue) / 0.45) if active else 0.0

        fill = (10, 38, 30, 234) if is_latest else ((10, 18, 32, 230) if active else (10, 14, 24, 155))
        bdr  = C_GREEN if is_latest else ((52, 168, 128, 195) if active else (46, 62, 88, 125))
        rrect(d, (46, y, W - 46, y + row_h - 14), r=18, fill=fill, outline=bdr, width=3 if is_latest else 2)

        bx0, by0 = 68, y + 26
        rrect(d, (bx0, by0, bx0 + 82, by0 + 82), r=16,
              fill=(18, 178, 114, int(60 + 170 * prog)) if active else (24, 34, 52, 200),
              outline=C_GREEN if active else (80, 98, 130), width=2)
        d.text((bx0 + 17, by0 + 19), "OK" if active else num, font=fnt("mbold", 34),
               fill=C_WHITE if active else C_MUTED)

        f_r = fnt("semi", 31)
        words = txt.split()
        l1, l2 = "", ""
        for w in words:
            if len((l1 + " " + w).strip()) <= 37 and not l2:
                l1 = (l1 + " " + w).strip()
            else:
                l2 = (l2 + " " + w).strip()
        tx = 174
        col_t = C_WHITE if active else (140, 156, 182)
        if l2:
            d.text((tx, y + 26), l1, font=f_r, fill=col_t)
            d.text((tx, y + 72), l2, font=f_r, fill=col_t)
        else:
            d.text((tx, y + 48), l1, font=f_r, fill=col_t)
        y += row_h

    by = 1456
    rrect(d, (46, by, W - 46, by + 266), r=24, fill=(10, 22, 42, 244), outline=C_CYAN, width=3)
    d.text((80, by + 24), "RUN THIS EXACT CASE LIVE IN 3D:", font=fnt("mbold", 23), fill=C_CYAN)
    d.text((80, by + 64), "PCB Engineering Toolkit 3D v10.0", font=fnt("bold", 42), fill=C_WHITE)
    d.text((80, by + 126), "CASE-03 · 62 mil Via Stub Backdrill", font=fnt("mbold", 25), fill=C_GOLD)
    pill(d, 265, by + 206, "f_stub: 22 -> 172 GHz", fnt("mbold", 22),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=18, py=9)
    pill(d, 745, by + 206, "L_ret: -45% (0.16 nH)", fnt("mbold", 22),
         fg=C_CYAN, bg=(8, 32, 52, 244), border=C_CYAN, px=18, py=9)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)
