"""
Cinema-Interactive v6.0 Real-Lab VFX, SI Oscilloscopes & HUD Engine
Reel #16 v2 — High-Speed Signal Via Return Vias & Backdrilling (CASE-16)
100% synced to src/engine/calculators/ext_via_stitching.js
(93 mil 12L backplane, 8/16/38 mil hole/pad/AP, 14 GHz Nyquist, Er=4.2).
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920

# Palette (Cinema-Interactive v6.0 Broadcast Dark-Glass)
C_BG_GLASS   = (8, 13, 24, 224)
C_BG_CARD    = (10, 16, 30, 232)
C_BG_PILL    = (12, 20, 36, 236)
C_BORDER     = (56, 86, 132, 185)
C_WHITE      = (244, 248, 255)
C_MUTED      = (166, 184, 212)
C_CYAN       = (56, 218, 255)
C_GOLD       = (250, 204, 68)
C_AMBER      = (248, 164, 42)
C_RED        = (255, 76, 98)
C_GREEN      = (34, 236, 152)
C_MAGENTA    = (224, 86, 255)

_FONT_CACHE = {}

def fnt(name, size):
    key = (name, size)
    if key not in _FONT_CACHE:
        paths = {
            "bold":    "/tmp/ttf/Inter-Bold.ttf",
            "semi":    "/tmp/ttf/Inter-SemiBold.ttf",
            "reg":     "/tmp/ttf/Inter-Regular.ttf",
            "mbold":   "/tmp/ttf/JetBrainsMono-Bold.ttf",
            "mreg":    "/tmp/ttf/JetBrainsMono-Regular.ttf",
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


def ken_burns(img, t_norm, z0=1.0, z1=1.05, dx0=0.0, dx1=0.0, dy0=0.0, dy1=0.0):
    """Smooth sub-pixel zoom/pan without losing 1080x1920 crispness."""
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


_SCRIM_CACHE = {}

def add_cinematic_scrim(base_rgb, top_h=270, bot_h=520, top_a=0.72, bot_a=0.86):
    """Pre-cached RGBA gradient scrim pasted directly onto RGB frame (~4 ms vs ~65 ms numpy copy)."""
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
    """Fast in-place alpha paste (10x faster than Image.alpha_composite + RGBA/RGB conversions)."""
    frame_rgb.paste(ov_rgba, (0, 0), ov_rgba)
    return frame_rgb


def rrect(draw, box, r=18, fill=C_BG_CARD, outline=C_BORDER, width=2):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def pill(draw, cx, cy, text, font, fg=C_WHITE, bg=C_BG_PILL, border=C_CYAN, px=22, py=10, radius=16, width=2):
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
    """Consistent v6.0 top telemetry header inside safe top zone (y=68..230)."""
    # Kicker pill + right case badge
    f_k = fnt("mbold", 23)
    bb = draw.textbbox((0, 0), kicker, font=f_k)
    kw = bb[2] - bb[0]
    draw.rounded_rectangle((46, 68, 46 + kw + 34, 114), radius=12,
                           fill=(10, 20, 38, 232), outline=(*badge_color, 210), width=2)
    draw.text((63, 77), kicker, font=f_k, fill=badge_color)

    # Right CASE-16 badge
    f_b = fnt("mbold", 22)
    bb2 = draw.textbbox((0, 0), badge_text, font=f_b)
    bw = bb2[2] - bb2[0]
    draw.rounded_rectangle((W - 46 - bw - 32, 68, W - 46, 114), radius=12,
                           fill=(14, 22, 38, 232), outline=(*C_GOLD, 195), width=2)
    draw.text((W - 46 - bw - 16, 78), badge_text, font=f_b, fill=C_GOLD)

    # Main bold headline
    f_t = fnt("bold", 44)
    draw.text((48, 128), title, font=f_t, fill=C_WHITE)


def draw_caption_bar(draw, text, y=1818):
    """Bottom broadcast subtitle pill safely above Shorts/Reels nav area."""
    if not text:
        return
    f_c = fnt("semi", 30)
    # Wrap cleanly at ~44 chars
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
                           fill=(6, 10, 20, 228), outline=(72, 114, 174, 175), width=2)
    for i, ln in enumerate(lines):
        bb = draw.textbbox((0, 0), ln, font=f_c)
        tw = bb[2] - bb[0]
        draw.text(((W - tw) // 2, y0 + 13 + i * lh - bb[1] // 2), ln, font=f_c, fill=C_WHITE)


def s21_stub_db(freq_ghz, stub_mil, l_ret_nh):
    """Physically realistic S21 insertion loss (dB) with quarter-wave stub notch + L_ret reflection."""
    # Quarter-wave stub resonance frequency in Er=4.2 dielectric: f_q = 1440 / stub_mil (approx 26.18 GHz @ 55 mil)
    f_q = 1440.0 / max(1.0, stub_mil)
    # Base dielectric/copper loss
    loss_base = -0.025 * freq_ghz
    # Stub notch (Lorentzian-like quarter-wave open stub shunt admittance)
    if stub_mil >= 12.0:
        q_factor = 7.5
        detune = (freq_ghz / f_q) - (f_q / max(0.5, freq_ghz))
        notch = -23.5 / (1.0 + (q_factor * detune) ** 2)
    else:
        # 8 mil backdrilled stub resonates at 180 GHz -> negligible below 40 GHz
        notch = -0.18 * (freq_ghz / 40.0) ** 2
    # Return-path series inductance mismatch loss: -10 log10(1 + (w*L / (2*Z0))^2)
    wl = 2.0 * math.pi * (freq_ghz * 1e9) * (l_ret_nh * 1e-9)
    mismatch = -10.0 * math.log10(1.0 + (wl / 100.0) ** 2)
    return max(-30.0, loss_base + notch + mismatch)


def draw_s21_scope(draw, box, t_sec, mode="fail", sweep_prog=1.0, show_compare=False):
    """Draw a high-precision dark-glass Vector Network Analyzer S21 Insertion Loss plot."""
    x0, y0, x1, y1 = box
    rrect(draw, box, r=18, fill=(7, 12, 22, 236), outline=(58, 96, 148, 200), width=2)

    # Title row
    f_h = fnt("mbold", 21)
    f_s = fnt("mreg", 18)
    draw.text((x0 + 20, y0 + 14), "VNA S21 INSERTION LOSS (0 - 40 GHz)", font=f_h, fill=C_CYAN)
    if show_compare:
        tag, tc = "REV A vs REV B", C_GOLD
    elif mode == "pass":
        tag, tc = "CLEAN THRU 40 GHz", C_GREEN
    elif mode in ("eco1", "eco2"):
        tag, tc = "STUB NOTCH @ 26.2 GHz", C_AMBER
    else:
        tag, tc = "STUB NOTCH @ 26.2 GHz", C_RED
    bb = draw.textbbox((0, 0), tag, font=f_h)
    draw.text((x1 - 20 - (bb[2] - bb[0]), y0 + 14), tag, font=f_h, fill=tc)

    px0, py0, px1, py1 = x0 + 68, y0 + 52, x1 - 24, y1 - 38
    pw, ph = px1 - px0, py1 - py0

    # Grid lines (0, -10, -20, -30 dB) & (0, 14, 26.2, 40 GHz)
    for db in (0, -10, -20, -30):
        gy = int(py0 + (-db / 30.0) * ph)
        draw.line((px0, gy, px1, gy), fill=(36, 54, 84, 150), width=1)
        draw.text((x0 + 12, gy - 10), f"{db:3d}dB", font=f_s, fill=C_MUTED)

    for fg, lbl, col in [(14.0, "14G", C_CYAN), (26.2, "26.2G", C_RED), (40.0, "40G", C_MUTED)]:
        gx = int(px0 + (fg / 40.0) * pw)
        draw.line((gx, py0, gx, py1), fill=(*col, 130), width=2 if fg != 40.0 else 1)
        draw.text((gx - 22, py1 + 8), lbl, font=f_s, fill=col)

    draw.rectangle((px0, py0, px1, py1), outline=(72, 108, 158, 175), width=1)

    max_f = 40.0 * max(0.05, min(1.0, sweep_prog))
    steps = 110

    def plot_curve(stub_m, l_nh, col, w=4):
        pts = []
        for i in range(steps + 1):
            fg = (i / steps) * max_f
            db = s21_stub_db(fg, stub_m, l_nh)
            px = px0 + (fg / 40.0) * pw
            py = py0 + (-db / 30.0) * ph
            pts.append((px, py))
        if len(pts) > 1:
            draw.line(pts, fill=col, width=w, joint="curve")
        return pts

    if show_compare:
        plot_curve(55.0, 1.76, (255, 76, 98, 225), w=4)
        plot_curve(8.0, 0.18, (34, 236, 152, 245), w=5)
        # Annotate notch
        nx = int(px0 + (26.2 / 40.0) * pw)
        ny = int(py0 + (24.0 / 30.0) * ph)
        draw.ellipse((nx - 7, ny - 7, nx + 7, ny + 7), fill=C_RED, outline=C_WHITE, width=2)
        draw.text((nx - 140, ny - 30), "-24 dB NOTCH", font=fnt("mbold", 19), fill=C_RED)
        draw.text((nx - 95, py0 + 16), "-0.4 dB PASS", font=fnt("mbold", 19), fill=C_GREEN)
    elif mode == "fail":
        plot_curve(55.0, 1.76, (255, 76, 98, 245), w=5)
        if max_f >= 26.2:
            nx = int(px0 + (26.2 / 40.0) * pw)
            ny = int(py0 + (24.2 / 30.0) * ph)
            pulse = 7 + int(3 * math.sin(t_sec * 8.0))
            draw.ellipse((nx - pulse, ny - pulse, nx + pulse, ny + pulse), outline=C_GOLD, width=3)
            draw.ellipse((nx - 5, ny - 5, nx + 5, ny + 5), fill=C_RED)
            draw.text((nx - 150, ny - 32), "-24 dB 1/4-WAVE", font=fnt("mbold", 19), fill=C_GOLD)
    elif mode == "eco1":
        plot_curve(55.0, 1.76, (255, 76, 98, 110), w=2)
        plot_curve(55.0, 0.30, (248, 164, 42, 245), w=5)
    elif mode == "eco2":
        plot_curve(55.0, 1.76, (255, 76, 98, 95), w=2)
        plot_curve(55.0, 0.18, (250, 204, 68, 245), w=5)
    else:
        plot_curve(55.0, 1.76, (255, 76, 98, 110), w=2)
        plot_curve(8.0, 0.18, (34, 236, 152, 250), w=5)


# =============================================================================
# SHOT 1 — ACT 1 HOOK: PCB VIEW <-> 14 GHz NEAR-FIELD CAVITY SCAN
# =============================================================================
def render_s1_hook(plate_pcb, plate_glow, t, dur, caption=""):
    """t < 9.6s: clean macro PCB; t >= 9.6s: smooth RF scanner sweep to blazing near-field glow."""
    switch_t = 9.4
    blend = ease_in_out((t - switch_t) / 1.1)
    # Lock identical Ken Burns zoom on both plates so pixel lock stays razor-solid!
    kb_a = ken_burns(plate_pcb, t / dur, 1.00, 1.06, 0, -10, 0, -15)
    if blend <= 0.001:
        frame = kb_a
    elif blend >= 0.999:
        frame = ken_burns(plate_glow, t / dur, 1.00, 1.06, 0, -10, 0, -15)
    else:
        kb_b = ken_burns(plate_glow, t / dur, 1.00, 1.06, 0, -10, 0, -15)
        frame = Image.blend(kb_a, kb_b, blend)

    frame = add_cinematic_scrim(frame, top_h=280, bot_h=560, top_a=0.76, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Expanding parallel-plate cavity mode concentric wavefront rings around via center (536, 960)
    if blend > 0.1:
        cx, cy = 536, 960
        for k in range(5):
            phase = ((t * 0.72) + k * 0.20) % 1.0
            rx = int(52 + phase * 420)
            ry = int(rx * 0.88)
            alpha = int(195 * (1.0 - phase) * blend)
            col = C_GOLD if phase < 0.28 else (C_RED if phase < 0.65 else C_MAGENTA)
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(*col, alpha), width=4 if phase < 0.4 else 3)

        # Callout tag pointing to radiating lone via
        if t >= 11.2:
            a_tag = ease_out_cubic((t - 11.2) / 0.5)
            d.line((580, 920, 745, 740), fill=(*C_GOLD, int(235 * a_tag)), width=3)
            d.ellipse((573, 913, 587, 927), fill=(*C_GOLD, int(255 * a_tag)))
            pill(d, 805, 712, "0 GND RETURN VIAS", fnt("mbold", 21),
                 fg=C_WHITE, bg=(68, 12, 24, int(238 * a_tag)), border=(*C_RED, int(240 * a_tag)), px=16, py=8)

    # Interactive View Toggle Pill (top-center below headline)
    draw_top_header(d, "REAL-LAB FORENSICS · 14 GHz SERDES",
                    "Lone Signal Via = Dipole Antenna", "CASE-16 · EXT", C_RED if blend > 0.5 else C_CYAN)

    # Mode switcher UI pill
    tx0, ty0, tx1, ty1 = 230, 206, 850, 266
    rrect(d, (tx0, ty0, tx1, ty1), r=30, fill=(10, 16, 28, 232), outline=(74, 108, 158, 190), width=2)
    # Sliding highlight thumb
    thumb_x0 = int(lerp(tx0 + 6, (tx0 + tx1) // 2 + 4, blend))
    thumb_x1 = thumb_x0 + 298
    thumb_col = (18, 66, 98, 245) if blend < 0.5 else (112, 20, 38, 245)
    thumb_bdr = C_CYAN if blend < 0.5 else C_RED
    d.rounded_rectangle((thumb_x0, ty0 + 6, thumb_x1, ty1 - 6), radius=24, fill=thumb_col, outline=thumb_bdr, width=2)
    d.text((tx0 + 68, ty0 + 17), "OPTICAL PCB", font=fnt("mbold", 23), fill=C_WHITE if blend < 0.5 else C_MUTED)
    d.text(((tx0 + tx1) // 2 + 24, ty0 + 17), "14 GHz H-FIELD", font=fnt("mbold", 23), fill=C_WHITE if blend >= 0.5 else C_MUTED)

    # Bottom Telemetry Card (Reveals live Rev A critical metrics)
    cy0 = 1442
    rrect(d, (46, cy0, W - 46, cy0 + 286), r=22, fill=C_BG_CARD,
          outline=(*C_RED, 220) if blend > 0.5 else C_BORDER, width=3 if blend > 0.5 else 2)
    d.text((74, cy0 + 20), "REV A BASELINE · 93 MIL 12L BACKPLANE · 8 MIL VIA",
           font=fnt("mbold", 22), fill=C_GOLD)
    st_lbl = "CRITICAL · CAVITY MODE" if blend > 0.5 else "SCANNING VIA..."
    pill(d, W - 210, cy0 + 34, st_lbl, fnt("mbold", 20),
         fg=C_RED if blend > 0.5 else C_CYAN,
         bg=(56, 12, 22, 236) if blend > 0.5 else (12, 34, 54, 236),
         border=C_RED if blend > 0.5 else C_CYAN, px=16, py=6, radius=10)

    # 3 metric tiles
    tiles = [
        ("RETURN L_ret", "1.76 nH", "NO LOCAL GND", C_RED),
        ("IMPEDANCE dZ", "+77.6 OHM", "INDUCTIVE WALL", C_RED),
        ("55 MIL STUB", "26.2 GHz", "1/4-WAVE NOTCH", C_AMBER),
    ]
    tw = 304
    for i, (k, val, sub, col) in enumerate(tiles):
        bx = 72 + i * (tw + 14)
        by = cy0 + 76
        rrect(d, (bx, by, bx + tw, by + 178), r=16, fill=(12, 18, 32, 235), outline=(*col, 170), width=2)
        d.text((bx + 18, by + 16), k, font=fnt("mbold", 20), fill=C_MUTED)
        d.text((bx + 18, by + 56), val, font=fnt("mbold", 40), fill=col)
        d.text((bx + 18, by + 124), sub, font=fnt("mbold", 19), fill=C_WHITE)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 2 — ACT 2A: 200x IPC-TM-650 CROSS-SECTION DUAL 14 GHz KILLERS
# =============================================================================
def render_s2_xsec_physics(plate_xsec, t, dur, caption=""):
    """
    200x 12-Layer PTH Cross-Section (y_L1=185, y_L4=610, stub y=635..1735):
      - Phase A (0..28s): Signal current L1->L4 (cyan) + Return current detour across L2/L5 planes (red)
      - Phase B (28..dur): 55 mil Hanging Stub Quarter-Wave Standing Wave Resonance (gold/red) + VNA S21 Scope!
    """
    frame = ken_burns(plate_xsec, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    frame = add_cinematic_scrim(frame, top_h=250, bot_h=540, top_a=0.78, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Microscopic coordinates (scaled ~1.015 subtly — keep well centered on exact copper features)
    vx = 538
    y_l1 = 195
    y_l4 = 612
    y_stub_top = 640
    y_stub_bot = 1690

    # --- 1) Active Signal Path (Layer 1 -> Barrel -> Layer 4 left stripline) ---
    sig_pts = [(120, y_l1), (vx, y_l1), (vx, y_l4), (80, y_l4)]
    d.line(sig_pts, fill=(*C_CYAN, 175), width=8, joint="curve")
    # Animated glowing signal photons flowing along L1 -> barrel -> L4
    for k in range(5):
        p = ((t * 0.55) + k * 0.20) % 1.0
        if p < 0.35:
            u = p / 0.35
            px, py = lerp(120, vx, u), y_l1
        elif p < 0.70:
            u = (p - 0.35) / 0.35
            px, py = vx, lerp(y_l1, y_l4, u)
        else:
            u = (p - 0.70) / 0.30
            px, py = lerp(vx, 80, u), y_l4
        d.ellipse((px - 14, py - 14, px + 14, py + 14), fill=(*C_CYAN, 110))
        d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=C_WHITE)

    pill(d, 220, y_l4 - 46, "L4 SIGNAL EXIT (ACTIVE)", fnt("mbold", 19),
         fg=C_CYAN, bg=(8, 28, 48, 232), border=C_CYAN, px=14, py=6, radius=10)

    # --- 2) Killer #1: Spreading Return Current Detour (highlighted strongly t=5..32s, visible always) ---
    ret_alpha = int(235 if t < 31.0 else 135)
    # Dashed red arrows spreading left & right along GND planes L2 (y=340) and L5 (y=750)
    for gy, side in [(342, -1), (342, 1), (754, -1), (754, 1)]:
        x_start = vx + side * 105
        x_end = vx + side * 435
        d.line((x_start, gy, x_end, gy), fill=(*C_RED, ret_alpha), width=5)
        # Moving current pulse outward
        prog = (t * 0.85) % 1.0
        mx = int(lerp(x_start, x_end, prog))
        d.ellipse((mx - 10, gy - 10, mx + 10, gy + 10), fill=(*C_RED, min(255, ret_alpha + 20)))
        d.ellipse((mx - 4, gy - 4, mx + 4, gy + 4), fill=C_WHITE)

    if t >= 6.0:
        a1 = ease_out_cubic((t - 6.0) / 0.6)
        pill(d, 822, 302, "KILLER #1: RETURN DETOUR", fnt("mbold", 19),
             fg=C_WHITE, bg=(72, 12, 24, int(238 * a1)), border=(*C_RED, int(245 * a1)), px=14, py=7, radius=10)
        pill(d, 822, 352, "L_ret = 1.76 nH · +77.6 OHM", fnt("mbold", 19),
             fg=C_GOLD, bg=(20, 14, 24, int(234 * a1)), border=(*C_AMBER, int(220 * a1)), px=14, py=6, radius=10)

    # --- 3) Killer #2: 55 mil Hanging Stub Quarter-Wave Standing Wave (ignites at t >= 27.5s!) ---
    if t >= 27.0:
        a2 = ease_out_cubic((t - 27.0) / 0.8)
        # Glow along the hanging copper barrel stub (y=640..1360 visible above HUD)
        y_vis_bot = 1345
        # Quarter-wave standing wave envelope oscillating inside stub
        osc = math.sin(t * 11.5)
        pts_wave = []
        for yy in range(y_stub_top, y_vis_bot, 6):
            frac = (yy - y_stub_top) / max(1.0, (y_vis_bot - y_stub_top))
            # Open-ended quarter-wave: voltage max at open end (bottom), node at tap (top)
            amp = 84.0 * math.sin(frac * math.pi * 0.5) * osc
            pts_wave.append((vx + amp, yy))
        if len(pts_wave) > 1:
            d.line(pts_wave, fill=(*C_GOLD, int(240 * a2)), width=7, joint="curve")
        # Translucent crimson danger shroud over unused stub barrel
        d.rounded_rectangle((vx - 88, y_stub_top, vx + 88, y_vis_bot), radius=14,
                            fill=(255, 56, 78, int(48 * a2)), outline=(*C_RED, int(235 * a2)), width=4)

        # Vertical caliper bracket along right of stub
        cx_cal = 696
        d.line((cx_cal, y_stub_top, cx_cal, y_vis_bot), fill=(*C_GOLD, int(245 * a2)), width=4)
        d.line((cx_cal - 16, y_stub_top, cx_cal + 16, y_stub_top), fill=(*C_GOLD, int(245 * a2)), width=4)
        d.line((cx_cal - 16, y_vis_bot, cx_cal + 16, y_vis_bot), fill=(*C_GOLD, int(245 * a2)), width=4)

        pill(d, 858, 935, "KILLER #2: 55 MIL STUB", fnt("mbold", 20),
             fg=C_WHITE, bg=(72, 12, 24, int(242 * a2)), border=(*C_RED, int(245 * a2)), px=14, py=8, radius=10)
        pill(d, 858, 990, "f_q = 26.2 GHz NOTCH", fnt("mbold", 20),
             fg=C_GOLD, bg=(16, 18, 30, int(238 * a2)), border=(*C_GOLD, int(235 * a2)), px=14, py=7, radius=10)

    # Top Header
    draw_top_header(d, "200x IPC-TM-650 METALLOGRAPHY · 93 MIL 12L",
                    "Two Simultaneous 14 GHz Killers", "REV A · FAIL", C_RED)

    # Bottom Live VNA S21 Scope (sweeps smoothly once Killer #2 starts, or holds baseline before)
    sweep = 0.35 + 0.65 * ease_out_cubic((t - 28.0) / 5.5) if t >= 28.0 else 0.35 * ease_out_cubic(t / 4.0)
    draw_s21_scope(d, (46, 1392, W - 46, 1744), t, mode="fail", sweep_prog=sweep)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 3 — ACT 2B: TOP-DOWN LAMBDA/20 vs LAMBDA/10 WAVELENGTH RADAR
# =============================================================================
def render_s3_top_lambda(plate_bare, t, dur, caption=""):
    frame = ken_burns(plate_bare, t / dur, 1.00, 1.04, 0, 0, 0, 0)
    frame = add_cinematic_scrim(frame, top_h=270, bot_h=480, top_a=0.78, bot_a=0.88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    cx, cy = 538, 964

    # Expanding cavity ripple escaping past LAMBDA/10
    for k in range(4):
        p = ((t * 0.65) + k * 0.25) % 1.0
        r = int(145 + p * 365)
        al = int(175 * (1.0 - p))
        col = C_GREEN if r < 268 else (C_AMBER if r < 430 else C_RED)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*col, al), width=3)

    # Strict LAMBDA/20 Coaxial Limit Ring (r=268 px -> 20.6 mil @ 14 GHz)
    r20 = 268
    a20 = ease_out_cubic(t / 1.0)
    d.ellipse((cx - r20, cy - r20, cx + r20, cy + r20), outline=(*C_GREEN, int(240 * a20)), width=5)
    # Rotating dashed radar tick on r20
    ang = t * 1.1
    px20 = int(cx + r20 * math.cos(ang))
    py20 = int(cy + r20 * math.sin(ang))
    d.ellipse((px20 - 8, py20 - 8, px20 + 8, py20 + 8), fill=C_GREEN, outline=C_WHITE, width=2)

    # Strict LAMBDA/10 Cavity Failure Ring (r=445 px -> 41.1 mil @ 14 GHz)
    r10 = 445
    a10 = ease_out_cubic((t - 1.2) / 1.0)
    if a10 > 0:
        d.ellipse((cx - r10, cy - r10, cx + r10, cy + r10), outline=(*C_RED, int(230 * a10)), width=5)

    # Labels pinned cleanly at top & bottom of rings
    pill(d, cx, cy - r20 - 30, "LAMBDA/20 = 20.6 MIL (COAX TARGET)", fnt("mbold", 21),
         fg=C_GREEN, bg=(8, 38, 28, 238), border=C_GREEN, px=18, py=8, radius=12)
    if a10 > 0.1:
        pill(d, cx, cy - r10 - 32, "LAMBDA/10 = 41.1 MIL (CAVITY FAIL)", fnt("mbold", 21),
             fg=C_RED, bg=(62, 12, 22, 238), border=C_RED, px=18, py=8, radius=12)

    # Radius caliper vector from center to r20
    d.line((cx, cy, cx + int(r20 * 0.707), cy + int(r20 * 0.707)), fill=C_CYAN, width=4)
    d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=C_CYAN)

    draw_top_header(d, "ELECTROMAGNETIC SCALING · Er = 4.2 FR-4",
                    "Why 20.6 Mils Is the Hard Limit", "14 GHz NYQUIST", C_CYAN)

    # Bottom Physics Equation Card
    cy0 = 1488
    rrect(d, (46, cy0, W - 46, cy0 + 252), r=22, fill=C_BG_CARD, outline=(*C_CYAN, 200), width=2)
    d.text((76, cy0 + 20), "GUIDED WAVELENGTH IN PCB DIELECTRIC (Er = 4.2)", font=fnt("mbold", 21), fill=C_CYAN)
    d.text((76, cy0 + 62), "LAMBDA_g  =  c / (f * sqrt(Er))  =  411.4 MIL", font=fnt("mbold", 34), fill=C_WHITE)
    # 3 limit boxes
    lim = [
        ("LAMBDA / 10 MAX", "41.1 MIL", C_RED),
        ("LAMBDA / 20 COAX", "20.6 MIL", C_GREEN),
        ("BARE VIA DETOUR", ">450 MIL", C_AMBER),
    ]
    for i, (k, v, col) in enumerate(lim):
        bx = 74 + i * 314
        rrect(d, (bx, cy0 + 122, bx + 298, cy0 + 228), r=14, fill=(10, 18, 32, 232), outline=(*col, 175), width=2)
        d.text((bx + 16, cy0 + 134), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 16, cy0 + 168), v, font=fnt("mbold", 34), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 4 — ACT 3: 3 DEADLY SIGNAL-VIA TRAPS TURRET
# =============================================================================
def render_s4_traps(plates, t, dur, caption=""):
    """
    plates = (bare_top, xsec_stub, xsec_bd)
    Synced to vo_03_traps.wav natural breath pauses:
      - Trap 1 (0.0  .. 16.8s): Lone GND via @ 120 mil (2.9x LAMBDA/10 -> 0.73 nH / +32.3 OHM FAIL)
      - Trap 2 (16.8 .. 30.6s): 4 Coax Vias @ 20 mil, NO Backdrill (55 mil stub -> 26.2 GHz NOTCH FAIL)
      - Trap 3 (30.6 .. dur):   Tight Antipad (< 38 mil) -> 18 mil Backdrill Bit Shorts Internal GND Planes!
    """
    if t < 16.8:
        idx = 0
        lt = t / 16.8
        base = ken_burns(plates[0], lt, 1.00, 1.06, 0, 20, 0, 0)
        trap_title = "TRAP 1: LONE GND VIA @ 120 MIL"
        trap_sub   = "2.9x BEYOND LAMBDA/10 (41.1 MIL LIMIT)"
        metrics    = [("L_ret", "0.73 nH", C_RED), ("IMPEDANCE dZ", "+32.3 OHM", C_RED), ("STATUS", "CRITICAL FAIL", C_RED)]
    elif t < 30.6:
        idx = 1
        lt = (t - 16.8) / 13.8
        base = ken_burns(plates[1], lt, 1.02, 1.08, 0, 0, 40, 85)
        trap_title = "TRAP 2: COAX STITCH, NO BACKDRILL"
        trap_sub   = "L_ret DROPS TO 0.18 nH, BUT 55 MIL STUB REMAINS"
        metrics    = [("STUB LENGTH", "55.0 MIL", C_RED), ("1/4-WAVE NOTCH", "26.2 GHz", C_RED), ("S21 DIP", "-24.0 dB", C_AMBER)]
    else:
        idx = 2
        lt = (t - 30.6) / max(1.0, dur - 30.6)
        # Zoom cleanly onto the backdrill counterbore & adjacent internal plane walls!
        base = ken_burns(plates[2], lt, 1.14, 1.24, 0, 0, 45, 70)
        trap_title = "TRAP 3: UNDERSIZED ANTIPAD (<38 MIL)"
        trap_sub   = "18 MIL BACKDRILL BIT + +/-10 MIL TOLERANCE SHORTS GND!"
        metrics    = [("BACKDRILL BIT", "18.0 MIL", C_AMBER), ("MIN ANTIPAD", "38.0 MIL", C_RED), ("RISK", "PLANE SHORT!", C_RED)]

    frame = add_cinematic_scrim(base, top_h=285, bot_h=540, top_a=0.80, bot_a=0.90)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Trap-specific visual physics overlay on the microscope photo
    pulse = 0.5 + 0.5 * math.sin(t * 9.0)
    if idx == 0:
        cx, cy = 538, 964
        # Draw far-off lonely GND via indicator at edge of frame + red dashed loop
        d.ellipse((cx - 430, cy - 430, cx + 430, cy + 430), outline=(*C_RED, 210), width=4)
        d.line((cx, cy, 945, 580), fill=(*C_RED, 235), width=5)
        d.ellipse((925, 560, 965, 600), fill=(*C_GOLD, 230), outline=C_RED, width=4)
        pill(d, 775, 540, "120 MIL AWAY = 2.9x FAIL", fnt("mbold", 20),
             fg=C_WHITE, bg=(72, 12, 22, 238), border=C_RED, px=14, py=7)
    elif idx == 1:
        # Flashing red X & standing wave on hanging 55 mil stub
        d.rounded_rectangle((432, 645, 644, 1340), radius=14,
                            fill=(255, 60, 82, int(35 + 35 * pulse)), outline=(*C_RED, 240), width=5)
        pill(d, 538, 995, "55 MIL STUB -> 26.2 GHz NOTCH!", fnt("mbold", 22),
             fg=C_GOLD, bg=(68, 12, 24, 242), border=C_RED, px=18, py=9)
    else:
        # Flashing antipad clearance calipers flanking the backdrill hole wall at y=980
        al = int(180 + 75 * pulse)
        d.rectangle((388, 790, 444, 1260), fill=(255, 52, 74, int(55 + 45 * pulse)), outline=(*C_RED, al), width=4)
        d.rectangle((632, 790, 688, 1260), fill=(255, 52, 74, int(55 + 45 * pulse)), outline=(*C_RED, al), width=4)
        pill(d, 538, 1020, "ANTIPAD >= BIT + 20 MIL (38 MIL)", fnt("mbold", 22),
             fg=C_WHITE, bg=(74, 14, 24, 244), border=C_GOLD, px=18, py=9)

    # Top Header + 3-Trap Progress Pills
    draw_top_header(d, "FIELD FAILURE AUTOPSY · 3 VIA TRAPS",
                    "What Breaks High-Speed Backplanes", f"TRAP {idx + 1} / 3", C_RED)

    for i in range(3):
        bx = 48 + i * 334
        active = (i == idx)
        rrect(d, (bx, 206, bx + 318, 254), r=12,
              fill=(72, 16, 28, 242) if active else (14, 22, 36, 210),
              outline=C_RED if active else (58, 78, 110, 160), width=3 if active else 1)
        lbls = ["1. 120 MIL VIA", "2. 55 MIL STUB", "3. TIGHT ANTIPAD"]
        d.text((bx + 24, 218), lbls[i], font=fnt("mbold", 21), fill=C_WHITE if active else C_MUTED)

    # Bottom Forensic Trap Card
    cy0 = 1446
    rrect(d, (46, cy0, W - 46, cy0 + 292), r=22, fill=C_BG_CARD, outline=(*C_RED, 225), width=3)
    d.text((74, cy0 + 20), trap_title, font=fnt("bold", 34), fill=C_WHITE)
    d.text((74, cy0 + 66), trap_sub, font=fnt("mbold", 21), fill=C_GOLD)

    for i, (k, v, col) in enumerate(metrics):
        bx = 74 + i * 314
        rrect(d, (bx, cy0 + 112, bx + 298, cy0 + 264), r=16, fill=(12, 18, 32, 236), outline=(*col, 185), width=2)
        d.text((bx + 18, cy0 + 128), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 18, cy0 + 174), v, font=fnt("mbold", 36), fill=col)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 5 — ACT 4A: 4-STAGE REAL-LAB ECO WORKSTATION (1:1 CASE-16 SYNC)
# =============================================================================
# Exact CASE-16 stages verified from src/engine/calculators/ext_via_stitching.js:
ECO_STAGES = [
    {
        "t0": 0.0, "label": "REV A", "status": "CRITICAL", "col": C_RED,
        "desc": "0 GND VIAS · 55 MIL STUB · AP 38 MIL",
        "L": 1.76, "dZ": 77.6, "fq": 26.2,
        "warn": "FAIL: NO_RETURN_VIA + BACKDRILL_RECOMMENDED",
        "mode": "fail", "plate_idx": 0,
    },
    {
        "t0": 8.9, "label": "ECO #1", "status": "WARN", "col": C_AMBER,
        "desc": "2 GND VIAS @ 30 MIL · 55 MIL STUB · AP 38 MIL",
        "L": 0.30, "dZ": 13.4, "fq": 26.2,
        "warn": "WARN: 30 MIL > LAMBDA/20 (20.6 MIL) + 55 MIL STUB",
        "mode": "eco1", "plate_idx": 1,
    },
    {
        "t0": 29.5, "label": "ECO #2", "status": "WARN", "col": C_GOLD,
        "desc": "4 COAX GND @ 20 MIL (<=L/20) · 55 MIL STUB",
        "L": 0.18, "dZ": 8.1, "fq": 26.2,
        "warn": "WARN: PITCH OK (9.8x L DROP!) · BACKDRILL REQ",
        "mode": "eco2", "plate_idx": 2,
    },
    {
        "t0": 49.0, "label": "REV B", "status": "PASS · OK", "col": C_GREEN,
        "desc": "4 COAX GND @ 20 MIL + 8 MIL BACKDRILL · AP 38",
        "L": 0.18, "dZ": 8.1, "fq": 180.0,
        "warn": "0 WARNINGS · COAXIAL SHIELD + BACKDRILL VERIFIED",
        "mode": "pass", "plate_idx": 3,
    },
]


def render_s5_eco_workstation(plates, t, dur, caption=""):
    """
    plates = (bare_top, two_via_top, quad_coax_top, xsec_backdrill)
    Smooth pixel-locked plate crossfades & interpolated live CASE-16 numbers!
    """
    cur_idx = 0
    for i, st in enumerate(ECO_STAGES):
        if t >= st["t0"]:
            cur_idx = i

    st = ECO_STAGES[cur_idx]
    prev = ECO_STAGES[max(0, cur_idx - 1)]
    trans = ease_in_out((t - st["t0"]) / 0.85) if cur_idx > 0 else 1.0

    # Pixel-locked crossfade between plates (top-view 0->2->4 vias, then clean dissolve to 200x backdrill XSEC)
    p_cur = ken_burns(plates[st["plate_idx"]], t / dur, 1.00, 1.04, 0, 0, 0, 0)
    if cur_idx > 0 and trans < 0.999:
        p_prv = ken_burns(plates[prev["plate_idx"]], t / dur, 1.00, 1.04, 0, 0, 0, 0)
        frame = Image.blend(p_prv, p_cur, trans)
    else:
        frame = p_cur

    frame = add_cinematic_scrim(frame, top_h=300, bot_h=650, top_a=0.80, bot_a=0.92)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Interactive plate highlight overlay matching active stage
    if cur_idx in (1, 2):
        cx, cy = 538, 964
        r20 = 268
        ring_col = C_AMBER if cur_idx == 1 else C_GREEN
        d.ellipse((cx - r20, cy - r20, cx + r20, cy + r20), outline=(*ring_col, 230), width=5)
        lbl = "30 MIL PITCH (>20.6 MIL LIMIT)" if cur_idx == 1 else "20 MIL COAX RING (<=20.6 MIL OK!)"
        d.line((cx, 488, cx, cy - r20), fill=(*ring_col, 190), width=3)
        pill(d, cx, 466, lbl, fnt("mbold", 21),
             fg=ring_col, bg=(10, 22, 34, 240), border=ring_col, px=18, py=8)
    elif cur_idx == 3:
        # Highlight 8 mil residual stub & clean backdrilled cavity + coaxial GND rails!
        d.rounded_rectangle((434, 785, 642, 1255), radius=14,
                            fill=(34, 236, 152, 28), outline=(*C_GREEN, 225), width=4)
        pill(d, 538, 1020, "8 MIL RESIDUAL STUB · 180 GHz PASS!", fnt("mbold", 22),
             fg=C_GREEN, bg=(8, 38, 28, 244), border=C_GREEN, px=18, py=9)
        pill(d, 195, 510, "COAX GND VIA", fnt("mbold", 18), fg=C_CYAN, bg=(8, 26, 44, 234), border=C_CYAN, px=12, py=5)
        pill(d, 885, 510, "COAX GND VIA", fnt("mbold", 18), fg=C_CYAN, bg=(8, 26, 44, 234), border=C_CYAN, px=12, py=5)

    # Top Header
    draw_top_header(d, "PCB ENGINEERING TOOLKIT 3D · LIVE ECO",
                    "3-Step Coaxial + Backdrill Fix", f"{st['label']} · {st['status']}", st["col"])

    # 4-Step Progress Stepper Bar (y=206..260)
    for i, s_item in enumerate(ECO_STAGES):
        bx = 46 + i * 251
        is_cur = (i == cur_idx)
        is_done = (i < cur_idx)
        bg = (*s_item["col"], 55) if is_cur else ((16, 42, 32, 220) if is_done else (12, 18, 32, 215))
        bdr = s_item["col"] if is_cur else (C_GREEN if is_done else (58, 78, 110, 160))
        rrect(d, (bx, 206, bx + 236, 260), r=14, fill=bg, outline=bdr, width=3 if is_cur else 2)
        d.text((bx + 22, 219), s_item["label"], font=fnt("mbold", 23), fill=C_WHITE if (is_cur or is_done) else C_MUTED)
        dot_c = s_item["col"] if is_cur else (C_GREEN if is_done else (90, 110, 140))
        d.ellipse((bx + 196, 223, bx + 216, 243), fill=dot_c)

    # Interpolated numeric telemetry values
    cur_L  = lerp(prev["L"],  st["L"],  trans)
    cur_dZ = lerp(prev["dZ"], st["dZ"], trans)
    cur_fq = lerp(prev["fq"], st["fq"], trans)

    # Bottom Glassmorphism Live Calculator + Mini VNA S21 Scope
    cy0 = 1286
    rrect(d, (46, cy0, W - 46, cy0 + 462), r=24, fill=C_BG_CARD, outline=(*st["col"], 225), width=3)

    # Active geometry summary bar
    d.text((74, cy0 + 18), st["desc"], font=fnt("mbold", 22), fill=C_WHITE)

    # 3 Live KPI Tiles
    kpis = [
        ("LOOP L_ret", f"{cur_L:.2f} nH", "9.8x DROP" if cur_idx >= 2 else ("5.9x DROP" if cur_idx == 1 else "BASELINE"),
         C_GREEN if cur_idx >= 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("IMPEDANCE dZ", f"+{cur_dZ:.1f} OHM", "TIGHT COAX" if cur_idx >= 2 else ("MARGINAL" if cur_idx == 1 else "WALL"),
         C_GREEN if cur_idx >= 2 else (C_AMBER if cur_idx == 1 else C_RED)),
        ("STUB f_q", f"{cur_fq:.1f} GHz", "6.9x CLEAN!" if cur_idx == 3 else "< 35 GHz REQ",
         C_GREEN if cur_idx == 3 else C_RED),
    ]
    for i, (k, val, sub, col) in enumerate(kpis):
        bx = 72 + i * 315
        by = cy0 + 58
        rrect(d, (bx, by, bx + 300, by + 144), r=16, fill=(10, 16, 28, 240), outline=(*col, 190), width=2)
        d.text((bx + 16, by + 12), k, font=fnt("mbold", 19), fill=C_MUTED)
        d.text((bx + 16, by + 44), val, font=fnt("mbold", 38), fill=col)
        d.text((bx + 16, by + 104), sub, font=fnt("mbold", 18), fill=C_WHITE)

    # Live Diagnostic Warning Strip
    wy0 = cy0 + 214
    rrect(d, (72, wy0, W - 72, wy0 + 48), r=12,
          fill=(10, 44, 32, 240) if cur_idx == 3 else ((58, 36, 10, 238) if cur_idx in (1, 2) else (62, 12, 22, 240)),
          outline=st["col"], width=2)
    d.text((92, wy0 + 12), st["warn"], font=fnt("mbold", 21), fill=st["col"])

    # Live Mini S21 Curve right inside the Workstation Card!
    draw_s21_scope(d, (72, cy0 + 272, W - 72, cy0 + 444), t, mode=st["mode"], sweep_prog=1.0)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 6 — ACT 4B: 200x IPC-TM-650 PIXEL-LOCKED SPLIT-CALIPER PROOF
# =============================================================================
def render_s6_split_caliper(plate_stub, plate_bd, t, dur, caption=""):
    """Sweeping real-lab metallography wiper: Rev A (55 mil Stub) vs Rev B (8 mil Backdrill + Coax GND)."""
    # Smooth sinusoidal caliper sweep right across the central copper via barrel & flanking coax vias!
    if t < 2.2:
        sx = lerp(0.24, 0.76, ease_in_out(t / 2.2))
    elif t < 10.5:
        sx = 0.50 + 0.28 * math.cos((t - 2.2) * 0.85)
    else:
        sx = lerp(0.50 + 0.28 * math.cos(8.3 * 0.85), 0.50, ease_in_out((t - 10.5) / 2.5))
    split_x = int(W * sx)

    # Identical gentle zoom on both pixel-locked cross-sections
    im_l = ken_burns(plate_stub, t / dur, 1.00, 1.03, 0, 0, 0, 0)
    im_r = ken_burns(plate_bd,   t / dur, 1.00, 1.03, 0, 0, 0, 0)

    comp = im_r.copy()
    comp.paste(im_l.crop((0, 0, split_x, H)), (0, 0))
    frame = add_cinematic_scrim(comp, top_h=275, bot_h=545, top_a=0.78, bot_a=0.90)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Glowing vertical caliper hairline + precision handle
    d.line((split_x, 210, split_x, 1380), fill=(*C_GOLD, 95), width=12)
    d.line((split_x, 210, split_x, 1380), fill=C_WHITE, width=4)
    hy = 820
    d.ellipse((split_x - 32, hy - 32, split_x + 32, hy + 32), fill=(12, 18, 32, 245), outline=C_GOLD, width=4)
    d.text((split_x - 19, hy - 14), "<->", font=fnt("mbold", 22), fill=C_GOLD)

    # Side badges
    pill(d, 224, 246, "REV A: 55 MIL STUB · FAIL", fnt("mbold", 21),
         fg=C_RED, bg=(64, 12, 22, 240), border=C_RED, px=16, py=8)
    pill(d, W - 246, 246, "REV B: 8 MIL BD + COAX · PASS", fnt("mbold", 21),
         fg=C_GREEN, bg=(8, 42, 30, 240), border=C_GREEN, px=16, py=8)

    draw_top_header(d, "200x METALLOGRAPHIC PROOF · SIDE BY SIDE",
                    "55 mil Hanging Stub vs 8 mil Backdrill", "9.8x L_ret DROP", C_GREEN)

    # Bottom Dual S21 Comparison Plot
    draw_s21_scope(d, (46, 1392, W - 46, 1744), t, show_compare=True)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)


# =============================================================================
# SHOT 7 — ACT 5: 7 HIGH-SPEED VIA TRANSITION RULES + CASE-16 CTA
# =============================================================================
RULES_LIST = [
    ("01", "Never drop a multi-Gb/s signal via without adjacent GND return vias"),
    ("02", "Keep coaxial stitching radius <= LAMBDA/20 (20 mil @ 14 GHz)"),
    ("03", "Place 2 to 4 symmetric GND vias to form a true coaxial cage"),
    ("04", "Backdrill any stub with f_q < 2.5x operating frequency"),
    ("05", "Hold controlled-depth backdrill residual stub <= 8 - 10 mils"),
    ("06", "Size plane antipads >= backdrill bit + 20 mil (38 mil min)"),
    ("07", "Verify L_ret & backdrill live in Toolkit 3D v10.0 -> CASE-16"),
]

# Natural cue offsets synced to vo_05_rule.wav pauses (4.6, 9.8, 15.8, 20.7, 26.8, 30.4, 35.7 s + 0.6s lead)
RULE_CUES = [4.8, 10.1, 16.0, 21.0, 27.0, 30.7, 36.0]


def render_s7_rules(plate_hero, t, dur, caption=""):
    frame = ken_burns(plate_hero, t / dur, 1.00, 1.06, 0, 0, 0, -15)
    # Darken slightly more for crisp checklist readability over backplane hero plate
    frame = frame.point(lambda v: int(v * 0.42))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    draw_top_header(d, "DESIGN SIGN-OFF CHECKLIST · IPC / SI",
                    "7 High-Speed Signal Via Rules", "SAVE THIS", C_GOLD)

    y = 224
    row_h = 172
    for i, (num, txt) in enumerate(RULES_LIST):
        cue = RULE_CUES[i]
        active = t >= cue
        is_latest = active and (i == len(RULES_LIST) - 1 or t < RULE_CUES[i + 1])
        prog = ease_out_cubic((t - cue) / 0.45) if active else 0.0

        fill = (10, 38, 30, 232) if is_latest else ((10, 18, 32, 226) if active else (10, 14, 24, 150))
        bdr  = C_GREEN if is_latest else ((52, 168, 128, 195) if active else (46, 62, 88, 120))
        rrect(d, (46, y, W - 46, y + row_h - 14), r=18, fill=fill, outline=bdr, width=3 if is_latest else 2)

        # Number / Check badge
        bx0, by0 = 68, y + 26
        rrect(d, (bx0, by0, bx0 + 82, by0 + 82), r=16,
              fill=(18, 178, 114, int(60 + 170 * prog)) if active else (24, 34, 52, 200),
              outline=C_GREEN if active else (80, 98, 130), width=2)
        d.text((bx0 + 17, by0 + 19), "OK" if active else num, font=fnt("mbold", 34),
               fill=C_WHITE if active else C_MUTED)

        # Wrap rule text cleanly across 2 lines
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

    # Bottom CASE-16 Interactive Toolkit CTA Banner
    by = 1456
    rrect(d, (46, by, W - 46, by + 266), r=24, fill=(10, 22, 42, 242), outline=C_CYAN, width=3)
    d.text((80, by + 24), "RUN THIS EXACT CASE LIVE IN 3D:", font=fnt("mbold", 23), fill=C_CYAN)
    d.text((80, by + 64), "PCB Engineering Toolkit 3D v10.0", font=fnt("bold", 42), fill=C_WHITE)
    d.text((80, by + 126), "CASE-16 · Signal Via Return Vias & Backdrill", font=fnt("mbold", 26), fill=C_GOLD)
    pill(d, 260, by + 206, "L_ret: 1.76 -> 0.18 nH (9.8x)", fnt("mbold", 22),
         fg=C_GREEN, bg=(8, 42, 30, 240), border=C_GREEN, px=18, py=9)
    pill(d, 745, by + 206, "f_stub: 26.2 -> 180 GHz", fnt("mbold", 22),
         fg=C_CYAN, bg=(8, 32, 52, 240), border=C_CYAN, px=18, py=9)

    draw_caption_bar(d, caption)
    return composite_ov(frame, ov)
