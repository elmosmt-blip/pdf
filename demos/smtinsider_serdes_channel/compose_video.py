#!/usr/bin/env python3
"""
SMTInsider SerDes Channel & Touchstone (.s2p/.s4p) — ZERO-BLUR Full HD 1920x1080@30fps Compositor
Duration: 136.00s (4,080 frames @ 30fps)
4-Layer Razor-Sharp Pipeline:
  1. TRUE 6K (5760x3240) UI master: every crop width >= 2280 source px -> strictly DOWNSAMPLED!
  2. 100% NATIVE 1920x1080 RGBA HUD & Overlays (ZERO 720p->1080p scaling!).
  3. Native 1920x1080 adaptive-4x-RGSS C++ PBR 3D clips + downscale-only viewport expand/collapse.
  4. Broadcast-sharp H.264 High@L4.2 (CRF 16 slow, aq-mode 3) + 192k AAC stereo.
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
DUR = 136.00
TOTAL_FRAMES = int(round(DUR * FPS))  # 4080

UI_6K_PATH = "/tmp/serdes_vid/app_6k.png"
S1_3D_PATH = "/tmp/serdes_vid/scene1_3d.mp4"
S4_3D_PATH = "/tmp/serdes_vid/scene4_3d.mp4"
AUDIO_PATH = "/tmp/serdes_vid/master_audio.wav"

# Scene boundaries (seconds) synced to 1.25x mastered voice-00 narration
T_S1_3D_END = 7.80
T_S1_TITLE_END = 11.00
T_S1_END = 14.20
T_S2_END = 49.20
T_S3_END = 83.20
T_S4_END = 122.20
T_ENDCARD = 131.30

# Exact 1080p logical coordinates from render_ui_6k.py (x3 for 6K source!)
S6K = 3.0
SI_TAB = (12.0, 30.0, 156.0, 53.0)
SERDES_TAB = (1086.0, 60.0, 1908.0, 83.0)
VP_1080 = (1118.0, 134.0, 1900.0, 728.0)
PLOT_1080 = (316.0, 744.0, 1066.0, 1006.0)  # x: 0.5..32.0 GHz, y: 0..-55 dB

# Exact 40-pt engine-verified PCIe Gen5 curves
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


def interp_freq(f_ghz, arr):
    u = clamp((f_ghz - 0.5) / (32.0 - 0.5), 0.0, 1.0)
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
        cmd = [FFMPEG, "-v", "error", "-i", self.path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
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
    bw = max(760.0, x1 - x0)  # >= 2280 native 6K px -> ZERO upscaling!
    bh = bw * (H / float(W))
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    nx0 = clamp(cx - bw * 0.5, 0.0, W - bw)
    ny0 = clamp(cy - bh * 0.5, 0.0, H - bh)
    nx1, ny1 = nx0 + bw, ny0 + bh
    box_6k = (int(round(nx0 * S6K)), int(round(ny0 * S6K)), int(round(nx1 * S6K)), int(round(ny1 * S6K)))
    out = ui_6k.crop(box_6k).resize((W, H), Image.Resampling.LANCZOS)
    return out.filter(_SHARP_FILTER), (nx0, ny0, nx1, ny1)


def map_pt(lx, ly, cam_rect):
    nx0, ny0, nx1, ny1 = cam_rect
    return (lx - nx0) / (nx1 - nx0) * W, (ly - ny0) / (ny1 - ny0) * H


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
    draw_rr(draw, (x0, y0, x1, y1), radius=radius, outline=color + (a,), width=width)


def draw_matte_pill(ov, x, y, title, sub, accent=CYAN, prog=1.0, center_x=False):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a_bg = int(round(238 * p))
    a_tx = int(round(255 * p))
    draw = ImageDraw.Draw(ov)
    f_t, f_s = F(FONT_SANS_B, 30), F(FONT_MONO, 20)
    tb = draw.textbbox((0, 0), title, font=f_t)
    sb = draw.textbbox((0, 0), sub, font=f_s)
    pw = max(tb[2] - tb[0], sb[2] - sb[0]) + 68
    ph = 96
    x0 = (W - pw) // 2 if center_x else x
    y0 = y
    draw_rr(draw, (x0, y0, x0 + pw, y0 + ph), radius=16, fill=(9, 15, 24, a_bg), outline=accent + (a_tx,), width=3)
    draw.rounded_rectangle((x0 + 16, y0 + 15, x0 + 23, y0 + ph - 15), radius=3, fill=accent + (a_tx,))
    draw.text((x0 + 38, y0 + 15), title, font=f_t, fill=WHITE + (a_tx,))
    draw.text((x0 + 38, y0 + 56), sub, font=f_s, fill=accent + (a_tx,))


def draw_leader_callout(ov, box_x, box_y, title, sub, target_x, target_y, accent=CYAN, prog=1.0):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a_bg = int(round(238 * p))
    a_tx = int(round(255 * p))
    draw = ImageDraw.Draw(ov)
    f_t, f_s = F(FONT_MONO_B, 25), F(FONT_MONO, 19)
    tb = draw.textbbox((0, 0), title, font=f_t)
    sb = draw.textbbox((0, 0), sub, font=f_s)
    pw = max(tb[2] - tb[0], sb[2] - sb[0]) + 48
    ph = 92
    x0, y0, x1, y1 = box_x, box_y, box_x + pw, box_y + ph
    ax = clamp(target_x, x0 + 36, x1 - 36)
    ay = y1
    ex, ey = lerp(ax, target_x, p), lerp(ay, target_y, p)
    draw.line((ax, ay, ex, ey), fill=accent + (a_tx,), width=4)
    r = 10
    draw.ellipse((ex - r - 3, ey - r - 3, ex + r + 3, ey + r + 3), fill=WHITE + (a_tx,))
    draw.ellipse((ex - r + 1, ey - r + 1, ex + r - 1, ey + r - 1), fill=accent + (a_tx,))
    draw_rr(draw, (x0, y0, x1, y1), radius=14, fill=(9, 15, 24, a_bg), outline=accent + (a_tx,), width=3)
    draw.text((x0 + 24, y0 + 14), title, font=f_t, fill=accent + (a_tx,))
    draw.text((x0 + 24, y0 + 52), sub, font=f_s, fill=WHITE + (a_tx,))


def draw_title_card(ov, prog=1.0):
    p = ease_out(prog)
    a_bg, a_tx = int(round(244 * p)), int(round(255 * p))
    draw = ImageDraw.Draw(ov)
    x0, y0, x1, y1 = 172, 336, 1748, 706
    draw_rr(draw, (x0 - 5, y0 - 5, x1 + 5, y1 + 5), radius=26, outline=CYAN + (int(a_tx * 0.35),), width=5)
    draw_rr(draw, (x0, y0, x1, y1), radius=22, fill=(8, 13, 22, a_bg), outline=CYAN + (a_tx,), width=4)
    draw.rounded_rectangle((x0 + 44, y0 + 44, x0 + 56, y1 - 44), radius=6, fill=AMBER + (a_tx,))
    draw.text((x0 + 88, y0 + 52), "SMTINSIDER HIGH-SPEED SI & CHANNEL SUITE",
              font=F(FONT_MONO_B, 25), fill=CYAN + (a_tx,))
    draw.text((x0 + 88, y0 + 102), "SERDES & TOUCHSTONE",
              font=F(FONT_SANS_B, 68), fill=WHITE + (a_tx,))
    draw.text((x0 + 88, y0 + 194), "Causal Djordjevic-Sarkar  ·  PCIe Gen5/6 & 100G PAM4  ·  .s2p / .s4p",
              font=F(FONT_SANS, 31), fill=AMBER + (a_tx,))
    draw.text((x0 + 88, y0 + 266), "Channel Loss Budget  ·  Huray Roughness  ·  CNC Backdrill 3D Lab",
              font=F(FONT_MONO, 24), fill=MUTED + (a_tx,))


def draw_sparam_sweep_overlay(ov, cam_rect, f_ghz, prog=1.0):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a = int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    px0, py0, px1, py1 = PLOT_1080
    u = clamp((f_ghz - 0.5) / (32.0 - 0.5), 0.0, 1.0)
    lx = px0 + u * (px1 - px0)

    s_meg = interp_freq(f_ghz, SDD21_MEG6)
    s_bd = interp_freq(f_ghz, SDD21_BD)
    s_st = interp_freq(f_ghz, SDD21_STUB)
    rl_st = interp_freq(f_ghz, SDD11_STUB)

    def ly_db(db):
        return py0 + (clamp(-db, 0.0, 55.0) / 55.0) * (py1 - py0)

    sx, sy_top = map_pt(lx, py0, cam_rect)
    _, sy_bot = map_pt(lx, py1, cam_rect)
    draw.line((sx, sy_top, sx, sy_bot), fill=CYAN + (a,), width=4)

    for dy_l, col in [(ly_db(s_meg), CYAN), (ly_db(s_bd), AMBER), (ly_db(s_st), CRIMSON), (ly_db(rl_st), TEAL)]:
        dx, dy = map_pt(lx, dy_l, cam_rect)
        r = 10
        draw.ellipse((dx - r - 3, dy - r - 3, dx + r + 3, dy + r + 3), fill=WHITE + (a,))
        draw.ellipse((dx - r, dy - r, dx + r, dy + r), fill=col + (a,))

    is_notch = abs(f_ghz - 19.4) < 2.2
    accent = CRIMSON if is_notch else (CYAN if abs(f_ghz - 16.0) < 1.2 else AMBER)
    verdict = (
        f"19.4 GHz STUB NOTCH! SDD21 {s_st:.1f} dB · RL SPIKES TO {rl_st:.1f} dB!"
        if is_notch
        else f"16 GHz NYQUIST: MEG6 {s_meg:.1f} dB · FR408HR+BD {s_bd:.1f} dB PASS ✓"
    )

    bw, bh = 790, 146
    bx = int(sx - bw - 26) if sx > 1000 else int(sx + 26)
    bx = int(clamp(bx, 110, W - bw - 48))
    by = int(clamp(sy_top + 46, 420, 740))

    draw_rr(draw, (bx, by, bx + bw, by + bh), radius=16, fill=(10, 16, 26, int(244 * p)), outline=accent + (a,), width=4)
    draw.text((bx + 24, by + 16), f"Frequency = {f_ghz:.1f} GHz   (SDD11 Stub RL = {rl_st:.1f} dB)",
              font=F(FONT_MONO_B, 24), fill=WHITE + (a,))
    draw.text((bx + 24, by + 56),
              f"Meg6+BD: {s_meg:5.1f} dB  |  FR408+BD: {s_bd:5.1f} dB  |  80mStub: {s_st:5.1f} dB",
              font=F(FONT_MONO_B, 20), fill=CYAN + (a,))
    draw.text((bx + 24, by + 98), verdict, font=F(FONT_MONO_B, 18), fill=accent + (a,))


def draw_serdes_matrix(ov, prog=1.0):
    if prog <= 0.01:
        return
    p = ease_out(prog)
    a_bg, a_tx = int(round(244 * p)), int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    x0, y0, x1, y1 = 72, 680, 1848, 1022
    draw_rr(draw, (x0, y0, x1, y1), radius=20, fill=(8, 14, 23, a_bg), outline=CYAN + (a_tx,), width=3)
    draw.text((x0 + 30, y0 + 20), "ONE CAUSAL SERDES SOLVER  ·  DJORDJEVIC-SARKAR, BACKDRILL & TOUCHSTONE VERIFIED",
              font=F(FONT_MONO_B, 22), fill=CYAN + (a_tx,))

    cards = [
        ("PCIe Gen5 FR408HR + BD", "IL 29.32 dB · +6.68 dB PASS ✓", GREEN),
        ("80 mil Un-Backdrilled Stub", "f_q 19.4G -> -44.8 dB Notch!", CRIMSON),
        ("Standard FR-4 + 80m Stub", "IL 41.96 dB -> -5.96 FAIL!", CRIMSON),
        ("Megtron 6 + Backdrill", "23.53 dB · 19.2 in Reach ✓", TEAL),
        ("100G PAM4 Tachyon + BD", "21.76 dB · +6.74 dB PASS ✓", GREEN),
        ("Touchstone v1.1 Export", "Passive Causal .s2p & .s4p ✓", AMBER),
    ]
    cw = (x1 - x0 - 96) // 3
    ch = 114
    for idx, (ct, cv, cc) in enumerate(cards):
        col, row = idx % 3, idx // 3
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
    a_bg, a_tx = int(round(238 * p)), int(round(255 * p))
    draw = ImageDraw.Draw(ov)

    if act_idx == 0:
        draw_matte_pill(ov, 48, 32, "3D SerDes Link & Backdrill Lab",
                        "Act 1: 80 mil Stub Notch  ·  Act 2: CNC Backdrill  ·  Act 3: 100G PAM4 Shoot-Out",
                        accent=CYAN, prog=p)
        x0, y0, x1, y1 = 1248, 32, 1872, 272
        draw_rr(draw, (x0, y0, x1, y1), radius=18, fill=(28, 10, 14, a_bg), outline=CRIMSON + (a_tx,), width=3)
        draw.text((x0 + 24, y0 + 18), "UN-BACKDRILLED 80 mil STUBS · PCIe5", font=F(FONT_MONO_B, 20), fill=AMBER + (a_tx,))
        draw.text((x0 + 24, y0 + 54), "QUARTER-WAVE NOTCH!", font=F(FONT_MONO_B, 28), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 24, y0 + 102), "Stub f_q:    19.4 GHz (Near 16G Nyq)", font=F(FONT_MONO, 21), fill=WHITE + (a_tx,))
        draw.text((x0 + 24, y0 + 136), "Notch SDD21: -44.8 dB · RL 11.3 dB", font=F(FONT_MONO_B, 21), fill=CRIMSON + (a_tx,))
        draw.text((x0 + 24, y0 + 174), "Reflections Starve RX Eye Envelope!", font=F(FONT_SANS_B, 21), fill=(255, 175, 165, a_tx))

        draw_matte_pill(ov, 48, 946,
                        "Act 1 · Hanging 80 mil Via Stubs Reflect Energy Back to TX!",
                        "Open-Circuit λ/4 Stub Resonance @ 19.4 GHz Carves a Deep SDD21 Notch & Spikes SDD11",
                        accent=CRIMSON, prog=p)

    elif act_idx == 1:
        draw_matte_pill(ov, 48, 32, "3D SerDes Link & Backdrill Lab",
                        "Act 1: 80 mil Stub Notch  ·  Act 2: CNC Backdrill  ·  Act 3: 100G PAM4 Shoot-Out",
                        accent=CYAN, prog=p)
        done = u >= 0.44
        ac = GREEN if done else AMBER
        x0, y0, x1, y1 = 1248, 32, 1872, 272
        draw_rr(draw, (x0, y0, x1, y1), radius=18,
                fill=(10, 28, 22, a_bg) if done else (28, 22, 10, a_bg),
                outline=ac + (a_tx,), width=3)
        draw.text((x0 + 24, y0 + 18), "CNC COUNTER-BORE BACKDRILL (<= 8 mil)", font=F(FONT_MONO_B, 20), fill=CYAN + (a_tx,))
        draw.text((x0 + 24, y0 + 54), "QUALIFIED PASS · +6.68 dB!" if done else "MILLING 80 mil STUBS...",
                  font=F(FONT_MONO_B, 28), fill=ac + (a_tx,))
        draw.text((x0 + 24, y0 + 102), "Stub f_q:    19.4 -> 193.9 GHz (10×)", font=F(FONT_MONO, 21), fill=WHITE + (a_tx,))
        draw.text((x0 + 24, y0 + 136), "Total IL:    29.32 dB · RL 24.3 dB", font=F(FONT_MONO_B, 21), fill=GREEN + (a_tx,))
        draw.text((x0 + 24, y0 + 174), "✓ Clean Differential Envelope to RX!", font=F(FONT_SANS_B, 21), fill=TEAL + (a_tx,))

        draw_matte_pill(ov, 48, 946,
                        "Act 2 · Precision Backdrilling Eliminates the 19.4 GHz Stub Notch!",
                        "Counter-Boring Down to <= 8 mil Restores 24.3 dB Return Loss & +6.68 dB PCIe5 Margin",
                        accent=GREEN, prog=p)

    else:
        # Act 3: Side-by-Side 100G PAM4 Shoot-Out (clean top-left & top-right cards in open navy sky!)
        lx0, ly0, lx1, ly1 = 44, 28, 764, 184
        rx0, ry0, rx1, ry1 = 1156, 28, 1876, 184

        draw_rr(draw, (lx0, ly0, lx1, ly1), radius=16, fill=(28, 10, 14, a_bg), outline=CRIMSON + (a_tx,), width=3)
        draw.text((lx0 + 24, ly0 + 16), "LEFT: FR408HR + 55 mil STUB @ 26.6 GHz", font=F(FONT_MONO_B, 23), fill=CRIMSON + (a_tx,))
        draw.text((lx0 + 24, ly0 + 58), "Total IL = 39.28 dB vs 28.5 dB Mask!", font=F(FONT_MONO_B, 21), fill=WHITE + (a_tx,))
        draw.text((lx0 + 24, ly0 + 102), "✗ CRITICAL FAIL (-10.8 dB) · Reach only 3.7 in", font=F(FONT_MONO_B, 19), fill=(255, 175, 165, a_tx))

        draw_rr(draw, (rx0, ry0, rx1, ry1), radius=16, fill=(10, 28, 22, a_bg), outline=GREEN + (a_tx,), width=3)
        draw.text((rx0 + 24, ry0 + 16), "RIGHT: TACHYON 100G + BACKDRILL (<=8 mil)", font=F(FONT_MONO_B, 23), fill=GREEN + (a_tx,))
        draw.text((rx0 + 24, ry0 + 58), "Total IL = 21.76 dB  ->  +6.74 dB PASS!", font=F(FONT_MONO_B, 21), fill=WHITE + (a_tx,))
        draw.text((rx0 + 24, ry0 + 102), "✓ Reach 13.3 in (3.6× Longer) · RL 24.3 dB", font=F(FONT_MONO_B, 19), fill=TEAL + (a_tx,))

        draw_matte_pill(ov, 48, 946,
                        "Act 3 · IEEE 802.3ck 100G PAM4 (106.25G) Laminate & Backdrill Shoot-Out",
                        "Ultra-Low-Loss Tachyon 100G (Df 0.0021) + Backdrill Cuts 26.6 GHz Loss by 17.5 dB!",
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

    x0, y0, x1, y1 = 204, 158, 1716, 922
    draw_rr(draw, (x0, y0, x1, y1), radius=28, fill=(10, 16, 26, int(248 * p)), outline=CYAN + (a_tx,), width=4)

    # Crisp vector Differential SerDes Eye / Wave Icon
    cx, cy = W // 2, 282
    draw_rr(draw, (cx - 72, cy - 72, cx + 72, cy + 72), radius=26, fill=(14, 34, 48, a_tx), outline=CYAN + (a_tx,), width=4)
    # Crisp open diamond eye inside badge
    draw.polygon([(cx - 48, cy), (cx, cy - 32), (cx + 48, cy), (cx, cy + 32)], outline=GREEN + (a_tx,), width=4)
    draw.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=AMBER + (a_tx,))

    draw.text((W // 2, 424), "SMTInsider — SerDes & Touchstone", font=F(FONT_SANS_B, 56), fill=WHITE + (a_tx,), anchor="mm")
    draw.text((W // 2, 498), "DJORDJEVIC-SARKAR  ·  PCIE GEN5/6  ·  100G PAM4  ·  .S2P / .S4P",
              font=F(FONT_MONO_B, 25), fill=CYAN + (a_tx,), anchor="mm")

    bx0, by0, bx1, by1 = W // 2 - 330, 586, W // 2 + 330, 682
    draw_rr(draw, (bx0, by0, bx1, by1), radius=20, fill=CYAN + (a_tx,), outline=WHITE + (a_tx,), width=3)
    draw.text((W // 2, (by0 + by1) // 2), "Launch SerDes & Touchstone",
              font=F(FONT_SANS_B, 33), fill=(8, 14, 22, a_tx), anchor="mm")

    draw.text((W // 2, 766), "www.smtinsider.com/tools", font=F(FONT_MONO_B, 38), fill=AMBER + (a_tx,), anchor="mm")
    draw.text((W // 2, 844), "✓ 31 Engineering Modules   ·   ✓ Causal SDD21/SDD11 & Backdrill   ·   ✓ Runs Locally in Browser",
              font=F(FONT_MONO, 22), fill=GREEN + (a_tx,), anchor="mm")


def render_frame(f_idx, ui_6k, s1_clip, s4_clip, random_access=False):
    t = f_idx / float(FPS)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    if t < T_S1_3D_END:
        base = s1_clip.get_frame(f_idx, random_access=random_access).copy()
        p = min(clamp((t - 0.35) / 0.55), clamp((T_S1_3D_END - t) / 0.40))
        draw_leader_callout(ov, 64, 58,
                            "80 mil VIA STUB · f_q = 19.4 GHz",
                            "SDD21 NOTCH -44.8 dB · RL SPIKES TO 11.3 dB",
                            620, 585, accent=CRIMSON, prog=p)
        draw_leader_callout(ov, 1130, 58,
                            "RX EYE ENVELOPE COLLAPSING",
                            "FR-4 + 80m STUB: 41.96 dB (-6.0 dB FAIL)",
                            1320, 440, accent=AMBER, prog=p)
        draw_matte_pill(ov, 56, 942,
                        "SMTInsider · SerDes Channel & Touchstone Analyzer",
                        "PCIe Gen5/6  ·  100G PAM4 (802.3ck)  ·  Djordjevic-Sarkar  ·  .s2p / .s4p",
                        accent=CYAN, prog=p)

    elif t < T_S1_TITLE_END:
        base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
        p = min(clamp((t - T_S1_3D_END) / 0.40), clamp((T_S1_TITLE_END - t) / 0.35))
        draw_title_card(ov, prog=p)

    elif t < T_S1_END:
        u = ease((t - T_S1_TITLE_END) / 1.4)
        base, cam = crop_ui_6k(ui_6k, (0, 0, 1920, lerp(1080, 960, u)))
        p1 = clamp((t - T_S1_TITLE_END - 0.15) / 0.45)
        p2 = clamp((t - T_S1_TITLE_END - 0.75) / 0.45)
        draw_highlight_box(ov, map_box(SI_TAB, cam), color=CYAN, prog=p1, width=4, radius=10)
        draw_highlight_box(ov, map_box(SERDES_TAB, cam), color=AMBER, prog=p2, width=4, radius=10)
        draw_matte_pill(ov, 0, 934,
                        "SI & High-Speed  →  SerDes & Touchstone",
                        "Causal Djordjevic-Sarkar Budget  ·  Backdrill Verification  ·  1-Click .s2p / .s4p",
                        accent=CYAN, prog=p1, center_x=True)

    elif t < T_S2_END:
        lt = t - T_S1_END  # 0..35.0s
        if lt < 10.0:
            u = ease(lt / 1.2)
            r = (lerp(0, 180, u), lerp(0, 56, u), lerp(1920, 1220, u), lerp(960, 641, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 0.5) / 0.5)
            draw_highlight_box(ov, map_box((254, 94, 1098, 286), cam), color=CYAN, prog=p, width=4)
            draw_matte_pill(ov, 0, 942,
                            "PCIe Gen5 (32 GT/s NRZ) @ 16 GHz Nyquist — 36 dB Budget",
                            "8.0 in · 85 Ω · Isola FR408HR (Dk 3.68 / Df 0.0092) · Backdrill ON (<= 8 mil)",
                            accent=CYAN, prog=p, center_x=True)
        elif lt < 22.0:
            u = ease((lt - 10.0) / 0.9)
            r = (lerp(180, 198, u), lerp(56, 132, u), lerp(1220, 1188, u), lerp(641, 689, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 10.3) / 0.5)
            draw_highlight_box(ov, map_box((262, 284, 1092, 376), cam), color=GREEN, prog=p, width=5)
            draw_matte_pill(ov, 0, 942,
                            "Total IL 29.32 dB · Headroom +6.68 dB · Return Loss 24.3 dB!",
                            "Causal Dk(16G) = 3.620 · Huray K = 1.59× · Max Compliant Reach = 11.6 in",
                            accent=GREEN, prog=p, center_x=True)
        else:
            u = ease((lt - 22.0) / 0.9)
            r = (lerp(198, 200, u), lerp(132, 210, u), lerp(1188, 1190, u), lerp(689, 767, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 22.3) / 0.5)
            draw_highlight_box(ov, map_box((262, 378, 1092, 430), cam), color=AMBER, prog=p, width=5)
            draw_matte_pill(ov, 0, 942,
                            "Skip Backdrill (80 mil Stub): f_q = 19.4 GHz -> -44.8 dB Notch!",
                            "On Standard FR-4 + 80 mil Stub: Total IL Explodes to 41.96 dB (-5.96 dB FAIL!)",
                            accent=CRIMSON, prog=p, center_x=True)

    elif t < T_S3_END:
        lt = t - T_S2_END  # 0..34.0s
        if lt < 10.0:
            u = ease(lt / 1.0)
            r = (lerp(200, 195, u), lerp(210, 390, u), lerp(1190, 1195, u), lerp(767, 952, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 0.5) / 0.5)
            draw_highlight_box(ov, map_box((604, 482, 1090, 664), cam), color=CRIMSON, prog=p, width=5)
            draw_matte_pill(ov, 0, 942,
                            "Laminate & Stub Shoot-Out: FR-4 Fails (-6.0 dB) · 100G FR408HR (-10.8 dB!)",
                            "Upgrade to Megtron 6 (23.5 dB / 19.2 in) or Tachyon 100G (21.8 dB PASS!)",
                            accent=CRIMSON, prog=p, center_x=True)
        elif lt < 28.3:
            u = ease((lt - 10.0) / 1.0)
            r = (lerp(195, 196, u), lerp(390, 518, u), lerp(1195, 1196, u), lerp(952, 1080, u))
            base, cam = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 10.4) / 0.5)
            draw_highlight_box(ov, map_box((254, 680, 1098, 1046), cam), color=AMBER, prog=p, width=4)

            # Smooth frequency sweep pausing at 16.0 GHz Nyquist & 19.4 GHz Stub Notch!
            st = lt - 10.0  # 0..18.3s
            if st < 2.2:
                fg = lerp(0.5, 16.0, ease(st / 2.2))
            elif st < 5.5:
                fg = 16.0
            elif st < 8.2:
                fg = lerp(16.0, 19.4, ease((st - 5.5) / 2.7))
            elif st < 13.5:
                fg = 19.4
            elif st < 16.0:
                fg = lerp(19.4, 30.0, ease((st - 13.5) / 2.5))
            else:
                fg = lerp(30.0, 19.4, ease((st - 16.0) / 1.8))

            draw_sparam_sweep_overlay(ov, cam, fg, prog=p)
            draw_matte_pill(ov, 64, 34,
                            "Live SDD21 / SDD11 Sweep (0.5 → 32 GHz): Quarter-Wave Stub Notch!",
                            "80 mil Stub Plunges SDD21 to -44.8 dB & Spikes SDD11 to -11.3 dB @ 19.4 GHz",
                            accent=AMBER, prog=p)
        else:
            u = ease((lt - 28.3) / 0.9)
            r = (lerp(196, 120, u), lerp(518, 420, u), lerp(1196, 1340, u), 1080)
            base, _ = crop_ui_6k(ui_6k, r)
            p = clamp((lt - 28.6) / 0.45)
            draw_serdes_matrix(ov, prog=p)

    elif t < T_S4_END:
        s4_t = t - T_S3_END  # 0..39.00s
        s4_f = int(round(s4_t * FPS))
        f3d = s4_clip.get_frame(s4_f, random_access=random_access)

        if s4_t < 0.45:
            p = ease(s4_t / 0.45)
            base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
            vx0, vy0 = int(round(lerp(VP_1080[0], 0, p))), int(round(lerp(VP_1080[1], 0, p)))
            vx1, vy1 = int(round(lerp(VP_1080[2], W, p))), int(round(lerp(VP_1080[3], H, p)))
            base.paste(f3d.resize((max(2, vx1 - vx0), max(2, vy1 - vy0)), Image.Resampling.LANCZOS), (vx0, vy0))
            draw_rr(ImageDraw.Draw(ov), (vx0, vy0, vx1, vy1), radius=max(2, int(round(10 * (1.0 - p)))),
                    outline=CYAN + (int(255 * (1.0 - p * 0.6)),), width=4)
        else:
            base = f3d.copy()
            if s4_t < 12.0:
                act_idx, act_u = 0, s4_t / 12.0
                hp = min(clamp((s4_t - 0.55) / 0.40), clamp((11.90 - s4_t) / 0.30))
            elif s4_t < 24.0:
                act_idx, act_u = 1, (s4_t - 12.0) / 12.0
                hp = min(clamp((s4_t - 12.25) / 0.40), clamp((23.90 - s4_t) / 0.30))
            else:
                act_idx, act_u = 2, (s4_t - 24.0) / 15.0
                hp = min(clamp((s4_t - 24.25) / 0.40), clamp((38.85 - s4_t) / 0.35))
            draw_s4_hud(ov, act_idx, act_u, prog=hp)

    else:
        lt = t - T_S4_END
        if lt < 0.45:
            p = ease(lt / 0.45)
            base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
            f3d = s4_clip.get_frame(1169, random_access=random_access)
            vx0, vy0 = int(round(lerp(0, VP_1080[0], p))), int(round(lerp(0, VP_1080[1], p)))
            vx1, vy1 = int(round(lerp(W, VP_1080[2], p))), int(round(lerp(H, VP_1080[3], p)))
            base.paste(f3d.resize((max(2, vx1 - vx0), max(2, vy1 - vy0)), Image.Resampling.LANCZOS), (vx0, vy0))
        elif t < 127.80:
            u = ease((lt - 0.45) / 1.0)
            base, cam = crop_ui_6k(ui_6k, (lerp(0, 960, u), lerp(0, 540, u), 1920, 1080))
            p = clamp((lt - 0.85) / 0.45)
            draw_highlight_box(ov, map_box((1108, 782, 1910, 1046), cam), color=GREEN, prog=p, width=5)
            draw_matte_pill(ov, 48, 42,
                            "✓ PRE-CHECK OK · IL 29.3 dB · Margin +6.7 dB",
                            "Causal Djordjevic-Sarkar & Backdrill Verified",
                            accent=GREEN, prog=p)
            draw_matte_pill(ov, 1138, 42,
                            "✓ Passive .s2p / .s4p Ready",
                            "Drop Straight into ADS, HFSS & HyperLynx",
                            accent=CYAN, prog=p)
        elif t < T_ENDCARD:
            u = ease((t - 127.80) / 1.5)
            base, _ = crop_ui_6k(ui_6k, (lerp(960, 0, u), lerp(540, 0, u), 1920, 1080))
        else:
            base, _ = crop_ui_6k(ui_6k, (0, 0, W, H))
            draw_end_card(ov, prog=clamp((t - T_ENDCARD) / 0.55))

    return Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="Render 16 native 1080p verification keyframes into dir")
    ap.add_argument("--render", help="Render final 136.00s 1920x1080@30fps MP4")
    args = ap.parse_args()

    ui_6k = Image.open(UI_6K_PATH).convert("RGB")
    s1_clip = ClipReader(S1_3D_PATH, 234)
    s4_clip = ClipReader(S4_3D_PATH, 1170)

    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        kfs = [
            ("kf01_s1_hook.jpg", 3.60),
            ("kf02_s1_title.jpg", 9.40),
            ("kf03_s1_tabs.jpg", 12.80),
            ("kf04_s2_inputs.jpg", 19.00),
            ("kf05_s2_kpis.jpg", 29.50),
            ("kf06_s2_stub_rule.jpg", 41.50),
            ("kf07_s3_bars.jpg", 54.00),
            ("kf08_s3_sparam_16g.jpg", 63.00),
            ("kf09_s3_sparam_19g.jpg", 70.00),
            ("kf10_s3_matrix.jpg", 80.50),
            ("kf11_trans_expand.jpg", 83.42),
            ("kf12_s4_act1_stub.jpg", 89.00),
            ("kf13_s4_act2_drill.jpg", 98.20),
            ("kf14_s4_act2_pass.jpg", 103.50),
            ("kf15_s4_act3_100g.jpg", 114.50),
            ("kf16_s5_precheck.jpg", 125.00),
            ("kf17_s5_endcard.jpg", 134.00),
        ]
        for fname, ts in kfs:
            img = render_frame(int(round(ts * FPS)), ui_6k, s1_clip, s4_clip, random_access=True)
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
                    print(f"[serdes_compose_1080p] {f_idx + 1}/{TOTAL_FRAMES} ({100.0 * (f_idx + 1) / TOTAL_FRAMES:.1f}%)",
                          file=sys.stderr, flush=True)
        finally:
            enc.stdin.close()
            rc = enc.wait()
            s1_clip.close()
            s4_clip.close()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {rc}")
        print(f"[serdes_compose_1080p] Done -> {args.render}")


if __name__ == "__main__":
    main()
