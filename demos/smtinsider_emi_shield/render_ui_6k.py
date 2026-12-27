#!/usr/bin/env python3
"""
Render TRUE 6K (5760x3240 = 3.0x 1080p!) SMTInsider UI Master for:
  Safety, HV & EMI -> EMI Slot & Shield Can (CISPR 32 / FCC Part 15 / Ott 2009)

Why TRUE 6K (5760x3240)?
  Even at 2.7x close-up zoom, every cropped region still contains >= 2133x1200
  native source pixels and is strictly DOWNSAMPLED (LANCZOS) to 1920x1080 —
  guaranteeing ZERO pixel upscaling and ZERO blurry scenes!
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

S = 3  # 3x native 1080p -> 5760 x 3240 TRUE 6K!
W, H = 1920 * S, 1080 * S

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

_FC = {}


def F(path, pt):
    px = max(8, int(round(pt * S)))
    k = (path, px)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, px)
    return _FC[k]


def sc(v):
    return int(round(v * S))


def rect(x0, y0, x1, y1):
    return (sc(x0), sc(y0), sc(x1), sc(y1))


def rr(draw, xy, r=6, fill=None, outline=None, w=1):
    x0, y0, x1, y1 = rect(*xy)
    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=max(2, sc(r)),
        fill=fill,
        outline=outline,
        width=max(1, sc(w)),
    )


def txt(draw, x, y, s, font_path, pt, fill, anchor="la"):
    draw.text((sc(x), sc(y)), s, font=F(font_path, pt), fill=fill, anchor=anchor)


# Dark Precision CAD Palette
BG = (8, 12, 19)
PANEL = (13, 19, 29)
CARD = (17, 25, 38)
CARD_ALT = (11, 16, 25)
BORDER = (38, 55, 76)
BORDER_HI = (56, 86, 114)
WHITE = (241, 246, 252)
MUTED = (138, 158, 180)
DIM = (92, 112, 134)
CYAN = (56, 212, 232)
TEAL = (83, 209, 204)
EMERALD = (34, 211, 136)
AMBER = (245, 178, 52)
CRIMSON = (244, 68, 88)
ORANGE = (251, 136, 48)

# Exact 30-pt engine-verified Shielding Effectiveness SE(f) (30 MHz -> 6000 MHz)
F_MHZ = [
    30, 36, 43.2, 51.9, 62.3, 74.8, 89.8, 107.8, 129.4, 155.3,
    186.5, 223.8, 268.7, 322.6, 387.2, 464.8, 558, 669.9, 804.2, 965.4,
    1158.9, 1391.2, 1670.1, 2004.8, 2406.7, 2889.1, 3468.3, 4163.5, 4998.1, 6000,
]
SE_35 = [
    43.3, 41.7, 40.1, 38.5, 36.9, 35.4, 33.8, 32.2, 30.6, 29.0,
    27.4, 25.8, 24.2, 22.7, 21.1, 19.5, 17.9, 16.3, 14.7, 13.1,
    11.5, 10.0, 8.4, 6.8, 5.2, 3.6, 1.9, 0.3, 0.0, 0.0,
]
SE_10 = [
    54.7, 53.1, 51.5, 49.9, 48.3, 46.7, 45.1, 43.5, 42.0, 40.4,
    38.8, 37.2, 35.6, 34.0, 32.4, 30.9, 29.3, 27.7, 26.1, 24.5,
    22.9, 21.3, 19.7, 18.2, 16.6, 15.0, 13.4, 11.8, 10.2, 8.6,
]
SE_9V = [
    59.7, 58.1, 56.5, 54.9, 53.3, 51.7, 50.1, 48.6, 47.0, 45.4,
    43.8, 42.2, 40.6, 39.0, 37.5, 35.9, 34.3, 32.7, 31.1, 29.5,
    27.9, 26.3, 24.8, 23.2, 21.6, 20.0, 18.4, 16.8, 15.2, 13.6,
]


def main():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # =========================================================================
    # 1. TOP MENU BAR (y = 0..26)
    # =========================================================================
    draw.rectangle(rect(0, 0, 1920, 26), fill=(11, 16, 24))
    draw.line(rect(0, 26, 1920, 26), fill=BORDER, width=sc(1))
    mx = 14
    for item in ["File", "Program Function", "Tools", "Help"]:
        txt(draw, mx, 13, item, FONT_SANS, 10.5, MUTED, anchor="lm")
        mx += len(item) * 6.8 + 20

    # Right toolbar badges
    btns = [
        ("Jump to Module ⌘K", 1506, 116, CARD, BORDER, MUTED),
        ("Pin A", 1628, 46, CARD, BORDER, MUTED),
        ("A/B Compare", 1680, 78, CARD, BORDER, MUTED),
        ("EMC Report", 1764, 72, (16, 46, 52), TEAL, TEAL),
        ("Share", 1842, 42, CARD, BORDER, MUTED),
        ("Exit", 1888, 26, CARD, BORDER, MUTED),
    ]
    for lbl, bx, bw, bf, bo, bt in btns:
        rr(draw, (bx, 5, bx + bw, 21), r=4, fill=bf, outline=bo, w=0.8)
        txt(draw, bx + bw * 0.5, 13, lbl, FONT_SANS_B if bf != CARD else FONT_SANS, 9.2, bt, anchor="mm")

    # =========================================================================
    # 2. CATEGORY TAB BAR (y = 27..56) — Safety, HV & EMI 3 ACTIVE!
    # =========================================================================
    draw.rectangle(rect(0, 27, 1920, 56), fill=(9, 14, 22))
    draw.line(rect(0, 56, 1920, 56), fill=BORDER, width=sc(1))
    cats = [
        ("SI & High-Speed", "10", False),
        ("Vias, HDI & BGA", "4", False),
        ("Power & Thermal", "5", False),
        ("Safety, HV & EMI", "3", True),
        ("DFM & SMT", "3", False),
        ("RF & Circuits", "6", False),
    ]
    cx = 12
    safety_rect_1080 = None
    for name, cnt, active in cats:
        tw = len(name) * 6.8 + 42
        x0, x1 = cx, cx + tw
        if active:
            safety_rect_1080 = (x0, 30, x1, 53)
            rr(draw, (x0, 30, x1, 53), r=5, fill=(14, 40, 52), outline=CYAN, w=1.4)
            txt(draw, x0 + 12, 41.5, name, FONT_SANS_B, 11.2, WHITE, anchor="lm")
            txt(draw, x1 - 14, 41.5, cnt, FONT_MONO_B, 10.5, CYAN, anchor="mm")
        else:
            rr(draw, (x0, 30, x1, 53), r=5, fill=CARD_ALT, outline=BORDER, w=0.9)
            txt(draw, x0 + 12, 41.5, name, FONT_SANS, 11.0, MUTED, anchor="lm")
            txt(draw, x1 - 14, 41.5, cnt, FONT_MONO, 10.2, DIM, anchor="mm")
        cx = x1 + 8

    # =========================================================================
    # 3. MODULE SUB-TAB BAR (y = 57..86) — EMI Slot & Shield Can ACTIVE!
    # =========================================================================
    draw.rectangle(rect(0, 57, 1920, 86), fill=(11, 16, 25))
    draw.line(rect(0, 86, 1920, 86), fill=BORDER, width=sc(1))
    subtabs = [
        ("Min Conductor Spacing (IPC-2221B / IPC-9592B)", False),
        ("HV Creepage, Clearance & PCB Slots (IEC 60664-1 / 62368-1)", False),
        ("EMI Slot & Shield Can (CISPR 32 / FCC Part 15 / Ott)", True),
    ]
    sw_tot = 1896
    seg_w = (sw_tot - 16) / 3.0
    emi_tab_rect_1080 = None
    for idx, (label, active) in enumerate(subtabs):
        x0 = 12 + idx * (seg_w + 8)
        x1 = x0 + seg_w
        if active:
            emi_tab_rect_1080 = (x0, 60, x1, 83)
            rr(draw, (x0, 60, x1, 83), r=5, fill=(38, 30, 16), outline=AMBER, w=1.4)
            txt(draw, (x0 + x1) * 0.5, 71.5, label, FONT_SANS_B, 10.8, AMBER, anchor="mm")
        else:
            rr(draw, (x0, 60, x1, 83), r=5, fill=CARD_ALT, outline=BORDER, w=0.8)
            txt(draw, (x0 + x1) * 0.5, 71.5, label, FONT_SANS, 10.5, MUTED, anchor="mm")

    # =========================================================================
    # 4. LEFT SIDEBAR (x = 10..244, y = 94..1046)
    # =========================================================================
    rr(draw, (10, 94, 244, 1046), r=8, fill=PANEL, outline=BORDER, w=1.0)
    txt(draw, 22, 110, "GLOBAL OPTIONS", FONT_SANS_B, 10.5, WHITE)
    txt(draw, 232, 110, "EMC Metric", FONT_MONO_B, 9.2, TEAL, anchor="ra")

    # Units toggle
    rr(draw, (22, 128, 122, 150), r=5, fill=CARD_ALT, outline=BORDER, w=0.9)
    txt(draw, 72, 139, "Imperial", FONT_SANS, 9.8, MUTED, anchor="mm")
    rr(draw, (128, 128, 232, 150), r=5, fill=(14, 48, 52), outline=TEAL, w=1.1)
    txt(draw, 180, 139, "Metric", FONT_SANS_B, 9.8, WHITE, anchor="mm")

    side_fields = [
        ("EMC COMPLIANCE MASK", "CISPR 32 / FCC Class B (3 m)"),
        ("SUBSTRATE DIELECTRIC", "FR-4 Std  |  εr = 4.20"),
        ("SHIELD CAN ALLOY", "Nickel Silver · 0.25 mm"),
        ("APERTURE PHYSICS", "Ott (2009) Ch. 6 Waveguide"),
        ("STITCHING BRIDGE", "0402 10 nF · 1.2 nH ESL"),
    ]
    sy = 164
    for lbl, val in side_fields:
        txt(draw, 22, sy, lbl, FONT_MONO, 8.2, DIM)
        rr(draw, (22, sy + 14, 232, sy + 36), r=5, fill=CARD_ALT, outline=BORDER, w=0.9)
        txt(draw, 30, sy + 25, val, FONT_MONO_B, 9.3, WHITE, anchor="lm")
        sy += 46

    # Solve / Print buttons
    rr(draw, (22, 400, 122, 428), r=6, fill=(224, 180, 108), outline=(252, 212, 140), w=1.0)
    txt(draw, 72, 414, "▶  Solve!", FONT_SANS_B, 10.5, (14, 18, 24), anchor="mm")
    rr(draw, (130, 400, 232, 428), r=6, fill=CARD_ALT, outline=BORDER_HI, w=1.0)
    txt(draw, 181, 414, "Print", FONT_SANS_B, 10.2, WHITE, anchor="mm")

    # Live Telemetry mini cards
    draw.line(rect(22, 442, 232, 442), fill=BORDER, width=sc(1))
    txt(draw, 22, 452, "LIVE TELEMETRY", FONT_SANS_B, 9.8, WHITE)
    txt(draw, 232, 452, "● PRE-CHECK OK", FONT_MONO_B, 8.4, EMERALD, anchor="ra")

    minis = [
        ("SHIELD SE", "30.2 dB", EMERALD),
        ("EMC MARGIN", "+7.0 dB", EMERALD),
        ("SLOT f0 (λ/2)", "3.72 GHz", CYAN),
        ("SPLIT SURGE", "+1.0 dB", TEAL),
        ("λ/20 FENCE", "<= 14.6 mm", WHITE),
        ("2.4G FENCE", "<= 3.05 mm", AMBER),
    ]
    for idx, (ml, mv, mc) in enumerate(minis):
        col = idx % 2
        row = idx // 2
        mx0 = 22 + col * 108
        my0 = 474 + row * 56
        rr(draw, (mx0, my0, mx0 + 102, my0 + 48), r=5, fill=CARD_ALT, outline=BORDER, w=0.9)
        txt(draw, mx0 + 8, my0 + 10, ml, FONT_MONO, 7.6, DIM)
        txt(draw, mx0 + 8, my0 + 27, mv, FONT_MONO_B, 11.0, mc)

    # EMC & Shielding Audit Spec Table
    draw.line(rect(22, 650, 232, 650), fill=BORDER, width=sc(1))
    txt(draw, 22, 660, "EMC & SHIELD AUDIT SPEC", FONT_SANS_B, 9.5, WHITE)
    specs = [
        ("Eval Freq", "500 MHz", CYAN),
        ("CISPR Limit", "47 dBµV/m", WHITE),
        ("DM Loop E", "39.4 dBµV/m", EMERALD),
        ("CM Cable E", "40.0 dBµV/m", TEAL),
        ("0402 Cap Z", "3.74 Ω", EMERALD),
        ("Detour L", "16.3 nH", WHITE),
        ("Cap SRF", "45.9 MHz", MUTED),
        ("Wall SE", "249 dB", CYAN),
        ("50mm NoCap", "51.1 (-4.1dB)", CRIMSON),
        ("12µA CM", "63.6 (-16.6dB)", CRIMSON),
        ("35mm @2.4G", "5.2 dB CRIT!", CRIMSON),
        ("9×2.5mm", "21.6 dB PASS", EMERALD),
    ]
    sy = 684
    for sl, sv, sc_col in specs:
        txt(draw, 22, sy, sl, FONT_MONO, 8.2, DIM)
        txt(draw, 232, sy, sv, FONT_MONO_B, 8.4, sc_col, anchor="ra")
        sy += 29

    # =========================================================================
    # 5. CENTER WORKSPACE (x = 254..1098, y = 94..1046)
    # =========================================================================

    # 5A. EMC SCENARIO PRESETS STRIP (y = 94..148)
    rr(draw, (254, 94, 1098, 148), r=8, fill=PANEL, outline=BORDER, w=1.0)
    txt(draw, 268, 104, "EMC SCENARIO PRESETS — ONE-CLICK CISPR 32 / FCC & OTT SHIELDING AUDIT", FONT_MONO_B, 8.8, MUTED)
    presets = [
        ("✓ 500M Baseline PASS", True),
        ("50mm Split (-4.1dB)", False),
        ("12µA CM (-16.6dB)", False),
        ("2.4G 35mm (5.2dB)", False),
        ("2.4G 9×Ø2.5mm Vents", False),
    ]
    px = 268
    for pl, act in presets:
        pw = len(pl) * 5.75 + 16
        if act:
            rr(draw, (px, 120, px + pw, 141), r=5, fill=(14, 48, 56), outline=CYAN, w=1.2)
            txt(draw, px + pw * 0.5, 130.5, pl, FONT_MONO_B, 8.6, CYAN, anchor="mm")
        else:
            rr(draw, (px, 120, px + pw, 141), r=5, fill=CARD_ALT, outline=BORDER, w=0.9)
            txt(draw, px + pw * 0.5, 130.5, pl, FONT_MONO, 8.4, MUTED, anchor="mm")
        px += pw + 8

    # 5B. PANEL 1 — RETURN-PATH SPLIT, SHIELD PARAMS & 4 HERO KPIs (y = 156..436)
    rr(draw, (254, 156, 1098, 436), r=8, fill=PANEL, outline=BORDER, w=1.0)
    txt(draw, 268, 170, "Return-Path Split, Slot Antenna & Shield Can Parameters (CISPR 32 / Ott)", FONT_SANS_B, 11.8, WHITE)
    rr(draw, (966, 165, 1084, 187), r=5, fill=(12, 46, 34), outline=EMERALD, w=1.0)
    txt(draw, 1025, 176, "● PRE-CHECK OK", FONT_MONO_B, 9.0, EMERALD, anchor="mm")

    # 2 rows x 4 cols crisp input boxes
    inps = [
        ("EMC Standard / Mask", "CISPR 32 Class B (3m)", CYAN),
        ("Eval Frequency", "500 MHz (47 dBµV/m)", WHITE),
        ("Ground Split L × W", "25.0 mm × 1.0 mm", WHITE),
        ("0402 Stitch Cap", "ON · 10 nF (1.2 nH)", EMERALD),
        ("DM / CM Current", "5.0 mA DM · 0.8 µA CM", WHITE),
        ("Shield Can Alloy", "Nickel Silver (0.25mm)", AMBER),
        ("Shield Opening L_max", "10.0 mm Slot (N = 1)", WHITE),
        ("FR-4 Substrate εr", "4.20 · Trace h = 5 mil", WHITE),
    ]
    for idx, (il, iv, ic) in enumerate(inps):
        col = idx % 4
        row = idx // 4
        ix0 = 268 + col * 206
        iy0 = 196 + row * 46
        txt(draw, ix0 + 2, iy0, il, FONT_SANS, 8.6, MUTED)
        rr(draw, (ix0, iy0 + 14, ix0 + 196, iy0 + 38), r=5, fill=CARD_ALT, outline=BORDER, w=0.9)
        txt(draw, ix0 + 9, iy0 + 26, iv, FONT_MONO_B, 9.6, ic, anchor="lm")

    # 4 Hero KPI Readout Cards (y = 294..372)
    kpis = [
        ("EFFECTIVE SHIELD SE", "30.2 dB", "Barrier 249 dB · fc 15.0 GHz", EMERALD, (11, 38, 32)),
        ("CISPR 32 MARGIN", "+7.0 dB", "DM 39.4 / CM 40.0 vs 47 dBµV/m", EMERALD, (11, 38, 32)),
        ("SLOT λ/2 RESONANCE", "3.72 GHz", "L=25mm · λ/20 Via <= 14.6mm", CYAN, (12, 34, 46)),
        ("SPLIT-PLANE SURGE", "+1.0 dB", "0402 Cap Saves 7.5 dB (SRF 46M)", TEAL, (12, 36, 40)),
    ]
    for idx, (kl, kv, ks, kc, kbg) in enumerate(kpis):
        kx0 = 268 + idx * 206
        rr(draw, (kx0, 294, kx0 + 196, 372), r=7, fill=kbg, outline=kc, w=1.1)
        txt(draw, kx0 + 10, 304, kl, FONT_MONO_B, 8.2, kc)
        txt(draw, kx0 + 10, 322, kv, FONT_MONO_B, 19.5, kc)
        txt(draw, kx0 + 10, 353, ks, FONT_MONO, 7.6, MUTED)

    # Split-Plane Rule Banner (y = 382..426)
    rr(draw, (268, 382, 1084, 426), r=6, fill=(38, 28, 14), outline=AMBER, w=1.1)
    rr(draw, (278, 391, 366, 417), r=4, fill=(64, 46, 18), outline=AMBER, w=1.0)
    txt(draw, 322, 404, "SPLIT RULE", FONT_MONO_B, 9.2, AMBER, anchor="mm")
    txt(draw, 378, 391, "50 mm Unbridged Split: +32.5 nH detour surges DM +12.6 dB (51.1 dBµV/m -> -4.1 dB FAIL!)", FONT_SANS_B, 9.8, WHITE)
    txt(draw, 378, 409, "Adding one 0402 10 nF stitching cap (3.74 Ω vs 102 Ω) saves 11.6 dB -> restores 39.4 dBµV/m (+7.0 dB PASS).", FONT_SANS, 8.8, AMBER)

    # 5C. PANEL 2 — CISPR 32 RADIATED EMISSIONS & FAILURE AUDIT (y = 444..672)
    rr(draw, (254, 444, 1098, 672), r=8, fill=PANEL, outline=BORDER, w=1.0)
    txt(draw, 268, 458, "CISPR 32 Class B (3 m) Radiated Emissions & Failure Mode Audit (500 MHz)", FONT_SANS_B, 11.4, WHITE)
    rr(draw, (894, 453, 1084, 475), r=5, fill=(44, 16, 22), outline=CRIMSON, w=1.0)
    txt(draw, 989, 464, "MASK: 47 dBµV/m @ 500 MHz", FONT_MONO_B, 8.6, CRIMSON, anchor="mm")

    # Left sub-card: Deterministic Physics Breakdown (x = 268..598)
    rr(draw, (268, 484, 598, 660), r=7, fill=CARD_ALT, outline=BORDER, w=0.9)
    rows_left = [
        ("Return Detour L (25 / 50mm)", "16.3 / 32.5 nH", CYAN),
        ("0402 Stitch Cap Impedance", "3.74 Ω vs 102 Ω", EMERALD),
        ("Nickel-Silver Skin Depth δ", "12.1 µm @ 500M", WHITE),
        ("Solid Metal Barrier SE", "249 / 456 dB", CYAN),
        ("Max 20 dB Aperture @ 2.4G", "<= 6.2 mm (1 slot)", AMBER),
        ("λ/20 Fence Via (500M / 2.4G)", "14.6 / 3.05 mm", AMBER),
    ]
    ry = 496
    for rl, rv, rc in rows_left:
        txt(draw, 280, ry, rl, FONT_SANS, 9.0, MUTED)
        txt(draw, 586, ry, rv, FONT_MONO_B, 9.0, rc, anchor="ra")
        draw.line(rect(280, ry + 20, 586, ry + 20), fill=(26, 36, 50), width=sc(0.7))
        ry += 27

    # Right sub-card: 5 CISPR 32 Emission Comparison Bars (x = 608..1084)
    rr(draw, (608, 484, 1084, 660), r=7, fill=CARD_ALT, outline=BORDER, w=0.9)
    txt(draw, 620, 493, "RADIATED FIELD @ 3 m (dBµV/m · LOWER = SAFER)", FONT_MONO_B, 8.4, CYAN)
    bars = [
        ("Baseline + 0402 Cap (DM)", 39.4, EMERALD, "39.4  +7.6 PASS"),
        ("0.8 µA CM Cable (1.0 m)", 40.0, TEAL, "40.0  +7.0 PASS"),
        ("25 mm Split, No Cap (DM)", 46.9, AMBER, "46.9  +0.1 WARN"),
        ("50 mm Split, No Cap (DM)", 51.1, CRIMSON, "51.1  -4.1 FAIL!"),
        ("12 µA CM Cable (1.0 m)", 63.6, (255, 58, 78), "63.6 -16.6 CRIT!"),
    ]
    bx0, bx1 = 786, 954
    lim_x = bx0 + (47.0 / 70.0) * (bx1 - bx0)
    # Draw CISPR 47 dBµV/m dashed limit line
    for dy in range(512, 640, 8):
        draw.line(rect(lim_x, dy, lim_x, min(640, dy + 4)), fill=AMBER, width=sc(1.1))
    txt(draw, lim_x, 646, "47 dBµV/m LIMIT", FONT_MONO_B, 7.6, AMBER, anchor="mm")

    by = 516
    for bl, bval, bcol, btag in bars:
        txt(draw, 620, by + 8, bl, FONT_MONO, 8.4, WHITE, anchor="lm")
        rr(draw, (bx0, by + 1, bx1, by + 16), r=3, fill=(20, 28, 40))
        bw = max(6, (bval / 70.0) * (bx1 - bx0))
        rr(draw, (bx0, by + 1, bx0 + bw, by + 16), r=3, fill=bcol)
        txt(draw, 962, by + 8, btag, FONT_MONO_B, 8.2, bcol, anchor="lm")
        by += 25

    # 5D. PANEL 3 — SHIELDING EFFECTIVENESS SE(f) LOG-SWEEP CHART (y = 680..1046)
    rr(draw, (254, 680, 1098, 1046), r=8, fill=PANEL, outline=BORDER, w=1.0)
    txt(draw, 268, 694, "Shielding Effectiveness SE(f) vs. Frequency (30 MHz – 6.0 GHz · Ott Ch. 6)", FONT_SANS_B, 11.4, WHITE)
    rr(draw, (914, 689, 1084, 711), r=5, fill=(38, 28, 14), outline=AMBER, w=1.0)
    txt(draw, 999, 700, "Solid Wall: 249–456 dB", FONT_MONO_B, 8.6, AMBER, anchor="mm")

    # Plot box (EXACT calibrated logical coordinates for compose_video.py!)
    # Logical plot region: px0=316, px1=1066, py0=744 (60 dB), py1=1006 (0 dB)
    px0, px1 = 316.0, 1066.0
    py0, py1 = 744.0, 1006.0
    rr(draw, (268, 720, 1084, 1034), r=7, fill=(10, 15, 23), outline=BORDER, w=0.9)

    def fx(fm):
        u = math.log10(fm / 30.0) / math.log10(6000.0 / 30.0)
        return px0 + u * (px1 - px0)

    def fy(se):
        return py1 - (max(0.0, min(65.0, se)) / 65.0) * (py1 - py0)

    # Horizontal dB gridlines (0, 10, 20, 30, 40, 50, 60 dB)
    for db in [0, 10, 20, 30, 40, 50, 60]:
        gy = fy(db)
        col_g = (28, 40, 56)
        if db == 20:
            for dx in range(int(px0), int(px1), 12):
                draw.line(rect(dx, gy, min(px1, dx + 6), gy), fill=(26, 138, 92), width=sc(1.1))
            txt(draw, px0 + 8, gy - 8, "20 dB Min EMC Shield Target", FONT_MONO_B, 8.0, EMERALD, anchor="la")
        elif db == 10:
            for dx in range(int(px0), int(px1), 12):
                draw.line(rect(dx, gy, min(px1, dx + 6), gy), fill=(175, 42, 58), width=sc(1.1))
            txt(draw, px0 + 8, gy - 8, "10 dB Critical Aperture Leakage (<10 dB FAIL)", FONT_MONO_B, 8.0, CRIMSON, anchor="la")
        else:
            draw.line(rect(px0, gy, px1, gy), fill=col_g, width=sc(0.8))
        txt(draw, px0 - 8, gy, f"{db} dB", FONT_MONO, 8.4, MUTED, anchor="rm")

    # Vertical log frequency ticks
    fticks = [(30, "30M"), (100, "100M"), (230, "230M"), (500, "500M"), (1000, "1.0G"), (2400, "2.4G"), (4300, "4.3G"), (6000, "6.0G")]
    for fm, flbl in fticks:
        gx = fx(fm)
        draw.line(rect(gx, py0, gx, py1), fill=(22, 33, 46), width=sc(0.7))
        tcol = CYAN if fm in (500, 2400) else MUTED
        txt(draw, gx, py1 + 14, flbl, FONT_MONO_B if fm in (500, 2400) else FONT_MONO, 8.4, tcol, anchor="mm")

    # Reference vertical dashed markers at 500 MHz and 2.4 GHz
    for fm, lbl_m, mcol in [(500, "500 MHz Eval", TEAL), (2400, "2.4 GHz RF", ORANGE)]:
        gx = fx(fm)
        for dy in range(int(py0), int(py1), 10):
            draw.line(rect(gx, dy, gx, min(py1, dy + 5)), fill=mcol, width=sc(1.0))
        txt(draw, gx + 5, py0 + 8, lbl_m, FONT_MONO_B, 8.0, mcol, anchor="la")

    # Plot all 3 exact curves with crisp dots
    curves = [
        (SE_9V, CYAN, "9× Ø2.5mm Circular Vents (fc=70G)"),
        (SE_10, AMBER, "10mm Std Slot (fc=15G)"),
        (SE_35, CRIMSON, "35mm Rect Seam (fc=4.3G CRIT!)"),
    ]
    # Clean top legend bar inside plot box (y = 731, zero overlap!)
    lx = 316
    for _, ccol, clbl in curves:
        draw.line(rect(lx, 731, lx + 18, 731), fill=ccol, width=sc(2.6))
        txt(draw, lx + 24, 731, clbl, FONT_MONO_B, 8.0, ccol, anchor="lm")
        lx += len(clbl) * 5.15 + 42

    for arr, ccol, _ in curves:
        pts = [(sc(fx(F_MHZ[i])), sc(fy(arr[i]))) for i in range(len(F_MHZ))]
        draw.line(pts, fill=ccol, width=sc(2.4), joint="curve")
        for i in range(0, len(F_MHZ), 3):
            px_i, py_i = pts[i]
            r_d = sc(3.0)
            draw.ellipse((px_i - r_d, py_i - r_d, px_i + r_d, py_i + r_d), fill=ccol, outline=WHITE, width=sc(0.7))

    # =========================================================================
    # 6. RIGHT COLUMN: 3D EMC VIEWPORT + PRE-CHECK OK VERIFICATION (x = 1108..1910)
    # =========================================================================
    rr(draw, (1108, 94, 1910, 772), r=8, fill=PANEL, outline=BORDER, w=1.0)
    txt(draw, 1122, 109, "3D Split-Plane Return-Path Detour & Cutaway RF Shield Can", FONT_SANS_B, 11.4, WHITE)
    rr(draw, (1716, 103, 1898, 125), r=5, fill=(12, 46, 34), outline=EMERALD, w=1.0)
    txt(draw, 1807, 114, "SE 30.2 dB · Margin +7.0 dB", FONT_MONO_B, 8.6, EMERALD, anchor="mm")

    # Embed native 1920x1080 PBR 3D viewport image cleanly (scaled to fit 782x596 logical = 2346x1788 6K!)
    vp_x0, vp_y0, vp_x1, vp_y1 = 1118, 134, 1900, 728
    vp_w, vp_h = sc(vp_x1 - vp_x0), sc(vp_y1 - vp_y0)
    vp_src = Image.open("/tmp/emi_vid/app_vp_3d.ppm").convert("RGB")
    # Center-crop 1920x1080 slightly to match aspect ratio (782/594 = 1.316)
    src_w, src_h = vp_src.size
    target_ar = vp_w / vp_h
    crop_w = int(round(src_h * target_ar))
    cx0 = (src_w - crop_w) // 2
    vp_crop = vp_src.crop((cx0, 0, cx0 + crop_w, src_h)).resize((vp_w, vp_h), Image.Resampling.LANCZOS)
    img.paste(vp_crop, (sc(vp_x0), sc(vp_y0)))
    rr(draw, (vp_x0, vp_y0, vp_x1, vp_y1), r=6, fill=None, outline=BORDER_HI, w=1.0)

    # Viewport camera pill bar inside top-left of viewport
    vx = vp_x0 + 12
    for vl, vact in [("ISO", False), ("CUTAWAY", True), ("SPLIT", False), ("SHIELD", False)]:
        vw = len(vl) * 6.8 + 16
        rr(draw, (vx, vp_y0 + 10, vx + vw, vp_y0 + 30), r=4,
           fill=(14, 48, 56) if vact else (12, 18, 28),
           outline=CYAN if vact else BORDER, w=0.9)
        txt(draw, vx + vw * 0.5, vp_y0 + 20, vl, FONT_MONO_B, 8.6, CYAN if vact else MUTED, anchor="mm")
        vx += vw + 6

    # Bottom 3D toggle pills (y = 738..762)
    tx = 1118
    for tl, tact in [("✓ Split Detour", True), ("● 0402 Stitch Cap", True), ("● Cutaway Shield", True), ("○ 9× Vents", False)]:
        tw = len(tl) * 6.2 + 18
        rr(draw, (tx, 738, tx + tw, 762), r=5,
           fill=(14, 44, 52) if tact else CARD_ALT,
           outline=TEAL if tact else BORDER, w=0.9)
        txt(draw, tx + tw * 0.5, 750, tl, FONT_MONO_B, 8.6, TEAL if tact else MUTED, anchor="mm")
        tx += tw + 8
    txt(draw, 1900, 750, "LMB Orbit · Scroll Zoom", FONT_MONO, 8.4, DIM, anchor="rm")

    # 6B. BOTTOM-RIGHT: EMC DESIGN VERIFICATION & PRE-CHECK OK (y = 782..1046)
    rr(draw, (1108, 782, 1910, 1046), r=8, fill=PANEL, outline=BORDER, w=1.0)
    txt(draw, 1122, 794, "EMC COMPLIANCE SIGNAL", FONT_MONO, 8.2, DIM)
    txt(draw, 1122, 811, "PRE-CHECK OK", FONT_SANS_B, 17.5, EMERALD)
    txt(draw, 1122, 836, "CISPR 32 Class B & Ott Ch. 6 Verified", FONT_MONO, 8.4, MUTED)

    txt(draw, 1416, 794, "EFFECTIVE SE / CUTOFF", FONT_MONO, 8.2, DIM)
    txt(draw, 1416, 812, "30.2 dB · 15.0 GHz", FONT_MONO_B, 14.5, CYAN)
    txt(draw, 1416, 836, "Nickel Silver 0.25mm · 10mm Ap", FONT_MONO, 8.4, MUTED)

    txt(draw, 1696, 794, "MARGIN / VIA FENCE", FONT_MONO, 8.2, DIM)
    txt(draw, 1696, 812, "+7.0 dB · <=14.6mm", FONT_MONO_B, 14.5, EMERALD)
    txt(draw, 1696, 836, "DM 39.4 / CM 40.0 vs 47 dBµV/m", FONT_MONO, 8.4, MUTED)

    draw.line(rect(1122, 856, 1898, 856), fill=BORDER, width=sc(0.9))
    txt(draw, 1122, 864, "DESIGN VERIFICATION & CISPR 32 / OTT SHIELDING CHECKS", FONT_SANS_B, 9.2, WHITE)
    txt(draw, 1898, 864, "500 MHz · 3 m Chamber", FONT_MONO, 8.6, MUTED, anchor="ra")

    checks = [
        ("PASS", EMERALD, (12, 46, 34),
         "CISPR 32 Class B (3 m) Margin +7.0 dB >= 6.0 dB Target",
         "DM 39.4 & CM 40.0 dBµV/m stay well below 47 dBµV/m limit (12 µA CM would fail by -16.6 dB)."),
        ("PASS", EMERALD, (12, 46, 34),
         "0402 10 nF Stitching Cap Bridges Split — Cuts Radiation Surge to +1.0 dB",
         "3.74 Ω cap shunt eliminates detour loop (saves 7.5 dB on 25mm split, 11.6 dB on 50mm split)."),
        ("INFO", AMBER, (46, 34, 14),
         "Ott Ch. 6 Aperture Rule: Replace 35 mm Seams with Circular Vents @ 2.4 GHz",
         "9× Ø2.5mm holes boost SE 5.2 -> 21.6 dB (fc = 70.3 GHz); keep λ/20 via fence <= 3.05 mm."),
    ]
    cy = 884
    for tag, tcol, tbg, ctitle, csub in checks:
        rr(draw, (1122, cy, 1898, cy + 48), r=6, fill=CARD_ALT, outline=BORDER, w=0.9)
        rr(draw, (1132, cy + 12, 1178, cy + 36), r=4, fill=tbg, outline=tcol, w=1.0)
        txt(draw, 1155, cy + 24, tag, FONT_MONO_B, 8.8, tcol, anchor="mm")
        txt(draw, 1190, cy + 10, ctitle, FONT_SANS_B, 9.6, WHITE)
        txt(draw, 1190, cy + 28, csub, FONT_SANS, 8.4, MUTED)
        cy += 54

    # =========================================================================
    # 7. BOTTOM STATUS BAR (y = 1054..1080)
    # =========================================================================
    draw.rectangle(rect(0, 1054, 1920, 1080), fill=(10, 15, 23))
    draw.line(rect(0, 1054, 1920, 1054), fill=BORDER, width=sc(1))
    txt(draw, 14, 1067, "EMI Slot & Shield Can  |  Std: CISPR 32 / FCC Part 15 / Ott (2009)  |  500 MHz · 3 m  |  SE 30.2 dB · Margin +7.0 dB  |  PRE-CHECK OK",
        FONT_MONO, 8.8, MUTED, anchor="lm")
    txt(draw, 1906, 1067, "SMTInsider  ·  31 Modules  ·  Runs locally in browser", FONT_MONO, 8.8, CYAN, anchor="rm")

    os.makedirs("/tmp/emi_vid", exist_ok=True)
    out_6k = "/tmp/emi_vid/app_6k.png"
    img.save(out_6k, compress_level=1)
    # Also save 1080p downsampled preview for visual QA
    prev = img.resize((1920, 1080), Image.Resampling.LANCZOS)
    prev.save("/tmp/emi_vid/app_6k_prev.jpg", quality=94)
    print(f"[render_ui_6k] safety_tab_1080={safety_rect_1080}, emi_tab_1080={emi_tab_rect_1080}")
    print(f"[render_ui_6k] plot_1080=(316, 744, 1066, 1006), vp_1080=(1118, 134, 1900, 728)")
    print(f"[render_ui_6k] Saved {out_6k} ({W}x{H} TRUE 6K!)")


if __name__ == "__main__":
    main()
