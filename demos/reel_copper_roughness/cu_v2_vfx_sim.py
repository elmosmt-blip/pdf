"""
Cinema-Interactive v6.0 Real-Lab VFX, 1-32 GHz Huray Insertion-Loss Scope & HUD Engine
Reel #14 v2 — 28 GHz Skin-Effect & Copper Surface Roughness Loss (STD vs HVLP4, CASE-14)
100% synced to src/engine/calculators/ext_loss_roughness.js
(6.5 mil microstrip, 1 oz Cu, H = 4.5 mil, L = 8 in, 28 GHz, T_op = 42 C -> delta = 0.412 um).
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
# EXACT MIRROR OF src/engine/calculators/ext_loss_roughness.js (CASE-14)
# =============================================================================
def loss_8in_db(f_ghz, tan_d=0.016, rq=2.2, a_um=0.95, sr=3.4, model="Huray"):
    """Returns 8-inch microstrip insertion loss (-dB, negative for VNA S21) matching ext_loss_roughness.js."""
    rho = 1.724e-8 * (1.0 + 0.00393 * 22.0)  # 42 C operating temp
    mu0 = 4.0 * math.pi * 1e-7
    f_hz = max(0.1, f_ghz) * 1e9
    delta_um = math.sqrt(rho / (math.pi * f_hz * mu0)) * 1e6
    # Anchor exact smooth conductor & dielectric scaling at 28 GHz from calcExtLossRoughness
    alpha_c_smooth = 0.6313 * math.sqrt(f_ghz / 28.0)
    if model == "Hammerstad":
        ratio = rq / max(1e-6, delta_um)
        k_r = 1.0 + (2.0 / math.pi) * math.atan(1.4 * ratio * ratio)
    else:
        d_a = delta_um / max(0.02, a_um)
        k_r = 1.0 + (1.5 * sr) / (1.0 + d_a + 0.5 * d_a * d_a)
    alpha_d = (1.6370 * (tan_d / 0.016)) * (f_ghz / 28.0)
    return -((alpha_c_smooth * k_r + alpha_d) * 8.0), k_r


def draw_vna_loss_scope(draw, box, t_sec, stage="fail", sweep_prog=1.0, show_compare=False, show_hb_trap=False):
    """Live 1-32 GHz VNA S21 Insertion Loss Scope (8-inch Microstrip, 12 dB link budget)."""
    x0, y0, x1, y1 = box
    rrect(draw, box, r=18, fill=(7, 12, 22, 244), outline=(58, 96, 148, 205), width=2)

    f_h = fnt("mbold", 19)
    f_s = fnt("mreg", 17)
    title_txt = "VNA S21: HURAY vs HAMMERSTAD (8 in)" if show_hb_trap else "VNA S21 LOSS (1 - 32 GHz · 8 in CHANNEL)"
    draw.text((x0 + 20, y0 + 13), title_txt, font=f_h, fill=C_CYAN)

    if show_hb_trap:
        tag, tc = "HB MISSES BY 11.9 dB!", C_GOLD
    elif show_compare:
        tag, tc = "+24.7 dB RECOVERED!", C_GREEN
    elif stage == "pass":
        tag, tc = "-10.30 dB (PASS)", C_GREEN
    elif stage == "eco2":
        tag, tc = "-20.12 dB (Df LIMIT)", C_CYAN
    elif stage == "eco1":
        tag, tc = "-26.37 dB (RTF)", C_AMBER
    else:
        tag, tc = "-35.02 dB (FAIL)", C_RED
    bb = draw.textbbox((0, 0), tag, font=f_h)
    draw.text((x1 - 20 - (bb[2] - bb[0]), y0 + 13), tag, font=f_h, fill=tc)

    px0, py0, px1, py1 = x0 + 64, y0 + 48, x1 - 22, y1 - 36
    pw, ph = px1 - px0, py1 - py0

    # Opaque dark-tinted pass/fail zones (y: 0 dB top to -40 dB bottom; budget line at -12 dB)
    y_12 = int(py0 + (12.0 / 40.0) * ph)
    draw.rectangle((px0, py0, px1, y_12), fill=(11, 32, 26, 246))
    draw.rectangle((px0, y_12, px1, py1), fill=(36, 15, 24, 246))
    draw.line((px0, y_12, px1, y_12), fill=C_GREEN, width=2)

    for db in (0, -12, -25, -40):
        gy = int(py0 + (-db / 40.0) * ph)
        draw.line((px0, gy, px1, gy), fill=(52, 74, 108, 175), width=1)
        draw.text((x0 + 8, gy - 9), f"{db:3d}", font=f_s, fill=C_GREEN if db == -12 else C_MUTED)

    for fg, lbl, col in [(1, "1G", C_MUTED), (10, "10G", C_MUTED), (20, "20G", C_MUTED), (28, "28 GHz", C_GOLD), (32, "32G", C_MUTED)]:
        gx = int(px0 + ((fg - 1.0) / 31.0) * pw)
        draw.line((gx, py0, gx, py1), fill=(*col, 140), width=2 if fg == 28 else 1)
        draw.text((gx - 22, py1 + 7), lbl, font=f_s, fill=col)

    draw.rectangle((px0, py0, px1, py1), outline=(74, 110, 160, 190), width=1)

    max_f = 1.0 + 31.0 * max(0.06, min(1.0, sweep_prog))

    def plot(tan_d, rq, a_um, sr, col, w=4, model="Huray"):
        pts = []
        for i in range(65):
            fg = 1.0 + (i / 64.0) * (max_f - 1.0)
            s21, _ = loss_8in_db(fg, tan_d, rq, a_um, sr, model)
            px = px0 + ((fg - 1.0) / 31.0) * pw
            py = py0 + (min(40.0, max(0.0, -s21)) / 40.0) * ph
            pts.append((px, py))
        if len(pts) > 1:
            draw.line(pts, fill=col, width=w, joint="curve")
        if max_f >= 28.0:
            s28, _ = loss_8in_db(28.0, tan_d, rq, a_um, sr, model)
            dx = int(px0 + ((28.0 - 1.0) / 31.0) * pw)
            dy = int(py0 + (min(40.0, max(0.0, -s28)) / 40.0) * ph)
            draw.ellipse((dx - 6, dy - 6, dx + 6, dy + 6), fill=col[:3], outline=C_WHITE, width=2)
            return (dx, dy, s28)
        return None

    if show_hb_trap:
        p_h = plot(0.016, 2.2, 0.95, 3.4, (255, 76, 98, 250), w=5, model="Huray")
        p_b = plot(0.016, 2.2, 0.95, 3.4, (248, 164, 42, 248), w=4, model="Hammerstad")
        if p_h and p_b:
            draw.line((p_h[0], p_b[1] + 6, p_h[0], p_h[1] - 6), fill=C_GOLD, width=3)
            pill(draw, p_b[0] - 155, p_b[1] - 32, "HAMMERSTAD: -23.1 dB", fnt("mbold", 16),
                 fg=C_AMBER, bg=(26, 20, 12, 242), border=C_AMBER, px=10, py=4, radius=8, width=1)
            pill(draw, p_h[0] - 155, p_h[1] + 24 if p_h[1] + 34 < py1 else p_h[1] - 32,
                 "REAL HURAY: -35.0 dB", fnt("mbold", 16),
                 fg=C_RED, bg=(42, 12, 20, 244), border=C_RED, px=10, py=4, radius=8, width=1)
    elif show_compare:
        p_f = plot(0.016, 2.2, 0.95, 3.4, (255, 76, 98, 235), w=4)
        p_p = plot(0.004, 0.28, 0.20, 1.35, (34, 236, 152, 250), w=5)
        if p_f and p_p:
            draw.line((p_p[0], p_p[1] + 8, p_f[0], p_f[1] - 8), fill=C_GOLD, width=3)
            pill(draw, p_p[0] - 155, max(py0 + 20, p_p[1] - 28), "REV B: -10.3 dB PASS", fnt("mbold", 16),
                 fg=C_GREEN, bg=(8, 36, 26, 244), border=C_GREEN, px=10, py=4, radius=8, width=1)
            pill(draw, p_f[0] - 155, p_f[1] - 34, "REV A: -35.0 dB FAIL", fnt("mbold", 16),
                 fg=C_RED, bg=(46, 12, 20, 244), border=C_RED, px=10, py=4, radius=8, width=1)
    elif stage == "fail":
        p_f = plot(0.016, 2.2, 0.95, 3.4, (255, 76, 98, 250), w=5)
        plot(0.004, 0.28, 0.20, 1.35, (34, 236, 152, 115), w=2)
        if p_f:
            pill(draw, p_f[0] - 155, p_f[1] - 34, "STD HURAY: -35.0 dB", fnt("mbold", 16),
                 fg=C_GOLD, bg=(42, 14, 20, 244), border=C_RED, px=10, py=4, radius=8, width=1)
    elif stage == "eco1":
        plot(0.016, 2.2, 0.95, 3.4, (255, 76, 98, 100), w=2)
        plot(0.016, 1.1, 0.55, 2.2, (248, 164, 42, 250), w=5)
    elif stage == "eco2":
        plot(0.016, 2.2, 0.95, 3.4, (255, 76, 98, 95), w=2)
        plot(0.016, 0.28, 0.20, 1.35, (56, 218, 255, 250), w=5)
    else:
        plot(0.016, 2.2, 0.95, 3.4, (255, 76, 98, 95), w=2)
        plot(0.004, 0.28, 0.20, 1.35, (34, 236, 152, 250), w=5)


# =============================================================================
# SHOT 1 — ACT 1 HOOK: 40 GHz GSG PROBE OPTICAL <-> 28 GHz RF ATTENUATION SCAN
# =============================================================================
def render_s1_hook(plate_opt, plate_rf, t, dur, caption=""):
    switch_t = 17.0
    blend = ease_in_out((t - switch_t) / 1.1)
    kb_a = ken_burns(plate_opt, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    if blend <= 0.001:
        frame = kb_a
    elif blend >= 0.999:
        frame = ken_burns(plate_rf, t / dur, 1.00, 1.04, 0, 0, 0, -10)
    else:
        kb_b = ken_burns(plate_rf, t / dur, 1.00, 1.04, 0, 0, 0, -10)
        frame = Image.blend(kb_a, kb_b, blend)

    frame = add_cinematic_scrim(frame, top_h=285, bot_h=550, top_a=0.78, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if blend > 0.1:
        # Pulsing 28 GHz launch rings at GSG probe contact (512, 1294) + attenuation fade callout at y=690
        cx, cy = 512, 1294
        for k in range(3):
            ph = ((t * 0.72) + k * 0.33) % 1.0
            rx = int(38 + ph * 210)
            al = int(200 * (1.0 - ph) * blend)
            d.ellipse((cx - rx, cy - int(rx * 0.55), cx + rx, cy + int(rx * 0.55)), outline=(*C_CYAN, al), width=3)

        if t >= 19.0:
            a_tag = ease_out_cubic((t - 19.0) / 0.5)
            d.line((500, 680, 290, 560), fill=(*C_RED, int(240 * a_tag)), width=4)
            d.ellipse((492, 672, 508, 688), fill=(*C_RED, int(255 * a_tag)))
            pill(d, 265, 520, "SIGNAL DIES: -35.0 dB!", fnt("mbold", 20),
                 fg=C_WHITE, bg=(74, 12, 24, int(244 * a_tag)), border=(*C_RED, int(245 * a_tag)), px=16, py=8)
            pill(d, 250, 1185, "28 GHz VNA LAUNCH", fnt("mbold", 19),
                 fg=C_CYAN, bg=(8, 30, 48, int(238 * a_tag)), border=(*C_CYAN, int(240 * a_tag)), px=14, py=7)

    draw_top_header(d, "REAL-LAB 40 GHz VNA · 8-INCH COUPON",
                    "Clean CAD — Dead at 28 GHz!", "CASE-14 · EXT", C_RED if blend > 0.5 else C_CYAN)

    # Interactive mode switcher pill
    tx0, ty0, tx1, ty1 = 205, 206, 875, 266
    rrect(d, (tx0, ty0, tx1, ty1), r=30, fill=(10, 16, 28, 236), outline=(74, 108, 158, 195), width=2)
    thumb_x0 = int(lerp(tx0 + 6, (tx0 + tx1) // 2 + 4, blend))
    thumb_x1 = thumb_x0 + 322
    d.rounded_rectangle((thumb_x0, ty0 + 6, thumb_x1, ty1 - 6), radius=24,
                        fill=(18, 66, 98, 245) if blend < 0.5 else (112, 20, 38, 245),
                        outline=C_CYAN if blend < 0.5 else C_RED, width=2)
    d.text((tx0 + 62, ty0 + 17), "OPTICAL VNA", font=fnt("mbold", 23), fill=C_WHITE if blend < 0.5 else C_MUTED)
    d.text(((tx0 + tx1) // 2 + 30, ty0 + 17), "28 GHz RF LOSS", font=fnt("mbold", 23), fill=C_WHITE if blend >= 0.5 else C_MUTED)

    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 286), r=22, fill=C_BG_CARD,
          outline=(*C_RED, 225) if blend > 0.5 else C_BORDER, width=3 if blend > 0.5 else 2)
    d.text((74, cy0 + 20), "REV A · 1 oz STD FOIL · Df 0.016 · 8 in", font=fnt("mbold", 21), fill=C_GOLD)
    st_lbl = "FAIL · -35.02 dB" if blend > 0.5 else "SMOOTH CAD: OK"
    pill(d, W - 185, cy0 + 34, st_lbl, fnt("mbold", 19),
         fg=C_RED if blend > 0.5 else C_GREEN,
         bg=(56, 12, 22, 240) if blend > 0.5 else (8, 42, 30, 240),
         border=C_RED if blend > 0.5 else C_GREEN, px=14, py=6, radius=10)

    tiles = [
        ("SKIN DEPTH d_s", "0.412 um", "@ 28 GHz, 42C", C_CYAN),
        ("HURAY K_SR", "4.34 x", "Rq = 2.2 um", C_RED),
        ("8-INCH S21", "-35.02 dB", "LIMIT: -12 dB", C_RED),
    ]
    tw = 304
    for i, (k, val, sub, col) in enumerate(tiles):
        bx = 72 + i * (tw + 14)
        by = cy0 + 76
        rrect(d, (bx, by, bx + tw, by + 178), r=16, fill=(12, 18, 32, 238), outline=(*col, 180), width=2)
        d.text((bx + 18, by + 16), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, by + 56), val, font=fnt("mbold", 38), fill=col)
        d.text((bx + 18, by + 124), sub, font=fnt("mbold", 19), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 2 — ACT 2A: 5000x IPC-TM-650 SKIN DEPTH (0.412 um) vs 2.2 um STD TEETH
# =============================================================================
def render_s2_xsec_skin(plate_std, t, dur, caption=""):
    frame = ken_burns(plate_std, t / dur, 1.00, 1.06, 0, 0, 0, 20)
    frame = add_cinematic_scrim(frame, top_h=260, bot_h=540, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Animated 28 GHz skin-effect current wave weaving across jagged bottom teeth (y ~ 1125..1240)
    pts = []
    for x in range(46, W - 46, 14):
        tooth = 42.0 * math.sin(x * 0.045) + 18.0 * math.sin(x * 0.13 + 0.7)
        ripple = 6.0 * math.sin(x * 0.08 - t * 9.0)
        pts.append((x, int(1165 + tooth + ripple)))
    d.line(pts, fill=(56, 218, 255, 110), width=14, joint="curve")
    d.line(pts, fill=(140, 242, 255, 245), width=4, joint="curve")

    # Caliper comparing 35 um (1 oz bulk) vs 0.412 um skin depth & 2.2 um teeth
    d.line((115, 620, 115, 1095), fill=C_AMBER, width=4)
    d.line((100, 620, 130, 620), fill=C_AMBER, width=4)
    d.line((100, 1095, 130, 1095), fill=C_AMBER, width=4)
    pill(d, 315, 760, "1 oz = 35 um (98.8% IDLE!)", fnt("mbold", 20),
         fg=C_GOLD, bg=(34, 24, 12, 238), border=C_AMBER, px=14, py=7)

    pill(d, 540, 1295, "SKIN DEPTH 0.412 um TRAPPED IN 2.2 um TEETH!", fnt("mbold", 21),
         fg=C_WHITE, bg=(74, 12, 24, 244), border=C_RED, px=18, py=8)

    draw_top_header(d, "5000x IPC-TM-650 METALLOGRAPHY · STD ED FOIL",
                    "0.412 um Skin Depth vs 2.2 um Teeth", "HURAY 4.34x", C_RED)

    sweep = ease_out_cubic(min(1.0, t / 8.0))
    draw_vna_loss_scope(d, (46, 1392, W - 46, 1744), t, stage="fail", sweep_prog=sweep)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 3 — ACT 2B: 10,000x FE-SEM 3D HURAY COPPER SNOWBALLS
# =============================================================================
def render_s3_sem_nodules(plate_sem, t, dur, caption=""):
    frame = ken_burns(plate_sem, t / dur, 1.00, 1.08, 0, -18, 0, 15)
    frame = add_cinematic_scrim(frame, top_h=275, bot_h=485, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Animated reticle rings locking onto prominent pyramidal Huray snowball clusters
    pulse = int(4 * math.sin(t * 7.5))
    clusters = [(445, 725, 110), (745, 620, 95), (475, 1085, 120), (260, 880, 92)]
    for i, (cx, cy, r) in enumerate(clusters):
        a = ease_out_cubic((t - 0.5 - i * 0.45) / 0.55)
        if a > 0:
            rr = r + pulse
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(*C_RED, int(235 * a)), width=4)
            d.ellipse((cx - rr + 10, cy - rr + 10, cx + rr - 10, cy + rr - 10), outline=(*C_GOLD, int(145 * a)), width=2)

    pill(d, 540, 445, "CLUSTERED HURAY SNOWBALLS (a = 0.95 um)", fnt("mbold", 21),
         fg=C_WHITE, bg=(74, 12, 24, 244), border=C_GOLD, px=16, py=8)

    draw_top_header(d, "10,000x FE-SEM · MATTE STD COPPER FOIL",
                    "Huray Snowball Surface Roughness", "SR = 3.4", C_RED)

    cy0 = 1478
    rrect(d, (46, cy0, W - 46, cy0 + 262), r=22, fill=C_BG_CARD, outline=(*C_RED, 220), width=2)
    d.text((74, cy0 + 18), "HURAY (2010): K_SR = 1 + 1.5*SR / (1 + d/a + d^2/2a^2)", font=fnt("mbold", 20), fill=C_GOLD)
    cols = [
        ("SMOOTH COND", "0.63 dB/in", "IDEAL FLAT CU", C_CYAN),
        ("HURAY K_SR", "4.34 x", "a=0.95, SR=3.4", C_RED),
        ("ROUGH COND", "2.74 dB/in", "+92.9% TOTAL!", C_RED),
    ]
    for i, (k, v, sub, col) in enumerate(cols):
        bx = 72 + i * 315
        rrect(d, (bx, cy0 + 66, bx + 300, cy0 + 236), r=16, fill=(10, 18, 32, 240), outline=(*col, 185), width=2)
        d.text((bx + 16, cy0 + 80), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 16, cy0 + 120), v, font=fnt("mbold", 36), fill=col)
        d.text((bx + 16, cy0 + 180), sub, font=fnt("mbold", 18), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 4 — ACT 3: 3 DEADLY 28 GHz COPPER ROUGHNESS TRAPS TURRET
# =============================================================================
def render_s4_traps(plates, t, dur, caption=""):
    """
    plates = (sem_nodules, xsec_std)
    Synced to vo_03_traps.wav pauses:
      - Trap 1 (0.0  .. 30.8s): Hammerstad-Bekkedahl saturates at 2x ceiling (1.98x vs Huray 4.34x -> 11.9 dB error!)
      - Trap 2 (30.8 .. 52.4s): Low-Df 0.004 resin with STD foil (+203% roughness penalty -> -25.19 dB FAIL!)
      - Trap 3 (52.4 .. dur):   Doubling 1 oz -> 2 oz copper (98.8% idle bulk -> -32.53 dB FAIL!)
    """
    if t < 30.8:
        idx = 0
        lt = t / 30.8
        base = ken_burns(plates[0], lt, 1.00, 1.08, 0, 15, 0, -15)
        trap_title = "TRAP 1: HAMMERSTAD ABOVE 15 GHz"
        trap_sub   = "ARCTAN SATURATES AT 2x — BLIND BY 11.9 dB @ 28 GHz!"
    elif t < 52.4:
        idx = 1
        lt = (t - 30.8) / 21.6
        base = ken_burns(plates[1], lt, 1.04, 1.12, 0, 0, 45, 70)
        trap_title = "TRAP 2: LOW-Df 0.004 + STD FOIL"
        trap_sub   = "EXOTIC RESIN WASTED: STD CU STILL BURNS 2.74 dB/in!"
    else:
        idx = 2
        lt = (t - 52.4) / max(1.0, dur - 52.4)
        base = ken_burns(plates[1], lt, 1.06, 1.14, 0, 0, -65, -45)
        trap_title = "TRAP 3: 1 oz -> 2 oz COPPER WEIGHT"
        trap_sub   = "d_s = 0.412 um: 98.8% OF 2 oz BULK CARRIES ZERO RF!"

    frame = add_cinematic_scrim(base, top_h=285, bot_h=550, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pulse = 0.5 + 0.5 * math.sin(t * 9.0)
    if idx == 0:
        pill(d, 540, 635, "HAMMERSTAD CEILING: 1.98x vs REAL 4.34x!", fnt("mbold", 21),
             fg=C_GOLD, bg=(74, 12, 24, 244), border=C_RED, px=18, py=9)
    elif idx == 1:
        d.rounded_rectangle((65, 990, W - 65, 1245), radius=18,
                            fill=(255, 62, 82, int(28 + 24 * pulse)), outline=C_RED, width=5)
        pill(d, 540, 945, "+202.6% ROUGHNESS PENALTY ON LOW-Df RESIN!", fnt("mbold", 20),
             fg=C_WHITE, bg=(74, 12, 24, 246), border=C_GOLD, px=16, py=8)
    else:
        d.rounded_rectangle((65, 690, W - 65, 1085), radius=18,
                            fill=(248, 164, 42, int(24 + 20 * pulse)), outline=C_AMBER, width=4)
        pill(d, 540, 885, "70 um (2 oz) BULK = ELECTRICALLY DEAD!", fnt("mbold", 22),
             fg=C_GOLD, bg=(42, 22, 10, 244), border=C_AMBER, px=18, py=9)

    draw_top_header(d, "HIGH-SPEED SI AUTOPSY · 3 ROUGHNESS TRAPS",
                    "Why 28 GHz Channels Miss by 12 dB", f"TRAP {idx + 1} / 3", C_RED)

    for i, lbl in enumerate(["1. HB 2x CAP", "2. Df + STD", "3. 2 oz MYTH"]):
        bx = 48 + i * 334
        act = (i == idx)
        rrect(d, (bx, 206, bx + 318, 254), r=12,
              fill=(72, 16, 28, 242) if act else (14, 22, 36, 214),
              outline=C_RED if act else (58, 78, 110, 160), width=3 if act else 1)
        d.text((bx + 36, 218), lbl, font=fnt("mbold", 21), fill=C_WHITE if act else C_MUTED)

    if idx == 0:
        draw_vna_loss_scope(d, (46, 1392, W - 46, 1744), t, show_hb_trap=True)
    else:
        cy0 = 1442
        rrect(d, (46, cy0, W - 46, cy0 + 296), r=22, fill=C_BG_CARD, outline=(*C_RED, 225), width=3)
        d.text((74, cy0 + 20), trap_title, font=fnt("bold", 33), fill=C_WHITE)
        d.text((74, cy0 + 66), trap_sub, font=fnt("mbold", 20), fill=C_GOLD)
        metrics = (
            [("DIEL LOSS (Df)", "0.41 dB/in", C_GREEN), ("COND LOSS (STD)", "2.74 dB/in", C_RED), ("8-INCH S21", "-25.19 dB", C_RED)]
            if idx == 1 else
            [("SKIN DEPTH d_s", "0.412 um", C_CYAN), ("1 oz S21", "-35.02 dB", C_RED), ("2 oz S21", "-32.53 dB", C_RED)]
        )
        for i, (k, v, col) in enumerate(metrics):
            bx = 74 + i * 314
            rrect(d, (bx, cy0 + 112, bx + 298, cy0 + 266), r=16, fill=(12, 18, 32, 240), outline=(*col, 185), width=2)
            d.text((bx + 18, cy0 + 128), k, font=fnt("mbold", 19), fill=C_MUTED)
            d.text((bx + 18, cy0 + 174), v, font=fnt("mbold", 35), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 5 — ACT 4A: LIVE 3-STEP ECO WORKSTATION (1:1 CASE-14 SYNC)
# =============================================================================
ECO_STAGES = [
    {
        "t0": 0.0, "label": "REV A", "status": "CRITICAL", "col": C_RED,
        "desc": "STD ED (Rq 2.2 um) · FR-4 Df 0.016 · 8 in @ 28 GHz",
        "ksr": 4.34, "alpha": 4.38, "s21": -35.02,
        "warn": "FAIL: -35.02 dB EXCEEDS 12 dB BUDGET BY 23 dB!",
        "stage": "fail", "blend": 0.0,
    },
    {
        "t0": 23.5, "label": "ECO #1", "status": "CRITICAL", "col": C_AMBER,
        "desc": "RTF FOIL (Rq 1.1 um) · FR-4 Df 0.016 · 8 in @ 28 GHz",
        "ksr": 2.63, "alpha": 3.30, "s21": -26.37,
        "warn": "+8.65 dB RECOVERED — STILL 14.4 dB OVER BUDGET!",
        "stage": "eco1", "blend": 0.35,
    },
    {
        "t0": 45.0, "label": "ECO #2", "status": "Df LIMIT", "col": C_CYAN,
        "desc": "HVLP4 (Rq 0.28 um) · FR-4 Df 0.016 · 8 in @ 28 GHz",
        "ksr": 1.39, "alpha": 2.52, "s21": -20.12,
        "warn": "K_SR DROPS 3.1x! NOW FR-4 Df = 65% OF TOTAL LOSS!",
        "stage": "eco2", "blend": 0.85,
    },
    {
        "t0": 74.0, "label": "REV B", "status": "PASS <=12dB", "col": C_GREEN,
        "desc": "HVLP4 (Rq 0.28 um) · LOW-Df 0.004 · 8 in @ 28 GHz",
        "ksr": 1.39, "alpha": 1.29, "s21": -10.30,
        "warn": "+24.72 dB RECOVERED! 3.4x LOWER LOSS -> CHANNEL PASS!",
        "stage": "pass", "blend": 1.0,
    },
]


def render_s5_eco_workstation(plate_std, plate_hvlp, t, dur, caption=""):
    cur_idx = 0
    for i, st in enumerate(ECO_STAGES):
        if t >= st["t0"]:
            cur_idx = i
    st = ECO_STAGES[cur_idx]
    prev = ECO_STAGES[max(0, cur_idx - 1)]
    tr = ease_in_out((t - st["t0"]) / 1.2) if cur_idx > 0 else 1.0

    b_val = lerp(prev["blend"], st["blend"], tr)
    im_a = ken_burns(plate_std, t / dur, 1.00, 1.03, 0, 0, 10, 22)
    if b_val <= 0.001:
        frame = im_a
    elif b_val >= 0.999:
        frame = ken_burns(plate_hvlp, t / dur, 1.00, 1.03, 0, 0, 10, 22)
    else:
        im_b = ken_burns(plate_hvlp, t / dur, 1.00, 1.03, 0, 0, 10, 22)
        frame = Image.blend(im_a, im_b, b_val)

    frame = add_cinematic_scrim(frame, top_h=300, bot_h=650, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if cur_idx == 2:
        pill(d, 540, 1185, "HVLP4 SMOOTH CU (K_SR = 1.39x)", fnt("mbold", 21),
             fg=C_CYAN, bg=(8, 30, 48, 242), border=C_CYAN, px=16, py=8)
    elif cur_idx == 3:
        pill(d, 540, 1155, "MIRROR-FLAT HVLP4 (Rq 0.28 um) + Df 0.004", fnt("mbold", 21),
             fg=C_GREEN, bg=(8, 42, 30, 246), border=C_GREEN, px=18, py=8)

    draw_top_header(d, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO",
                    "3-Step 28 GHz Loss Recovery", f"{st['label']} · {st['status']}", st["col"])

    for i, s_item in enumerate(ECO_STAGES):
        bx = 46 + i * 251
        is_cur = (i == cur_idx)
        is_done = (i < cur_idx)
        bg = (*s_item["col"], 55) if is_cur else ((16, 42, 32, 224) if is_done else (12, 18, 32, 220))
        bdr = s_item["col"] if is_cur else (C_GREEN if is_done else (58, 78, 110, 160))
        rrect(d, (bx, 206, bx + 236, 260), r=14, fill=bg, outline=bdr, width=3 if is_cur else 2)
        d.text((bx + 22, 219), s_item["label"], font=fnt("mbold", 23), fill=C_WHITE if (is_cur or is_done) else C_MUTED)
        dot_c = s_item["col"] if is_cur else (C_GREEN if is_done else (90, 110, 140))
        d.ellipse((bx + 196, 223, bx + 216, 243), fill=dot_c)

    cur_k   = lerp(prev["ksr"],   st["ksr"],   tr)
    cur_a   = lerp(prev["alpha"], st["alpha"], tr)
    cur_s21 = lerp(prev["s21"],   st["s21"],   tr)

    cy0 = 1286
    rrect(d, (46, cy0, W - 46, cy0 + 462), r=24, fill=C_BG_CARD, outline=(*st["col"], 225), width=3)
    d.text((74, cy0 + 18), st["desc"], font=fnt("mbold", 21), fill=C_WHITE)

    kpis = [
        ("HURAY K_SR", f"{cur_k:.2f} x",
         "3.1x LOWER!" if cur_idx >= 2 else ("RTF FOIL" if cur_idx == 1 else "STD TEETH"),
         C_GREEN if cur_idx >= 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("TOTAL LOSS", f"{cur_a:.2f} dB/in",
         "3.4x LOWER!" if cur_idx == 3 else ("Df = 65%" if cur_idx == 2 else "HIGH LOSS"),
         C_GREEN if cur_idx == 3 else (C_CYAN if cur_idx == 2 else (C_AMBER if cur_idx == 1 else C_RED))),
        ("8-INCH S21", f"{cur_s21:.2f} dB",
         "<= 12 dB OK!" if cur_idx == 3 else "OVER 12 dB",
         C_GREEN if cur_idx == 3 else (C_CYAN if cur_idx == 2 else (C_AMBER if cur_idx == 1 else C_RED))),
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
          fill=(10, 44, 32, 244) if cur_idx == 3 else ((12, 34, 52, 242) if cur_idx == 2 else ((58, 36, 10, 242) if cur_idx == 1 else (62, 12, 22, 244))),
          outline=st["col"], width=2)
    d.text((92, wy0 + 12), st["warn"], font=fnt("mbold", 20), fill=st["col"])

    draw_vna_loss_scope(d, (72, cy0 + 272, W - 72, cy0 + 444), t, stage=st["stage"], sweep_prog=1.0)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 6 — ACT 4B: 5000x PIXEL-LOCKED SPLIT-CALIPER PROOF (STD vs HVLP4)
# =============================================================================
def render_s6_split_caliper(plate_std, plate_hvlp, t, dur, caption=""):
    if t < 2.2:
        sx = lerp(0.24, 0.76, ease_in_out(t / 2.2))
    elif t < 10.0:
        sx = 0.50 + 0.28 * math.cos((t - 2.2) * 0.85)
    else:
        sx = lerp(0.50 + 0.28 * math.cos(7.8 * 0.85), 0.50, ease_in_out((t - 10.0) / 2.5))
    split_x = int(W * sx)

    im_l = ken_burns(plate_std,  t / dur, 1.00, 1.03, 0, 0, 0, 0)
    im_r = ken_burns(plate_hvlp, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    comp = im_r.copy()
    comp.paste(im_l.crop((0, 0, split_x, H)), (0, 0))
    frame = add_cinematic_scrim(comp, top_h=275, bot_h=545, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    d.line((split_x, 210, split_x, 1380), fill=(*C_GOLD, 95), width=12)
    d.line((split_x, 210, split_x, 1380), fill=C_WHITE, width=4)
    hy = 1095
    d.ellipse((split_x - 32, hy - 32, split_x + 32, hy + 32), fill=(12, 18, 32, 245), outline=C_GOLD, width=4)
    d.text((split_x - 19, hy - 14), "<->", font=fnt("mbold", 22), fill=C_GOLD)

    pill(d, 232, 246, "REV A: STD 2.2 um · FAIL", fnt("mbold", 20),
         fg=C_RED, bg=(64, 12, 22, 244), border=C_RED, px=16, py=8)
    pill(d, W - 252, 246, "REV B: HVLP4 0.28 um · PASS", fnt("mbold", 20),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "5000x METALLOGRAPHIC PROOF · SIDE BY SIDE",
                    "STD Snowballs vs Mirror-Flat HVLP4", "+24.7 dB GAIN", C_GREEN)

    draw_vna_loss_scope(d, (46, 1392, W - 46, 1744), t, show_compare=True)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 7 — ACT 5: 7 HIGH-SPEED COPPER ROUGHNESS RULES + CASE-14 CTA
# =============================================================================
RULES_LIST = [
    ("01", "Use the Huray Snowball model >10 GHz (never Hammerstad >15 GHz)"),
    ("02", "Specify HVLP2 / HVLP3 / HVLP4 foil (Rq <= 0.30 um) for 28G / 112G"),
    ("03", "Pair smooth HVLP foil with low-Df <= 0.004 resin together"),
    ("04", "Never jump 1 oz -> 2 oz for RF loss (d_s = 0.41 um @ 28 GHz)"),
    ("05", "Check drum-side & matte-side roughness on stripline layers"),
    ("06", "Call out smooth oxide-alternative inner-layer prep on fab notes"),
    ("07", "Decompose Huray conductor & Df loss in Toolkit 3D v10 -> CASE-14"),
]

# Synced to vo_05_rule.wav natural breath pauses (6.1, 15.2, 26.2, 35.2, 44.2, 52.0, 61.0 s + 0.6s lead)
RULE_CUES = [6.5, 15.6, 26.6, 35.6, 44.6, 52.4, 61.4]


def render_s7_rules(plate_hero, t, dur, caption=""):
    frame = ken_burns(plate_hero, t / dur, 1.00, 1.06, 0, 0, 0, -15)
    frame = frame.point(lambda v: int(v * 0.40))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    draw_top_header(d, "HIGH-SPEED SI CHECKLIST · HURAY / 28-56 GHz",
                    "7 Copper Roughness Rules", "SAVE THIS", C_GOLD)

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
            if len((l1 + " " + w).strip()) <= 36 and not l2:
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
    d.text((80, by + 126), "CASE-14 · 28 GHz Copper Roughness & HVLP4", font=fnt("mbold", 25), fill=C_GOLD)
    pill(d, 265, by + 206, "S21: -35 -> -10.3 dB", fnt("mbold", 22),
         fg=C_GREEN, bg=(8, 42, 30, 244), border=C_GREEN, px=18, py=9)
    pill(d, 745, by + 206, "K_SR: 4.34x -> 1.39x", fnt("mbold", 22),
         fg=C_CYAN, bg=(8, 32, 52, 244), border=C_CYAN, px=18, py=9)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)
