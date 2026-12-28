#!/usr/bin/env python3
"""
Generate 4K Gerber PCB UV textures + QFN-32 top/bottom exposed-paddle textures +
shielded power inductor (2R2) & 0603 resistor laser-marking textures for the
SMTInsider Cinema-CAD v3 Thermal Pad Reel.
"""

import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = "/tmp/therm_tex"
os.makedirs(OUT_DIR, exist_ok=True)

# Real 4-Layer Buck Converter PCB footprint: 36.0 mm (X: -18..+18) x 24.0 mm (Z: -12..+12)
TW, TH = 2048, 1365
BX_MIN, BX_MAX = -18.0, 18.0
BZ_MIN, BZ_MAX = -12.0, 12.0

def w2px(x, z):
    return (x - BX_MIN) / (BX_MAX - BX_MIN) * TW, (z - BZ_MIN) / (BZ_MAX - BZ_MIN) * TH

def mm2px(d):
    return d * (TW / (BX_MAX - BX_MIN))

F_INTER_B = "/tmp/ttf/Inter-Bold.ttf"
F_MONO_B  = "/tmp/ttf/JetBrainsMono-Bold.ttf"
F_MONO_M  = "/tmp/ttf/JetBrainsMono-Medium.ttf"

def draw_pad(da, dh, dm, cx, cz, wx, wz, gold=(228, 186, 76)):
    x0, y0 = w2px(cx - wx / 2, cz - wz / 2)
    x1, y1 = w2px(cx + wx / 2, cz + wz / 2)
    pm = max(2, int(round(mm2px(0.08))))
    da.rounded_rectangle((x0 - pm, y0 - pm, x1 + pm, y1 + pm), radius=4, fill=(22, 76, 46))
    da.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=gold)
    dh.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=236)
    dm.rounded_rectangle((x0, y0, x1, y1), radius=3, fill=255)

def draw_via(da, dh, dm, cx, cz, rp_mm, rh_mm, gold=(228, 186, 76)):
    px, py = w2px(cx, cz)
    rp, rh = mm2px(rp_mm), mm2px(rh_mm)
    rc = rp + mm2px(0.09)
    da.ellipse((px - rc, py - rc, px + rc, py + rc), fill=(22, 76, 46))
    da.ellipse((px - rp, py - rp, px + rp, py + rp), fill=gold)
    dh.ellipse((px - rp, py - rp, px + rp, py + rp), fill=238)
    dm.ellipse((px - rp, py - rp, px + rp, py + rp), fill=255)
    da.ellipse((px - rh, py - rh, px + rh, py + rh), fill=(16, 20, 18))
    dh.ellipse((px - rh, py - rh, px + rh, py + rh), fill=20)
    dm.ellipse((px - rh, py - rh, px + rh, py + rh), fill=0)

def draw_trace(da, dh, pts_mm, w_mm, col=(49, 142, 90)):
    pts = [w2px(x, z) for x, z in pts_mm]
    wpx = max(2, int(round(mm2px(w_mm))))
    da.line(pts, fill=col, width=wpx, joint="curve")
    dh.line(pts, fill=198, width=wpx, joint="curve")
    r = wpx // 2
    for px, py in pts:
        da.ellipse((px - r, py - r, px + r, py + r), fill=col)
        dh.ellipse((px - r, py - r, px + r, py + r), fill=198)

def draw_copper_pour(da, dh, x0, z0, x1, z1, col=(46, 134, 84)):
    p0, p1 = w2px(x0, z0), w2px(x1, z1)
    da.rounded_rectangle((p0[0], p0[1], p1[0], p1[1]), radius=26, fill=col)
    dh.rounded_rectangle((p0[0], p0[1], p1[0], p1[1]), radius=26, fill=176)

def build_pcb_top():
    # Rich satin emerald solder mask base (gerber.files luxury tone!)
    albedo = Image.new("RGB", (TW, TH), (31, 100, 62))
    height = Image.new("L", (TW, TH), 116)
    metal  = Image.new("L", (TW, TH), 0)
    da, dh, dm = ImageDraw.Draw(albedo), ImageDraw.Draw(height), ImageDraw.Draw(metal)

    # Heavy 2 oz Power Copper Pours embossed under green solder mask (VIN left, SW mid-right, VOUT far-right, GND top/bot!)
    draw_copper_pour(da, dh, -16.2, -5.2, -3.6,  5.2, (46, 136, 85))  # VIN heavy copper pour
    draw_copper_pour(da, dh,   3.2, -4.4,  8.8,  4.4, (49, 142, 90))  # SW switch-node pour to L1
    draw_copper_pour(da, dh,  11.8, -5.6, 16.2,  5.6, (46, 136, 85))  # VOUT output rail pour
    draw_copper_pour(da, dh, -12.5, -10.5, 12.5, -6.2, (40, 122, 76)) # Top GND copper pour
    draw_copper_pour(da, dh, -12.5,   6.2, 12.5, 10.5, (40, 122, 76)) # Bottom GND copper pour

    # Feedback & gate-drive precision traces around U1 (0, 0)
    draw_trace(da, dh, [(-1.4, -3.0), (-1.4, -6.8), (-4.2, -6.8)], 0.30)
    draw_trace(da, dh, [(-0.7, -3.0), (-0.7, -7.8), ( 3.2, -7.8)], 0.30)
    draw_trace(da, dh, [( 0.7, -3.0), ( 0.7, -7.8), ( 5.5, -7.8)], 0.30)
    draw_trace(da, dh, [(-0.7,  3.0), (-0.7,  7.4), (-4.5,  7.4)], 0.30)
    draw_trace(da, dh, [( 0.7,  3.0), ( 0.7,  7.4), ( 4.2,  7.4)], 0.30)
    draw_trace(da, dh, [( 2.9,  0.0), ( 6.5,  0.0)], 0.85)  # Wide SW trace to Inductor L1
    draw_trace(da, dh, [(-6.2,  0.0), (-2.9,  0.0)], 0.85)  # Wide VIN feed from input caps

    # ------------------------------------------------------------------
    # HERO U1 QFN-32 LAND PATTERN at exact board center (0.0, 0.0)!
    # ------------------------------------------------------------------
    # Exposed Gold ENIG Thermal Pad (3.4 x 3.4 mm) right at center (0, 0)!
    draw_pad(da, dh, dm, 0.0, 0.0, 3.45, 3.45, gold=(234, 190, 76))

    # 32 QFN-32 perimeter gold ENIG pads (8 per side, 0.50 mm pitch around 5.0 x 5.0 mm body!)
    for i in range(8):
        off = -1.75 + i * 0.50
        draw_pad(da, dh, dm, -2.75, off, 0.72, 0.27)
        draw_pad(da, dh, dm,  2.75, off, 0.72, 0.27)
        draw_pad(da, dh, dm, off, -2.75, 0.27, 0.72)
        draw_pad(da, dh, dm, off,  2.75, 0.27, 0.72)

    # Shielded Power Inductor L1 (2R2, centered at (9.4, 0.0), body 6.2 x 6.2 mm)
    draw_pad(da, dh, dm,  6.8, 0.0, 1.8, 4.4)
    draw_pad(da, dh, dm, 12.0, 0.0, 1.8, 4.4)

    # Input Ceramic MLCC Bulk Caps C1, C2 (left of U1 at (-8.8, -2.0) and (-8.8, 2.0))
    for cx, cz in [(-8.8, -2.1), (-8.8, 2.1), (-12.4, -2.1), (-12.4, 2.1)]:
        draw_pad(da, dh, dm, cx, cz - 1.15, 1.55, 0.82)
        draw_pad(da, dh, dm, cx, cz + 1.15, 1.55, 0.82)

    # Output Bulk MLCC Caps C5, C6 (far right at (14.4, -2.1) & (14.4, 2.1))
    for cx, cz in [(14.4, -2.1), (14.4, 2.1)]:
        draw_pad(da, dh, dm, cx, cz - 1.15, 1.55, 0.82)
        draw_pad(da, dh, dm, cx, cz + 1.15, 1.55, 0.82)

    # 0603 Feedback & Bootstrap Resistors R1..R4 above U1
    for rx, rz in [(-4.8, -7.8), (-1.6, -7.8), (2.2, -7.8), (5.4, -7.8)]:
        draw_pad(da, dh, dm, rx - 0.72, rz, 0.62, 0.90)
        draw_pad(da, dh, dm, rx + 0.72, rz, 0.62, 0.90)

    # GND Stitching Via Fence (clean spacing, 0 silkscreen overlap!)
    gnd_vias = [
        (-10.6, -7.8), (-7.8, -7.8), (8.6, -7.8), (11.6, -7.8),
        (-10.6,  7.8), (-7.8,  7.8), (-4.4,  7.8), (11.8,  7.8),
        (-5.6,  -4.2), (-5.6,  4.2), ( 4.6, -4.6), ( 4.6,  4.6),
    ]
    for vx, vz in gnd_vias:
        draw_via(da, dh, dm, vx, vz, 0.42, 0.18)

    # 4 Corner Mounting Holes (large ENIG gold rings)
    for mx in (-15.8, 15.8):
        for mz in (-9.8, 9.8):
            draw_via(da, dh, dm, mx, mz, 1.38, 0.78)

    # Crisp White Silkscreen Legends
    f_lg = ImageFont.truetype(F_INTER_B, 54)
    f_md = ImageFont.truetype(F_MONO_B, 30)
    f_sm = ImageFont.truetype(F_MONO_B, 24)
    silk = (238, 243, 239)

    def put_silk(x, z, txt, fnt=f_sm):
        px, py = w2px(x, z)
        da.text((px, py), txt, font=fnt, fill=silk)
        dh.text((px, py), txt, font=fnt, fill=168)

    # Pin-1 dot for U1
    p1x, p1y = w2px(-3.4, -3.4)
    da.ellipse((p1x - 9, p1y - 9, p1x + 9, p1y + 9), fill=silk)
    put_silk(-4.4, -4.8, "U1", f_md)
    put_silk( 8.6, -4.8, "L1", f_md)
    put_silk(-9.4, -4.9, "C1", f_sm)
    put_silk(-9.4,  4.3, "C2", f_sm)
    put_silk(-13.0,-4.9, "C3", f_sm)
    put_silk(-13.0, 4.3, "C4", f_sm)
    put_silk(13.8, -4.9, "C5", f_sm)
    put_silk(13.8,  4.3, "C6", f_sm)
    put_silk(-5.3, -9.8, "R1", f_sm)
    put_silk(-2.1, -9.8, "R2", f_sm)
    put_silk( 1.7, -9.8, "R3", f_sm)
    put_silk( 4.9, -9.8, "R4", f_sm)
    put_silk(-15.6, -0.5, "VIN", f_sm)
    put_silk(15.2, -6.8, "VOUT", f_sm)

    # Clean bottom-right board legend
    put_silk(0.8, 7.0, "SMTINSIDER", f_lg)
    put_silk(0.9, 8.6, "BUCK 5V/3A   REV 3.1", f_sm)

    height_s = height.filter(ImageFilter.GaussianBlur(radius=1.4))
    with open(os.path.join(OUT_DIR, "pcb_top_albedo.rgb"), "wb") as f: f.write(albedo.tobytes())
    with open(os.path.join(OUT_DIR, "pcb_top_height.gray"), "wb") as f: f.write(height_s.tobytes())
    with open(os.path.join(OUT_DIR, "pcb_top_metal.gray"), "wb") as f: f.write(metal.tobytes())
    albedo.resize((1024, 682), Image.LANCZOS).save(os.path.join(OUT_DIR, "preview_therm_pcb.jpg"), quality=92)
    print("Saved 4K Thermal Pad PCB Gerber maps ->", OUT_DIR)

def build_component_textures():
    # 1. QFN-32 Top Laser-Etched Epoxy Package (512x512)
    im = Image.new("RGB", (512, 512), (24, 26, 28))
    d = ImageDraw.Draw(im)
    d.rectangle((14, 14, 498, 498), outline=(36, 40, 42), width=4)
    d.ellipse((54, 54, 92, 92), fill=(14, 16, 17), outline=(62, 66, 69), width=3)
    f1 = ImageFont.truetype(F_INTER_B, 82)
    f2 = ImageFont.truetype(F_MONO_M, 38)
    f3 = ImageFont.truetype(F_MONO_M, 32)
    for txt, y, fnt, col in [
        ("TPS54",     142, f1, (212, 218, 214)),
        ("5V 3A REG", 250, f2, (150, 158, 154)),
        ("2.5W QFN",  310, f3, (132, 140, 136)),
        ("2642 A",    370, f3, (108, 115, 112)),
    ]:
        tw = d.textlength(txt, font=fnt)
        d.text(((512 - tw) / 2, y), txt, font=fnt, fill=col)
    with open(os.path.join(OUT_DIR, "qfn_top.rgb"), "wb") as f: f.write(im.tobytes())

    # 2. QFN-32 UNDERSIDE Texture (512x512) — Gleaming Gold Exposed Thermal Paddle + 32 Leadframe Pads!
    imb = Image.new("RGB", (512, 512), (28, 30, 32))
    db = ImageDraw.Draw(imb)
    # Central exposed metallic copper-gold thermal pad (68% of package width = 3.4 / 5.0 mm!)
    db.rounded_rectangle((90, 90, 422, 422), radius=14, fill=(228, 186, 80))
    # Subtle Pin-1 chamfer corner on exposed thermal pad (real JEDEC QFN detail!)
    db.polygon([(90, 90), (138, 90), (90, 138)], fill=(28, 30, 32))
    # 32 bright metallic perimeter leadframe contact pads along all 4 edges
    for i in range(8):
        pos = int(84 + i * 49)
        db.rounded_rectangle((pos - 11, 10, pos + 11, 56), radius=5, fill=(216, 220, 224))
        db.rounded_rectangle((pos - 11, 456, pos + 11, 502), radius=5, fill=(216, 220, 224))
        db.rounded_rectangle((10, pos - 11, 56, pos + 11), radius=5, fill=(216, 220, 224))
        db.rounded_rectangle((456, pos - 11, 502, pos + 11), radius=5, fill=(216, 220, 224))
    with open(os.path.join(OUT_DIR, "qfn_bot.rgb"), "wb") as f: f.write(imb.tobytes())

    # 3. Shielded Power Inductor L1 Top Texture ("2R2", 256x256 molded dark iron-powder ferrite!)
    iml = Image.new("RGB", (256, 256), (34, 37, 40))
    dl = ImageDraw.Draw(iml)
    dl.rounded_rectangle((10, 10, 246, 246), radius=24, outline=(52, 56, 60), width=5)
    fl = ImageFont.truetype(F_INTER_B, 86)
    tw = dl.textlength("2R2", font=fl)
    dl.text(((256 - tw) / 2, 76), "2R2", font=fl, fill=(198, 204, 200))
    with open(os.path.join(OUT_DIR, "ind_2r2.rgb"), "wb") as f: f.write(iml.tobytes())

    # 4. 0603 Feedback Resistor ("100K", 256x128)
    imr = Image.new("RGB", (256, 128), (22, 24, 26))
    dr = ImageDraw.Draw(imr)
    fr = ImageFont.truetype(F_MONO_B, 66)
    tw = dr.textlength("100K", font=fr)
    dr.text(((256 - tw) / 2, 26), "100K", font=fr, fill=(235, 238, 236))
    with open(os.path.join(OUT_DIR, "smd_100k.rgb"), "wb") as f: f.write(imr.tobytes())
    print("Saved QFN top/bottom + 2R2 inductor + 100K textures ->", OUT_DIR)

if __name__ == "__main__":
    build_pcb_top()
    build_component_textures()
