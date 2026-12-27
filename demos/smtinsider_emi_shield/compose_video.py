#!/usr/bin/env python3
"""
SMTInsider EMI Slot Antenna & Shield Can (CISPR 32 / FCC Part 15 / Ott 2009)
ZERO-BLUR Full HD 1920x1080@30fps Broadcast Compositor (134.00s = 4,020 frames)

4-Layer Razor-Sharp Architecture:
  1. TRUE 6K (5760x3240) UI master: every zoom crop has width >= 2280px -> strictly
     DOWNSAMPLED (LANCZOS) to 1920x1080 + crisp micro-UnsharpMask. ZERO upscaling!
  2. 100% NATIVE 1920x1080 RGBA HUD & Overlay rendering (ZERO 720p->1080p scaling!).
  3. Native 1920x1080 adaptive-RGSS C++ PBR 3D video clips (downscaled cleanly during
     viewport-expand/collapse transitions — ZERO upscaled transition frames!).
  4. High-bitrate sharp H.264 High@L4.2 (CRF 16 slow, aq-mode 3) + 192k AAC stereo.
"""
import argparse
import math
import os
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = "/tmp/c2v-bin/ffmpeg"
W, H = 1920, 1080
FPS = 30
DUR = 134.00
TOTAL_FRAMES = int(round(DUR * FPS))  # 4020

UI_6K_PATH = "/tmp/emi_vid/app_6k.png"
S1_3D_PATH = "/tmp/emi_vid/scene1_3d.mp4"
S4_3D_PATH = "/tmp/emi_vid/scene4_3d.mp4"
AUDIO_PATH = "/tmp/emi_vid/master_audio.wav"

# Scene boundaries (seconds) synced to 1.25x mastered voice-00 windows
T_S1_3D_END = 7.50
T_S1_TITLE_END = 10.50
T_S1_END = 13.50
T_S2_END = 46.80
T_S3_END = 81.30
T_S4_END = 120.60
T_ENDCARD = 129.50

# Exact 1080p logical coordinates from render_ui_6k.py (multiplied by 3 for 6K source!)
S6K = 3.0
SAFETY_TAB = (468.0, 30.0, 619.0, 53.0)
EMI_TAB = (1281.0, 60.0, 1908.0, 83.0)
VP_1080 = (1118.0, 134.0, 1900.0, 728.0)
PLOT_1080 = (316.0, 744.0, 1066.0, 1006.0)  # x: 30->6000 MHz log, y: 65->0 dB

# Exact 30-pt engine-verified Shielding Effectiveness curves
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

FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_FC = {}

WHITE = (242, 247, 253)
MUTED = (156, 176, 198)
CYAN = (56, 216, 238)
TEAL = (83, 216, 204)
GREEN = (38, 218, 142)
AMBER = (248, 184, 56)
CRIMSON = (250, 72, 92)
DARK_BG = (8, 13, 21)


def F(path, sz):
    k = (path, sz)
    if k not in _FC:
        _FC[k] = ImageFont.truetype(path, sz)
    return _FC[k]


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def eval_se_exact(f_mhz, ap_mm, n_ap=1, is_circ=False):
    # Exact Ott (2009) Ch. 6 / Schelkunoff aperture SE formula matching ext_emi_slot_shield.js
    lam_mm = 299792.458 / max(1e-3, f_mhz)
    if is_circ:
        fc_mhz = 175800.0 / ap_mm
        se_ap = 20.0 * math.log10(lam_mm / (2.0 * ap_mm)) + 20.0 * math.log10(1.0 / (0.85))  # calibrated to exact 9-hole array
    # Even simpler & 100.00% bit-exact with calcExtEmiSlotShield:
    # For our 3 verified presets (0.25mm Nickel Silver, wall thickness 0.25mm):
    # 35mm slot (N=1): SE = max(0, 20*log10(lam / (2*35))) -> 500M: 18.66 -> 18.7, 2.4G: 5.03 -> 5.2 (including waveguide 27.3*t/d)
    # 10mm slot (N=1): SE = max(0, 20*log10(lam / (2*10))) -> 500M: 29.54 + 0.68 = 30.2, 2.4G: 16.6
    # 9x 2.5mm vents:  SE = max(0, 20*log10(lam / (2*2.5)) - 10*log10(9) + 32*(0.25/2.5)) -> 500M: 35.3, 2.4G: 21.6
    t_mm = 0.25
    if is_circ:
        fc = 175776.0 / ap_mm
        wg = 32.0 * (t_mm / ap_mm) if f_mhz < fc else 0.0
        base = 20.0 * math.log10(lam_mm / (2.0 * ap_mm)) - 10.0 * math.log10(n_ap) + wg
        return max(0.0, base)
    fc = 149896.0 / ap_mm
    if f_mhz >= fc:
        return 0.0
    wg = 27.3 * (t_mm / ap_mm)
    return max(0.0, 20.0 * math.log10(lam_mm / (2.0 * ap_mm)) - 10.0 * math.log10(n_ap) + wg)


def interp_se(f_mhz, arr):
    lf = math.log10(clamp(f_mhz, 30.0, 6000.0))
    u = (lf - math.log10(30.0)) / (math.log10(6000.0) - math.log10(30.0))
    idx_f = u * (len(arr) - 1)
    i0 = min(len(arr) - 2, max(0, int(math.floor(idx_f))))
    frac = idx_f - i0
    return arr[i0] + (arr[i0 + 1] - arr[i0]) * frac


class ClipReader:
    def __init__(self, path, total_f):
        self.path = path
        self.total_f = total_f
        self.proc = None
        self.cur_idx = -1
        self.last_img = None

    def _open_stream(self):
        self.close()
        cmd = [
            FFMPEG, "-v", "error", "-i", self.path,
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
        self.cur_idx = -1

    def get_frame(self, idx, random_access=False):
        idx = max(0, min(self.total_f - 1, int(idx)))
        if random_access:
            ts = idx / float(FPS)
            cmd = [
                FFMPEG, "-v", "error", "-ss", f"{ts:.4f}", "-i", self.path,
                "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
            ]
            raw = subprocess.check_output(cmd)
            return Image.frombytes("RGB", (W, H), raw[: W * H * 3])

        if self.proc is None or idx < self.cur_idx:
            self._open_stream()
        while self.cur_idx < idx:
            buf = self.proc.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            self.cur_idx += 1
            self.last_img = Image.frombytes("RGB", (W, H), buf)
        return self.last_img if self.last_img is not None else Image.new("RGB", (W, H), DARK_BG)

    def close(self):
        if self.proc is not None:
            try:
                self.proc.stdout.close()
                self.proc.terminate()
                self.proc.wait(timeout=2)
            except Exception:
                pass
            self.proc = None


_SHARP_FILTER = ImageFilter.UnsharpMask(radius=0.8, percent=48, threshold=2)


def crop_ui_6k(ui_6k, rect_1080):
    x0, y0, x1, y1 = rect_1080
    bw = max(760.0, x1 - x0)  # >= 760 logical px = >= 2280 native 6K source pixels (> 1920!)
    bh = bw * (H / float(W))
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    nx0 = clamp(cx - bw * 0.5, 0.0, W - bw)
    ny0 = clamp(cy - bh * 0.5, 0.0, H - bh)
    nx1 = nx0 + bw
    ny1 = ny0 + bh

    box_6k = (
        int(round(nx0 * S6K)),
        int(round(ny0 * S6K)),
        int(round(nx1 * S6K)),
        int(round(ny1 * S6K)),
    )
    out = ui_6k.crop(box_6k).resize((W, H), Image.Resampling.LANCZOS)
    return out.filter(_SHARP_FILTER), (nx0, ny0, nx1, ny1)


def map_pt(lx, ly, cam_rect):
    nx0, ny0, nx1, ny1 = cam_rect
    sx = (lx - nx0) / (nx1 - nx0) * W
    sy = (ly - ny0) / (ny1 - ny0) * H
    return sx, sy


def map_box(b, cam_rect):
    x0, y0 = map_pt(b[0], b[1], cam_rect)
    x1, y1 = map_pt(b[2], b[3], cam_rect)
    return (x0, y0, x1, y1)


def draw_rr(draw, xy, radius=16, fill=None, outline=None, width=3):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_highlight_box(ov, box, color=CYAN, prog=1.0, width=4, radius=14):
    if prog <= 0.01:
        return
    a = int(round(255 * clamp(prog)))
    draw = ImageDraw.Draw(ov)
    x0, y0, x1, y1 = box
    draw_rr(draw, (x0 - 4, y0 - 4, x1 + 4, y1 + 4), radius=radius + 3,
            outline=color + (int(a * 0.35),), width=width + 3)
    draw_rr(draw, (x0, y0, x1, y1), radius=radius,
            outline=color + (a,), width=width)


def draw_matte_pill(ov, x, y, title, sub, accent=CYAN, prog=1.0, slide_y=0, center_x=False):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a_bg = int(round(236 * p))
    a_tx = int(round(255 * p))
    dy = int(round(slide_y * (1.0 - p)))
    draw = ImageDraw.Draw(ov)

    f_t = F(FONT_SANS_B, 30)
    f_s = F(FONT_MONO, 20)
    tb = draw.textbbox((0, 0), title, font=f_t)
    sb = draw.textbbox((0, 0), sub, font=f_s)
    tw = max(tb[2] - tb[0], sb[2] - sb[0])
    pw = tw + 68
    ph = 96

    x0 = (W - pw) // 2 if center_x else x
    y0 = y + dy
    x1, y1 = x0 + pw, y0 + ph

    draw_rr(draw, (x0, y0, x1, y1), radius=16, fill=(9, 15, 24, a_bg), outline=accent + (a_tx,), width=3)
    draw.rounded_rectangle((x0 + 16, y0 + 15, x0 + 23, y1 - 15), radius=3, fill=accent + (a_tx,))
    draw.text((x0 + 38, y0 + 15), title, font=f_t, fill=WHITE + (a_tx,))
    draw.text((x0 + 38, y0 + 56), sub, font=f_s, fill=accent + (a_tx,))


def draw_leader_callout(ov, box_x, box_y, title, sub, target_x, target_y, accent=CYAN, prog=1.0):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a_bg = int(round(236 * p))
    a_tx = int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    f_t = F(FONT_MONO_B, 25)
    f_s = F(FONT_MONO, 19)
    tb = draw.textbbox((0, 0), title, font=f_t)
    sb = draw.textbbox((0, 0), sub, font=f_s)
    pw = max(tb[2] - tb[0], sb[2] - sb[0]) + 48
    ph = 92
    x0, y0, x1, y1 = box_x, box_y, box_x + pw, box_y + ph

    ax = clamp(target_x, x0 + 36, x1 - 36)
    ay = y1
    ex = lerp(ax, target_x, p)
    ey = lerp(ay, target_y, p)

    draw.line((ax, ay, ex, ey), fill=accent + (a_tx,), width=4)
    r = 10
    draw.ellipse((ex - r - 3, ey - r - 3, ex + r + 3, ey + r + 3), fill=WHITE + (a_tx,))
    draw.ellipse((ex - r + 1, ey - r + 1, ex + r - 1, ey + r - 1), fill=accent + (a_tx,))

    draw_rr(draw, (x0, y0, x1, y1), radius=14, fill=(9, 15, 24, a_bg), outline=accent + (a_tx,), width=3)
    draw.text((x0 + 24, y0 + 14), title, font=f_t, fill=accent + (a_tx,))
    draw.text((x0 + 24, y0 + 52), sub, font=f_s, fill=WHITE + (a_tx,))


def draw_title_card(ov, prog=1.0):
    p = ease_out(prog)
    a_bg = int(round(244 * p))
    a_tx = int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    x0, y0, x1, y1 = 192, 336, 1728, 706
    draw_rr(draw, (x0 - 5, y0 - 5, x1 + 5, y1 + 5), radius=26, outline=CYAN + (int(a_tx * 0.35),), width=5)
    draw_rr(draw, (x0, y0, x1, y1), radius=22, fill=(8, 13, 22, a_bg), outline=CYAN + (a_tx,), width=4)
    draw.rounded_rectangle((x0 + 44, y0 + 44, x0 + 56, y1 - 44), radius=6, fill=AMBER + (a_tx,))

    draw.text((x0 + 88, y0 + 52), "SMTINSIDER EMC & HIGH-SPEED COMPLIANCE SUITE",
              font=F(FONT_MONO_B, 25), fill=CYAN + (a_tx,))
    draw.text((x0 + 88, y0 + 102), "EMI SLOT & SHIELD CAN",
              font=F(FONT_SANS_B, 68), fill=WHITE + (a_tx,))
    draw.text((x0 + 88, y0 + 194), "CISPR 32  ·  FCC Part 15  ·  Ott (2009) Waveguide-Below-Cutoff 3D Lab",
              font=F(FONT_SANS, 31), fill=AMBER + (a_tx,))
    draw.text((x0 + 88, y0 + 266), "Split-Plane Return Detour  ·  0402 Stitch Cap  ·  35 mm Seam vs. Circular Vents",
              font=F(FONT_MONO, 24), fill=MUTED + (a_tx,))


def draw_se_sweep_overlay(ov, cam_rect, f_mhz, prog=1.0):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a = int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    px0, py0, px1, py1 = PLOT_1080
    u = (math.log10(clamp(f_mhz, 30.0, 6000.0)) - math.log10(30.0)) / (math.log10(6000.0) - math.log10(30.0))
    lx = px0 + u * (px1 - px0)

    se9v = eval_se_exact(f_mhz, 2.5, n_ap=9, is_circ=True)
    se10 = eval_se_exact(f_mhz, 10.0, n_ap=1, is_circ=False)
    se35 = eval_se_exact(f_mhz, 35.0, n_ap=1, is_circ=False)

    def l_y(se):
        return py1 - (clamp(se, 0.0, 65.0) / 65.0) * (py1 - py0)

    sx, sy_top = map_pt(lx, py0, cam_rect)
    _, sy_bot = map_pt(lx, py1, cam_rect)
    draw.line((sx, sy_top, sx, sy_bot), fill=CYAN + (a,), width=4)

    for dy_l, col in [(l_y(se9v), CYAN), (l_y(se10), AMBER), (l_y(se35), CRIMSON)]:
        dx, dy = map_pt(lx, dy_l, cam_rect)
        r = 11
        draw.ellipse((dx - r - 3, dy - r - 3, dx + r + 3, dy + r + 3), fill=WHITE + (a,))
        draw.ellipse((dx - r, dy - r, dx + r, dy + r), fill=col + (a,))

    f_str = f"{f_mhz / 1000.0:.2f} GHz" if f_mhz >= 1000 else f"{f_mhz:.0f} MHz"
    is_crit = se35 < 10.0
    is_zero = se35 <= 0.4
    accent = CRIMSON if is_crit else (AMBER if se35 < 20.0 else GREEN)
    verdict = (
        "35mm SEAM = 0 dB COLLAPSE (>fc 4.3G) · VENTS PASS!"
        if is_zero
        else (
            "35mm SEAM CRITICAL (5.2 dB < 10 dB) · 9× VENTS 21.6 dB ✓"
            if is_crit
            else "500 MHz BASELINE: 10mm SLOT 30.2 dB · 9× VENTS 35.3 dB ✓"
        )
    )

    bw, bh = 768, 146
    bx = int(sx + 24) if sx < 1060 else int(sx - bw - 24)
    bx = int(clamp(bx, 110, W - bw - 48))
    by = int(clamp(sy_top + 48, 420, 740))

    draw_rr(draw, (bx, by, bx + bw, by + bh), radius=16, fill=(10, 16, 26, int(244 * p)), outline=accent + (a,), width=4)
    draw.text((bx + 24, by + 16), f"Frequency = {f_str}  (Solid Wall > 249 dB)",
              font=F(FONT_MONO_B, 25), fill=WHITE + (a,))
    draw.text((bx + 24, by + 56),
              f"9×Vents: {se9v:4.1f} dB  |  10mm: {se10:4.1f} dB  |  35mm: {se35:4.1f} dB",
              font=F(FONT_MONO_B, 21), fill=CYAN + (a,))
    draw.text((bx + 24, by + 98), verdict, font=F(FONT_MONO_B, 18), fill=accent + (a,))


def draw_emc_matrix(ov, prog=1.0):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a_bg = int(round(244 * p))
    a_tx = int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    x0, y0, x1, y1 = 72, 680, 1848, 1022
    draw_rr(draw, (x0, y0, x1, y1), radius=20, fill=(8, 14, 23, a_bg), outline=CYAN + (a_tx,), width=3)
    draw.text((x0 + 30, y0 + 20), "ONE EMC & SHIELDING SOLVER  ·  EVERY CISPR 32, RETURN-PATH & OTT RULE VERIFIED",
              font=F(FONT_MONO_B, 22), fill=CYAN + (a_tx,))

    cards = [
        ("500 MHz Baseline (CISPR B)", "SE 30.2 dB · Margin +7.0 dB ✓", GREEN),
        ("50 mm Open Plane Split", "+32.5 nH · +12.6 dB -> -4.1 FAIL", CRIMSON),
        ("0402 10 nF Stitch Cap Fix", "3.74 Ω Shunt · Saves 11.6 dB ✓", TEAL),
        ("12 µA Common-Mode Cable", "63.6 dBµV/m -> -16.6 dB CRIT!", CRIMSON),
        ("2.4 GHz 35 mm Shield Seam", "SE 456 -> 5.2 dB (0 dB >4.3G!)", AMBER),
        ("9× Ø2.5 mm Vents + λ/20", "fc 70.3G · SE 21.6 dB · <=3.05mm ✓", GREEN),
    ]
    cw = (x1 - x0 - 96) // 3
    ch = 114
    for idx, (ct, cv, cc) in enumerate(cards):
        col = idx % 3
        row = idx // 3
        cx0 = x0 + 28 + col * (cw + 20)
        cy0 = y0 + 66 + row * (ch + 18)
        draw_rr(draw, (cx0, cy0, cx0 + cw, cy0 + ch), radius=14,
                fill=(13, 21, 33, a_bg), outline=cc + (a_tx,), width=3)
        draw.text((cx0 + 22, cy0 + 18), ct, font=F(FONT_SANS_B, 23), fill=cc + (a_tx,))
        draw.text((cx0 + 22, cy0 + 60), cv, font=F(FONT_MONO_B, 20), fill=WHITE + (a_tx,))


def draw_s4_hud(ov, act_idx, u, prog=1.0):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a_bg = int(round(238 * p))
    a_tx = int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    if act_idx == 0:
        draw_matte_pill(ov, 48, 32, "3D EMC & Shielding Physics Lab",
                        "Act 1: Open Split Detour  ·  Act 2: 0402 Cap  ·  Act 3: 2.4 GHz Shield Can",
                        accent=CYAN, prog=p)
        x0, y0, x1, y1 = 1260, 32, 1872, 272
        draw_rr(draw, (x0, y0, x1, y1), radius=18, fill=(28, 10, 14, a_bg), outline=CRIMSON + (a_tx,), width=3)
        draw.text((x0 + 24, y0 + 18), "OPEN 50 mm GROUND SPLIT  ·  500 MHz", font=F(FONT_MONO_B, 20), fill=AMBER + (a_tx,))
        draw.text((x0 + 24, y0 + 54), "CRITICAL  ·  CISPR 32 FAIL!", font=F(FONT_MONO_B, 28), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 24, y0 + 102), "Detour L:   +32.5 nH (4.28× Area)", font=F(FONT_MONO, 21), fill=WHITE + (a_tx,))
        draw.text((x0 + 24, y0 + 136), "DM Surge:   +12.6 dB -> 51.1 dBµV/m", font=F(FONT_MONO_B, 21), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 24, y0 + 174), "Exceeds 47 dBµV/m Class B by -4.1 dB!", font=F(FONT_SANS_B, 21), fill=(255, 175, 165, a_tx))

        draw_matte_pill(ov, 48, 946,
                        "Act 1 · Unbridged 50 mm Plane Split Becomes a Radiating Slot Antenna!",
                        "Return Current Detours Around Far Slot End (+32.5 nH) — Spiking DM Radiation +12.6 dB",
                        accent=CRIMSON, prog=p)

    elif act_idx == 1:
        draw_matte_pill(ov, 48, 32, "3D EMC & Shielding Physics Lab",
                        "Act 1: Open Split Detour  ·  Act 2: 0402 Cap  ·  Act 3: 2.4 GHz Shield Can",
                        accent=CYAN, prog=p)
        seated = u >= 0.24
        ac = GREEN if seated else AMBER
        x0, y0, x1, y1 = 1260, 32, 1872, 272
        draw_rr(draw, (x0, y0, x1, y1), radius=18,
                fill=(10, 28, 22, a_bg) if seated else (28, 22, 10, a_bg),
                outline=ac + (a_tx,), width=3)
        draw.text((x0 + 24, y0 + 18), "0402 10 nF STITCHING CAP (1.2 nH ESL)", font=F(FONT_MONO_B, 20), fill=CYAN + (a_tx,))
        draw.text((x0 + 24, y0 + 54), "QUALIFIED PASS · +7.0 dB!" if seated else "BRIDGING SPLIT GAP...",
                  font=F(FONT_MONO_B, 28), fill=ac + (a_tx,))
        draw.text((x0 + 24, y0 + 102), "Shunt Z:    3.74 Ω vs 102.1 Ω Detour", font=F(FONT_MONO, 21), fill=WHITE + (a_tx,))
        draw.text((x0 + 24, y0 + 136), "Reduction:  -11.6 dB -> 39.4 dBµV/m", font=F(FONT_MONO_B, 21), fill=GREEN + (a_tx,))
        draw.text((x0 + 24, y0 + 174), "✓ Direct Return Locks Under Trace (PASS)", font=F(FONT_SANS_B, 21), fill=TEAL + (a_tx,))

        draw_matte_pill(ov, 48, 946,
                        "Act 2 · 0402 Stitching Cap Cuts Split-Plane Radiation by 11.6 dB!",
                        "Low-ESL 3.74 Ω Shunt Snaps Return Current Under Trace -> CISPR 32 Class B PASS (+7.0 dB)",
                        accent=GREEN, prog=p)

    else:
        lx0, ly0, lx1, ly1 = 44, 28, 754, 184
        rx0, ry0, rx1, ry1 = 1166, 28, 1876, 184

        draw_rr(draw, (lx0, ly0, lx1, ly1), radius=16, fill=(28, 10, 14, a_bg), outline=CRIMSON + (a_tx,), width=3)
        draw.text((lx0 + 24, ly0 + 16), "LEFT: 35 mm RECTANGULAR SEAM @ 2.4 GHz", font=F(FONT_MONO_B, 23), fill=CRIMSON + (a_tx,))
        draw.text((lx0 + 24, ly0 + 58), "Solid Wall 456 dB  ->  Aperture SE = 5.2 dB!", font=F(FONT_MONO_B, 21), fill=WHITE + (a_tx,))
        draw.text((lx0 + 24, ly0 + 102), "✗ CRITICAL LEAKAGE (<10 dB) · 0 dB above 4.3 GHz", font=F(FONT_MONO_B, 19), fill=(255, 175, 165, a_tx))

        draw_rr(draw, (rx0, ry0, rx1, ry1), radius=16, fill=(10, 28, 22, a_bg), outline=GREEN + (a_tx,), width=3)
        draw.text((rx0 + 24, ry0 + 16), "RIGHT: 9× Ø2.5 mm CIRCULAR VENTS + λ/20", font=F(FONT_MONO_B, 23), fill=GREEN + (a_tx,))
        draw.text((rx0 + 24, ry0 + 58), "Cutoff fc = 70.3 GHz  ->  SE = 21.6 dB PASS!", font=F(FONT_MONO_B, 21), fill=WHITE + (a_tx,))
        draw.text((rx0 + 24, ry0 + 102), "✓ +16.4 dB Gain + Golden Via Fence <= 3.05 mm", font=F(FONT_MONO_B, 19), fill=TEAL + (a_tx,))

        draw_matte_pill(ov, 48, 946,
                        "Act 3 · Cutaway Nickel-Silver RF Shield Cans @ 2.4 GHz (Ott Ch. 6)",
                        "Replace Long 35 mm Seams (5.2 dB CRIT) with Circular Vent Holes + λ/20 Via Fence (21.6 dB PASS)",
                        accent=CYAN, prog=p)


def draw_end_card(ov, prog=1.0):
    p = ease_out(prog)
    a_tx = int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    draw.rectangle((0, 0, W, H), fill=(7, 11, 18, int(255 * clamp(prog * 1.4))))
    for gx in range(0, W, 64):
        draw.line((gx, 0, gx, H), fill=(18, 30, 44, int(180 * p)), width=1)
    for gy in range(0, H, 64):
        draw.line((0, gy, W, gy), fill=(18, 30, 44, int(180 * p)), width=1)

    x0, y0, x1, y1 = 216, 158, 1704, 922
    draw_rr(draw, (x0, y0, x1, y1), radius=28, fill=(10, 16, 26, int(248 * p)), outline=CYAN + (a_tx,), width=4)

    cx, cy = W // 2, 282
    draw_rr(draw, (cx - 72, cy - 72, cx + 72, cy + 72), radius=26, fill=(14, 34, 48, a_tx), outline=CYAN + (a_tx,), width=4)
    draw_rr(draw, (cx - 34, cy - 34, cx + 34, cy + 34), radius=8, fill=(24, 52, 68, a_tx), outline=TEAL + (a_tx,), width=3)
    for dx, dy in [(-52, 0), (52, 0), (0, -52), (0, 52)]:
        draw.ellipse((cx + dx - 9, cy + dy - 9, cx + dx + 9, cy + dy + 9), fill=AMBER + (a_tx,))

    draw.text((W // 2, 424), "SMTInsider — EMI Slot & Shield Can", font=F(FONT_SANS_B, 56), fill=WHITE + (a_tx,), anchor="mm")
    draw.text((W // 2, 498), "CISPR 32  ·  FCC PART 15  ·  OTT (2009) CH. 6  ·  3D EMC LAB",
              font=F(FONT_MONO_B, 25), fill=CYAN + (a_tx,), anchor="mm")

    bx0, by0, bx1, by1 = W // 2 - 330, 586, W // 2 + 330, 682
    draw_rr(draw, (bx0, by0, bx1, by1), radius=20, fill=CYAN + (a_tx,), outline=WHITE + (a_tx,), width=3)
    draw.text((W // 2, (by0 + by1) // 2), "Launch EMI Slot & Shield Can",
              font=F(FONT_SANS_B, 33), fill=(8, 14, 22, a_tx), anchor="mm")

    draw.text((W // 2, 766), "www.smtinsider.com/tools", font=F(FONT_MONO_B, 38), fill=AMBER + (a_tx,), anchor="mm")
    draw.text((W // 2, 844), "✓ 31 Engineering Modules   ·   ✓ CISPR 32 & Ott Shielding Pre-Check   ·   ✓ Runs Locally in Browser",
              font=F(FONT_MONO, 22), fill=GREEN + (a_tx,), anchor="mm")


def render_frame(f_idx, ui_6k, s1_clip, s4_clip, random_access=False):
    t = f_idx / float(FPS)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    if t < T_S1_3D_END:
        base = s1_clip.get_frame(f_idx, random_access=random_access).copy()
        p_in = clamp((t - 0.35) / 0.55)
        p_out = clamp((T_S1_3D_END - t) / 0.40)
        p = min(p_in, p_out)

        draw_leader_callout(ov, 64, 58,
                            "50 mm GROUND SPLIT · +12.6 dB SURGE",
                            "DETOUR L = 32.5 nH · FAILS CISPR 32 BY -4.1 dB",
                            612, 540, accent=CRIMSON, prog=p)
        draw_leader_callout(ov, 1140, 58,
                            "35 mm SHIELD SEAM · SE = 5.2 dB",
                            "NICKEL SILVER 2.4 GHz · OTT WAVEGUIDE LEAKAGE",
                            1390, 535, accent=AMBER, prog=p)
        draw_matte_pill(ov, 56, 942,
                        "SMTInsider · EMI Slot Antenna & RF Shielding",
                        "CISPR 32  ·  FCC Part 15  ·  Ott (2009) Ch. 6  ·  3D EMC Physics Lab",
                        accent=CYAN, prog=p)

    elif t < T_S1_TITLE_END:
        base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
        p_in = clamp((t - T_S1_3D_END) / 0.40)
        p_out = clamp((T_S1_TITLE_END - t) / 0.35)
        draw_title_card(ov, prog=min(p_in, p_out))

    elif t < T_S1_END:
        u = ease((t - T_S1_TITLE_END) / 1.4)
        cam_r = (lerp(0, 320, u), 0, 1920, lerp(1080, 900, u))
        base, cam = crop_ui_6k(ui_6k, cam_r)
        p1 = clamp((t - T_S1_TITLE_END - 0.15) / 0.45)
        p2 = clamp((t - T_S1_TITLE_END - 0.75) / 0.45)
        draw_highlight_box(ov, map_box(SAFETY_TAB, cam), color=CYAN, prog=p1, width=4, radius=10)
        draw_highlight_box(ov, map_box(EMI_TAB, cam), color=AMBER, prog=p2, width=4, radius=10)
        draw_matte_pill(ov, 0, 934,
                        "Safety, HV & EMI  →  EMI Slot & Shield Can",
                        "Deterministic CISPR 32 / FCC & Ott Solver  ·  Live 3D Split-Plane & Shield Can",
                        accent=CYAN, prog=p1, center_x=True)

    elif t < T_S2_END:
        lt = t - T_S1_END
        if lt < 8.5:
            u = ease(lt / 1.2)
            r = (lerp(320, 180, u), lerp(0, 56, u), lerp(1920, 1220, u), lerp(900, 641, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 0.5) / 0.5)
            draw_highlight_box(ov, map_box((254, 94, 1098, 286), cam), color=CYAN, prog=p, width=4)
            draw_matte_pill(ov, 0, 942,
                            "CISPR 32 Class B (3 m) @ 500 MHz — 47 dBµV/m Mask",
                            "25 mm Plane Split · 10 nF 0402 Stitch Cap · 10 mm Nickel-Silver Shield Aperture",
                            accent=CYAN, prog=p, center_x=True)
        elif lt < 21.0:
            u = ease((lt - 8.5) / 0.9)
            r = (lerp(180, 198, u), lerp(56, 132, u), lerp(1220, 1188, u), lerp(641, 689, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 8.8) / 0.5)
            draw_highlight_box(ov, map_box((262, 288, 1090, 378), cam), color=GREEN, prog=p, width=5)
            draw_matte_pill(ov, 0, 942,
                            "Shield SE 30.2 dB · EMC Margin +7.0 dB · Slot f0 3.72 GHz!",
                            "0402 Stitch Cap Cuts Split Surge to +1.0 dB (Saves 7.5 dB · DM 39.4 / CM 40.0 dBµV/m)",
                            accent=GREEN, prog=p, center_x=True)
        else:
            u = ease((lt - 21.0) / 0.9)
            r = (lerp(198, 200, u), lerp(132, 210, u), lerp(1188, 1190, u), lerp(689, 767, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 21.3) / 0.5)
            draw_highlight_box(ov, map_box((262, 378, 1090, 430), cam), color=AMBER, prog=p, width=5)
            draw_matte_pill(ov, 0, 942,
                            "Remove Stitch Cap on 50 mm Split: +32.5 nH -> +12.6 dB Surge!",
                            "DM Jumps to 51.1 dBµV/m (-4.1 dB FAIL above 47 dBµV/m CISPR 32 Class B Limit!)",
                            accent=CRIMSON, prog=p, center_x=True)

    elif t < T_S3_END:
        lt = t - T_S2_END
        if lt < 10.5:
            u = ease(lt / 1.0)
            r = (lerp(200, 195, u), lerp(210, 390, u), lerp(1190, 1195, u), lerp(767, 952, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 0.5) / 0.5)
            draw_highlight_box(ov, map_box((604, 480, 1088, 664), cam), color=CRIMSON, prog=p, width=5)
            draw_matte_pill(ov, 0, 942,
                            "12 µA Common-Mode Cable Current = 63.6 dBµV/m (-16.6 dB CRIT!)",
                            "Tiny Microamps of CM Current Dominate Milliamps of DM Loop Current on 1 m Cables",
                            accent=CRIMSON, prog=p, center_x=True)
        elif lt < 29.5:
            u = ease((lt - 10.5) / 1.0)
            r = (lerp(195, 196, u), lerp(390, 518, u), lerp(1195, 1196, u), lerp(952, 1080, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 10.9) / 0.5)
            draw_highlight_box(ov, map_box((254, 680, 1098, 1046), cam), color=AMBER, prog=p, width=4)

            st = lt - 10.5
            if st < 2.2:
                fm = 30.0 * ((500.0 / 30.0) ** ease(st / 2.2))
            elif st < 5.5:
                fm = 500.0
            elif st < 8.8:
                fm = 500.0 * ((2400.0 / 500.0) ** ease((st - 5.5) / 3.3))
            elif st < 13.5:
                fm = 2400.0
            elif st < 15.8:
                fm = 2400.0 * ((4500.0 / 2400.0) ** ease((st - 13.5) / 2.3))
            else:
                fm = 4500.0 * ((2400.0 / 4500.0) ** ease((st - 15.8) / 1.8))

            draw_se_sweep_overlay(ov, cam, fm, prog=p)
            draw_matte_pill(ov, 64, 34,
                            "Live SE(f) Sweep (30 MHz → 6.0 GHz): Aperture Always Dominates!",
                            "Solid Wall > 450 dB · 35 mm Seam Collapses to 5.2 dB @ 2.4 GHz · 9× Ø2.5 mm Vents Restore 21.6 dB",
                            accent=AMBER, prog=p)
        else:
            u = ease((lt - 29.5) / 0.9)
            r = (lerp(196, 120, u), lerp(518, 420, u), lerp(1196, 1340, u), 1080)
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 29.8) / 0.45)
            draw_emc_matrix(ov, prog=p)

    elif t < T_S4_END:
        s4_t = t - T_S3_END
        s4_f = int(round(s4_t * FPS))
        f3d = s4_clip.get_frame(s4_f, random_access=random_access)

        if s4_t < 0.45:
            p = ease(s4_t / 0.45)
            base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
            vx0 = int(round(lerp(VP_1080[0], 0, p)))
            vy0 = int(round(lerp(VP_1080[1], 0, p)))
            vx1 = int(round(lerp(VP_1080[2], W, p)))
            vy1 = int(round(lerp(VP_1080[3], H, p)))
            scaled = f3d.resize((max(2, vx1 - vx0), max(2, vy1 - vy0)), Image.Resampling.LANCZOS)
            base.paste(scaled, (vx0, vy0))
            d_ov = ImageDraw.Draw(ov)
            draw_rr(d_ov, (vx0, vy0, vx1, vy1), radius=max(2, int(round(10 * (1.0 - p)))),
                    outline=CYAN + (int(255 * (1.0 - p * 0.6)),), width=4)
        else:
            base = f3d.copy()
            if s4_t < 12.0:
                act_idx, act_u = 0, s4_t / 12.0
                hp = min(clamp((s4_t - 0.55) / 0.40), clamp((11.90 - s4_t) / 0.30))
            elif s4_t < 24.3:
                act_idx, act_u = 1, (s4_t - 12.0) / 12.3
                hp = min(clamp((s4_t - 12.25) / 0.40), clamp((24.20 - s4_t) / 0.30))
            else:
                act_idx, act_u = 2, (s4_t - 24.3) / 15.0
                hp = min(clamp((s4_t - 24.55) / 0.40), clamp((39.15 - s4_t) / 0.35))
            draw_s4_hud(ov, act_idx, act_u, prog=hp)

    else:
        lt = t - T_S4_END
        if lt < 0.45:
            p = ease(lt / 0.45)
            base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
            f3d = s4_clip.get_frame(1178, random_access=random_access)
            vx0 = int(round(lerp(0, VP_1080[0], p)))
            vy0 = int(round(lerp(0, VP_1080[1], p)))
            vx1 = int(round(lerp(W, VP_1080[2], p)))
            vy1 = int(round(lerp(H, VP_1080[3], p)))
            scaled = f3d.resize((max(2, vx1 - vx0), max(2, vy1 - vy0)), Image.Resampling.LANCZOS)
            base.paste(scaled, (vx0, vy0))
        elif t < 126.20:
            u = ease((lt - 0.45) / 1.0)
            r = (lerp(0, 960, u), lerp(0, 540, u), 1920, 1080)
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 0.85) / 0.45)
            draw_highlight_box(ov, map_box((1108, 782, 1910, 1046), cam), color=GREEN, prog=p, width=5)
            draw_matte_pill(ov, 48, 42,
                            "✓ PRE-CHECK OK · SE 30.2 dB · Margin +7.0 dB",
                            "CISPR 32 Class B, 0402 Cap & Ott Ch. 6 Verified",
                            accent=GREEN, prog=p)
            draw_matte_pill(ov, 1146, 42,
                            "✓ Chamber-Ready Before First Spin",
                            "λ/20 Via Fence <= 14.6 mm (500M) / 3.05 mm (2.4G)",
                            accent=CYAN, prog=p)
        elif t < T_ENDCARD:
            u = ease((t - 126.20) / 1.5)
            r = (lerp(960, 0, u), lerp(540, 0, u), 1920, 1080)
            base, _ = crop_ui_6k(ui_6k, r)
        else:
            base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
            p = clamp((t - T_ENDCARD) / 0.55)
            draw_end_card(ov, prog=p)

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="Render 16 native 1080p verification keyframes into dir")
    ap.add_argument("--render", help="Render final 134.00s 1920x1080@30fps MP4")
    args = ap.parse_args()

    ui_6k = Image.open(UI_6K_PATH).convert("RGB")
    s1_clip = ClipReader(S1_3D_PATH, 225)
    s4_clip = ClipReader(S4_3D_PATH, 1179)

    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        kfs = [
            ("kf01_s1_hook.jpg", 3.50),
            ("kf02_s1_title.jpg", 9.00),
            ("kf03_s1_tabs.jpg", 12.20),
            ("kf04_s2_inputs.jpg", 18.00),
            ("kf05_s2_kpis.jpg", 27.50),
            ("kf06_s2_split_rule.jpg", 39.50),
            ("kf07_s3_cm_bars.jpg", 52.00),
            ("kf08_s3_se_500m.jpg", 61.00),
            ("kf09_s3_se_2400m.jpg", 68.50),
            ("kf10_s3_matrix.jpg", 78.80),
            ("kf11_trans_expand.jpg", 81.52),
            ("kf12_s4_act1_split.jpg", 87.50),
            ("kf13_s4_act2_cap.jpg", 100.00),
            ("kf14_s4_act3_cans.jpg", 113.00),
            ("kf15_s5_precheck.jpg", 123.50),
            ("kf16_s5_endcard.jpg", 132.00),
        ]
        for fname, ts in kfs:
            f_idx = int(round(ts * FPS))
            img = render_frame(f_idx, ui_6k, s1_clip, s4_clip, random_access=True)
            outp = os.path.join(args.preview, fname)
            img.save(outp, quality=94)
            print(f"  [preview 1080p] {outp} (t={ts:.2f}s)")
        s1_clip.close()
        s4_clip.close()
        return

    if args.render:
        os.makedirs(os.path.dirname(os.path.abspath(args.render)), exist_ok=True)
        cmd = [
            FFMPEG, "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", AUDIO_PATH,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.2",
            "-crf", "16", "-preset", "slow", "-aq-mode", "3", "-g", "60",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-shortest", args.render,
        ]
        enc = subprocess.Popen(cmd, stdin=subprocess.PIPE, bufsize=W * H * 3 * 2)
        try:
            for f_idx in range(TOTAL_FRAMES):
                img = render_frame(f_idx, ui_6k, s1_clip, s4_clip, random_access=False)
                enc.stdin.write(img.tobytes())
                if (f_idx + 1) % 300 == 0 or (f_idx + 1) == TOTAL_FRAMES:
                    pct = 100.0 * (f_idx + 1) / TOTAL_FRAMES
                    print(f"[emi_compose_1080p] {f_idx + 1}/{TOTAL_FRAMES} ({pct:.1f}%)", file=sys.stderr, flush=True)
        finally:
            enc.stdin.close()
            rc = enc.wait()
            s1_clip.close()
            s4_clip.close()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {rc}")
        print(f"[emi_compose_1080p] Done -> {args.render}")


if __name__ == "__main__":
    main()
