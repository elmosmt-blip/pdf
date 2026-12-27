#!/usr/bin/env python3
"""
Renders a true native 4K (3840x2160) pixel-faithful SMTInsider — IEC HV Creepage & Slots
UI master (/tmp/crp_vid/app_4k.png) with embedded real C++17 PBR 3D High-Voltage PCB Viewport.
100% engine-verified IEC 60664-1 / IEC 62368-1 telemetry.
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 3840, 2160
WORKDIR = "/tmp/crp_vid"

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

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

    mx = 24
    for lbl in ["File", "Program Function", "Tools", "Help"]:
        d.text((mx, 14), lbl, font=F(FONT_SANS, 22), fill=SLATE_LT)
        mx += int(d.textlength(lbl, font=F(FONT_SANS, 22))) + 46

    rx = 2900
    for lbl, col in [("Jump to Module  ⌘K", SLATE_LT), ("Pin A", SLATE_LT), ("A/B Compare", SLATE_LT),
                     ("Safety Report", TEAL), ("Share", SLATE_LT), ("Exit", SLATE)]:
        tw = int(d.textlength(lbl, font=F(FONT_SANS, 20))) + 28
        rr(d, (rx, 8, rx + tw, 44), r=8, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((rx + 14, 14), lbl, font=F(FONT_SANS, 20), fill=col)
        rx += tw + 14

    # Row 1 Domain Category Tabs — Safety, HV & EMI ACTIVE!
    cats = [("SI & High-Speed  10", False), ("Vias, HDI & BGA  4", False), ("Power & Thermal  5", False),
            ("Safety, HV & EMI  3", True), ("DFM & SMT  3", False), ("RF & Circuits  6", False)]
    cx = 22
    for lbl, act in cats:
        tw = int(d.textlength(lbl, font=F(FONT_SANS_B if act else FONT_SANS, 22))) + 40
        rr(d, (cx, 58, cx + tw, 108), r=10,
           fill=(16, 42, 50) if act else BG_CARD,
           outline=TEAL if act else BORDER, w=3 if act else 2)
        d.text((cx + 20, 70), lbl, font=F(FONT_SANS_B if act else FONT_SANS, 22), fill=TEAL if act else SLATE_LT)
        cx += tw + 16

    # Row 2 Module Tabs under Safety, HV & EMI (3 wide tabs)
    mods = [("Min Conductor Spacing (IPC-2221B)", False),
            ("IEC HV Creepage & Slots (60664-1 / 62368-1)", True),
            ("EMI Slot & Shield Can (CISPR 32)", False)]
    tx = 22
    mw_unit = (W - 44 - 2 * 18) // 3
    for lbl, act in mods:
        rr(d, (tx, 118, tx + mw_unit, 166), r=9,
           fill=(38, 32, 22) if act else BG_INPUT,
           outline=GOLD if act else BORDER, w=3 if act else 2)
        lw = int(d.textlength(lbl, font=F(FONT_SANS_B if act else FONT_SANS, 22)))
        d.text((tx + (mw_unit - lw) // 2, 129), lbl,
               font=F(FONT_SANS_B if act else FONT_SANS, 22), fill=GOLD if act else SLATE_LT)
        tx += mw_unit + 18

    # ===================== LEFT SIDEBAR (x = 12 .. 466) =====================
    rr(d, (12, 188, 466, 906), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((32, 208), "GLOBAL OPTIONS", font=F(FONT_SANS_B, 22), fill=SLATE_LT)
    d.text((328, 208), "IEC Metric", font=F(FONT_MONO_B, 19), fill=TEAL)
    rr(d, (32, 250, 236, 298), r=10, fill=BG_INPUT, outline=BORDER, w=2)
    d.text((92, 262), "Imperial", font=F(FONT_SANS, 21), fill=SLATE)
    rr(d, (244, 250, 446, 298), r=10, fill=(18, 44, 52), outline=TEAL, w=2)
    d.text((312, 262), "Metric", font=F(FONT_SANS_B, 21), fill=TEAL)

    fields_sb = [
        ("SAFETY COORDINATION STD", "IEC 60664-1 / 62368-1", 318),
        ("CTI Laminate Material", "Group IIIa (175–399 V)", 408),
        ("PCB Thickness  |  PD", "1.60 mm  |  PD2 Office", 498),
        ("Impulse Withstand U_imp", "4,000 Vpk (+1 Reinf)", 588),
        ("Altitude Derating k_alt", "2,000 m  |  1.00×", 678),
    ]
    for fl, fv, fy in fields_sb:
        d.text((32, fy), fl, font=F(FONT_SANS, 18), fill=SLATE)
        rr(d, (32, fy + 26, 446, fy + 74), r=9, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((48, fy + 38), fv, font=F(FONT_MONO, 20), fill=WHITE)

    rr(d, (32, 822, 240, 882), r=11, fill=GOLD, outline=WHITE, w=2)
    d.text((86, 838), "▶ Solve!", font=F(FONT_SANS_B, 24), fill=(16, 18, 22))
    rr(d, (254, 822, 446, 882), r=11, fill=BG_INPUT, outline=BORDER_HI, w=2)
    d.text((314, 838), "Print", font=F(FONT_SANS_B, 23), fill=WHITE)

    # LIVE TELEMETRY
    rr(d, (12, 922, 466, 1340), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((32, 942), "LIVE TELEMETRY", font=F(FONT_SANS_B, 22), fill=SLATE_LT)
    d.text((264, 944), "● CERTIFIED PASS", font=F(FONT_MONO_B, 17), fill=GREEN)
    telem = [
        ("REQ CLEARANCE", "3.00 mm", TEAL,  "ACT CLEARANCE", "5.00 mm", GREEN),
        ("REQ CREEPAGE",  "8.00 mm", AMBER, "ACT CREEPAGE",  "10.23 mm", GREEN),
        ("IMPULSE U_IMP", "4.00 kV", GOLD,  "ALTITUDE k_alt","1.00×",   WHITE),
        ("MIN SLOT X",    "1.00 mm", CYAN,  "SLOT GAIN",     "+5.23 mm", GREEN),
    ]
    for ri, (l1, v1, c1, l2, v2, c2) in enumerate(telem):
        ty = 988 + ri * 84
        rr(d, (28, ty, 234, ty + 72), r=10, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((40, ty + 9), l1, font=F(FONT_MONO, 15), fill=SLATE)
        d.text((40, ty + 35), v1, font=F(FONT_MONO_B, 22), fill=c1)
        rr(d, (244, ty, 450, ty + 72), r=10, fill=BG_INPUT, outline=BORDER, w=2)
        d.text((256, ty + 9), l2, font=F(FONT_MONO, 15), fill=SLATE)
        d.text((256, ty + 35), v2, font=F(FONT_MONO_B, 22), fill=c2)

    # SAFETY & CTI SPECIFICATION
    rr(d, (12, 1356, 466, 2092), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((32, 1376), "IEC ISOLATION AUDIT SPEC", font=F(FONT_SANS_B, 21), fill=SLATE_LT)
    spec_rows = [
        ("Active Preset",      "230V EU Mains Reinf", TEAL),
        ("Mains L-N Voltage",  "230 Vrms (OVC II)",   WHITE),
        ("Working Voltage",    "400 Vrms (566 Vpk)",  GOLD),
        ("Insulation Class",   "Reinforced (2× Crp)", AMBER),
        ("Pollution Degree",   "PD2 (Office / Lab)",  WHITE),
        ("CTI Material Group", "IIIa (Std FR-4)",     WHITE),
        ("Milled Air Slot",    "1.50 × 14.00 mm",     TEAL),
        ("IEC Groove Min X",   "1.00 mm (W >= X ✓)",  GREEN),
        ("Slot Overhang",      "4.00 mm each end",    WHITE),
        ("Copper-to-Slot Rim", "1.75 mm (DFM OK)",    GREEN),
        ("Bare PCB (No Slot)", "5.00 mm (FAIL -3mm)", CRIMSON),
        ("Telecom @ 5000m",    "k_alt 1.48× (5.33mm)",CYAN),
        ("800V EV Inverter",   "6.27 mm Clr / Crp",   GOLD),
        ("Ind. Drive PD3 Rib", "12.68 / 12.60 mm ✓",  GREEN),
    ]
    for si, (sk, sv, sc) in enumerate(spec_rows):
        sy = 1422 + si * 47
        d.line((28, sy + 40, 450, sy + 40), fill=(24, 34, 48), width=1)
        d.text((32, sy + 6), sk, font=F(FONT_SANS, 18), fill=SLATE)
        sw = int(d.textlength(sv, font=F(FONT_MONO_B, 17)))
        d.text((448 - sw, sy + 7), sv, font=F(FONT_MONO_B, 17), fill=sc)

    # ===================== CENTER PANEL 0: QUICK HV SAFETY PRESETS (y = 188 .. 300) =====================
    rr(d, (486, 188, 2192, 300), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 202), "CERTIFIED HIGH-VOLTAGE APPLICATION PRESETS (ONE-CLICK)", font=F(FONT_MONO_B, 18), fill=TEAL)
    presets = [
        ("✓ 230V EU Mains (OVC II Reinf)", True),
        ("Telecom PSU @ 5000m (62368-1)", False),
        ("800V DC EV Inverter (PD2)", False),
        ("400V Industrial Drive (PD3)", False),
    ]
    px = 510
    for pl, act in presets:
        pw = int(d.textlength(pl, font=F(FONT_MONO_B if act else FONT_MONO, 19))) + 34
        rr(d, (px, 236, px + pw, 282), r=10,
           fill=(16, 48, 56) if act else BG_INPUT, outline=TEAL if act else BORDER, w=3 if act else 2)
        d.text((px + 17, 248), pl, font=F(FONT_MONO_B if act else FONT_MONO, 19), fill=TEAL if act else SLATE_LT)
        px += pw + 14

    # ===================== CENTER PANEL 1: IEC SAFETY & ISOLATION PARAMETERS (y = 316 .. 826) =====================
    rr(d, (486, 316, 2192, 826), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 336), "IEC 60664-1 / IEC 62368-1 Safety & Isolation Parameters", font=F(FONT_SANS_B, 25), fill=WHITE)
    rr(d, (1894, 330, 2168, 372), r=10, fill=(14, 48, 34), outline=GREEN, w=3)
    d.text((1926, 340), "● CERTIFIED PASS", font=F(FONT_MONO_B, 20), fill=GREEN)

    # 8 Parameter Controls (4 x 2)
    pgrid = [
        ("Safety Standard",    "IEC 60664-1",     TEAL),
        ("Insulation Type",    "Reinforced",      AMBER),
        ("Overvoltage Cat.",   "OVC II",          WHITE),
        ("Pollution Degree",   "PD2 (Office/Lab)",WHITE),
        ("Mains Voltage",      "230 Vrms",        WHITE),
        ("Working Voltage",    "400 Vrms",        GOLD),
        ("CTI Material Group", "IIIa (175–399 V)",WHITE),
        ("Operating Altitude", "2,000 m (1.00×)", CYAN),
    ]
    cw = 400
    for idx, (pl, pv, pc) in enumerate(pgrid):
        ci, ri = idx % 4, idx // 4
        ix = 510 + ci * (cw + 18)
        iy = 388 + ri * 94
        d.text((ix, iy), pl, font=F(FONT_SANS, 18), fill=SLATE)
        rr(d, (ix, iy + 26, ix + cw, iy + 76), r=10, fill=BG_INPUT,
           outline=BORDER_HI if idx in (0, 1, 5, 7) else BORDER, w=2)
        d.text((ix + 16, iy + 39), pv, font=F(FONT_MONO_B, 21), fill=pc)

    # 4 Main Clearance / Creepage Verdict Cards
    kpis = [
        ("REQUIRED AIR CLEARANCE", "3.00 mm",  "U_imp = 4.00 kVpk (+1 Reinf Step)", TEAL,  (12, 38, 46)),
        ("ACTUAL AIR CLEARANCE",   "5.00 mm",  "PASS  +2.00 mm (+66.7% Margin)",    GREEN, (14, 44, 34)),
        ("REQUIRED CREEPAGE",      "8.00 mm",  "2× Basic (4.00 mm) · PD2 CTI IIIa", AMBER, (40, 32, 16)),
        ("ACTUAL CREEPAGE (SLOT)", "10.23 mm", "PASS  +2.23 mm (+27.9% · Detour)",  GREEN, (14, 44, 34)),
    ]
    kw = 400
    for idx, (kl, kv, ks, kc, kbg) in enumerate(kpis):
        kx = 510 + idx * (kw + 18)
        ky = 584
        rr(d, (kx, ky, kx + kw, ky + 132), r=12, fill=kbg, outline=kc, w=3)
        d.text((kx + 16, ky + 14), kl, font=F(FONT_MONO_B, 16), fill=SLATE_LT)
        d.text((kx + 16, ky + 44), kv, font=F(FONT_MONO_B, 36), fill=kc)
        d.text((kx + 16, ky + 96), ks, font=F(FONT_MONO, 15), fill=SLATE_LT)

    # Solder Mask Rule Warning Strip
    rr(d, (510, 734, 2168, 804), r=10, fill=(38, 28, 12), outline=AMBER, w=2)
    rr(d, (526, 750, 668, 788), r=7, fill=(64, 44, 14), outline=AMBER, w=2)
    d.text((542, 758), "IEC RULE", font=F(FONT_MONO_B, 18), fill=AMBER)
    d.text((688, 746), "Standard LPI Solder Mask does NOT count as solid insulation for IEC 60664-1 / 62368-1 creepage!",
           font=F(FONT_SANS_B, 20), fill=WHITE)
    d.text((688, 774), "Only qualified IEC 60664-3 Conformal Coating reduces microenvironment PD2 -> PD1 (lowering req. creepage to 3.00 mm).",
           font=F(FONT_SANS, 17), fill=GOLD)

    # ===================== CENTER PANEL 2: PCB GEOMETRY & MILLED AIR SLOT CHECK (y = 842 .. 1252) =====================
    rr(d, (486, 842, 2192, 1252), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 860), "PCB Isolation Geometry, Milled Air Slot & IEC Dimension X Compliance", font=F(FONT_SANS_B, 24), fill=WHITE)
    rr(d, (1862, 856, 2168, 894), r=9, fill=(14, 46, 34), outline=GREEN, w=2)
    d.text((1884, 864), "✓ SLOT W 1.50 >= X 1.00 mm", font=F(FONT_MONO_B, 17), fill=GREEN)

    # Left Sub-card: Geometry parameters
    rr(d, (510, 910, 1272, 1230), r=12, fill=BG_INPUT, outline=BORDER_HI, w=2)
    grows = [
        ("Barrier / Slot Type",   "Air Slot (Through-Cutout)", TEAL),
        ("Conductor Air Gap",     "5.00 mm  (196.9 mil)",      WHITE),
        ("HV Busbar Pad Length",  "6.00 mm  (236.2 mil)",      WHITE),
        ("Milled Slot Width W",   "1.50 mm  (IEC X >= 1.00mm)",GREEN),
        ("Milled Slot Length L",  "14.00 mm (Min Rec 11.48mm)",TEAL),
        ("Copper-to-Slot Margin", "1.75 mm  |  Overhang 4.0mm",GOLD),
    ]
    for gi, (gk, gv, gc) in enumerate(grows):
        gy = 928 + gi * 49
        d.line((530, gy + 41, 1252, gy + 41), fill=(24, 34, 48), width=1)
        d.text((532, gy + 9), gk, font=F(FONT_SANS, 19), fill=SLATE_LT)
        gw = int(d.textlength(gv, font=F(FONT_MONO_B, 19)))
        d.text((1250 - gw, gy + 9), gv, font=F(FONT_MONO_B, 19), fill=gc)

    # Right Sub-card: Barrier Strategy Comparison (Visual Bars!)
    rr(d, (1294, 910, 2168, 1230), r=12, fill=BG_INPUT, outline=BORDER_HI, w=2)
    d.text((1318, 926), "ISOLATION STRATEGY COMPARISON (REQ CREEPAGE = 8.00 mm)", font=F(FONT_MONO_B, 17), fill=CYAN)
    bars = [
        ("Bare PCB (No Slot)",         5.00, "5.00 mm  FAIL (-3.00)", CRIMSON),
        ("Narrow Slot (0.8mm < X)",    5.00, "5.00 mm  BRIDGED FAIL", CRIMSON),
        ("Milled Air Slot (1.5×14mm)", 10.23,"10.23 mm PASS (+2.23)", GREEN),
        ("3.0mm GPO-3 Rib (@ 5000m)",  10.23,"Clr 8.45 / Crp 10.23 ✓",TEAL),
    ]
    bx0, bx1 = 1624, 1916
    # Vertical 8.00 mm requirement reference line!
    x_req = int(bx0 + (bx1 - bx0) * (8.00 / 12.0))
    d.line((x_req, 962, x_req, 1188), fill=AMBER, width=3)
    d.text((x_req - 46, 1196), "8.00mm REQ", font=F(FONT_MONO_B, 14), fill=AMBER)

    for bi, (bl, bval, btxt, bcol) in enumerate(bars):
        by = 970 + bi * 54
        d.text((1318, by + 5), bl, font=F(FONT_MONO, 17), fill=WHITE if bi >= 2 else SLATE_LT)
        rr(d, (bx0, by + 4, bx1, by + 32), r=6, fill=(22, 30, 44), outline=BORDER, w=1)
        bw = int((bx1 - bx0) * min(1.0, bval / 12.0))
        rr(d, (bx0, by + 4, bx0 + bw, by + 32), r=6, fill=bcol)
        d.text((1930, by + 5), btxt, font=F(FONT_MONO_B, 16), fill=bcol)

    # ===================== CENTER PANEL 3: ALTITUDE DERATING TABLE A.2 (y = 1268 .. 1546) =====================
    rr(d, (486, 1268, 2192, 1546), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 1286), "High-Altitude Air Clearance Derating (IEC 60664-1 Table A.2 / 62368-1)", font=F(FONT_SANS_B, 23), fill=WHITE)
    d.text((1854, 1290), "Thin Air Reduces Breakdown", font=F(FONT_MONO, 17), fill=CYAN)

    alt_cols = [
        ("<= 2,000 m", "1.00×", "3.00 mm", "3.60 mm", False),
        ("3,000 m",    "1.14×", "3.42 mm", "4.10 mm", False),
        ("4,000 m",    "1.29×", "3.87 mm", "4.64 mm", False),
        ("5,000 m ★",  "1.48×", "4.44 mm", "5.33 mm", True),
        ("6,000 m",    "1.70×", "5.10 mm", "6.12 mm", False),
        ("8,000 m",    "2.25×", "6.75 mm", "8.10 mm", False),
    ]
    acw = 264
    for ai, (al, ak, ac1, ac2, ahi) in enumerate(alt_cols):
        ax = 510 + ai * (acw + 15)
        ay = 1336
        rr(d, (ax, ay, ax + acw, ay + 190), r=11,
           fill=(16, 42, 54) if ahi else BG_INPUT, outline=CYAN if ahi else BORDER, w=3 if ahi else 2)
        d.text((ax + 16, ay + 12), al, font=F(FONT_MONO_B, 20), fill=CYAN if ahi else WHITE)
        d.text((ax + 16, ay + 46), f"k_alt = {ak}", font=F(FONT_MONO_B, 24), fill=AMBER if ahi else GOLD)
        d.line((ax + 14, ay + 88, ax + acw - 14, ay + 88), fill=BORDER, width=2)
        d.text((ax + 16, ay + 100), f"60664-1: {ac1}", font=F(FONT_MONO, 17), fill=TEAL if ahi else SLATE_LT)
        d.text((ax + 16, ay + 134), f"62368-1: {ac2}", font=F(FONT_MONO_B, 17), fill=WHITE if ahi else SLATE)

    # ===================== CENTER PANEL 4: LIVE VOLTAGE SWEEP CHART (y = 1562 .. 2092) =====================
    # EXACT KNOWN PLOT COORDS FOR SCENE-3 SUB-PIXEL CROSSHAIR:
    #   PLOT_X0 = 604 (50 Vrms) .. PLOT_X1 = 2044 (1,000 Vrms)  -> 1440 / 950 px/Vrms
    #   PLOT_Y_BOT = 2028 (0.0 mm) .. PLOT_Y_TOP = 1672 (20.0 mm) -> 356 / 20.0 = 17.80 px/mm
    rr(d, (486, 1562, 2192, 2092), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((510, 1580), "Required Creepage & Clearance (mm) vs. Working Voltage (50–1,000 Vrms)",
           font=F(FONT_SANS_B, 23), fill=WHITE)
    rr(d, (1716, 1576, 2168, 1614), r=8, fill=BG_INPUT, outline=AMBER, w=2)
    d.text((1736, 1584), "Reinforced · PD2 · CTI IIIa · 2000m", font=F(FONT_MONO_B, 17), fill=AMBER)

    px0, px1, py_top, py_bot = 604, 2044, 1672, 2028
    # Horizontal grid + Left Y axis (0 .. 20 mm)
    for gi in range(5):
        gy = int(py_bot - gi * (py_bot - py_top) / 4.0)
        d.line((px0, gy, px1, gy), fill=(26, 36, 52), width=2)
        d.text((514, gy - 11), f"{gi * 5:2d} mm", font=F(FONT_MONO, 17), fill=SLATE_LT)

    # Vertical grid + X axis Voltage ticks
    for vv in [50, 230, 400, 630, 800, 1000]:
        gx = int(round(px0 + (vv - 50.0) * (px1 - px0) / 950.0))
        is_des = (vv == 400)
        d.line((gx, py_top, gx, py_bot), fill=AMBER if is_des else (26, 36, 52), width=3 if is_des else 2)
        d.text((gx - 28, py_bot + 10), f"{vv}V", font=F(FONT_MONO_B if is_des else FONT_MONO, 17),
               fill=AMBER if is_des else SLATE)

    # Dashed green reference line for Actual Milled Air-Slot Creepage (10.23 mm)!
    y_act = int(round(py_bot - (10.232 / 20.0) * (py_bot - py_top)))
    for dx in range(px0, px1, 24):
        d.line((dx, y_act, min(px1, dx + 13), y_act), fill=GREEN, width=3)
    d.text((px1 - 332, y_act - 26), "Actual Slot Creepage: 10.23 mm", font=F(FONT_MONO_B, 17), fill=GREEN)

    # Exact verified Node voltageSweep points!
    v_pts = [
        (50, 3.00, 3.00), (100, 3.00, 3.00), (150, 3.14, 3.00), (230, 4.60, 3.00),
        (320, 6.40, 3.00), (400, 8.00, 3.00), (500, 10.00, 3.00),
        (630, 12.60, 3.00), (800, 16.00, 3.00), (1000, 20.00, 3.00),
    ]
    crp_xy = [(int(round(px0 + (v - 50.0) * (px1 - px0) / 950.0)),
               int(round(py_bot - (c / 20.0) * (py_bot - py_top)))) for (v, c, _) in v_pts]
    clr_xy = [(int(round(px0 + (v - 50.0) * (px1 - px0) / 950.0)),
               int(round(py_bot - (cl / 20.0) * (py_bot - py_top)))) for (v, _, cl) in v_pts]

    d.line(clr_xy, fill=CYAN, width=5)
    d.line(crp_xy, fill=AMBER, width=5)
    for (x, y) in crp_xy:
        d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=AMBER, outline=WHITE, width=2)
    for (x, y) in clr_xy:
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=CYAN, outline=WHITE, width=2)

    # Legend
    d.line((880, 2068, 926, 2068), fill=AMBER, width=5)
    d.text((936, 2056), "Req. Reinforced Creepage (mm)", font=F(FONT_MONO_B, 17), fill=AMBER)
    d.line((1330, 2068, 1376, 2068), fill=CYAN, width=5)
    d.text((1386, 2056), "Req. Air Clearance (mm)", font=F(FONT_MONO_B, 17), fill=CYAN)

    # ===================== RIGHT TOP: EMBEDDED REAL 3D HV ISOLATION VIEWPORT (2214,188 .. 3828,1696) =====================
    rr(d, (2214, 188, 3828, 1696), r=16, fill=(10, 15, 22), outline=BORDER, w=2)
    d.text((2244, 206), "3D High-Voltage PCB Isolation, Milled Air Slot & Clearance/Creepage", font=F(FONT_SANS_B, 22), fill=WHITE)
    rr(d, (3318, 202, 3804, 240), r=9, fill=(14, 42, 50), outline=TEAL, w=2)
    d.text((3338, 210), "Clr 5.00 mm · Crp 10.23 mm · PASS", font=F(FONT_MONO_B, 18), fill=TEAL)

    vp_img = Image.open(os.path.join(WORKDIR, "app_vp_3d.ppm")).convert("RGB")
    vp_w, vp_h = 1580, 1340
    src_w, src_h = vp_img.size
    crop_w = int(src_h * (vp_w / vp_h))
    cx0 = (src_w - crop_w) // 2
    vp_cropped = vp_img.crop((cx0, 0, cx0 + crop_w, src_h)).resize((vp_w, vp_h), Image.Resampling.LANCZOS)
    img.paste(vp_cropped, (2231, 256))

    vx = 2254
    for lbl, act in [("ISO", True), ("TOP", False), ("FRONT", False), ("SIDE", False)]:
        rr(d, (vx, 276, vx + 86, 316), r=8, fill=(16, 46, 56) if act else (14, 20, 30),
           outline=TEAL if act else BORDER_HI, w=2)
        d.text((vx + 18, 286), lbl, font=F(FONT_MONO_B, 18), fill=TEAL if act else SLATE_LT)
        vx += 96

    d.rectangle((2231, 1602, 3811, 1684), fill=BG_HDR)
    bx = 2254
    for lbl, col in [("✓ Air Slot: ON", TEAL), ("~ Clearance Arc", CYAN), ("≡ Creepage Detour", AMBER), ("○ Barrier Rib", SLATE_LT)]:
        bw = int(d.textlength(lbl, font=F(FONT_MONO_B, 19))) + 34
        rr(d, (bx, 1620, bx + bw, 1666), r=9, fill=BG_INPUT, outline=col, w=2)
        d.text((bx + 17, 1631), lbl, font=F(FONT_MONO_B, 19), fill=col)
        bx += bw + 16
    d.text((3460, 1632), "LMB Orbit · Scroll Zoom", font=F(FONT_MONO, 18), fill=SLATE)

    # ===================== RIGHT BOTTOM: DESIGN VERIFICATION & SAFETY AUDIT (2214,1712 .. 3828,2092) =====================
    rr(d, (2214, 1712, 3828, 2092), r=16, fill=BG_CARD, outline=BORDER, w=2)
    d.text((2244, 1730), "SAFETY AUDIT SIGNAL", font=F(FONT_MONO, 16), fill=SLATE)
    d.text((2244, 1754), "CERTIFIED PASS", font=F(FONT_SANS_B, 28), fill=GREEN)
    d.text((2244, 1790), "IEC 60664-1 Reinforced Verified", font=F(FONT_SANS, 18), fill=SLATE_LT)

    d.line((2760, 1732, 2760, 1814), fill=BORDER, width=2)
    d.text((2790, 1730), "AIR CLEARANCE", font=F(FONT_MONO, 16), fill=SLATE)
    d.text((2790, 1754), "5.00 / 3.00 mm", font=F(FONT_MONO_B, 28), fill=CYAN)
    d.text((2790, 1790), "U_imp 4.00 kV · Margin +66.7%", font=F(FONT_MONO, 17), fill=SLATE_LT)

    d.line((3310, 1732, 3310, 1814), fill=BORDER, width=2)
    d.text((3340, 1730), "SURFACE CREEPAGE", font=F(FONT_MONO, 16), fill=SLATE)
    d.text((3340, 1754), "10.23 / 8.00 mm", font=F(FONT_MONO_B, 28), fill=GREEN)
    d.text((3340, 1790), "Slot Gain +5.23 mm · W >= X OK", font=F(FONT_MONO, 17), fill=SLATE_LT)

    d.line((2240, 1832, 3802, 1832), fill=BORDER, width=2)
    d.text((2244, 1844), "DESIGN VERIFICATION & IEC COMPLIANCE CHECKS", font=F(FONT_SANS_B, 19), fill=SLATE_LT)
    d.text((3466, 1844), "230V EU Mains · 400 Vrms", font=F(FONT_MONO, 18), fill=SLATE)

    checks = [
        ("PASS", GREEN, (14, 42, 32),
         "Air Clearance 5.00 mm >= 3.00 mm Required (U_imp 4.0 kVpk · 2,000 m)",
         "Direct air path across 1.50 mm slot clears OVC II Reinforced impulse requirement with +2.00 mm margin."),
        ("PASS", GREEN, (14, 42, 32),
         "Surface Creepage 10.23 mm >= 8.00 mm Required (Air Slot Detour Valid)",
         "Slot width 1.50 mm >= IEC groove X (1.00 mm at PD2). Detour around 14 mm slot adds +5.23 mm over bare PCB."),
        ("INFO", AMBER, (42, 30, 12),
         "Solder Mask Non-Insulating Rule & High-Altitude Scaling Checked",
         "Standard LPI mask excluded from creepage. Ready for UL / TUV / CE pre-compliance documentation."),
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
    d.text((24, 2124), "IEC HV Creepage & Slots   |   Std: IEC 60664-1 / IEC 62368-1   |   400 Vrms Reinforced · PD2 · CTI IIIa   |   Certified PASS",
           font=F(FONT_MONO, 19), fill=SLATE_LT)
    ft_r = "SMTInsider  ·  31 Modules  ·  Runs locally in browser"
    fw_r = int(d.textlength(ft_r, font=F(FONT_MONO_B, 19)))
    d.text((W - fw_r - 28, 2124), ft_r, font=F(FONT_MONO_B, 19), fill=TEAL)

    out_png = os.path.join(WORKDIR, "app_4k.png")
    img.save(out_png)
    img.resize((1280, 720), Image.Resampling.LANCZOS).save(os.path.join(WORKDIR, "app_4k_prev.jpg"), quality=94)
    print(f"[render_ui_4k] Saved {out_png} ({W}x{H})")


if __name__ == "__main__":
    main()
