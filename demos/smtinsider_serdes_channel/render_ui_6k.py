#!/usr/bin/env python3
"""
SMTInsider SerDes & Touchstone (.s2p/.s4p) — TRUE 6K (5760x3240, S=3) UI Master Renderer
- Every font, rounded card, SDD21/SDD11 40-pt curve, and badge rendered natively at 5760x3240
- All UI zooms crop >= 2280 source pixels -> strictly DOWNSAMPLED to 1920x1080 (ZERO BLUR!)
- 100% engine-verified numbers from calcExtSerdesChannel (Djordjevic-Sarkar + Huray + PCIe5/100G)
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

S = 3
W_L, H_L = 1920, 1080
W, H = W_L * S, H_L * S

VP_3D_PATH = "/tmp/serdes_vid/app_vp_3d.ppm"
OUT_6K = "/tmp/serdes_vid/app_6k.png"
OUT_PREV = "/tmp/serdes_vid/app_6k_prev.jpg"

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_FC = {}

BG = (7, 11, 18)
PANEL = (12, 19, 30)
CARD = (15, 24, 37)
INP_BG = (10, 16, 26)
BORDER = (34, 51, 72)
WHITE = (240, 246, 253)
TEXT = (205, 218, 232)
MUTED = (130, 150, 174)
CYAN = (56, 214, 236)
TEAL = (83, 214, 200)
GREEN = (38, 216, 138)
AMBER = (246, 182, 54)
CRIMSON = (248, 72, 92)
SLATE = (28, 41, 58)

# Exact 40-pt engine-verified PCIe Gen5 (0.5 -> 32 GHz) curves from calcExtSerdesChannel
F_GHZ = [
    0.5, 1.31, 2.12, 2.92, 3.73, 4.54, 5.35, 6.15, 6.96, 7.77,
    8.58, 9.38, 10.19, 11.0, 11.81, 12.62, 13.42, 14.23, 15.04, 15.85,
    16.65, 17.46, 18.27, 19.08, 19.89, 20.69, 21.5, 22.31, 23.11, 23.92,
    24.73, 25.54, 26.35, 27.15, 27.96, 28.77, 29.58, 30.39, 31.19, 32.0,
]
SDD21_MEG6 = [
    -8.51, -9.86, -11.12, -12.24, -13.26, -14.23, -15.15, -16.04, -16.91, -17.75,
    -18.57, -19.38, -20.17, -20.94, -21.71, -22.47, -23.22, -23.96, -24.69, -25.41,
    -26.13, -26.85, -27.55, -28.25, -28.95, -29.64, -30.33, -31.01, -31.69, -32.36,
    -33.04, -33.7, -34.37, -35.03, -35.69, -36.34, -36.99, -37.64, -38.29, -38.93,
]
SDD21_BD = [
    -8.67, -10.31, -11.87, -13.29, -14.62, -15.89, -17.12, -18.31, -19.48, -20.62,
    -21.74, -22.84, -23.92, -24.99, -26.04, -27.08, -28.12, -29.14, -30.15, -31.15,
    -32.15, -33.13, -34.11, -35.08, -36.05, -37.01, -37.96, -38.91, -39.85, -40.78,
    -41.71, -42.64, -43.56, -44.48, -45.39, -46.3, -47.21, -48.11, -49.0, -49.9,
]
SDD21_STUB = [
    -8.94, -10.63, -12.25, -13.72, -15.1, -16.43, -17.71, -18.97, -20.19, -21.4,
    -22.61, -23.8, -25.0, -26.21, -27.44, -28.7, -30.03, -31.45, -33.0, -34.77,
    -36.84, -39.25, -41.83, -43.93, -44.76, -44.44, -43.82, -43.44, -43.4, -43.65,
    -44.09, -44.67, -45.34, -46.07, -46.85, -47.65, -48.47, -49.31, -50.15, -51.0,
]
SDD11_STUB = [
    -32.68, -32.54, -31.41, -30.11, -29.09, -28.23, -27.48, -26.8, -26.17, -25.56,
    -24.97, -24.38, -23.77, -23.13, -22.44, -21.68, -20.81, -19.81, -18.63, -17.24,
    -15.63, -13.88, -12.27, -11.29, -11.36, -12.41, -13.93, -15.45, -16.74, -17.77,
    -18.56, -19.15, -19.58, -19.89, -20.12, -20.28, -20.39, -20.46, -20.5, -20.52,
]


def F(path, sz):
    k = (path, sz * S)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, sz * S)
    return _FC[k]


def rr(draw, x0, y0, x1, y1, r=8, fill=None, outline=None, w=1):
    draw.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), radius=r * S, fill=fill, outline=outline, width=max(1, int(round(w * S))))


def txt(draw, x, y, s, font, fill=WHITE, anchor="la"):
    draw.text((x * S, y * S), s, font=font, fill=fill, anchor=anchor)


def line(draw, x0, y0, x1, y1, fill, w=1.2):
    draw.line((x0 * S, y0 * S, x1 * S, y1 * S), fill=fill, width=max(1, int(round(w * S))))


def dashed_line(draw, x0, y0, x1, y1, fill, w=1.2, dash=8, gap=6):
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return
    ux, uy = dx / dist, dy / dist
    cur = 0.0
    while cur < dist:
        nxt = min(dist, cur + dash)
        line(draw, x0 + ux * cur, y0 + uy * cur, x0 + ux * nxt, y0 + uy * nxt, fill, w)
        cur += dash + gap


def render_ui():
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # ---- Top Menu Bar ----
    draw.rectangle((0, 0, W, 26 * S), fill=(10, 15, 24))
    line(draw, 0, 26, W_L, 26, BORDER, 1)
    mx = 14
    for item in ["File", "Program Function", "Tools", "Help"]:
        txt(draw, mx, 13, item, F(FONT_SANS, 10), TEXT, "lm")
        mx += len(item) * 6.5 + 24

    rx = W_L - 14
    for lbl, col, bg in [
        ("Exit", MUTED, None),
        ("Share", MUTED, None),
        ("SI Report", TEAL, (18, 42, 52)),
        ("A/B Compare", MUTED, None),
        ("Pin A", MUTED, None),
        ("Jump to Module ⌘K", MUTED, None),
    ]:
        bw = len(lbl) * 6.2 + 16
        rx -= bw
        if bg:
            rr(draw, rx, 4, rx + bw, 22, r=4, fill=bg, outline=TEAL, w=1)
        txt(draw, rx + bw * 0.5, 13, lbl, F(FONT_SANS_B if bg else FONT_SANS, 9.5), col, "mm")
        rx -= 6

    # ---- Row 1: Module Groups (SI & High-Speed ACTIVE!) ----
    draw.rectangle((0, 27 * S, W, 56 * S), fill=(9, 14, 22))
    groups = [
        ("SI & High-Speed", "10", True),
        ("Vias, HDI & BGA", "4", False),
        ("Power & Thermal", "5", False),
        ("Safety, HV & EMI", "3", False),
        ("DFM & SMT", "3", False),
        ("RF & Circuits", "6", False),
    ]
    gx = 12
    si_tab_box = None
    for name, cnt, active in groups:
        tw = len(name) * 6.8 + 42
        if active:
            rr(draw, gx, 30, gx + tw, 53, r=6, fill=(14, 34, 48), outline=CYAN, w=1.5)
            si_tab_box = (gx, 30, gx + tw, 53)
        else:
            rr(draw, gx, 30, gx + tw, 53, r=6, fill=PANEL, outline=BORDER, w=1)
        txt(draw, gx + 12, 41.5, name, F(FONT_SANS_B if active else FONT_SANS, 10.5), WHITE if active else TEXT, "lm")
        txt(draw, gx + tw - 12, 41.5, cnt, F(FONT_MONO_B, 9.5), CYAN if active else MUTED, "rm")
        gx += tw + 8

    # ---- Row 2: Sub-tabs under SI & High-Speed (SerDes & Touchstone ACTIVE!) ----
    draw.rectangle((0, 56 * S, W, 86 * S), fill=(11, 17, 27))
    line(draw, 0, 86, W_L, 86, BORDER, 1)
    subtabs = [
        ("Stackup & Loss Planner", False),
        ("Differential Pairs (IPC-2141)", False),
        ("Loss & Huray Roughness", False),
        ("SerDes & Touchstone (PCIe 3-6 / 802.3ck / .s2p & .s4p)", True),
    ]
    sx = 12
    serdes_tab_box = None
    widths = [320, 380, 350, 822]
    for (st, active), sw in zip(subtabs, widths):
        if active:
            rr(draw, sx, 60, sx + sw, 83, r=6, fill=(44, 36, 18), outline=AMBER, w=1.5)
            serdes_tab_box = (sx, 60, sx + sw, 83)
        else:
            rr(draw, sx, 60, sx + sw, 83, r=6, fill=PANEL, outline=BORDER, w=1)
        txt(draw, sx + sw * 0.5, 71.5, st, F(FONT_SANS_B if active else FONT_SANS, 10.5), AMBER if active else MUTED, "mm")
        sx += sw + 8

    # ========================================================================
    # LEFT SIDEBAR (x: 12 .. 242, y: 94 .. 1046)
    # ========================================================================
    rr(draw, 12, 94, 242, 1046, r=10, fill=PANEL, outline=BORDER, w=1)
    txt(draw, 24, 108, "GLOBAL OPTIONS", F(FONT_SANS_B, 10), WHITE, "lm")
    txt(draw, 230, 108, "SI Imperial", F(FONT_MONO_B, 9), CYAN, "rm")
    rr(draw, 24, 121, 126, 141, r=5, fill=(14, 40, 50), outline=CYAN, w=1.2)
    txt(draw, 75, 131, "Imperial (in/mil)", F(FONT_SANS_B, 9.2), CYAN, "mm")
    rr(draw, 130, 121, 230, 141, r=5, fill=INP_BG, outline=BORDER, w=1)
    txt(draw, 180, 131, "Metric (mm)", F(FONT_SANS, 9.2), MUTED, "mm")

    sy = 158
    for lbl, val in [
        ("SERDES STANDARD", "PCIe Gen5 · 32 GT/s NRZ"),
        ("LAMINATE PRESET", "Isola FR408HR · Dk 3.68"),
        ("CAUSAL DISPERSION", "Djordjevic-Sarkar Wideband"),
        ("CONDUCTOR MODEL", "Huray Snowball (Rq 0.6 µm)"),
        ("VIA BACKDRILL", "ON · Residual Stub <= 8 mil"),
    ]:
        txt(draw, 24, sy, lbl, F(FONT_MONO, 8.2), MUTED, "lm")
        rr(draw, 24, sy + 9, 230, sy + 32, r=5, fill=INP_BG, outline=BORDER, w=1)
        txt(draw, 32, sy + 20.5, val, F(FONT_MONO_B, 8.8), WHITE, "lm")
        sy += 44

    # Action Buttons
    rr(draw, 24, 384, 124, 410, r=6, fill=AMBER, outline=AMBER, w=1)
    txt(draw, 74, 397, "▶ Solve!", F(FONT_SANS_B, 10.5), (15, 20, 28), "mm")
    rr(draw, 130, 384, 230, 410, r=6, fill=(14, 38, 48), outline=CYAN, w=1)
    txt(draw, 180, 397, "Export .s4p", F(FONT_SANS_B, 10), CYAN, "mm")

    # Live Telemetry mini cards
    line(draw, 24, 424, 230, 424, BORDER, 1)
    txt(draw, 24, 437, "LIVE TELEMETRY", F(FONT_SANS_B, 9.5), WHITE, "lm")
    txt(draw, 230, 437, "● PRE-CHECK OK", F(FONT_MONO_B, 8), GREEN, "rm")
    tcards = [
        ("TOTAL IL @16G", "29.32 dB", GREEN),
        ("HEADROOM", "+6.68 dB", GREEN),
        ("RETURN LOSS", "24.3 dB", CYAN),
        ("MAX REACH", "11.6 in", TEAL),
        ("CAUSAL Dk(16G)", "3.620", CYAN),
        ("STUB NOTCH f_q", "193.9 GHz", AMBER),
    ]
    for idx, (tl, tv, tc) in enumerate(tcards):
        col = idx % 2
        row = idx // 2
        cx0 = 24 + col * 105
        cy0 = 452 + row * 48
        rr(draw, cx0, cy0, cx0 + 100, cy0 + 42, r=5, fill=INP_BG, outline=BORDER, w=1)
        txt(draw, cx0 + 8, cy0 + 12, tl, F(FONT_MONO, 7.3), MUTED, "lm")
        txt(draw, cx0 + 8, cy0 + 29, tv, F(FONT_MONO_B, 10.5), tc, "lm")

    # Full SerDes Spec Audit List
    line(draw, 24, 608, 230, 608, BORDER, 1)
    txt(draw, 24, 622, "SERDES CHANNEL SPEC", F(FONT_SANS_B, 9.5), WHITE, "lm")
    specs = [
        ("Nyquist Freq", "16.0 GHz", CYAN),
        ("PCIe5 Budget", "36.0 dB", WHITE),
        ("Trace Loss", "14.72 dB", TEAL),
        ("Loss / Inch", "1.84 dB/in", WHITE),
        ("Cond / Diel", "9.5 / 5.2 dB", MUTED),
        ("Huray K_rough", "1.59×", AMBER),
        ("Via Loss (BD)", "0.59 dB", GREEN),
        ("Conn / Pkg", "1.0 / 9.0 dB", WHITE),
        ("Req CTLE", "12.3 dB", CYAN),
        ("80mil Stub f_q", "19.4 GHz!", CRIMSON),
        ("FR-4 + Stub", "41.96 dB FAIL", CRIMSON),
        ("Megtron6 + BD", "23.53 dB (19in)", GREEN),
        ("100G FR408HR", "39.28 dB CRIT", CRIMSON),
        ("100G Tachyon", "21.76 dB PASS", GREEN),
    ]
    ry = 640
    for k, v, vc in specs:
        txt(draw, 24, ry, k, F(FONT_MONO, 8.3), MUTED, "lm")
        txt(draw, 230, ry, v, F(FONT_MONO_B, 8.5), vc, "rm")
        ry += 28.5

    # ========================================================================
    # CENTER COLUMN (x: 254 .. 1098)
    # ========================================================================
    # Quick Low-Loss Laminate + Touchstone Export Bar (y: 94 .. 138)
    rr(draw, 254, 94, 1098, 138, r=9, fill=PANEL, outline=(95, 78, 44), w=1.2)
    txt(draw, 266, 116, "LAMINATE:", F(FONT_MONO_B, 9.2), AMBER, "lm")
    lams = [
        ("FR4-STD", False),
        ("FR408HR ✓", True),
        ("MEGTRON-6", False),
        ("TACHYON-100G", False),
        ("RO4350B", False),
    ]
    px = 340
    for lbl, act in lams:
        pw = len(lbl) * 6.4 + 22
        if act:
            rr(draw, px, 103, px + pw, 129, r=5, fill=(14, 42, 48), outline=CYAN, w=1.3)
        else:
            rr(draw, px, 103, px + pw, 129, r=5, fill=INP_BG, outline=BORDER, w=1)
        txt(draw, px + pw * 0.5, 116, lbl, F(FONT_MONO_B if act else FONT_MONO, 8.8), CYAN if act else TEXT, "mm")
        px += pw + 8

    # One-click Touchstone Export buttons on right of bar
    rr(draw, 882, 102, 982, 130, r=5, fill=(14, 40, 48), outline=CYAN, w=1.3)
    txt(draw, 932, 116, "↓ Export .s2p", F(FONT_MONO_B, 9.2), CYAN, "mm")
    rr(draw, 990, 102, 1090, 130, r=5, fill=(44, 34, 16), outline=AMBER, w=1.3)
    txt(draw, 1040, 116, "↓ Export .s4p", F(FONT_MONO_B, 9.2), AMBER, "mm")

    # ---- Panel 1: SerDes Protocol & Causal Djordjevic-Sarkar Inputs (y: 148 .. 438) ----
    rr(draw, 254, 148, 1098, 438, r=10, fill=PANEL, outline=BORDER, w=1.2)
    txt(draw, 268, 166, "SerDes Protocol, Causal Djordjevic-Sarkar & Backdrill Inputs", F(FONT_SANS_B, 12), WHITE, "lm")
    rr(draw, 962, 156, 1086, 177, r=5, fill=(12, 42, 30), outline=GREEN, w=1.2)
    txt(draw, 1024, 166.5, "● PRE-CHECK OK", F(FONT_MONO_B, 9.2), GREEN, "mm")

    inp_fields = [
        ("SerDes Standard", "PCIe Gen5 (32 GT/s NRZ)", CYAN),
        ("Laminate Dk / tanδ @1G", "3.68  ·  0.0092 (FR408HR)", WHITE),
        ("Channel Length & Z_diff", "8.0 in  ·  85 Ω (4.5 mil)", WHITE),
        ("Via Backdrill (2 Pairs)", "ON · Stub <= 8 mil (194G)", GREEN),
        ("Huray Copper Roughness", "Rq = 0.60 µm (K = 1.59×)", AMBER),
        ("Connectors & Package", "1 CEM (1.0dB) · Pkg 9.0dB", WHITE),
        ("Design Margin Reserve", "4.0 dB · Budget 36.0 dB", WHITE),
        ("Causal Model / Export", "Djordjevic-Sarkar · .s4p", TEAL),
    ]
    fw = 198
    for idx, (fl, fv, fc) in enumerate(inp_fields):
        col = idx % 4
        row = idx // 4
        fx = 268 + col * (fw + 10)
        fy = 186 + row * 46
        txt(draw, fx, fy + 6, fl, F(FONT_SANS, 8.6), MUTED, "lm")
        rr(draw, fx, fy + 16, fx + fw, fy + 40, r=5, fill=INP_BG, outline=AMBER if idx == 4 else BORDER, w=1)
        txt(draw, fx + 9, fy + 28, fv, F(FONT_MONO_B, 8.9), fc, "lm")

    # 4 Hero KPI Cards (y: 288 .. 374)
    kpis = [
        ("TOTAL CHANNEL IL @ 16G", "29.32 dB", "Budget 36.0 dB · Trace 14.7 dB", GREEN, (12, 34, 28)),
        ("BUDGET HEADROOM", "+6.68 dB", "SDD21 -31.3 dB · CTLE 12.3 dB", GREEN, (12, 34, 28)),
        ("RETURN LOSS (SDD11)", "24.3 dB", "Mask >= 10 dB · Backdrill ON", CYAN, (12, 28, 38)),
        ("MAX COMPLIANT REACH", "11.6 in", "Megtron 6 -> 19.2 in (+66%)", TEAL, (12, 30, 36)),
    ]
    kw = 198
    for idx, (kl, kv, ks, kc, kbg) in enumerate(kpis):
        kx = 268 + idx * (kw + 10)
        rr(draw, kx, 288, kx + kw, 372, r=8, fill=kbg, outline=kc, w=1.4)
        txt(draw, kx + 12, 303, kl, F(FONT_MONO, 8.2), kc, "lm")
        txt(draw, kx + 12, 333, kv, F(FONT_MONO_B, 20), kc, "lm")
        txt(draw, kx + 12, 358, ks, F(FONT_MONO, 7.8), TEXT, "lm")

    # Rule Banner (y: 382 .. 426)
    rr(draw, 268, 382, 1086, 426, r=7, fill=(36, 26, 12), outline=AMBER, w=1.3)
    rr(draw, 278, 391, 374, 417, r=5, fill=(48, 34, 14), outline=AMBER, w=1)
    txt(draw, 326, 404, "STUB RULE", F(FONT_MONO_B, 9.2), AMBER, "mm")
    txt(draw, 388, 397, "Un-Backdrilled 80 mil Stub: f_q = 19.4 GHz plunges SDD21 to -44.8 dB & RL to 11.3 dB!",
        F(FONT_SANS_B, 10.2), WHITE, "lm")
    txt(draw, 388, 415, "On Standard FR-4 + 80 mil Stub: Total IL explodes to 41.96 dB (-5.96 dB CRITICAL FAIL vs 36 dB PCIe5 mask).",
        F(FONT_SANS, 9.0), (235, 198, 130), "lm")

    # ---- Panel 2: Channel Loss Breakdown & Laminate/Stub Audit (y: 448 .. 672) ----
    rr(draw, 254, 448, 1098, 672, r=10, fill=PANEL, outline=BORDER, w=1.2)
    txt(draw, 268, 466, "Causal Loss Budget & Laminate / Via-Stub Shoot-Out (16 & 26.6 GHz)", F(FONT_SANS_B, 11.8), WHITE, "lm")
    rr(draw, 912, 456, 1086, 478, r=5, fill=(44, 16, 22), outline=CRIMSON, w=1.2)
    txt(draw, 999, 467, "MASK: 36 dB PCIe5 / 28.5 dB 100G", F(FONT_MONO_B, 8.2), CRIMSON, "mm")

    # Left sub-card: Causal Physics Readouts (x: 268 .. 596)
    rr(draw, 268, 486, 596, 660, r=7, fill=INP_BG, outline=BORDER, w=1)
    rows_l = [
        ("Causal Dk(16G) / Drift", "3.620 (-1.35%/dec)", CYAN),
        ("Causal tan δ @ 16 GHz", "0.0093 (Kramers-K)", TEAL),
        ("Huray K_rough (0.6µm)", "1.59× Cu Loss", AMBER),
        ("Trace Loss (Cu / Diel)", "9.51 + 5.22 dB", WHITE),
        ("Via Stub f_q (BD/80m)", "193.9 / 19.4 GHz", AMBER),
        ("100G PAM4 Penalty", "-9.54 dB SNR", CRIMSON),
    ]
    ly = 504
    for idx, (rk, rv, rc) in enumerate(rows_l):
        txt(draw, 280, ly, rk, F(FONT_SANS, 9.5), TEXT, "lm")
        txt(draw, 584, ly, rv, F(FONT_MONO_B, 9.5), rc, "rm")
        if idx < len(rows_l) - 1:
            line(draw, 280, ly + 14, 584, ly + 14, (24, 36, 52), 0.9)
        ly += 27.5

    # Right sub-card: 5 Comparison Bars vs Budget Limit (x: 608 .. 1086)
    rr(draw, 608, 486, 1086, 660, r=7, fill=INP_BG, outline=BORDER, w=1)
    txt(draw, 620, 502, "TOTAL INSERTION LOSS @ NYQUIST (dB · LOWER = SAFER)", F(FONT_MONO_B, 8.6), CYAN, "lm")

    bars = [
        ("100G Tachyon + BD (26.6G)", 21.76, "+6.7 PASS", GREEN, 28.5),
        ("PCIe5 Megtron 6 + BD",     23.53, "+12.5 PASS", TEAL, 36.0),
        ("PCIe5 FR408HR + BD (Base)",29.32, "+6.7 PASS", GREEN, 36.0),
        ("100G FR408HR + 55m Stub",  39.28, "-10.8 CRIT!", CRIMSON, 28.5),
        ("PCIe5 Std FR-4 + 80m Stub",41.96, "-6.0 FAIL!", CRIMSON, 36.0),
    ]
    bx0, bx1 = 796, 976
    by = 524
    for bl, val, tag, bc, lim in bars:
        txt(draw, 620, by + 6, bl, F(FONT_SANS, 9.1), TEXT, "lm")
        rr(draw, bx0, by - 2, bx1, by + 14, r=3, fill=(20, 31, 46), outline=None)
        fw_b = min(1.0, val / 46.0) * (bx1 - bx0)
        rr(draw, bx0, by - 2, bx0 + fw_b, by + 14, r=3, fill=bc, outline=None)
        # Budget marker tick
        lx_lim = bx0 + (lim / 46.0) * (bx1 - bx0)
        line(draw, lx_lim, by - 4, lx_lim, by + 16, AMBER, 1.4)
        txt(draw, 984, by + 6, f"{val:4.1f}  {tag}", F(FONT_MONO_B, 8.8), bc, "lm")
        by += 26.5
    txt(draw, bx0 + (36.0 / 46.0) * (bx1 - bx0), 651, "36 dB PCIe5 LIMIT", F(FONT_MONO_B, 7.6), AMBER, "mm")

    # ---- Panel 3: Causal SDD21 / SDD11 Frequency Sweep (0.5 -> 32 GHz) (y: 682 .. 1046) ----
    rr(draw, 254, 682, 1098, 1046, r=10, fill=PANEL, outline=BORDER, w=1.2)
    txt(draw, 268, 700, "Causal S-Parameter Sweep: SDD21 (IL) & SDD11 (RL)  ·  0.5 – 32.0 GHz", F(FONT_SANS_B, 11.8), WHITE, "lm")
    rr(draw, 916, 690, 1086, 712, r=5, fill=(38, 30, 14), outline=AMBER, w=1.1)
    txt(draw, 1001, 701, "Touchstone .s2p / .s4p Ready", F(FONT_MONO_B, 8.4), AMBER, "mm")

    # Plot frame (px0=316, py0=744, px1=1066, py1=1006)
    px0, py0, px1, py1 = 316, 744, 1066, 1006
    rr(draw, 268, 718, 1086, 1036, r=8, fill=INP_BG, outline=BORDER, w=1)

    # Top Legend (generous spacing, zero collisions!)
    legends = [
        (308, CYAN, "Megtron 6 + BD (19.2in)"),
        (518, AMBER, "FR408HR + BD (Base)"),
        (718, CRIMSON, "FR408HR + 80m Stub"),
        (912, TEAL, "SDD11 Stub RL (Dash)"),
    ]
    for lx, lc, ll in legends:
        line(draw, lx, 730, lx + 20, 730, lc, 2.5)
        txt(draw, lx + 26, 730, ll, F(FONT_MONO_B, 8.4), lc, "lm")

    # Y-axis: 0 dB (top) down to -55 dB (bottom)
    def map_x(f):
        return px0 + ((f - 0.5) / (32.0 - 0.5)) * (px1 - px0)

    def map_y(db):
        return py0 + (max(0.0, min(55.0, -db)) / 55.0) * (py1 - py0)

    for db in [0, -10, -20, -30, -40, -50]:
        yy = map_y(db)
        line(draw, px0, yy, px1, yy, (24, 36, 52), 1.0)
        txt(draw, px0 - 8, yy, f"{db} dB", F(FONT_MONO, 8.4), MUTED, "rm")

    # Horizontal compliance masks: -10 dB RL Mask & -36 dB PCIe5 IL Budget
    y_rl = map_y(-10.0)
    dashed_line(draw, px0, y_rl, px1, y_rl, TEAL, 1.3, dash=7, gap=5)
    txt(draw, px0 + 10, y_rl - 7, "-10 dB Min Return Loss Mask (SDD11)", F(FONT_MONO_B, 8.0), TEAL, "lm")

    y_bud = map_y(-36.0)
    dashed_line(draw, px0, y_bud, px1, y_bud, CRIMSON, 1.3, dash=7, gap=5)
    txt(draw, px0 + 10, y_bud - 7, "-36 dB PCIe Gen5 Budget Floor", F(FONT_MONO_B, 8.0), CRIMSON, "lm")

    # X-axis ticks (linear 0.5 .. 32 GHz)
    for ft, lbl in [(0.5, "0.5G"), (5.0, "5G"), (10.0, "10G"), (16.0, "16G Nyq"), (19.4, "19.4G Stub"), (26.6, "26.6G"), (32.0, "32G")]:
        xx = map_x(ft)
        is_nyq = abs(ft - 16.0) < 0.1
        is_stub = abs(ft - 19.4) < 0.2
        if is_nyq:
            dashed_line(draw, xx, py0, xx, py1, CYAN, 1.4, dash=6, gap=5)
            txt(draw, xx - 6, py0 + 12, "16G Nyquist", F(FONT_MONO_B, 8.2), CYAN, "rm")
        elif is_stub:
            dashed_line(draw, xx, py0, xx, py1, CRIMSON, 1.4, dash=6, gap=5)
            txt(draw, xx + 6, py0 + 12, "19.4G Notch!", F(FONT_MONO_B, 8.2), CRIMSON, "lm")
        else:
            line(draw, xx, py0, xx, py1, (22, 33, 48), 0.9)
        txt(draw, xx, py1 + 14, lbl, F(FONT_MONO_B if (is_nyq or is_stub) else FONT_MONO, 8.2),
            CYAN if is_nyq else (CRIMSON if is_stub else MUTED), "mm")

    # Draw Dashed SDD11 Stub Return Loss curve (showing spike up to -11.3 dB at 19.4 GHz!)
    for i in range(len(F_GHZ) - 1):
        dashed_line(draw, map_x(F_GHZ[i]), map_y(SDD11_STUB[i]),
                    map_x(F_GHZ[i + 1]), map_y(SDD11_STUB[i + 1]), TEAL, 1.8, dash=5, gap=3)

    # Draw 3 Solid SDD21 Insertion Loss curves
    for arr, col in [(SDD21_STUB, CRIMSON), (SDD21_BD, AMBER), (SDD21_MEG6, CYAN)]:
        pts = [(map_x(F_GHZ[i]) * S, map_y(arr[i]) * S) for i in range(len(F_GHZ))]
        draw.line(pts, fill=col, width=int(round(2.6 * S)), joint="curve")
        for i in range(0, len(F_GHZ), 4):
            cx_d, cy_d = map_x(F_GHZ[i]) * S, map_y(arr[i]) * S
            r = 3.2 * S
            draw.ellipse((cx_d - r, cy_d - r, cx_d + r, cy_d + r), fill=col, outline=WHITE, width=max(1, int(0.9 * S)))

    # ========================================================================
    # RIGHT COLUMN (x: 1108 .. 1910): 3D Viewport + PRE-CHECK OK Compliance
    # ========================================================================
    rr(draw, 1108, 94, 1910, 772, r=10, fill=PANEL, outline=BORDER, w=1.2)
    txt(draw, 1122, 113, "3D End-to-End SerDes Link, Via Stubs & Causal SDD21 / SDD11 Lab", F(FONT_SANS_B, 11.8), WHITE, "lm")
    rr(draw, 1712, 102, 1898, 124, r=5, fill=(12, 42, 32), outline=GREEN, w=1.2)
    txt(draw, 1805, 113, "IL 29.3 dB · Margin +6.7 dB", F(FONT_MONO_B, 8.8), GREEN, "mm")

    # Embed Native 1920x1080 3D Viewport (vp_1080 = 1118, 134, 1900, 728)
    vp_l = (1118, 134, 1900, 728)
    vp_w = (vp_l[2] - vp_l[0]) * S
    vp_h = (vp_l[3] - vp_l[1]) * S
    vp3d = Image.open(VP_3D_PATH).convert("RGB").resize((vp_w, vp_h), Image.Resampling.LANCZOS)
    img.paste(vp3d, (vp_l[0] * S, vp_l[1] * S))
    rr(draw, vp_l[0], vp_l[1], vp_l[2], vp_l[3], r=6, fill=None, outline=BORDER, w=1.2)

    # Top-left 3D Camera Chips inside Viewport
    cx_b = 1130
    for cl, cact in [("ISO", False), ("CUTAWAY", True), ("BACKDRILL", False), ("100G PAM4", False)]:
        cw = len(cl) * 6.5 + 18
        rr(draw, cx_b, 144, cx_b + cw, 166, r=4, fill=(14, 42, 50) if cact else (14, 22, 34),
           outline=CYAN if cact else BORDER, w=1.1)
        txt(draw, cx_b + cw * 0.5, 155, cl, F(FONT_MONO_B, 8.6), CYAN if cact else TEXT, "mm")
        cx_b += cw + 8

    # Bottom 3D Toggle Chips (y: 740 .. 763)
    cx_b = 1122
    for cl, cact in [("✓ Via Stubs", True), ("● CNC Backdrill", True), ("● SDD21 Envelope", True), ("○ 100G Dual", False)]:
        cw = len(cl) * 6.3 + 22
        rr(draw, cx_b, 740, cx_b + cw, 763, r=5, fill=(14, 38, 46) if cact else INP_BG,
           outline=TEAL if cact else BORDER, w=1.1)
        txt(draw, cx_b + cw * 0.5, 751.5, cl, F(FONT_MONO_B if cact else FONT_MONO, 8.6), TEAL if cact else MUTED, "mm")
        cx_b += cw + 8
    txt(draw, 1898, 751.5, "LMB Orbit · Scroll Zoom", F(FONT_MONO, 8.5), MUTED, "rm")

    # ---- Bottom-Right PRE-CHECK OK Compliance Panel (y: 782 .. 1046) ----
    rr(draw, 1108, 782, 1910, 1046, r=10, fill=PANEL, outline=BORDER, w=1.2)
    txt(draw, 1124, 800, "SERDES COMPLIANCE SIGNAL", F(FONT_MONO, 8.6), MUTED, "lm")
    txt(draw, 1124, 824, "PRE-CHECK OK", F(FONT_SANS_B, 17), GREEN, "lm")
    txt(draw, 1124, 845, "Djordjevic-Sarkar Causal & Touchstone Ready", F(FONT_MONO, 8.6), MUTED, "lm")

    txt(draw, 1418, 800, "TOTAL IL / HEADROOM", F(FONT_MONO, 8.6), MUTED, "lm")
    txt(draw, 1418, 824, "29.3 dB · +6.7 dB", F(FONT_MONO_B, 14.5), CYAN, "lm")
    txt(draw, 1418, 845, "PCIe Gen5 32 GT/s · 16 GHz Nyq", F(FONT_MONO, 8.6), MUTED, "lm")

    txt(draw, 1700, 800, "RETURN LOSS / REACH", F(FONT_MONO, 8.6), MUTED, "lm")
    txt(draw, 1700, 824, "24.3 dB · 11.6 in", F(FONT_MONO_B, 14.5), GREEN, "lm")
    txt(draw, 1700, 845, "Backdrill <=8 mil · CTLE 12.3 dB", F(FONT_MONO, 8.6), MUTED, "lm")

    line(draw, 1124, 862, 1894, 862, BORDER, 1)
    txt(draw, 1124, 876, "DESIGN VERIFICATION & TOUCHSTONE (.s2p / .s4p) CHECKS", F(FONT_SANS_B, 9.6), WHITE, "lm")
    txt(draw, 1894, 876, "PCIe Gen5 · 85 Ω Diff", F(FONT_MONO, 8.6), MUTED, "rm")

    checks = [
        ("PASS", GREEN, "Channel Loss Budget 29.32 dB <= 36.0 dB (+6.68 dB Headroom)",
         "Trace 14.72 + Pkg 9.00 + Margin 4.00 + Conn 1.01 + Backdrilled Vias 0.59 dB -> 11.6 in reach."),
        ("PASS", GREEN, "Backdrill <= 8 mil Eliminates 19.4 GHz Quarter-Wave Stub Notch",
         "Pushes stub resonance 19.4 -> 193.9 GHz, restoring SDD11 Return Loss from 11.3 to 24.3 dB."),
        ("INFO", AMBER, "100G PAM4 (802.3ck) Upgrade Path: Tachyon 100G + Backdrill",
         "Cuts 26.6 GHz IL from 39.28 dB (-10.8 FAIL on FR408HR) to 21.76 dB (+6.74 PASS, 13.3 in reach)."),
    ]
    cy = 892
    for tag, col, ctitle, cdet in checks:
        rr(draw, 1124, cy, 1894, cy + 44, r=6, fill=INP_BG, outline=BORDER, w=1)
        rr(draw, 1134, cy + 10, 1180, cy + 34, r=4, fill=(14, 40, 28) if tag == "PASS" else (44, 34, 14), outline=col, w=1.1)
        txt(draw, 1157, cy + 22, tag, F(FONT_MONO_B, 9.0), col, "mm")
        txt(draw, 1192, cy + 15, ctitle, F(FONT_SANS_B, 9.8), WHITE, "lm")
        txt(draw, 1192, cy + 32, cdet, F(FONT_SANS, 8.6), MUTED, "lm")
        cy += 50

    # ---- Bottom Status Bar ----
    draw.rectangle((0, 1054 * S, W, H), fill=(10, 15, 24))
    line(draw, 0, 1054, W_L, 1054, BORDER, 1)
    txt(draw, 14, 1067, "SerDes & Touchstone  |  Djordjevic-Sarkar / PCIe Gen5-6 / 802.3ck  |  16 GHz Nyq  |  IL 29.32 dB  |  PRE-CHECK OK",
        F(FONT_MONO, 8.8), MUTED, "lm")
    txt(draw, W_L - 14, 1067, "SMTInsider  ·  31 Modules  ·  Passive .s2p / .s4p Export",
        F(FONT_MONO_B, 8.8), CYAN, "rm")

    os.makedirs(os.path.dirname(OUT_6K), exist_ok=True)
    img.save(OUT_6K)
    img.resize((1920, 1080), Image.Resampling.LANCZOS).save(OUT_PREV, quality=94)
    print(f"[render_ui_6k] si_tab={si_tab_box}, serdes_tab={serdes_tab_box}")
    print(f"[render_ui_6k] plot=({px0}, {py0}, {px1}, {py1}), vp={vp_l}")
    print(f"[render_ui_6k] Saved {OUT_6K} ({W}x{H} TRUE 6K!)")


if __name__ == "__main__":
    render_ui()
