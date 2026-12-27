#!/usr/bin/env python3
"""
Renders a true native 4K (3840x2160) pixel-faithful SMTInsider — Stackup & Impedance Planner
UI master (/tmp/stk_vid/app_4k.png) with embedded real C++17 PBR 3D Stackup Viewport.
Exact dark-slate design system matching live SMTInsider v9.2.
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 3840, 2160
WORKDIR = "/tmp/stk_vid"

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# Exact SMTInsider Dark-Slate Palette
BG_APP = (10, 14, 21)
BG_CARD = (16, 22, 31)
BG_INPUT = (11, 16, 24)
BG_HDR = (13, 19, 28)
BORDER = (40, 54, 72)
BORDER_HI = (68, 92, 118)
CYAN = (0, 229, 255)
TEAL = (83, 209, 204)
AMBER = (246, 184, 58)
GOLD = (221, 187, 131)
ORANGE = (255, 116, 48)
GREEN = (34, 216, 128)
CRIMSON = (239, 68, 68)
WHITE = (240, 244, 248)
SLATE_LT = (182, 196, 212)
SLATE = (126, 144, 166)
SLATE_DK = (76, 92, 112)

_FC = {}
def F(p, sz):
    k = (p, sz)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(p, sz)
    return _FC[k]

def rr(d, box, r=14, fill=None, outline=None, w=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=w)

def main():
    img = Image.new("RGB", (W, H), BG_APP)
    d = ImageDraw.Draw(img)

    # ===================== TOP MENU & 2-ROW DOMAIN TABS (y = 0 .. 174) =====================
    d.rectangle((0, 0, W, 174), fill=BG_HDR)
    d.line((0, 174, W, 174), fill=BORDER, width=2)

    # Menu row
    mx = 24
    for lbl in ["File", "Program Function", "Tools", "Help"]:
        d.text((mx, 14), lbl, font=F(FONT_SANS, 22), fill=SLATE_LT)
        mx += int(d.textlength(lbl, font=F(FONT_SANS, 22))) + 46

    # Right quick buttons
    rx = 2900
    for lbl, col in [("Q Jump to Module  ⌘K", SLATE_LT), ("Pin A", SLATE_LT), ("A/B Compare", SLATE_LT),
                     ("EDA Export", TEAL), ("Share", SLATE_LT), ("Exit", SLATE)]:
        tw = int(d.textlength(lbl, font=F(FONT_SANS, 20))) + 28
        rr(d, (rx, 8, rx + tw, 44), r=8, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((rx + 14, 14), lbl, font=F(FONT_SANS, 20), fill=col)
        rx += tw + 14

    # Row 1 Domain Category Tabs
    cats = [("SI & High-Speed  10", True), ("Vias, HDI & BGA  4", False), ("Power & Thermal  5", False),
            ("Safety, HV & EMI  3", False), ("DFM & SMT  3", False), ("RF & Circuits  6", False)]
    cx = 22
    for lbl, act in cats:
        tw = int(d.textlength(lbl, font=F(FONT_SANS_B if act else FONT_SANS, 22))) + 40
        rr(d, (cx, 58, cx + tw, 108), r=10,
           fill=(16, 42, 50) if act else BG_CARD,
           outline=TEAL if act else BORDER, w=3 if act else 2)
        d.text((cx + 20, 70), lbl, font=F(FONT_SANS_B if act else FONT_SANS, 22), fill=TEAL if act else SLATE_LT)
        cx += tw + 16

    # Row 2 Module Tabs under SI & High-Speed
    mods = [("Conductor Impedance", False), ("Differential Pairs", False), ("Bandwidth", False),
            ("Stackup & Impedance Planner", True), ("Loss & Roughness", False), ("2D EM Field Solver", False)]
    tx = 22
    mw_unit = (W - 44 - 5 * 14) // 6
    for lbl, act in mods:
        rr(d, (tx, 118, tx + mw_unit, 166), r=9,
           fill=(38, 32, 22) if act else BG_INPUT,
           outline=GOLD if act else BORDER, w=3 if act else 2)
        lw = int(d.textlength(lbl, font=F(FONT_SANS_B if act else FONT_SANS, 21)))
        d.text((tx + (mw_unit - lw) // 2, 129), lbl,
               font=F(FONT_SANS_B if act else FONT_SANS, 21), fill=GOLD if act else SLATE_LT)
        tx += mw_unit + 14

    # ===================== LEFT SIDEBAR (x = 12 .. 466) =====================
    rr(d, (12, 188, 466, 922), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((32, 208), "GLOBAL OPTIONS", font=F(FONT_SANS_B, 22), fill=SLATE_LT)
    d.text((314, 208), "Cu: 1.40 mils", font=F(FONT_MONO_B, 19), fill=TEAL)
    rr(d, (32, 250, 236, 298), r=10, fill=(18, 44, 52), outline=TEAL, w=2)
    d.text((92, 262), "Imperial", font=F(FONT_SANS_B, 21), fill=TEAL)
    rr(d, (244, 250, 446, 298), r=10, fill=BG_INPUT, outline=BORDER, w=2)
    d.text((312, 262), "Metric", font=F(FONT_SANS, 21), fill=SLATE)

    fields_sb = [
        ("SUBSTRATE MATERIAL", "FR-4 STD (3313 / Core)", 318),
        ("Dielectric Er   |   Glass Tg (°C)", "3.87 / 4.03   |   130°C", 408),
        ("Outer Copper    |   Inner Planes", "1.0 oz (1.4m) | 0.5 oz", 498),
        ("Reference Standard", "IPC-2141 / Wadell", 588),
        ("Temp Rise ΔT    |   Ambient Ta", "20 °C         |   22 °C", 678),
    ]
    for fl, fv, fy in fields_sb:
        d.text((32, fy), fl, font=F(FONT_SANS, 18), fill=SLATE)
        rr(d, (32, fy + 26, 446, fy + 74), r=9, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((48, fy + 38), fv, font=F(FONT_MONO, 20), fill=WHITE)

    # Solve! + Print buttons
    rr(d, (32, 838, 240, 898), r=11, fill=GOLD, outline=WHITE, w=2)
    d.text((86, 854), "▶ Solve!", font=F(FONT_SANS_B, 24), fill=(16, 18, 22))
    rr(d, (254, 838, 446, 898), r=11, fill=BG_INPUT, outline=BORDER_HI, w=2)
    d.text((314, 854), "Print", font=F(FONT_SANS_B, 23), fill=WHITE)

    # LIVE TELEMETRY
    rr(d, (12, 938, 466, 1348), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((32, 958), "LIVE TELEMETRY", font=F(FONT_SANS_B, 22), fill=SLATE_LT)
    d.text((284, 960), "● PRE-CHECK OK", font=F(FONT_MONO_B, 18), fill=GREEN)
    telem = [
        ("SOLVED ZDIFF", "100.00 Ω", GREEN, "TARGET ERR", "+0.00 %", GREEN),
        ("SOLVED WIDTH W", "7.64 mil", TEAL, "DIFF SPACE S", "7.00 mil", GOLD),
        ("PREPREG H", "4.80 mil", WHITE, "TOTAL STACK", "62.0 mil", WHITE),
        ("3σ TOLERANCE", "±7.20 %", AMBER, "WARP RISK", "LOW (0%)", GREEN),
    ]
    for ri, (l1, v1, c1, l2, v2, c2) in enumerate(telem):
        ty = 1002 + ri * 82
        rr(d, (28, ty, 234, ty + 70), r=10, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((40, ty + 9), l1, font=F(FONT_MONO, 15), fill=SLATE)
        d.text((40, ty + 34), v1, font=F(FONT_MONO_B, 22), fill=c1)
        rr(d, (244, ty, 450, ty + 70), r=10, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((256, ty + 9), l2, font=F(FONT_MONO, 15), fill=SLATE)
        d.text((256, ty + 34), v2, font=F(FONT_MONO_B, 22), fill=c2)

    # STACK-UP & LAMINATE SPEC
    rr(d, (12, 1364, 466, 2092), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((32, 1384), "STACK-UP & LAMINATE SPEC", font=F(FONT_SANS_B, 21), fill=SLATE_LT)
    spec_rows = [
        ("Fabricator Preset", "JLCPCB 4L-3313", TEAL),
        ("Copper Layers", "4L (7 Total Slabs)", WHITE),
        ("Finished Thickness", "62.0 mil (1.57 mm)", WHITE),
        ("Prepreg 1-2 / 3-4", "4.80 mil · Er 3.87", GOLD),
        ("Core 2-3", "48.20 mil · Er 4.03", WHITE),
        ("Loss Tangent tanδ", "0.015 @ 1.0 GHz", WHITE),
        ("Effective Er_eff", "2.774 (Diff MS)", TEAL),
        ("Single-Ended Z0", "56.31 Ω (Ref)", WHITE),
        ("50 Ω SE Width", "9.47 mil (Microstrip)", WHITE),
        ("90 Ω USB Width", "9.25 mil (S=7.0m)", WHITE),
        ("6L 100 Ω Stripline", "W=3.62 mil (Er 3.92)", WHITE),
        ("Top / Bot Copper", "1.5 oz / 1.5 oz (0%)", GREEN),
        ("Centerline Symmetry", "BALANCED · LOW WARP", GREEN),
    ]
    for si, (sk, sv, sc) in enumerate(spec_rows):
        sy = 1432 + si * 49
        d.line((28, sy + 42, 450, sy + 42), fill=(24, 34, 48), width=1)
        d.text((32, sy + 6), sk, font=F(FONT_SANS, 18), fill=SLATE)
        sw = int(d.textlength(sv, font=F(FONT_MONO_B, 18)))
        d.text((448 - sw, sy + 6), sv, font=F(FONT_MONO_B, 18), fill=sc)

    # ===================== CENTER PANEL 0: FAB PRESETS & EDA EXPORT (y = 188 .. 320) =====================
    rr(d, (486, 188, 2192, 320), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 202), "VERIFIED FABRICATOR PRESETS", font=F(FONT_MONO_B, 18), fill=TEAL)
    fabs = [("✓ JLCPCB 4L-3313 (1.6mm)", True), ("JLCPCB 6L-3313 POFV", False),
            ("PCBWay 4L-7628", False), ("Eurocircuits 6C", False), ("IPC Class 3 Isola 370HR", False)]
    fx = 510
    for fl, act in fabs:
        fw = int(d.textlength(fl, font=F(FONT_MONO_B if act else FONT_MONO, 19))) + 34
        rr(d, (fx, 230, fx + fw, 272), r=9,
           fill=(16, 48, 56) if act else BG_INPUT, outline=TEAL if act else BORDER, w=3 if act else 2)
        d.text((fx + 17, 240), fl, font=F(FONT_MONO_B if act else FONT_MONO, 19), fill=TEAL if act else SLATE_LT)
        fx += fw + 14

    # Direct EDA Export strip
    d.text((510, 286), "DIRECT EDA EXPORT:", font=F(FONT_MONO_B, 17), fill=SLATE)
    exx = 738
    for el, col in [("Altium Stackup (.csv)", GOLD), ("KiCad Rules (.json)", TEAL),
                    ("Cadence Allegro (.xml)", SLATE_LT), ("Fab Sign-Off Report (PDF)", GREEN)]:
        ew = int(d.textlength(el, font=F(FONT_MONO_B, 17))) + 28
        rr(d, (exx, 280, exx + ew, 312), r=7, fill=BG_INPUT, outline=col, w=2)
        d.text((exx + 14, 286), el, font=F(FONT_MONO_B, 17), fill=col)
        exx += ew + 14

    # ===================== CENTER PANEL 1: IMPEDANCE SYNTHESIS & INVERSE SOLVER (y = 334 .. 800) =====================
    rr(d, (486, 334, 2192, 800), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 354), "Impedance Synthesis Target & Inverse Solver Results", font=F(FONT_SANS_B, 25), fill=WHITE)
    rr(d, (1330, 350, 1564, 388), r=9, fill=(24, 52, 42), outline=GREEN, w=2)
    d.text((1350, 358), "● CONVERGED (0.00%)", font=F(FONT_MONO_B, 17), fill=GREEN)
    rr(d, (1860, 348, 2168, 392), r=10, fill=(14, 42, 50), outline=TEAL, w=2)
    d.text((1888, 359), "✓ Apply Solved W / S / H", font=F(FONT_SANS_B, 20), fill=TEAL)

    # Row of 6 Input Controls
    inps = [
        ("Line Type", "Diff Microstrip", TEAL),
        ("Inverse Solver Mode", "Bisection (W)", WHITE),
        ("Target Zdiff", "100.0  Ω", GOLD),
        ("Initial Width W", "5.50  mil", SLATE_LT),
        ("Diff Spacing S", "7.00  mil", GOLD),
        ("Prepreg Height H", "4.80  mil", TEAL),
    ]
    cw = 266
    for idx, (il, iv, ic) in enumerate(inps):
        ix = 510 + idx * (cw + 12)
        d.text((ix, 408), il, font=F(FONT_SANS, 18), fill=SLATE)
        rr(d, (ix, 434, ix + cw, 486), r=10, fill=BG_INPUT, outline=BORDER_HI if idx in (0, 2) else BORDER, w=2)
        d.text((ix + 14, 448), iv, font=F(FONT_MONO_B, 21), fill=ic)

    # Stack Preset Pills (2L 4L* 6L 8L 12L 16L)
    d.text((510, 506), "Stack Preset:", font=F(FONT_SANS, 19), fill=SLATE)
    px = 656
    for cnt in [2, 4, 6, 8, 12, 16]:
        act = (cnt == 4)
        rr(d, (px, 500, px + 76, 536), r=8,
           fill=(16, 48, 56) if act else BG_INPUT, outline=TEAL if act else BORDER, w=3 if act else 2)
        d.text((px + (16 if cnt >= 10 else 22), 507), f"{cnt}L",
               font=F(FONT_MONO_B, 20), fill=TEAL if act else SLATE_LT)
        px += 88
    d.text((1300, 506), "Solver: Bisection (Wadell / Hammerstad-Jensen)  ·  Er_eff = 2.774  ·  f = 1.0 GHz",
           font=F(FONT_MONO, 18), fill=SLATE_LT)

    # 6 Big Inverse Solver Result Cards (3 x 2)
    kpis = [
        ("SOLVED ZDIFF", "100.00 Ω", "Single-Ended Z0 = 56.31 Ω", GREEN, (14, 44, 34)),
        ("TARGET ERROR", "+0.00 %", "Exact Bisection Convergence", GREEN, (14, 44, 34)),
        ("SOLVED WIDTH W", "7.64 mil", "0.194 mm  (Target 100 Ω)", TEAL, (12, 38, 46)),
        ("SOLVED SPACING S", "7.00 mil", "Coupled Pair Pitch = 14.64 mil", GOLD, (38, 32, 18)),
        ("TOTAL STACK THICKNESS", "62.00 mil", "1.57 mm  (4 Cu · 7 Layers)", WHITE, BG_INPUT),
        ("CENTERLINE SYMMETRY", "Balanced (0% skew)", "Warp Risk: LOW · Top/Bot 1.5oz", GREEN, (14, 44, 34)),
    ]
    kw, kh = 540, 108
    for idx, (kl, kv, ks, kc, kbg) in enumerate(kpis):
        ci, ri = idx % 3, idx // 3
        kx = 510 + ci * (kw + 18)
        ky = 556 + ri * (kh + 16)
        rr(d, (kx, ky, kx + kw, ky + kh), r=12, fill=kbg, outline=kc if idx in (0, 2, 5) else BORDER_HI, w=3 if idx in (0, 2, 5) else 2)
        d.text((kx + 18, ky + 12), kl, font=F(FONT_MONO_B, 16), fill=SLATE_LT)
        d.text((kx + 18, ky + 38), kv, font=F(FONT_MONO_B, 32), fill=kc)
        d.text((kx + 18, ky + 78), ks, font=F(FONT_MONO, 16), fill=SLATE)

    # ===================== CENTER PANEL 2: TRAPEZOIDAL ETCH & 3-SIGMA TOLERANCE (y = 816 .. 1222) =====================
    rr(d, (486, 816, 2192, 1222), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 834), "Trapezoidal Copper Etch & 3σ Process Tolerance (Monte Carlo / RSS)", font=F(FONT_SANS_B, 24), fill=WHITE)
    rr(d, (1946, 830, 2168, 868), r=9, fill=(14, 46, 34), outline=GREEN, w=2)
    d.text((1968, 838), "✓ PASS ±10% FAB", font=F(FONT_MONO_B, 18), fill=GREEN)

    # Left Sub-card: Trapezoidal Etch + 3-Sigma Band
    rr(d, (510, 884, 1300, 1200), r=12, fill=BG_INPUT, outline=BORDER_HI, w=2)
    d.text((532, 900), "TRAPEZOIDAL ETCH COMPENSATION (EF = 2.5)", font=F(FONT_MONO_B, 18), fill=GOLD)
    # Crisp vector trapezoid cross-section diagram
    d.polygon([(550, 1024), (734, 1024), (708, 950), (576, 950)], fill=(195, 110, 42), outline=GOLD)
    d.line((550, 1024, 734, 1024), fill=TEAL, width=4)
    d.line((576, 950, 708, 950), fill=AMBER, width=4)
    d.text((572, 922), "W_top = 7.27 mil", font=F(FONT_MONO_B, 16), fill=AMBER)
    d.text((560, 1032), "W_bot = 8.39 mil", font=F(FONT_MONO_B, 16), fill=TEAL)
    d.text((764, 944), "Etch Impedance Shift:", font=F(FONT_SANS, 19), fill=SLATE_LT)
    d.text((764, 974), "+4.92 Ω  (if ignored!)", font=F(FONT_MONO_B, 27), fill=ORANGE)
    d.text((764, 1014), "Auto-compensated in Bisection Solver", font=F(FONT_MONO, 16), fill=GREEN)

    # 3-Sigma Band horizontal gauge
    d.line((532, 1074, 1278, 1074), fill=BORDER, width=2)
    d.text((532, 1088), "3σ RSS FABRICATION BAND  (±10% W/H/S/T, ±5% Dk):", font=F(FONT_MONO_B, 17), fill=CYAN)
    d.text((532, 1118), "92.80 Ω  ◀━━  100.00 Ω NOM  ━━▶  107.20 Ω   (±7.20%)", font=F(FONT_MONO_B, 22), fill=WHITE)
    d.text((532, 1156), "Worst-Case Corner Envelope:  87.17 Ω – 113.96 Ω  (±13.96%)", font=F(FONT_MONO, 17), fill=SLATE)

    # Right Sub-card: 5 Exact Verified Sensitivity Share Bars!
    rr(d, (1320, 884, 2168, 1200), r=12, fill=BG_INPUT, outline=BORDER_HI, w=2)
    d.text((1344, 900), "IMPEDANCE VARIANCE SENSITIVITY SHARES (RSS)", font=F(FONT_MONO_B, 18), fill=CYAN)
    sens = [
        ("Trace Width (W ±10%)", 55.5, "±5.36 Ω", CYAN),
        ("Dielectric H (±10%)",   31.0, "±4.01 Ω", AMBER),
        ("Substrate Dk (±5%)",    7.8, "±2.02 Ω", GOLD),
        ("Pair Spacing (S ±10%)", 5.5, "±1.68 Ω", TEAL),
        ("Copper Thick (T ±10%)", 0.2, "±0.33 Ω", SLATE_LT),
    ]
    for si, (sl, spct, sdz, scol) in enumerate(sens):
        sy = 942 + si * 50
        d.text((1344, sy), sl, font=F(FONT_MONO, 18), fill=SLATE_LT)
        bx0, bx1 = 1646, 2006
        rr(d, (bx0, sy + 4, bx1, sy + 28), r=6, fill=(22, 30, 44), outline=BORDER, w=1)
        bw = max(12, int((bx1 - bx0) * (spct / 62.0)))
        rr(d, (bx0, sy + 4, bx0 + bw, sy + 28), r=6, fill=scol)
        d.text((2020, sy), f"{spct:4.1f}%  {sdz}", font=F(FONT_MONO_B, 17), fill=scol)

    # ===================== CENTER PANEL 3: 7-LAYER STACKUP EDITOR TABLE (y = 1238 .. 1628) =====================
    rr(d, (486, 1238, 2192, 1628), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 1256), "Stackup Layer Editor  (4 Cu · 7 Total Layers · 62.00 mil / 1.57 mm)", font=F(FONT_SANS_B, 23), fill=WHITE)
    rr(d, (1944, 1250, 2168, 1290), r=9, fill=BG_INPUT, outline=TEAL, w=2)
    d.text((1968, 1260), "+ Add Core Pair", font=F(FONT_SANS_B, 19), fill=TEAL)

    rr(d, (510, 1302, 2168, 1608), r=10, fill=BG_INPUT, outline=BORDER, w=2)
    # Table header
    d.rectangle((512, 1304, 2166, 1344), fill=(20, 28, 40))
    cols = [(526, "#"), (580, "Layer Name"), (960, "Type"), (1190, "Thick (mil)"),
            (1430, "Copper"), (1640, "Dk (Er)"), (1840, "tanδ"), (2004, "Symmetry")]
    for cx0, ch in cols:
        d.text((cx0, 1314), ch, font=F(FONT_MONO_B, 18), fill=SLATE_LT)

    stack_rows = [
        ("1", "L1 Top Signal (D+ / D-)", "Signal",  "1.40",  "1.0 oz", "—",    "—",     "✓ Matched L4", (224, 132, 56)),
        ("2", "Prepreg 1-2 (3313)",      "Prepreg", "4.80",  "—",      "3.87", "0.015", "✓ Matched PP34", (150, 168, 92)),
        ("3", "L2 GND Reference Plane",  "Plane",   "0.70",  "0.5 oz", "—",    "—",     "✓ Matched L3", (184, 98, 44)),
        ("4", "Core 2-3 (FR-4 Woven)",   "Core",    "48.20", "—",      "4.03", "0.015", "● Neutral Axis", (108, 134, 72)),
        ("5", "L3 PWR Plane",            "Plane",   "0.70",  "0.5 oz", "—",    "—",     "✓ Matched L2", (184, 98, 44)),
        ("6", "Prepreg 3-4 (3313)",      "Prepreg", "4.80",  "—",      "3.87", "0.015", "✓ Matched PP12", (150, 168, 92)),
        ("7", "L4 Bot Signal",           "Signal",  "1.40",  "1.0 oz", "—",    "—",     "✓ Matched L1", (224, 132, 56)),
    ]
    for ri, (n, nm, tp, th, cu, dk, td, sym, chip) in enumerate(stack_rows):
        ry = 1348 + ri * 37
        if ri % 2 == 1:
            d.rectangle((512, ry, 2166, ry + 36), fill=(14, 20, 30))
        d.rectangle((514, ry + 6, 520, ry + 30), fill=chip)
        d.text((528, ry + 7), n, font=F(FONT_MONO, 18), fill=SLATE)
        d.text((580, ry + 7), nm, font=F(FONT_MONO_B if tp in ("Signal", "Plane") else FONT_MONO, 18),
               fill=WHITE if tp in ("Signal", "Plane") else SLATE_LT)
        d.text((960, ry + 7), tp, font=F(FONT_MONO_B, 17), fill=chip)
        d.text((1206, ry + 7), th, font=F(FONT_MONO_B, 18), fill=TEAL if n == "2" else WHITE)
        d.text((1436, ry + 7), cu, font=F(FONT_MONO, 18), fill=GOLD if cu != "—" else SLATE_DK)
        d.text((1648, ry + 7), dk, font=F(FONT_MONO, 18), fill=WHITE if dk != "—" else SLATE_DK)
        d.text((1844, ry + 7), td, font=F(FONT_MONO, 18), fill=SLATE_LT if td != "—" else SLATE_DK)
        d.text((2004, ry + 7), sym, font=F(FONT_MONO_B, 16), fill=GREEN if "✓" in sym else CYAN)

    # ===================== CENTER PANEL 4: DUAL-AXIS SWEEP CHART (y = 1644 .. 2092) =====================
    # EXACT KNOWN PLOT COORDS FOR LIVE SCENE-3 SUB-PIXEL CROSSHAIR:
    #   PLOT_X0 = 604 (H=2.5 mil) .. PLOT_X1 = 2044 (H=16.0 mil)  -> 106.6667 px/mil
    #   PLOT_Y_BOT = 2028 (W=0 mil) .. PLOT_Y_TOP = 1744 (W=20.0 mil) -> 14.20 px/mil
    #   Right Y Axis Er_eff: 2.700 (y=2028) .. 2.800 (y=1744) -> 2840 px/unit
    rr(d, (486, 1644, 2192, 2092), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 1662), "Synthesized Trace Width W (mil) & Er_eff vs Prepreg Dielectric H (mil)",
           font=F(FONT_SANS_B, 22), fill=WHITE)
    rr(d, (1760, 1658, 2168, 1696), r=8, fill=BG_INPUT, outline=TEAL, w=2)
    d.text((1780, 1666), "Target 100 Ω · Diff Microstrip", font=F(FONT_MONO_B, 18), fill=TEAL)

    px0, px1, py_top, py_bot = 604, 2044, 1744, 2028
    # Horizontal grid + Left/Right Y labels
    for gi in range(5):
        gy = int(py_bot - gi * (py_bot - py_top) / 4.0)
        d.line((px0, gy, px1, gy), fill=(26, 36, 52), width=2)
        w_val = gi * 5
        er_val = 2.70 + gi * 0.025
        d.text((514, gy - 11), f"{w_val:2d} mil", font=F(FONT_MONO, 17), fill=TEAL)
        d.text((2056, gy - 11), f"{er_val:.3f}", font=F(FONT_MONO, 17), fill=GOLD)

    # Vertical grid + X labels
    for hv in [2.5, 4.8, 7.0, 9.0, 12.0, 16.0]:
        gx = int(round(px0 + (hv - 2.5) * (px1 - px0) / (16.0 - 2.5)))
        is_des = (abs(hv - 4.8) < 0.05)
        d.line((gx, py_top, gx, py_bot), fill=AMBER if is_des else (26, 36, 52), width=3 if is_des else 2)
        lbl = f"{hv:.1f}m"
        d.text((gx - 22, py_bot + 10), lbl, font=F(FONT_MONO_B if is_des else FONT_MONO, 17),
               fill=AMBER if is_des else SLATE)

    # Exact verified calcExtStackupPlanner curve data!
    pts_data = [
        (2.5, 4.46, 2.739), (3.5, 5.97, 2.763), (4.5, 7.28, 2.773),
        (4.8, 7.64, 2.774), (5.5, 8.45, 2.777), (7.0, 10.03, 2.778),
        (9.0, 11.96, 2.778), (12.0, 14.63, 2.777), (16.0, 18.00, 2.776),
    ]
    w_pts = [(int(round(px0 + (h - 2.5) * (px1 - px0) / 13.5)),
              int(round(py_bot - (wv / 20.0) * (py_bot - py_top)))) for (h, wv, _) in pts_data]
    er_pts = [(int(round(px0 + (h - 2.5) * (px1 - px0) / 13.5)),
               int(round(py_bot - ((ev - 2.70) / 0.10) * (py_bot - py_top)))) for (h, _, ev) in pts_data]

    d.line(w_pts, fill=TEAL, width=5)
    d.line(er_pts, fill=GOLD, width=5)
    for (x, y) in w_pts:
        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=TEAL, outline=WHITE, width=2)
    for (x, y) in er_pts:
        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=GOLD, outline=WHITE, width=2)

    # Legend
    d.line((1060, 2068, 1106, 2068), fill=TEAL, width=5)
    d.text((1116, 2056), "Solved Trace Width W (mil)", font=F(FONT_MONO_B, 17), fill=TEAL)
    d.line((1446, 2068, 1492, 2068), fill=GOLD, width=5)
    d.text((1502, 2056), "Effective Dielectric Er_eff", font=F(FONT_MONO_B, 17), fill=GOLD)

    # ===================== RIGHT TOP: EMBEDDED REAL 3D STACKUP VIEWPORT (2214,188 .. 3828,1696) =====================
    vp_box = (2214, 188, 3828, 1696)
    rr(d, vp_box, r=16, fill=(10, 15, 22), outline=BORDER, w=2)
    d.text((2244, 206), "3D Multi-Layer Stackup Cutaway, Symmetry & W/S Impedance", font=F(FONT_SANS_B, 23), fill=WHITE)
    rr(d, (3364, 202, 3804, 240), r=9, fill=(14, 42, 50), outline=TEAL, w=2)
    d.text((3384, 210), "100.00 Ω · W 7.64m · S 7.00m", font=F(FONT_MONO_B, 18), fill=TEAL)

    # Paste real C++17 PBR 3D Stackup render!
    vp_img = Image.open(os.path.join(WORKDIR, "app_vp_3d.ppm")).convert("RGB")
    vp_w, vp_h = 1580, 1340
    # Crop 16:9 slightly centered to fill cleanly without distortion
    target_ratio = vp_w / vp_h
    src_w, src_h = vp_img.size
    crop_w = int(src_h * target_ratio)
    cx0 = (src_w - crop_w) // 2
    vp_cropped = vp_img.crop((cx0, 0, cx0 + crop_w, src_h)).resize((vp_w, vp_h), Image.Resampling.LANCZOS)
    img.paste(vp_cropped, (2231, 256))

    # Crisp 3D Viewport toolbar badges over dark studio backdrop
    vx = 2254
    for lbl, act in [("ISO", True), ("TOP", False), ("FRONT", False), ("SIDE", False)]:
        rr(d, (vx, 276, vx + 86, 316), r=8, fill=(16, 46, 56) if act else (14, 20, 30),
           outline=TEAL if act else BORDER_HI, w=2)
        d.text((vx + 18, 286), lbl, font=F(FONT_MONO_B, 18), fill=TEAL if act else SLATE_LT)
        vx += 96

    # Bottom viewport controls bar
    d.rectangle((2231, 1602, 3811, 1684), fill=BG_HDR)
    bx = 2254
    for lbl, col in [("✓ Cutaway: ON", TEAL), ("≡ Explode Layers", GOLD), ("~ E/H Fields", CYAN), ("○ Orbit", SLATE_LT)]:
        bw = int(d.textlength(lbl, font=F(FONT_MONO_B, 19))) + 34
        rr(d, (bx, 1620, bx + bw, 1666), r=9, fill=BG_INPUT, outline=col, w=2)
        d.text((bx + 17, 1631), lbl, font=F(FONT_MONO_B, 19), fill=col)
        bx += bw + 16
    d.text((3460, 1632), "LMB Orbit · Scroll Zoom", font=F(FONT_MONO, 18), fill=SLATE)

    # ===================== RIGHT BOTTOM: DESIGN VERIFICATION & ENGINEERING CHECKS (2214,1712 .. 3828,2092) =====================
    rr(d, (2214, 1712, 3828, 2092), r=16, fill=BG_CARD, outline=BORDER, w=2)
    # 3 Release Header Strip Cards
    d.text((2244, 1730), "RELEASE SIGNAL", font=F(FONT_MONO, 16), fill=SLATE)
    d.text((2244, 1754), "PRE-CHECK OK", font=F(FONT_SANS_B, 28), fill=GREEN)
    d.text((2244, 1790), "IPC-2141 / Wadell Stackup Verified", font=F(FONT_SANS, 18), fill=SLATE_LT)

    d.line((2740, 1732, 2740, 1814), fill=BORDER, width=2)
    d.text((2770, 1730), "IMPEDANCE SYNTHESIS", font=F(FONT_MONO, 16), fill=SLATE)
    d.text((2770, 1754), "100.00 Ω  (0.00%)", font=F(FONT_MONO_B, 28), fill=TEAL)
    d.text((2770, 1790), "3σ Band: 92.80 – 107.20 Ω (±7.20%)", font=F(FONT_MONO, 17), fill=SLATE_LT)

    d.line((3320, 1732, 3320, 1814), fill=BORDER, width=2)
    d.text((3350, 1730), "SYMMETRY & REFLOW", font=F(FONT_MONO, 16), fill=SLATE)
    d.text((3350, 1754), "WARP RISK: LOW", font=F(FONT_SANS_B, 28), fill=GREEN)
    d.text((3350, 1790), "0.0% Cu Skew · 4.8m / 4.8m Diel", font=F(FONT_MONO, 17), fill=SLATE_LT)

    d.line((2240, 1832, 3802, 1832), fill=BORDER, width=2)
    d.text((2244, 1844), "DESIGN VERIFICATION & ENGINEERING CHECKS", font=F(FONT_SANS_B, 19), fill=SLATE_LT)
    d.text((3526, 1844), "JLCPCB 4L-3313 · 62 mil", font=F(FONT_MONO, 18), fill=SLATE)

    checks = [
        ("PASS", GREEN, (14, 42, 32),
         "Diff Microstrip Zdiff = 100.00 Ω (W = 7.64 mil, S = 7.00 mil) · 3σ PASS ±10%",
         "Bisection solver converged (+0.00% err). 3σ RSS envelope 92.80–107.20 Ω stays safely inside ±10% fab spec."),
        ("PASS", GREEN, (14, 42, 32),
         "Centerline Stack Symmetry Verified · Reflow Warp Risk: LOW (0% Copper Skew)",
         "Top Cu 1.5 oz = Bot Cu 1.5 oz · Prepreg 1-2 (4.8 mil) = Prepreg 3-4 (4.8 mil) · Symmetric around Core 2-3."),
        ("INFO", CYAN, (14, 34, 46),
         "Direct EDA Export Ready: Altium (.csv), KiCad (.json), Cadence & Fab Sign-Off",
         "Etch compensation (EF 2.5 -> +4.92 Ω) & sensitivity shares included in downloadable fabricator specification."),
    ]
    for ci, (tag, tcol, tbg, ctit, cdet) in enumerate(checks):
        cy = 1878 + ci * 68
        rr(d, (2240, cy, 3804, cy + 60), r=10, fill=BG_INPUT, outline=BORDER, w=2)
        rr(d, (2254, cy + 12, 2348, cy + 48), r=8, fill=tbg, outline=tcol, w=2)
        d.text((2272, cy + 19), tag, font=F(FONT_MONO_B, 19), fill=tcol)
        d.text((2368, cy + 9), ctit, font=F(FONT_SANS_B, 19), fill=WHITE)
        d.text((2368, cy + 34), cdet, font=F(FONT_SANS, 16), fill=SLATE)

    # ===================== BOTTOM STATUS BAR (y = 2112 .. 2160) =====================
    d.rectangle((0, 2112, W, H), fill=BG_HDR)
    d.line((0, 2112, W, 2112), fill=BORDER, width=2)
    d.text((24, 2124), "Stackup & Impedance Planner   |   Std: IPC-2141 / Wadell / Hammerstad-Jensen   |   4L 62.0 mil (1.57 mm)   |   JLCPCB 4L-3313",
           font=F(FONT_MONO, 19), fill=SLATE_LT)
    ft_r = "SMTInsider  ·  31 Modules  ·  Runs locally in browser"
    fw_r = int(d.textlength(ft_r, font=F(FONT_MONO_B, 19)))
    d.text((W - fw_r - 28, 2124), ft_r, font=F(FONT_MONO_B, 19), fill=TEAL)

    out_png = os.path.join(WORKDIR, "app_4k.png")
    img.save(out_png)
    # Also save 1280x720 preview jpg for fast visual inspection
    img.resize((1280, 720), Image.Resampling.LANCZOS).save(os.path.join(WORKDIR, "app_4k_prev.jpg"), quality=94)
    print(f"[render_ui_4k] Saved {out_png} ({W}x{H})")


if __name__ == "__main__":
    main()
