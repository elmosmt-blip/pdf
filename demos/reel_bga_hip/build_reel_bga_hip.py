#!/usr/bin/env python3
"""
SMTInsider Reel #15 (v2 Interactive True-Physics Master) — BGA Head-in-Pillow (HiP)
===================================================================================
Cinema-Interactive v5.6 PRO VFX Standard — Complete Interactive & Physical Rebuild:
  - ACT 1 (0.00–23.05 s): Interactive ICT & Thermal-Cycle Chamber (-40/+125 C, 0->420 cycles),
    live 4-wire Kelvin R(t) milliohm oscilloscope (14.2 mOhm -> chatter -> OPEN crash),
    animated precision engineer cursor + real optical Inspection Loupe showing hip_s2 dimple.
  - ACT 2 (23.05–70.50 s): LIVE 7-ball 3D-shaded PBR FCBGA Thermomechanical Reflow Simulator
    (PBRBgaChamber: continuous parabolic elastic bowing, Si 2.6 vs BT 15 ppm/C CTE strain,
    center balls coalescing into molten chrome while outer corners detach +165 um, oxidize into
    matte SnO2 crust, and indent concave HiP pillows on cooling), ending with an interactive
    click-to-zoom into the real 500x lab metallograph (hip_s2_xsec_hip_defect.png).
  - ACT 3 (70.50–97.90 s): Interactive ICT Spring Pogo-Pin Actuator (cursor compresses brass pin
    1.8 N -> closes cold gap -> 16.2 mOhm FALSE PASS -> releases -> OPEN!) + live AXI OBLIQUE
    TILT slider dragged 0 deg -> 55 deg driving continuous radiographic transition and real-time
    radiographic intensity line-scan I(z) exposing the -42% peanut neck dip!
  - ACT 4 (97.90–141.40 s): Interactive 3-Step SMT Process Optimizer driving PBRBgaChamber live
    step-by-step (Click 1: RTS 0.9 C/s -> Flux 14->74%; Click 2: N2 350 ppm -> laminar purge
    dissolves SnO2 14.2->0.8 nm into mirror chrome; Click 3: +15% Corner Paste -> domes bridge
    gap & surface tension snaps barrels), followed by Click 4 -> 500x Lab X-Section Verification
    with a crisp cursor-dragged calibrated optical caliper slider (0.00000 MAD hip_s2 vs hip_s4).
  - ACT 5 (141.40–159.00 s): Hero Glossy Midnight-Blue BGA PCB, IPC-7095D Rule Card & Sonar Outro.
  - Broadcast Audio: voice-00 mastered to -14.0 LUFS / True Peak <= -1.5 dBFS using zero-overshoot
    AAC encoding (-aac_coder twoloop -aac_pns 0 -aac_is 0 -aac_tns 0).
"""

import argparse
import math
import multiprocessing as mp
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/home/user/pdf/demos/reel_bga_hip")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from pbr_bga_sim import PBRBgaChamber, SIM_W, SIM_H  # noqa: E402

# -----------------------------------------------------------------------------
# CONFIGURATION & TIMELINE (locked to verified voice-00 stems: 152.50 s)
# -----------------------------------------------------------------------------
SCENES_DIR = ROOT / "scenes"
AUDIO_DIR = ROOT / "audio"
BUILD_DIR = ROOT / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = ROOT / "SMTInsider_BGA_Head_in_Pillow_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
SR = 48000
DURATION = 159.00
N_FRAMES = int(round(DURATION * FPS))
PBR_Y0 = 555  # Vertical placement of 1080x680 PBR chamber (555..1235)

VO_CLIPS = [
    (0.10,   AUDIO_DIR / "vo_01_hook.wav"),
    (23.45,  AUDIO_DIR / "vo_02_physics.wav"),
    (70.90,  AUDIO_DIR / "vo_03_trap.wav"),
    (98.30,  AUDIO_DIR / "vo_04_fix.wav"),
    (141.80, AUDIO_DIR / "vo_05_rule.wav"),
]

SHOTS = [
    (0.00,   23.05),   # Shot 0: Act 1 — Interactive ICT & Thermal-Cycle Chamber + Corner Loupe
    (23.05,  70.50),   # Shot 1: Act 2 — Live 7-Ball PBR Reflow Warpage Simulator + 500x Microscope Zoom
    (70.50,  97.90),   # Shot 2: Act 3 — Interactive ICT Pogo-Pin Force Test + 0->55 deg 3D AXI Tilt Slider
    (97.90,  141.40),  # Shot 3: Act 4 — 3-Step Interactive SMT Process Optimizer + 500x Optical Caliper
    (141.40, 159.00),  # Shot 4: Act 5 — Hero BGA PCB + IPC-7095D Design Rule Card + Golden Sonar Outro
]
TRANS_HALF = 0.42
TRANS_SPECS = [
    (23.05,  0, 1, "dolly_dive"),
    (70.50,  1, 2, "pull_glide"),
    (97.90,  2, 3, "focus_zoom"),
    (141.40, 3, 4, "tilt_bloom"),
]
T_OUTRO_0 = 155.35

# Palette (Cinema-Interactive v5.6 PRO VFX)
C_BG      = (6, 9, 15)
C_PANEL   = (9, 14, 24)
C_WHITE   = (244, 247, 252)
C_MUTED   = (146, 162, 186)
C_GOLD    = (246, 198, 92)
C_CYAN    = (64, 224, 255)
C_AMBER   = (255, 166, 62)
C_CRIMSON = (255, 72, 92)
C_EMERALD = (42, 232, 154)


# -----------------------------------------------------------------------------
# MATH / EASING HELPERS
# -----------------------------------------------------------------------------
def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e0 else 0.0
    u = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def smootherstep(x: float) -> float:
    u = clamp(x, 0.0, 1.0)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def ease_out_back(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    c1 = 1.35
    c3 = c1 + 1.0
    return 1.0 + c3 * ((u - 1.0) ** 3) + c1 * ((u - 1.0) ** 2)


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * clamp(u, 0.0, 1.0)


def cursor_path(t: float, keyframes):
    """
    Smooth precision cursor interpolation through [(t_k, x_k, y_k, click_t_or_None), ...].
    Returns (x, y, click_ripple_u in [0..1] or 0.0, pressed_bool).
    """
    if t <= keyframes[0][0]:
        x, y = keyframes[0][1], keyframes[0][2]
    elif t >= keyframes[-1][0]:
        x, y = keyframes[-1][1], keyframes[-1][2]
    else:
        x, y = keyframes[0][1], keyframes[0][2]
        for i in range(len(keyframes) - 1):
            t0, x0, y0, _ = keyframes[i]
            t1, x1, y1, _ = keyframes[i + 1]
            if t0 <= t <= t1:
                u = smootherstep((t - t0) / max(1e-4, t1 - t0))
                # Subtle natural arc perpendicular to travel
                dx, dy = x1 - x0, y1 - y0
                dist = math.hypot(dx, dy)
                arc = math.sin(math.pi * u) * min(22.0, dist * 0.08)
                nx, ny = (-dy / max(1.0, dist), dx / max(1.0, dist))
                x = x0 + dx * u + nx * arc
                y = y0 + dy * u + ny * arc
                break

    click_u = 0.0
    pressed = False
    for _, _, _, ct in keyframes:
        if ct is not None:
            dt = t - ct
            if 0.0 <= dt <= 0.55:
                click_u = max(click_u, dt / 0.55)
            if 0.0 <= dt <= 0.18:
                pressed = True
    return x, y, click_u, pressed


def draw_engineer_cursor(draw, gdraw, x: float, y: float, click_u: float = 0.0, pressed: bool = False,
                         col=C_CYAN, alpha: float = 1.0):
    """Crisp aerospace workstation pointer with concentric tactile click ripple."""
    if alpha <= 0.02:
        return
    if 0.0 < click_u < 1.0:
        r1 = 8.0 + click_u * 38.0
        a1 = (1.0 - click_u) * alpha
        draw.ellipse((x - r1, y - r1, x + r1, y + r1), outline=(*col, int(240 * a1)), width=3)
        if click_u > 0.15:
            u2 = (click_u - 0.15) / 0.85
            r2 = 6.0 + u2 * 24.0
            a2 = (1.0 - u2) * alpha * 0.75
            draw.ellipse((x - r2, y - r2, x + r2, y + r2), outline=(*C_WHITE, int(220 * a2)), width=2)
        glow_circle(gdraw, x, y, r1 * 0.9, col, 0.45 * a1)

    sc = 0.88 if pressed else 1.0
    pts_rel = [(0, 0), (0, 27), (7, 21), (12, 31), (16, 29), (11, 19), (20, 19)]
    shadow = [(x + dx * sc + 2.5, y + dy * sc + 3.0) for dx, dy in pts_rel]
    poly   = [(x + dx * sc,       y + dy * sc)       for dx, dy in pts_rel]
    draw.polygon(shadow, fill=(0, 0, 0, int(135 * alpha)))
    draw.polygon(poly, fill=(*C_WHITE, int(252 * alpha)), outline=(10, 16, 28, int(252 * alpha)))
    # Tiny cyan tip accent
    draw.ellipse((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=(*col, int(245 * alpha)))


# -----------------------------------------------------------------------------
# CALIBRATED REFLOW PROFILE, BGA WARPAGE & FLUX OXIDATION PHYSICS
# -----------------------------------------------------------------------------
def reflow_state(u_cycle: float, rts_u: float = 0.0, n2_u: float = 0.0, paste_u: float = 0.0):
    """
    Independent physically coupled reflow process controls:
      - rts_u   (0..1): Linear Ramp-to-Spike (0.9 C/s) + anti-HiP flux -> preserves Flux 14% -> 74%
      - n2_u    (0..1): Nitrogen purge (<500 ppm O2) -> collapses SnO2 oxide 14.2 -> 0.8 nm
      - paste_u (0..1): +15% corner aperture paste overprint -> bridges remaining lifted corner gap!
    """
    u = clamp(u_cycle, 0.0, 1.0)
    r = clamp(rts_u, 0.0, 1.0)
    n = clamp(n2_u, 0.0, 1.0)
    p = clamp(paste_u, 0.0, 1.0)

    if u < 0.30:
        t_bad = 25.0 + 150.0 * (u / 0.30)
    elif u < 0.62:
        t_bad = 175.0 + 23.0 * ((u - 0.30) / 0.32)
    elif u < 0.78:
        t_bad = 198.0 + 47.0 * math.sin(((u - 0.62) / 0.16) * (math.pi * 0.5))
    else:
        t_bad = 245.0 - 180.0 * (((u - 0.78) / 0.22) ** 1.15)

    if u < 0.76:
        t_good = 25.0 + 220.0 * (u / 0.76) ** 0.96
    else:
        t_good = 245.0 - 180.0 * (((u - 0.76) / 0.24) ** 1.15)

    temp_c = t_bad * (1.0 - r) + t_good * r
    w_therm = 18.0 + 147.0 * (clamp((temp_c - 125.0) / 120.0, 0.0, 1.0) ** 1.45)
    warp_um = w_therm * (1.0 - 0.16 * r)

    # Active flux capacity (%): driven primarily by RTS + anti-HiP flux
    flux_bad = 100.0 - 86.0 * smoothstep(0.18, 0.74, u)
    flux_good = 100.0 - 26.0 * smoothstep(0.25, 0.80, u)
    flux_pct = flux_bad * (1.0 - r) + flux_good * r

    # SnO2 oxide skin (nm): air soak grows 14.2 nm; RTS alone drops to ~9.5 nm; N2 <500 ppm slashes to 0.8 nm!
    ox_prog = smoothstep(0.32, 0.78, u)
    ox_air_soak = 1.2 + 13.0 * ox_prog
    ox_air_rts  = 1.2 + 8.3 * ox_prog
    ox_n2       = 0.8 + 0.1 * ox_prog
    ox_pre_n2 = ox_air_soak * (1.0 - r) + ox_air_rts * r
    sno2_nm = ox_pre_n2 * (1.0 - n) + ox_n2 * n

    paste_h_um = 105.0 + 26.0 * p
    gap_um = max(0.0, warp_um - paste_h_um)
    o2_ppm = 210000.0 * ((350.0 / 210000.0) ** n)
    return temp_c, warp_um, flux_pct, sno2_nm, gap_um, o2_ppm


_CURVE_US = np.linspace(0.0, 1.0, 96)
_T_AIR_CURVE = [reflow_state(float(u), 0.0, 0.0, 0.0)[0] for u in _CURVE_US]
_T_RTS_CURVE = [reflow_state(float(u), 1.0, 1.0, 1.0)[0] for u in _CURVE_US]
_W_AIR_CURVE = [reflow_state(float(u), 0.0, 0.0, 0.0)[1] for u in _CURVE_US]
_W_RTS_CURVE = [reflow_state(float(u), 1.0, 1.0, 1.0)[1] for u in _CURVE_US]
_F_AIR_CURVE = [reflow_state(float(u), 0.0, 0.0, 0.0)[2] for u in _CURVE_US]
_F_RTS_CURVE = [reflow_state(float(u), 1.0, 1.0, 1.0)[2] for u in _CURVE_US]

_RNG_BOKEH = np.random.default_rng(15152)
_BOKEH_SEEDS = [
    (float(_RNG_BOKEH.uniform(0, W)), float(_RNG_BOKEH.uniform(0, H)),
     float(_RNG_BOKEH.uniform(-10, 10)), float(_RNG_BOKEH.uniform(-8, 8)),
     float(_RNG_BOKEH.uniform(3.0, 9.0)))
    for _ in range(20)
]


# -----------------------------------------------------------------------------
# FONTS & SCENE LOADER
# -----------------------------------------------------------------------------
def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "hud_t":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 17),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 28),
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 23),
        "card_s":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 17),
        "card_xs": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 15),
        "sub":     ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 31),
        "rule_h":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "rule_b":  ImageFont.truetype("/tmp/ttf/Inter-Medium.ttf", 24),
        "rule_m":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 21),
        "outro_b": ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 44),
        "outro_s": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
    }


def load_cover(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    sc = max(W / iw, H / ih)
    nw, nh = int(round(iw * sc)), int(round(ih * sc))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    return im.crop((x0, y0, x0 + W, y0 + H))


def load_all_scenes():
    s2 = load_cover(SCENES_DIR / "hip_s2_xsec_hip_defect.png")
    s3 = load_cover(SCENES_DIR / "hip_s3_xray_2d_vs_3d.png")
    s4 = load_cover(SCENES_DIR / "hip_s4_xsec_coalesced.png")

    # Pre-build circular loupe micro-crop centered squarely on the real curved HiP cold seam & concave pillow!
    loupe_crop = s2.crop((325, 845, 755, 1275)).resize((216, 216), Image.Resampling.LANCZOS)
    lmask = Image.new("L", (216, 216), 0)
    ImageDraw.Draw(lmask).ellipse((4, 4, 212, 212), fill=255)

    # Pre-build Act 3 interactive right-panel radiograph:
    # Left panel (x=0..532) is 0 deg 2D X-ray; Right panel (x=547..1079) is 55 deg 3D AXI!
    # We create a mirrored 0-deg panel for the right half so dragging AXI TILT 0->55 deg smoothly
    # transforms the right view from 0 deg overhead into real 55 deg oblique 3D AXI!
    s3_left_tile = s3.crop((0, 694, 532, 1226))
    s3_zero_deg = s3.copy()
    s3_zero_deg.paste(s3_left_tile, (547, 694))

    # Pre-build PBR 7-ball thermomechanical simulator
    pbr = PBRBgaChamber(s2)

    return {
        "s1_bga":       load_cover(SCENES_DIR / "hip_s1_oblique_bga.png"),
        "s2_hip":       s2,
        "s3_xray_55":   s3,
        "s3_xray_0":    s3_zero_deg,
        "s4_good":      s4,
        "s5_hero":      load_cover(SCENES_DIR / "hip_s5_hero_bga_pcb.png"),
        "loupe_crop":   loupe_crop,
        "loupe_mask":   lmask,
        "pbr":          pbr,
    }


def make_vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.56)
    ny = (yy - H * 0.50) / (H * 0.54)
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.26 * np.maximum(0.0, r2 - 0.42), 0.60, 1.0)
    return vig[:, :, None]


def cam_transform(img: Image.Image, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    if abs(zoom - 1.0) < 1e-4 and abs(dx) < 0.25 and abs(dy) < 0.25:
        return img.copy()
    nw = max(W, int(round(W * zoom)))
    nh = max(H, int(round(H * zoom)))
    res = img.resize((nw, nh), Image.Resampling.BILINEAR)
    cx = (nw - W) * 0.5 - dx
    cy = (nh - H) * 0.5 - dy
    x0 = int(round(clamp(cx, 0.0, nw - W)))
    y0 = int(round(clamp(cy, 0.0, nh - H)))
    return res.crop((x0, y0, x0 + W, y0 + H))


def pt_cam(x: float, y: float, zoom: float, dx: float, dy: float):
    return (W * 0.5 + (x - W * 0.5) * zoom + dx, H * 0.5 + (y - H * 0.5) * zoom + dy)


# -----------------------------------------------------------------------------
# AUDIO SYNTHESIS & BROADCAST MASTERING (-14.0 LUFS / TP <= -1.5 dBFS)
# -----------------------------------------------------------------------------
def _load_wav_mono_48k(path: Path) -> np.ndarray:
    tmp = BUILD_DIR / f"_tmp_{path.stem}.wav"
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(tmp)],
        check=True,
    )
    with wave.open(str(tmp), "rb") as w:
        raw = w.readframes(w.getnframes())
    tmp.unlink(missing_ok=True)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _mix_in(buf: np.ndarray, sig: np.ndarray, t0: float, gain: float = 1.0):
    i0 = int(round(t0 * SR))
    if i0 >= len(buf) or i0 + len(sig) <= 0:
        return
    s0 = max(0, -i0)
    d0 = max(0, i0)
    n = min(len(sig) - s0, len(buf) - d0)
    if n > 0:
        buf[d0:d0 + n] += sig[s0:s0 + n] * gain


def _synth_optical_whoosh(dur: float, f0: float, f1: float) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 1.45
    ph = 2.0 * np.pi * np.cumsum(f0 * ((f1 / f0) ** u)) / SR
    rng = np.random.default_rng(int(f0 * 100 + f1))
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    noise = np.convolve(noise, np.ones(15, dtype=np.float32) / 15.0, mode="same")
    return env * (0.45 * np.sin(ph) + 0.25 * noise)


def _synth_sub_impact(dur: float, f0: float = 115.0, f1: float = 36.0) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.exp(-5.4 * u) * np.minimum(1.0, u / 0.015)
    ph = 2.0 * np.pi * np.cumsum(f0 * ((f1 / f0) ** (u ** 0.7))) / SR
    return env * (0.78 * np.sin(ph) + 0.20 * np.sin(2.0 * ph))


def _synth_radar_ping(dur: float = 0.28, freq: float = 960.0) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.exp(-8.5 * u) * np.minimum(1.0, u / 0.012)
    return env * (0.70 * np.sin(2.0 * np.pi * freq * u * dur) + 0.25 * np.sin(2.0 * np.pi * freq * 1.5 * u * dur))


def _synth_ui_tick(freq: float = 1620.0) -> np.ndarray:
    n = int(0.065 * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.exp(-36.0 * u) * np.minimum(1.0, u / 0.008)
    return env * (0.65 * np.sin(2.0 * np.pi * freq * u * 0.065) + 0.35 * np.sin(2.0 * np.pi * (freq * 1.48) * u * 0.065))


def _synth_pogo_click() -> np.ndarray:
    n = int(0.11 * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.exp(-26.0 * u) * np.minimum(1.0, u / 0.006)
    return env * (0.55 * np.sin(2.0 * np.pi * 620.0 * u * 0.11) + 0.45 * np.sin(2.0 * np.pi * 2380.0 * u * 0.11))


def _synth_n2_purge(dur: float = 2.4) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 0.75
    rng = np.random.default_rng(77350)
    wn = rng.normal(0.0, 1.0, n).astype(np.float32)
    bp = np.convolve(wn, np.ones(11, dtype=np.float32) / 11.0, mode="same")
    bp -= np.convolve(bp, np.ones(45, dtype=np.float32) / 45.0, mode="same")
    return env * bp * 0.75


def _synth_lock_chord(dur: float = 2.2) -> np.ndarray:
    n = int(dur * SR)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(1.0, t / 0.14) * np.exp(-1.55 * t)
    sig = np.zeros(n, dtype=np.float32)
    for f, a in [(220.0, 0.30), (277.18, 0.25), (329.63, 0.25), (440.0, 0.18), (659.25, 0.10)]:
        sig += a * np.sin(2.0 * np.pi * f * t)
    return env * sig


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo = np.zeros(n_tot, dtype=np.float32)
    for t0, p in VO_CLIPS:
        _mix_in(vo, _load_wav_mono_48k(p), t0, 1.0)

    tt = np.linspace(0.0, DURATION, n_tot, dtype=np.float32)
    bed = np.zeros(n_tot, dtype=np.float32)
    for f, a, fm in [(55.00, 0.30, 0.08), (110.00, 0.24, 0.11), (164.81, 0.17, 0.14), (220.00, 0.12, 0.18), (277.18, 0.08, 0.22)]:
        lfo = 0.72 + 0.28 * np.sin(2.0 * np.pi * fm * tt + f * 0.04)
        bed += a * lfo * np.sin(2.0 * np.pi * f * tt)
    bed *= np.minimum(1.0, tt / 1.5) * np.clip((DURATION - tt) / 2.2, 0.0, 1.0)

    hop = 480
    rms_ds = np.sqrt(np.maximum(1e-8, np.convolve(vo * vo, np.ones(hop * 8, dtype=np.float32) / (hop * 8), mode="same")))
    duck = 1.0 - 0.48 * np.clip(rms_ds / 0.045, 0.0, 1.0)
    bed_ducked = bed * duck * 0.070

    sfx = np.zeros(n_tot, dtype=np.float32)
    # Act 1 interactive clicks + field crash + loupe open
    _mix_in(sfx, _synth_ui_tick(1580.0), 1.40, 0.16)
    _mix_in(sfx, _synth_radar_ping(0.28, 860.0), 3.40, 0.12)
    _mix_in(sfx, _synth_ui_tick(1420.0), 7.90, 0.18)
    _mix_in(sfx, _synth_sub_impact(0.55, 118.0, 38.0), 9.45, 0.20)
    _mix_in(sfx, _synth_ui_tick(1820.0), 15.20, 0.16)
    # Transition 1
    _mix_in(sfx, _synth_optical_whoosh(0.92, 145.0, 1150.0), 22.63, 0.17)
    # Act 2 interactive clicks: CTE map, peak lift, cooling press, 500x lab zoom!
    _mix_in(sfx, _synth_ui_tick(1680.0), 24.80, 0.15)
    _mix_in(sfx, _synth_sub_impact(0.50, 96.0, 34.0), 42.50, 0.15)
    _mix_in(sfx, _synth_sub_impact(0.45, 88.0, 36.0), 61.80, 0.14)
    _mix_in(sfx, _synth_ui_tick(1860.0), 66.20, 0.17)
    # Transition 2
    _mix_in(sfx, _synth_optical_whoosh(0.92, 920.0, 210.0), 70.08, 0.17)
    # Act 3 interactive ICT pogo-pin press/release + 55 deg AXI peanut lock!
    _mix_in(sfx, _synth_pogo_click(), 79.80, 0.20)
    _mix_in(sfx, _synth_radar_ping(0.22, 1040.0), 80.50, 0.11)
    _mix_in(sfx, _synth_pogo_click(), 85.40, 0.16)
    _mix_in(sfx, _synth_ui_tick(1540.0), 88.40, 0.15)
    _mix_in(sfx, _synth_radar_ping(0.32, 1140.0), 92.60, 0.16)
    # Transition 3
    _mix_in(sfx, _synth_optical_whoosh(0.92, 175.0, 1080.0), 97.48, 0.17)
    # Act 4 interactive 3-step SMT Process Optimizer + 500x Lab Caliper Verify!
    _mix_in(sfx, _synth_ui_tick(1600.0), 100.20, 0.19)    # Click 1: RTS 0.9 C/s
    _mix_in(sfx, _synth_ui_tick(1720.0), 109.20, 0.19)    # Click 2: N2 350 ppm
    _mix_in(sfx, _synth_n2_purge(2.50),  109.40, 0.18)    # Laminar N2 purge whisper
    _mix_in(sfx, _synth_ui_tick(1840.0), 119.00, 0.19)    # Click 3: +15% Corner Paste
    _mix_in(sfx, _synth_lock_chord(2.20), 123.00, 0.17)   # Barrel surface-tension snap!
    _mix_in(sfx, _synth_ui_tick(1920.0), 128.50, 0.18)    # Click 4: 500x Lab Verify
    _mix_in(sfx, _synth_lock_chord(2.00), 134.80, 0.15)   # 500x IMC PASS lock!
    # Transition 4
    _mix_in(sfx, _synth_optical_whoosh(0.95, 220.0, 880.0), 140.98, 0.17)
    # Act 5 Design Rule ticks + Golden Sonar Outro
    for bt in (142.80, 144.25, 145.70, 147.15):
        _mix_in(sfx, _synth_ui_tick(1660.0), bt, 0.13)
    _mix_in(sfx, _synth_lock_chord(2.80), T_OUTRO_0, 0.15)

    sfx_r = np.roll(sfx, int(0.006 * SR))
    bed_r = np.roll(bed_ducked, int(0.011 * SR))
    left = np.nan_to_num(np.clip(vo * 0.92 + bed_ducked + sfx, -0.98, 0.98), nan=0.0)
    right = np.nan_to_num(np.clip(vo * 0.92 + bed_r + sfx_r, -0.98, 0.98), nan=0.0)

    raw_wav = BUILD_DIR / "master_raw.wav"
    pcm = (np.stack([left, right], axis=1) * 32767.0).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    out_wav = BUILD_DIR / "master_broadcast.wav"
    af = "loudnorm=I=-14.0:TP=-1.8:LRA=7.0,alimiter=limit=0.79:attack=0.5:release=50:level=disabled"
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
    )
    return out_wav


# -----------------------------------------------------------------------------
# QUARTER-RES OPTICAL BLOOM & COMPOSITING
# -----------------------------------------------------------------------------
def glow_circle(gdraw, x: float, y: float, r: float, col, strength: float = 0.5):
    if strength <= 0.01 or r <= 1.0:
        return
    qx, qy, qr = x * 0.25, y * 0.25, max(1.5, r * 0.25)
    gdraw.ellipse((qx - qr, qy - qr, qx + qr, qy + qr), fill=(col[0], col[1], col[2], int(clamp(strength) * 255)))


def glow_line(gdraw, p0, p1, col, width: float = 8.0, strength: float = 0.5):
    if strength <= 0.01:
        return
    gdraw.line(
        [(p0[0] * 0.25, p0[1] * 0.25), (p1[0] * 0.25, p1[1] * 0.25)],
        fill=(col[0], col[1], col[2], int(clamp(strength) * 255)),
        width=max(1, int(round(width * 0.25))),
    )


def glow_polyline(gdraw, pts, col, width: float = 6.0, strength: float = 0.45):
    if strength <= 0.01 or len(pts) < 2:
        return
    qpts = [(p[0] * 0.25, p[1] * 0.25) for p in pts]
    gdraw.line(qpts, fill=(col[0], col[1], col[2], int(clamp(strength) * 255)), width=max(1, int(round(width * 0.25))))


def composite_glow_and_ov(base_rgb: Image.Image, ov_rgba: Image.Image, glow_q: Image.Image, vig: np.ndarray | None) -> Image.Image:
    g_soft = glow_q.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.Resampling.BILINEAR)
    g_core = glow_q.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.Resampling.BILINEAR)

    b_arr = np.array(base_rgb, dtype=np.float32, copy=True)
    if vig is not None:
        b_arr *= vig
    gs = np.asarray(g_soft, dtype=np.float32)
    b_arr += gs[:, :, :3] * (gs[:, :, 3:4] * (0.72 / 255.0))
    gc = np.asarray(g_core, dtype=np.float32)
    b_arr += gc[:, :, :3] * (gc[:, :, 3:4] * (0.50 / 255.0))
    np.clip(b_arr, 0.0, 255.0, out=b_arr)

    ov = np.asarray(ov_rgba, dtype=np.float32)
    oa = ov[:, :, 3:4] * (1.0 / 255.0)
    b_arr *= (1.0 - oa)
    b_arr += ov[:, :, :3] * oa
    np.clip(b_arr, 0.0, 255.0, out=b_arr)
    return Image.fromarray(b_arr.astype(np.uint8))


def composite_chrome_strips(world: Image.Image, ov_g: Image.Image, gq: Image.Image) -> Image.Image:
    out = world.copy()
    g_soft = gq.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.Resampling.BILINEAR)
    g_core = gq.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.Resampling.BILINEAR)
    for y0, y1 in ((0, 160), (1500, 1760)):
        box = (0, y0, W, y1)
        b_arr = np.array(out.crop(box), dtype=np.float32)
        gs = np.asarray(g_soft.crop(box), dtype=np.float32)
        b_arr += gs[:, :, :3] * (gs[:, :, 3:4] * (0.72 / 255.0))
        gc = np.asarray(g_core.crop(box), dtype=np.float32)
        b_arr += gc[:, :, :3] * (gc[:, :, 3:4] * (0.50 / 255.0))
        np.clip(b_arr, 0.0, 255.0, out=b_arr)
        ov = np.asarray(ov_g.crop(box), dtype=np.float32)
        oa = ov[:, :, 3:4] * (1.0 / 255.0)
        b_arr *= (1.0 - oa)
        b_arr += ov[:, :, :3] * oa
        np.clip(b_arr, 0.0, 255.0, out=b_arr)
        out.paste(Image.fromarray(b_arr.astype(np.uint8)), (0, y0))
    return out


# -----------------------------------------------------------------------------
# REUSABLE TACTILE WORKSTATION UI COMPONENTS
# -----------------------------------------------------------------------------
def draw_layer_switcher(draw, gdraw, fonts, tabs, active_idx, alpha=1.0):
    if alpha <= 0.01:
        return
    x, y = 44, 124
    for i, (label, col) in enumerate(tabs):
        tw = int(draw.textlength(label, font=fonts["card_xs"])) + 22
        act = (i == active_idx)
        bg = (16, 26, 40, int(235 * alpha)) if act else (9, 14, 24, int(185 * alpha))
        bd = (*col, int(242 * alpha)) if act else (52, 66, 88, int(160 * alpha))
        tc = (*col, int(252 * alpha)) if act else (*C_MUTED, int(195 * alpha))
        draw.rounded_rectangle((x, y, x + tw, y + 32), radius=7, fill=bg, outline=bd, width=(2 if act else 1))
        draw.text((x + 11, y + 7), label, font=fonts["card_xs"], fill=tc)
        if act:
            glow_line(gdraw, (x + 8, y + 16), (x + tw - 8, y + 16), col, width=10, strength=0.20 * alpha)
        x += tw + 8


def draw_sim_scrubber(draw, gdraw, fonts, label, progress, temp_c, warp_um, flux_pct, col, alpha=1.0):
    if alpha <= 0.01:
        return (72.0, 1464.0)
    x0, y0, x1, y1 = 52, 1412, 1028, 1484
    draw.rounded_rectangle((x0, y0, x1, y1), radius=11,
                           fill=(*C_PANEL, int(234 * alpha)), outline=(*col, int(185 * alpha)), width=1)
    px, py = x0 + 20, y0 + 14
    draw.polygon([(px, py), (px, py + 14), (px + 12, py + 7)], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 40, y0 + 12), f"{label}  T = {temp_c:5.1f}°C", font=fonts["card_xs"], fill=(*C_WHITE, int(238 * alpha)))
    draw.text((x0 + 420, y0 + 12), f"WARP: +{warp_um:3.0f} µm", font=fonts["card_xs"], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 634, y0 + 12), f"FLUX: {flux_pct:3.0f}%", font=fonts["card_xs"], fill=(*C_GOLD, int(235 * alpha)))
    draw.text((x0 + 812, y0 + 12), "0.80mm FCBGA", font=fonts["card_xs"], fill=(*C_MUTED, int(220 * alpha)))

    bx0, by, bx1 = x0 + 20, y0 + 52, x1 - 20
    draw.rounded_rectangle((bx0, by - 4, bx1, by + 4), radius=4, fill=(28, 38, 56, int(235 * alpha)))
    kx = bx0 + clamp(progress, 0.0, 1.0) * (bx1 - bx0)
    draw.rounded_rectangle((bx0, by - 4, max(bx0 + 6, kx), by + 4), radius=4, fill=(*col, int(242 * alpha)))
    draw.ellipse((kx - 9, by - 9, kx + 9, by + 9), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, by, 24, col, 0.45 * alpha)
    return (kx, by)


def draw_toggle_pill(draw, x, y, w, h, on_u: float, col_on, col_off, alpha: float = 1.0):
    bg_r = int(lerp(28, col_on[0] * 0.32, on_u))
    bg_g = int(lerp(38, col_on[1] * 0.32, on_u))
    bg_b = int(lerp(56, col_on[2] * 0.32, on_u))
    bd_c = tuple(int(lerp(col_off[i], col_on[i], on_u)) for i in range(3))
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2,
                           fill=(bg_r, bg_g, bg_b, int(242 * alpha)), outline=(*bd_c, int(235 * alpha)), width=2)
    kr = h * 0.36
    kx = lerp(x + h * 0.5, x + w - h * 0.5, on_u)
    ky = y + h * 0.5
    draw.ellipse((kx - kr, ky - kr, kx + kr, ky + kr), fill=(*C_WHITE, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 1 HUDs: INTERACTIVE ICT / THERMAL CHAMBER + 4-WIRE KELVIN OSCILLOSCOPE
# -----------------------------------------------------------------------------
def draw_act1_console(draw, gdraw, fonts, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    is_fail = (t >= 9.45)
    is_cyc = (t >= 7.90)
    is_loupe = (t >= 15.20)
    col = C_CRIMSON if is_fail else (C_AMBER if is_cyc else C_CYAN)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "RELIABILITY BENCH · BALL A1", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Interactive Button 1: Factory ICT / 2D X-ray
    b1_act = (1.40 <= t < 7.90)
    b1_bg = (14, 54, 48, int(240 * alpha)) if (t >= 1.40 and not is_cyc) else (16, 24, 38, int(225 * alpha))
    b1_bd = C_EMERALD if t >= 1.40 else C_MUTED
    draw.rounded_rectangle((x0 + 14, y0 + 42, x1 - 14, y0 + 96), radius=9,
                           fill=b1_bg, outline=(*b1_bd, int(230 * alpha)), width=(2 if b1_act else 1))
    draw.text((x0 + 26, y0 + 50), "1. FACTORY ICT + 2D X-RAY", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 26, y0 + 71), "DAY 1: PASS · 14.2 mOhm", font=fonts["card_xs"], fill=(*C_EMERALD, int(245 * alpha)))

    # Interactive Button 2: Thermal Chamber -40/+125 C
    b2_bg = (68, 18, 28, int(240 * alpha)) if is_fail else ((56, 36, 16, int(235 * alpha)) if is_cyc else (16, 24, 38, int(225 * alpha)))
    b2_bd = C_CRIMSON if is_fail else (C_AMBER if is_cyc else C_MUTED)
    draw.rounded_rectangle((x0 + 14, y0 + 108, x1 - 14, y0 + 174), radius=9,
                           fill=b2_bg, outline=(*b2_bd, int(235 * alpha)), width=(2 if is_cyc else 1))
    draw.text((x0 + 26, y0 + 116), "2. RUN THERMAL CYCLE (-40/+125°C)", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    cyc_n = int(lerp(0, 420, smoothstep(7.90, 12.80, t))) if is_cyc else 0
    st2 = f"CYCLES: {cyc_n:3d} · WEEK 3 OPEN!" if is_fail else (f"CYCLING: {cyc_n:3d} · CHATTER..." if is_cyc else "IDLE (0 CYCLES)")
    draw.text((x0 + 26, y0 + 142), st2, font=fonts["card_xs"], fill=(*b2_bd, int(248 * alpha)))

    # Interactive Button 3: Corner A1 Microscope Loupe
    b3_bg = (42, 24, 52, int(240 * alpha)) if is_loupe else (16, 24, 38, int(225 * alpha))
    b3_bd = C_AMBER if is_loupe else C_MUTED
    draw.rounded_rectangle((x0 + 14, y0 + 186, x1 - 14, y0 + 240), radius=9,
                           fill=b3_bg, outline=(*b3_bd, int(235 * alpha)), width=(2 if is_loupe else 1))
    draw.text((x0 + 26, y0 + 194), "3. INSPECT CORNER A1 LOUPE", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 26, y0 + 215), "COLD DIMPLE · ZERO FUSION" if is_loupe else "CLICK TO MAGNIFY JOINT",
              font=fonts["card_xs"], fill=(*(C_CRIMSON if is_loupe else C_MUTED), int(245 * alpha)))

    # Status footer bar
    ft_txt = "FAILURE: INTERMITTENT HiP OPEN" if is_fail else "FACTORY RELEASE: 100% PASS"
    ft_col = C_CRIMSON if is_fail else C_EMERALD
    draw.rounded_rectangle((x0 + 14, y0 + 252, x1 - 14, y1 - 12), radius=7,
                           fill=(10, 16, 26, int(240 * alpha)), outline=(*ft_col, int(210 * alpha)), width=1)
    fw = draw.textlength(ft_txt, font=fonts["card_xs"])
    draw.text(((x0 + x1 - fw) * 0.5, y0 + 261), ft_txt, font=fonts["card_xs"], fill=(*ft_col, int(252 * alpha)))


def draw_act1_kelvin_scope(draw, gdraw, fonts, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 468, 118, 1036, 474
    is_fail = (t >= 9.45)
    is_cyc = (t >= 7.90)
    col = C_CRIMSON if is_fail else (C_AMBER if is_cyc else C_EMERALD)

    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), "4-WIRE KELVIN R(t) · CORNER A1", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    badge = "OPEN!" if is_fail else ("STRESS" if is_cyc else "PASS")
    bbg = (78, 18, 28, int(240 * alpha)) if is_fail else ((56, 36, 14, int(240 * alpha)) if is_cyc else (14, 60, 42, int(240 * alpha)))
    draw.rounded_rectangle((x1 - 108, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=bbg, outline=(*col, int(235 * alpha)), width=1)
    bw = draw.textlength(badge, font=fonts["card_xs"])
    draw.text((x1 - 61 - bw * 0.5, y0 + 12), badge, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # UPPER TRACE: Live Kelvin Resistance R(t) (0 .. 500 mOhm + OPEN rail!)
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 178
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    # 500 mOhm failure threshold dashed rail
    y_thr = py0 + 30
    for gx in range(px0 + 8, px1 - 8, 16):
        draw.line([(gx, y_thr), (min(gx + 8, px1 - 8), y_thr)], fill=(*C_CRIMSON, int(145 * alpha)), width=1)
    draw.text((px0 + 8, py0 + 6), "R_joint (mOhm)   IPC OPEN LIMIT (>500 mOhm)", font=fonts["card_xs"], fill=(*C_MUTED, int(220 * alpha)))

    pts_r = []
    n_pts = 84
    for i in range(n_pts):
        u_x = i / (n_pts - 1)
        x = px0 + 8 + u_x * (px1 - px0 - 16)
        t_samp = max(0.0, t - (1.0 - u_x) * 8.5)
        if t_samp < 7.90:
            r_val = 14.2 + 0.9 * math.sin(t_samp * 5.0 + i * 0.3)
        elif t_samp < 9.45:
            uu = (t_samp - 7.90) / 1.55
            chatter = (0.5 + 0.5 * math.sin(t_samp * 34.0)) * (uu ** 1.6) * 320.0
            r_val = 14.2 + 65.0 * uu + chatter
        else:
            # Intermittent open crack: pegged to OPEN rail (>500 mOhm) with brief micro-chatter drops
            ch = 540.0 if (math.sin(t_samp * 17.0) > -0.68) else 340.0
            r_val = ch
        y = py1 - 12 - clamp(r_val / 560.0, 0.0, 1.0) * (py1 - py0 - 40)
        pts_r.append((x, y))
    draw.line(pts_r, fill=(*col, int(248 * alpha)), width=3)
    glow_polyline(gdraw, pts_r, col, width=8, strength=0.35 * alpha)
    draw.ellipse((pts_r[-1][0] - 5, pts_r[-1][1] - 5, pts_r[-1][0] + 5, pts_r[-1][1] + 5), fill=(*C_WHITE, int(252 * alpha)))

    # LOWER TRACE: Thermal Chamber Cycling (-40 C <-> +125 C)
    qx0, qy0, qx1, qy1 = x0 + 18, y0 + 188, x1 - 18, y0 + 276
    draw.rounded_rectangle((qx0, qy0, qx1, qy1), radius=8, fill=(5, 9, 16, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    draw.text((qx0 + 8, qy0 + 6), "CHAMBER T(t): -40°C / +125°C JEDEC TC-G", font=fonts["card_xs"], fill=(*C_CYAN, int(225 * alpha)))
    pts_t = []
    for i in range(n_pts):
        u_x = i / (n_pts - 1)
        x = qx0 + 8 + u_x * (qx1 - qx0 - 16)
        t_samp = max(0.0, t - (1.0 - u_x) * 8.5)
        if t_samp < 7.90:
            tc = 25.0
        else:
            tc = 42.5 + 82.5 * math.sin((t_samp - 7.90) * 3.8)
        y = qy1 - 10 - clamp((tc + 50.0) / 190.0, 0.0, 1.0) * (qy1 - qy0 - 34)
        pts_t.append((x, y))
    draw.line(pts_t, fill=(*C_AMBER, int(235 * alpha)), width=2)

    # Readout metrics row
    ry = y0 + 292
    r_disp = ">10 MOhm" if is_fail else ("184 mOhm" if is_cyc else "14.2 mOhm")
    cyc_disp = f"{int(lerp(0, 420, smoothstep(7.90, 12.80, t)))} CYC" if is_cyc else "DAY 1"
    gap_disp = "CRACKED" if is_fail else ("STRESSED" if is_cyc else "PIN SHUT")
    metrics = [
        ("KELVIN R_A1", r_disp, col),
        ("THERMAL AGE", cyc_disp, C_AMBER if is_cyc else C_CYAN),
        ("JOINT STATE", gap_disp, col),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx = x0 + 18 + i * mw
        draw.text((mx, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 2 & ACT 4 RIGHT HUD: LIVE REFLOW PROFILE T(t) + WARPAGE & FLUX TELEMETRY
# -----------------------------------------------------------------------------
def draw_reflow_warpage_hud(draw, gdraw, fonts, u_cycle: float, rts_u: float, n2_u: float, paste_u: float,
                            title: str, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    temp_c, warp_um, flux_pct, sno2_nm, gap_um, o2_ppm = reflow_state(u_cycle, rts_u, n2_u, paste_u)
    all_fixed = (rts_u > 0.5 and n2_u > 0.5 and paste_u > 0.5)
    col = C_EMERALD if all_fixed else (C_CYAN if n2_u > 0.5 else (C_CRIMSON if (warp_um > 100.0 or sno2_nm > 6.0) else C_AMBER))

    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), f"REFLOW SIM · {title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    st_txt = "FUSED" if all_fixed else ("N2 CLEAN" if n2_u > 0.5 else ("RTS ON" if rts_u > 0.5 else "HiP RISK"))
    st_bg = (14, 60, 42, int(240 * alpha)) if all_fixed else ((14, 46, 58, int(240 * alpha)) if n2_u > 0.5 else (78, 18, 28, int(240 * alpha)))
    draw.rounded_rectangle((x1 - 118, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=st_bg, outline=(*col, int(235 * alpha)), width=1)
    sw_t = draw.textlength(st_txt, font=fonts["card_xs"])
    draw.text((x1 - 66 - sw_t * 0.5, y0 + 12), st_txt, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # UPPER PLOT: Reflow Temperature T(t) (20..265 C) + 217 C SAC305 Liquidus line!
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 166
    pw = px1 - px0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(236 * alpha)), outline=(34, 46, 66, int(190 * alpha)), width=1)
    y_top_p, y_bot_p = py0 + 22, py1 - 14
    y_span = y_bot_p - y_top_p

    y_217 = y_bot_p - ((217.0 - 20.0) / 245.0) * y_span
    for gx in range(px0 + 8, px1 - 8, 16):
        draw.line([(gx, y_217), (min(gx + 8, px1 - 8), y_217)], fill=(*C_GOLD, int(145 * alpha)), width=1)
    draw.text((px0 + 8, py0 + 4), "OVEN T(t)   217°C SAC305 LIQUIDUS", font=fonts["card_xs"], fill=(*C_GOLD, int(225 * alpha)))

    # Ghost baseline long-soak curve
    ghost_pts = [(px0 + 8 + float(u) * (pw - 16), y_bot_p - clamp((tc - 20.0) / 245.0, 0.0, 1.0) * y_span)
                 for u, tc in zip(_CURVE_US, _T_AIR_CURVE)]
    draw.line(ghost_pts, fill=(*C_CRIMSON, int((78 if rts_u > 0.2 else 210) * alpha)), width=2)

    cur_pts = []
    for u, tb, tg in zip(_CURVE_US, _T_AIR_CURVE, _T_RTS_CURVE):
        tc = tb * (1.0 - rts_u) + tg * rts_u
        cur_pts.append((px0 + 8 + float(u) * (pw - 16), y_bot_p - clamp((tc - 20.0) / 245.0, 0.0, 1.0) * y_span))
    t_col = C_EMERALD if rts_u > 0.5 else C_AMBER
    draw.line(cur_pts, fill=(*t_col, int(242 * alpha)), width=3)
    glow_polyline(gdraw, cur_pts, t_col, width=8, strength=0.25 * alpha)

    mx = px0 + 8 + clamp(u_cycle, 0.0, 1.0) * (pw - 16)
    my = y_bot_p - clamp((temp_c - 20.0) / 245.0, 0.0, 1.0) * y_span
    draw.line([(mx, py0 + 20), (mx, py1 - 6)], fill=(*C_WHITE, int(115 * alpha)), width=1)
    draw.ellipse((mx - 6, my - 6, mx + 6, my + 6), fill=(*C_WHITE, int(252 * alpha)), outline=(*t_col, int(252 * alpha)), width=2)
    glow_circle(gdraw, mx, my, 18, t_col, 0.45 * alpha)

    # LOWER PLOT: Corner Warpage (+um) & Active Flux (%)
    qx0, qy0, qx1, qy1 = x0 + 18, y0 + 176, x1 - 18, y0 + 278
    draw.rounded_rectangle((qx0, qy0, qx1, qy1), radius=8, fill=(5, 9, 16, int(236 * alpha)), outline=(34, 46, 66, int(190 * alpha)), width=1)
    qt, qb = qy0 + 22, qy1 - 10
    qs = qb - qt
    draw.text((qx0 + 8, qy0 + 4), "CORNER LIFT (+µm)   ACTIVE FLUX (%)", font=fonts["card_xs"], fill=(*C_MUTED, int(225 * alpha)))

    w_pts = [(qx0 + 8 + float(u) * (pw - 16), qb - clamp((wb * (1.0 - rts_u) + wg * rts_u) / 185.0, 0.0, 1.0) * qs)
             for u, wb, wg in zip(_CURVE_US, _W_AIR_CURVE, _W_RTS_CURVE)]
    f_pts = [(qx0 + 8 + float(u) * (pw - 16), qb - clamp((fb * (1.0 - rts_u) + fg * rts_u) / 110.0, 0.0, 1.0) * qs)
             for u, fb, fg in zip(_CURVE_US, _F_AIR_CURVE, _F_RTS_CURVE)]
    draw.line(w_pts, fill=(*C_AMBER, int(235 * alpha)), width=2)
    draw.line(f_pts, fill=(*(C_EMERALD if rts_u > 0.5 else C_CRIMSON), int(235 * alpha)), width=2)
    mx2 = qx0 + 8 + clamp(u_cycle, 0.0, 1.0) * (pw - 16)
    draw.line([(mx2, qy0 + 20), (mx2, qy1 - 6)], fill=(*C_WHITE, int(115 * alpha)), width=1)

    # Bottom 3 live KPI readouts
    ry = y0 + 292
    ox_col = C_EMERALD if sno2_nm < 2.0 else (C_AMBER if sno2_nm < 10.5 else C_CRIMSON)
    fl_col = C_EMERALD if flux_pct > 55.0 else (C_AMBER if flux_pct > 25.0 else C_CRIMSON)
    metrics = [
        ("CORNER LIFT", f"+{warp_um:3.0f} µm", C_CRIMSON if warp_um > 110.0 else C_AMBER),
        ("ACTIVE FLUX", f"{flux_pct:3.0f}%",   fl_col),
        ("SnO2 OXIDE",  f"{sno2_nm:4.1f} nm",  ox_col),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx_i = x0 + 18 + i * mw
        draw.text((mx_i, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx_i, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 2 LEFT PANEL: INTERACTIVE REFLOW CHAMBER TELEMETRY & 500x MICROSCOPE
# -----------------------------------------------------------------------------
def draw_act2_chamber_panel(draw, gdraw, fonts, t: float, temp_c: float, warp_um: float,
                            flux_pct: float, sno2_nm: float, cte_on: bool, zoom_lab_on: bool, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    col = C_CRIMSON if sno2_nm > 6.5 else C_AMBER
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "THERMOMECHANICAL CHAMBER", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Toggle 1: CTE Strain Overlay
    draw.rounded_rectangle((x0 + 14, y0 + 40, x1 - 14, y0 + 88), radius=8,
                           fill=(26, 30, 46, int(235 * alpha)) if cte_on else (14, 20, 32, int(225 * alpha)),
                           outline=(*(C_AMBER if cte_on else C_MUTED), int(225 * alpha)), width=1)
    draw.text((x0 + 24, y0 + 47), "CTE STRAIN MAP (5.8×)", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 66), "Si: 2.6 vs BT: 15 ppm/°C", font=fonts["card_xs"], fill=(*C_AMBER, int(238 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 50, 50, 26, 1.0 if cte_on else 0.0, C_AMBER, C_MUTED, alpha)

    # Live horizontal gauge bars: Active Flux & SnO2 Oxide
    draw.text((x0 + 18, y0 + 100), f"ACTIVE FLUX CAPACITY: {flux_pct:3.0f}%", font=fonts["card_xs"], fill=(*C_WHITE, int(238 * alpha)))
    draw.rounded_rectangle((x0 + 18, y0 + 122, x1 - 18, y0 + 138), radius=6, fill=(22, 30, 44, int(238 * alpha)))
    fw_bar = int(clamp(flux_pct / 100.0, 0.02, 1.0) * (x1 - x0 - 36))
    fcol = C_EMERALD if flux_pct > 55 else (C_AMBER if flux_pct > 25 else C_CRIMSON)
    draw.rounded_rectangle((x0 + 18, y0 + 122, x0 + 18 + fw_bar, y0 + 138), radius=6, fill=(*fcol, int(242 * alpha)))

    draw.text((x0 + 18, y0 + 148), f"SnO2 OXIDE SKIN: {sno2_nm:4.1f} nm (AIR)", font=fonts["card_xs"], fill=(*C_WHITE, int(238 * alpha)))
    draw.rounded_rectangle((x0 + 18, y0 + 170, x1 - 18, y0 + 186), radius=6, fill=(22, 30, 44, int(238 * alpha)))
    ow_bar = int(clamp(sno2_nm / 15.0, 0.04, 1.0) * (x1 - x0 - 36))
    ocol = C_CRIMSON if sno2_nm > 6.5 else C_AMBER
    draw.rounded_rectangle((x0 + 18, y0 + 170, x0 + 18 + ow_bar, y0 + 186), radius=6, fill=(*ocol, int(242 * alpha)))

    # Atmosphere badge
    draw.text((x0 + 18, y0 + 198), "OVEN GAS: AIR (210,000 ppm O2)", font=fonts["card_xs"], fill=(*C_CRIMSON, int(232 * alpha)))
    draw.text((x0 + 18, y0 + 218), f"PEAK TEMP: {temp_c:5.1f}°C · LIFT +{warp_um:3.0f} µm", font=fonts["card_xs"], fill=(*C_MUTED, int(230 * alpha)))

    # Interactive Button: 500x Lab Metallograph Verify
    zb_bg = (74, 18, 28, int(242 * alpha)) if zoom_lab_on else (18, 28, 44, int(232 * alpha))
    zb_bd = C_CRIMSON if zoom_lab_on else C_CYAN
    draw.rounded_rectangle((x0 + 14, y0 + 244, x1 - 14, y1 - 12), radius=8,
                           fill=zb_bg, outline=(*zb_bd, int(235 * alpha)), width=(2 if zoom_lab_on else 1))
    ztxt = "500× LAB METALLOGRAPH ACTIVE" if zoom_lab_on else "CLICK CORNER -> 500× LAB ZOOM"
    zw = draw.textlength(ztxt, font=fonts["card_xs"])
    draw.text(((x0 + x1 - zw) * 0.5, y0 + 256), ztxt, font=fonts["card_xs"], fill=(*zb_bd, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 3 INTERACTIVE WORKSTATION: SPRING POGO-PIN ACTUATOR + AXI TILT SLIDER + I(z)
# -----------------------------------------------------------------------------
def draw_act3_interactive_panel(draw, gdraw, fonts, pin_force_u: float, tilt_deg: float, alpha: float = 1.0):
    """Top-left workstation with LIVE animated brass ICT Pogo-Pin pressing a HiP ball + AXI Tilt Slider!"""
    if alpha <= 0.01:
        return (100.0, 420.0)
    x0, y0, x1, y1 = 44, 174, 446, 474
    pin_closed = (pin_force_u > 0.65)
    axi_caught = (tilt_deg >= 42.0)
    col = C_CRIMSON if axi_caught else (C_AMBER if pin_force_u > 0.05 else C_CYAN)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "ICT POGO PIN & 3D AXI CONTROL", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # --- LIVE ANIMATED SPRING-LOADED BRASS POGO-PIN MECHANISM (y0+38 .. y0+196) ---
    mx0, my0, mx1, my1 = x0 + 14, y0 + 38, x1 - 14, y0 + 196
    draw.rounded_rectangle((mx0, my0, mx1, my1), radius=9, fill=(6, 10, 18, int(238 * alpha)), outline=(40, 54, 76, int(200 * alpha)), width=1)

    # Left half of box: live animated schematic of brass pogo pin pushing BGA corner down!
    pcx = mx0 + 74
    # Brass barrel housing (moves down slightly when actuated)
    pin_push = pin_force_u * 16.0
    draw.rectangle((pcx - 10, my0 + 8, pcx + 10, my0 + 36 + pin_push * 0.4), fill=(212, 168, 72, int(245 * alpha)), outline=(250, 224, 140, int(230 * alpha)), width=1)
    # Animated helical coil spring zigzag!
    sy0 = my0 + 36 + pin_push * 0.4
    sy1 = my0 + 72 + pin_push * 0.65
    s_pts = [(pcx, sy0)]
    for si in range(5):
        sy = lerp(sy0 + 3, sy1 - 3, si / 4.0)
        s_pts.append((pcx + (9 if si % 2 == 0 else -9), sy))
    s_pts.append((pcx, sy1))
    draw.line(s_pts, fill=(235, 200, 110, int(245 * alpha)), width=2)
    # Gold plunger tip pressing BGA package!
    draw.polygon([(pcx - 6, sy1), (pcx + 6, sy1), (pcx, sy1 + 12)], fill=(252, 218, 120, int(252 * alpha)))

    # Mini BGA substrate + corner ball + paste pillow being physically squeezed shut!
    pkg_y = my0 + 86 + pin_push * 0.65
    draw.rectangle((pcx - 42, pkg_y, pcx + 42, pkg_y + 12), fill=(66, 92, 76, int(245 * alpha)), outline=(130, 160, 138, int(220 * alpha)), width=1)
    ball_cy = pkg_y + 24
    draw.ellipse((pcx - 15, ball_cy - 14, pcx + 15, ball_cy + 14), fill=(125, 122, 118, int(245 * alpha)), outline=(210, 214, 222, int(230 * alpha)), width=1)
    # Stationary paste pillow & PCB at bottom
    pil_y = my1 - 24
    draw.pieslice((pcx - 20, pil_y - 12, pcx + 20, pil_y + 12), 180, 360, fill=(145, 148, 152, int(245 * alpha)))
    draw.rectangle((pcx - 48, pil_y, pcx + 48, my1 - 8), fill=(18, 44, 72, int(245 * alpha)))
    # Contact flash spark when pin squeezes cold contact shut!
    if pin_closed:
        glow_circle(gdraw, pcx, pil_y - 10, 26, C_AMBER, 0.55 * alpha)
        draw.line([(pcx - 18, pil_y - 10), (pcx + 18, pil_y - 10)], fill=(*C_AMBER, int(250 * alpha)), width=2)

    # Right half of box: Live Force & Continuity Readout + Interactive Press Button
    rx = mx0 + 132
    draw.text((rx, my0 + 10), "ICT POGO PIN FORCE", font=fonts["card_xs"], fill=(*C_MUTED, int(220 * alpha)))
    draw.text((rx, my0 + 28), f"{pin_force_u * 1.8:4.1f} N", font=fonts["hud_val"], fill=(*(C_AMBER if pin_force_u > 0.1 else C_WHITE), int(252 * alpha)))
    draw.text((rx, my0 + 64), "CONTINUITY METER", font=fonts["card_xs"], fill=(*C_MUTED, int(220 * alpha)))
    if pin_closed:
        draw.text((rx, my0 + 82), "16.2 mOhm", font=fonts["card_t"], fill=(*C_EMERALD, int(252 * alpha)))
        draw.text((rx, my0 + 108), "FALSE PASS!", font=fonts["card_xs"], fill=(*C_AMBER, int(252 * alpha)))
    else:
        draw.text((rx, my0 + 82), "OPEN (>10M)", font=fonts["card_t"], fill=(*C_CRIMSON, int(252 * alpha)))
        draw.text((rx, my0 + 108), "COLD GAP OPEN", font=fonts["card_xs"], fill=(*C_CRIMSON, int(240 * alpha)))

    # Button pill at bottom-right of pogo box (generous padding!)
    btn_x0, btn_y0, btn_x1, btn_y1 = rx, my0 + 128, mx1 - 10, my1 - 8
    draw.rounded_rectangle((btn_x0, btn_y0, btn_x1, btn_y1), radius=6,
                           fill=(72, 46, 14, int(242 * alpha)) if pin_force_u > 0.1 else (20, 32, 50, int(235 * alpha)),
                           outline=(*(C_AMBER if pin_force_u > 0.1 else C_CYAN), int(235 * alpha)), width=1)
    bt = "PIN PRESSED" if pin_force_u > 0.1 else "PRESS ICT PIN"
    btw = draw.textlength(bt, font=fonts["card_xs"])
    draw.text(((btn_x0 + btn_x1 - btw) * 0.5, btn_y0 + 4), bt, font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))

    # --- LIVE INTERACTIVE AXI OBLIQUE TILT SLIDER (0 deg -> 55 deg) ---
    sy_t = y0 + 208
    draw.text((x0 + 18, sy_t), f"3D AXI OBLIQUE TILT: {tilt_deg:4.1f}°", font=fonts["card_xs"],
              fill=(*(C_CRIMSON if axi_caught else C_CYAN), int(252 * alpha)))
    st_lbl = "PEANUT!" if axi_caught else "BLIND 2D"
    sw = draw.textlength(st_lbl, font=fonts["card_xs"])
    draw.text((x1 - 18 - sw, sy_t), st_lbl, font=fonts["card_xs"], fill=(*(C_CRIMSON if axi_caught else C_MUTED), int(248 * alpha)))

    sx0, sx1, sy_bar = x0 + 22, x1 - 22, y0 + 246
    draw.rounded_rectangle((sx0, sy_bar - 5, sx1, sy_bar + 5), radius=5, fill=(28, 38, 56, int(238 * alpha)))
    u_tilt = clamp(tilt_deg / 55.0, 0.0, 1.0)
    kx = sx0 + u_tilt * (sx1 - sx0)
    scol = C_CRIMSON if axi_caught else C_CYAN
    draw.rounded_rectangle((sx0, sy_bar - 5, max(sx0 + 8, kx), sy_bar + 5), radius=5, fill=(*scol, int(245 * alpha)))
    draw.ellipse((kx - 10, sy_bar - 10, kx + 10, sy_bar + 10), fill=(*C_WHITE, int(252 * alpha)), outline=(*scol, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, sy_bar, 24, scol, 0.45 * alpha)
    draw.text((sx0, y0 + 266), "0° TOP-DOWN", font=fonts["card_xs"], fill=(*C_MUTED, int(210 * alpha)))
    draw.text((sx1 - 122, y0 + 266), "55° OBLIQUE", font=fonts["card_xs"], fill=(*(C_CRIMSON if axi_caught else C_MUTED), int(230 * alpha)))
    return (kx, sy_bar)


def draw_act3_radiograph_scope(draw, gdraw, fonts, tilt_deg: float, alpha: float = 1.0):
    """Top-right live Radiographic Intensity Line-Scan I(z) across corner ball A1!"""
    if alpha <= 0.01:
        return
    u = clamp(tilt_deg / 55.0, 0.0, 1.0)
    caught = (tilt_deg >= 42.0)
    col = C_CRIMSON if caught else C_CYAN

    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), "X-RAY DENSITY PROFILE I(z) · BALL A1", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    st = "HiP CATCH" if caught else "FALSE PASS"
    sbg = (78, 18, 28, int(240 * alpha)) if caught else (12, 46, 56, int(240 * alpha))
    draw.rounded_rectangle((x1 - 126, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=sbg, outline=(*col, int(235 * alpha)), width=1)
    sw = draw.textlength(st, font=fonts["card_xs"])
    draw.text((x1 - 70 - sw * 0.5, y0 + 12), st, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # Plot box: X-ray attenuation along vertical axis z of corner ball
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 266
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    draw.text((px0 + 10, py0 + 8), f"TILT = {tilt_deg:4.1f}°   PEANUT NECK DIP DETECTION", font=fonts["card_xs"], fill=(*col, int(235 * alpha)))

    # Ghost 0-deg smooth single-lobe bell curve
    pts_0, pts_cur = [], []
    n_p = 90
    for i in range(n_p):
        z = (i / (n_p - 1)) * 2.0 - 1.0  # -1..+1
        # At 0 deg: clean circular projection -> single smooth bell!
        i0 = math.exp(-(z / 0.58) ** 2)
        # At 55 deg: oblique ray separates upper Head (+0.34) & lower Pillow (-0.34) with sharp -42% neck dip at z=0!
        i55 = 0.96 * math.exp(-((z + 0.34) / 0.25) ** 2) + 0.88 * math.exp(-((z - 0.34) / 0.24) ** 2)
        ic = lerp(i0, i55, u * u)
        x = px0 + 14 + (i / (n_p - 1)) * (px1 - px0 - 28)
        y0_p = py1 - 18 - i0 * (py1 - py0 - 58)
        yc_p = py1 - 18 - ic * (py1 - py0 - 58)
        pts_0.append((x, y0_p))
        pts_cur.append((x, yc_p))

    draw.line(pts_0, fill=(*C_CYAN, int((70 if u > 0.2 else 225) * alpha)), width=2)
    draw.line(pts_cur, fill=(*col, int(248 * alpha)), width=3)
    glow_polyline(gdraw, pts_cur, col, width=8, strength=0.35 * alpha)

    # Mark the peanut center neck dip once tilt > 30 deg!
    if u > 0.55:
        a_dip = smoothstep(0.55, 0.85, u) * alpha
        mid_x, mid_y = pts_cur[n_p // 2]
        draw.line([(mid_x, py0 + 38), (mid_x, mid_y - 6)], fill=(*C_CRIMSON, int(225 * a_dip)), width=2)
        draw.ellipse((mid_x - 6, mid_y - 6, mid_x + 6, mid_y + 6), fill=(*C_WHITE, int(252 * a_dip)), outline=(*C_CRIMSON, int(252 * a_dip)), width=2)
        draw.rounded_rectangle((mid_x - 86, py0 + 34, mid_x + 86, py0 + 60), radius=6,
                               fill=(78, 16, 28, int(238 * a_dip)), outline=(*C_CRIMSON, int(235 * a_dip)), width=1)
        draw.text((mid_x - 74, py0 + 39), "-42% COLD NECK!", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_dip)))

    # Bottom 3 metrics
    ry = y0 + 286
    neck_dip = int(round(42.0 * (u * u)))
    det_rate = int(round(99.0 * smoothstep(0.55, 0.92, u)))
    metrics = [
        ("BEAM ANGLE",  f"{tilt_deg:4.1f}°",     col),
        ("NECK DIP",    f"-{neck_dip:2d}%",      C_CRIMSON if neck_dip > 22 else C_MUTED),
        ("HiP CATCH",   f"{det_rate:2d}%",       C_EMERALD if det_rate > 85 else C_CRIMSON),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx_i = x0 + 18 + i * mw
        draw.text((mx_i, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx_i, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 4 INTERACTIVE 3-STEP SMT PROCESS OPTIMIZER (INDIVIDUAL LIVE TOGGLES!)
# -----------------------------------------------------------------------------
def draw_act4_optimizer(draw, gdraw, fonts, rts_u: float, n2_u: float, paste_u: float, lab_u: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    all_on = (rts_u > 0.5 and n2_u > 0.5 and paste_u > 0.5)
    col = C_EMERALD if all_on else (C_CYAN if n2_u > 0.5 else (C_GOLD if rts_u > 0.5 else C_CRIMSON))
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "SMT PROCESS OPTIMIZER · LIVE", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    items = [
        ("1. REFLOW PROFILE", "RTS 0.9°C/s" if rts_u > 0.5 else "LONG SOAK 120s", rts_u,   C_EMERALD),
        ("2. OVEN GAS PURGE", "N2 350 ppm O2" if n2_u > 0.5 else "AIR 210k ppm",  n2_u,    C_CYAN),
        ("3. CORNER PASTE",   "+15% OVERPRINT" if paste_u > 0.5 else "100% BASE", paste_u, C_EMERALD),
    ]
    ry = y0 + 40
    for lbl, val, u_on, c_on in items:
        is_on = (u_on > 0.5)
        bg = (14, 40, 38, int(238 * alpha)) if is_on else (16, 22, 34, int(230 * alpha))
        bd = c_on if is_on else (56, 68, 88)
        draw.rounded_rectangle((x0 + 14, ry, x1 - 14, ry + 56), radius=9,
                               fill=bg, outline=(*bd, int(232 * alpha)), width=(2 if is_on else 1))
        draw.text((x0 + 24, ry + 8),  lbl, font=fonts["card_xs"], fill=(*C_MUTED, int(225 * alpha)))
        draw.text((x0 + 24, ry + 29), val, font=fonts["card_xs"], fill=(*(c_on if is_on else C_CRIMSON), int(250 * alpha)))
        draw_toggle_pill(draw, x1 - 76, ry + 15, 50, 26, u_on, c_on, C_CRIMSON, alpha)
        ry += 64

    # Step 4 Button: 500x Lab X-Section Verification
    by0, by1 = y0 + 236, y1 - 14
    l_on = (lab_u > 0.5)
    bcol = C_EMERALD if l_on else (C_GOLD if all_on else C_MUTED)
    bfill = (14, 62, 44, int(242 * alpha)) if l_on else (20, 32, 48, int(235 * alpha))
    draw.rounded_rectangle((x0 + 14, by0, x1 - 14, by1), radius=9,
                           fill=bfill, outline=(*bcol, int(238 * alpha)), width=(2 if (l_on or all_on) else 1))
    btxt = "500× LAB CALIPER · CLASS 3 PASS" if l_on else "4. VERIFY 500× LAB X-SECTION"
    bw = draw.textlength(btxt, font=fonts["card_xs"])
    draw.text(((x0 + x1 - bw) * 0.5, by0 + 15), btxt, font=fonts["card_xs"], fill=(*bcol, int(252 * alpha)))
    if l_on:
        glow_line(gdraw, (x0 + 40, (by0 + by1) * 0.5), (x1 - 40, (by0 + by1) * 0.5), C_EMERALD, width=14, strength=0.28 * alpha)


# -----------------------------------------------------------------------------
# GLOBAL CHROME, SUBTITLES, RULE CARD & GOLDEN SONAR OUTRO
# -----------------------------------------------------------------------------
def draw_bokeh(draw, gdraw, t: float, col):
    for bx0, by0, vx, vy, r in _BOKEH_SEEDS:
        bx = (bx0 + vx * t) % W
        by = (by0 + vy * t) % H
        if 540 < by < 1340:
            continue
        al = int(26 + 18 * math.sin(t * 1.4 + bx0 * 0.02))
        draw.ellipse((bx - r, by - r, bx + r, by + r), fill=(*col, al))
        glow_circle(gdraw, bx, by, r * 2.6, col, 0.08)


def draw_global_chrome(draw, gdraw, fonts, t: float, accent_col):
    px0, py, px1 = 44, 24, W - 44
    draw.rounded_rectangle((px0, py - 2, px1, py + 2), radius=2, fill=(32, 42, 58, 210))
    u = clamp(t / DURATION, 0.0, 1.0)
    kx = px0 + u * (px1 - px0)
    draw.rounded_rectangle((px0, py - 2, max(px0 + 4, kx), py + 2), radius=2, fill=(*accent_col, 245))
    for s0, _ in SHOTS[1:]:
        tx = px0 + (s0 / DURATION) * (px1 - px0)
        draw.rectangle((tx - 1, py - 5, tx + 1, py + 5), fill=(88, 104, 128, 210))
    draw.ellipse((kx - 5, py - 5, kx + 5, py + 5), fill=(*C_WHITE, 255))
    glow_circle(gdraw, kx, py, 18, accent_col, 0.50)

    cx, cy = 62, 66
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, 245), width=3)
    draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=(*C_GOLD, 255))
    glow_circle(gdraw, cx, cy, 22, C_GOLD, 0.32)
    draw.text((86, 46), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, 250))
    draw.text((88, 86), "SMT RELIABILITY · BGA HiP", font=fonts["tag"], fill=(*C_GOLD, 232))


SUBTITLES = [
    # Act 1 (0.10 .. 22.64 s)
    (0.15,   7.50, [("Your 2,000-ball AI processor passed ", C_WHITE), ("100% of\n2D X-ray ", C_CYAN), ("and factory functional test on day one.", C_WHITE)]),
    (7.65,  14.80, [("Three weeks later in the server, ", C_WHITE), ("the board\ncrashes dead — ", C_CRIMSON), ("the scariest hidden SMT defect:", C_WHITE)]),
    (14.95, 22.55, [("Head-in-Pillow: ", C_CRIMSON), ("the corner BGA ball never fused,\njust resting in a ", C_WHITE), ("cold dimple on the paste.", C_AMBER)]),
    # Act 2 (23.45 .. 70.09 s)
    (23.55, 32.80, [("Silicon CTE is ", C_WHITE), ("2.6 ppm/°C ", C_CYAN), ("vs ", C_WHITE), ("15 ppm/°C\n", C_AMBER), ("for organic BGA substrate — ", C_WHITE), ("nearly 6× faster!", C_AMBER)]),
    (32.95, 42.80, [("Past 180°C, that mismatch bows the package —\nlifting corner balls ", C_WHITE), ("+165 µm out of the paste!", C_CRIMSON)]),
    (42.95, 52.80, [("A long soak in air ", C_WHITE), ("exhausts the flux ", C_AMBER), ("before\nSAC305 even melts at ", C_WHITE), ("217°C liquidus.", C_GOLD)]),
    (52.95, 61.50, [("Oxygen wraps both lifted ball and paste pillow\nin a stubborn ", C_WHITE), ("tin-oxide (SnO2) skin.", C_CRIMSON)]),
    (61.65, 70.00, [("On cooling, the oxidized ball presses into the\npillow — ", C_WHITE), ("concave dent, ZERO metallic fusion.", C_CRIMSON)]),
    # Act 3 (70.90 .. 97.45 s)
    (71.00, 79.40, [("Overhead ", C_WHITE), ("0° 2D X-ray ", C_CYAN), ("projects the ball straight\nonto the pad — looking ", C_WHITE), ("round and flawless.", C_EMERALD)]),
    (79.55, 88.20, [("Spring-loaded test pins ", C_WHITE), ("push the package down,\n", C_AMBER), ("squeezing the cold touch contact shut to boot!", C_WHITE)]),
    (88.35, 97.35, [("Only ", C_WHITE), ("55° oblique 3D AXI ", C_GOLD), ("or dye-and-pry exposes\nthe ", C_WHITE), ("peanut-shaped cold seam ", C_CRIMSON), ("underneath.", C_WHITE)]),
    # Act 4 (98.30 .. 140.95 s)
    (98.40, 107.80, [("Switch to a ", C_WHITE), ("linear Ramp-to-Spike profile ", C_EMERALD), ("+\nanti-HiP flux — keeping ", C_WHITE), (">70% flux alive ", C_GOLD), ("at 217°C.", C_WHITE)]),
    (107.95, 117.50, [("Purge the oven with ", C_WHITE), ("nitrogen (<500 ppm O2)\n", C_CYAN), ("to starve ", C_WHITE), ("SnO2 tin-oxide growth ", C_EMERALD), ("during lift.", C_WHITE)]),
    (117.65, 128.20, [("Overprint corner BGA apertures by ", C_WHITE), ("+15% paste\nvolume ", C_EMERALD), ("so taller molten domes bridge the gap.", C_WHITE)]),
    (128.35, 140.85, [("Surface tension snaps a ", C_WHITE), ("seamless SAC305 barrel\n", C_EMERALD), ("with continuous Cu6Sn5 IMC — ", C_WHITE), (">3,000 cycles PASS!", C_GOLD)]),
    # Act 5 (141.80 .. 155.92 s)
    (141.90, 148.60, [("The SMT law: Head-in-Pillow needs two culprits\n— ", C_WHITE), ("package warpage plus oxidation.", C_GOLD)]),
    (148.75, 155.85, [("Run ", C_WHITE), ("RTS + N2, ", C_EMERALD), ("boost corner paste, verify with\n", C_WHITE), ("3D AXI. ", C_CYAN), ("Follow ", C_WHITE), ("SMT Insider.", C_GOLD)]),
]


def draw_subtitle(draw, gdraw, fonts, t: float):
    active = None
    a = 0.0
    for t0, t1, segs in SUBTITLES:
        if t0 <= t <= t1:
            active = segs
            a = smoothstep(t0, t0 + 0.20, t) * (1.0 - smoothstep(t1 - 0.20, t1, t))
            break
    if active is None or a <= 0.01:
        return
    lines = [[]]
    for txt, col in active:
        for idx, p in enumerate(txt.split("\n")):
            if idx > 0:
                lines.append([])
            if p:
                lines[-1].append((p, col))
    font = fonts["sub"]
    line_ws = [sum(draw.textlength(p, font=font) for p, _ in ln) for ln in lines]
    max_w = max(line_ws) if line_ws else 200
    lh = 44
    box_w = min(W - 72, int(max_w) + 64)
    box_h = len(lines) * lh + 32
    x0 = (W - box_w) // 2
    y0 = 1550
    draw.rounded_rectangle((x0, y0, x0 + box_w, y0 + box_h), radius=16,
                           fill=(8, 13, 22, int(226 * a)), outline=(58, 74, 98, int(155 * a)), width=1)
    for li, ln in enumerate(lines):
        cx = (W - line_ws[li]) * 0.5
        cy = y0 + 16 + li * lh
        for p, col in ln:
            draw.text((cx, cy), p, font=font, fill=(*col, int(252 * a)))
            if col != C_WHITE:
                pw = draw.textlength(p, font=font)
                glow_line(gdraw, (cx + 8, cy + 18), (cx + pw - 8, cy + 18), col, width=14, strength=0.14 * a)
            cx += draw.textlength(p, font=font)


def draw_rule_card(draw, gdraw, fonts, t: float, alpha: float = 1.0):
    a_card = smoothstep(141.85, 142.65, t) * (1.0 - smoothstep(T_OUTRO_0 - 0.35, T_OUTRO_0 + 0.15, t)) * alpha
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 56, 176, W - 56, 684
    draw.rounded_rectangle((x0, y0, x1, y1), radius=18,
                           fill=(9, 14, 24, int(242 * a_card)), outline=(*C_GOLD, int(225 * a_card)), width=2)
    glow_line(gdraw, (x0 + 40, y0), (x1 - 40, y0), C_GOLD, width=10, strength=0.26 * a_card)

    sw_u = ((t - 142.2) * 0.36) % 1.4
    if sw_u < 1.0:
        sx = x0 + sw_u * (x1 - x0)
        poly = [(sx - 40, y0 + 4), (sx + 28, y0 + 4), (sx - 56, y1 - 4), (sx - 124, y1 - 4)]
        draw.polygon(poly, fill=(246, 214, 128, int(26 * a_card)))

    draw.rectangle((x0 + 26, y0 + 24, x0 + 32, y0 + 112), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 48, y0 + 24), "DESIGN RULE · BGA HEAD-IN-PILLOW (IPC-7095D)", font=fonts["card_xs"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 48, y0 + 54), "Break Warpage AND Oxidation", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (142.75, "Run linear Ramp-to-Spike (0.9°C/s) + anti-HiP flux"),
        (144.20, "Purge reflow oven with N2 (<500 ppm O2) above 180°C"),
        (145.65, "Overprint corner BGA apertures +15% paste volume"),
        (147.10, "Qualify corners via 55° 3D AXI (never 0° 2D alone)"),
    ]
    by = y0 + 144
    for bt, txt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            dx_in = (1.0 - ease_out_back(ab)) * 18.0
            draw.ellipse((x0 + 46 + dx_in, by + 9, x0 + 58 + dx_in, by + 21), fill=(*C_EMERALD, int(250 * ab)))
            draw.text((x0 + 74 + dx_in, by), txt, font=fonts["rule_b"], fill=(*C_WHITE, int(246 * ab)))
        by += 54

    draw.rounded_rectangle((x0 + 34, y1 - 86, x1 - 34, y1 - 24), radius=10,
                           fill=(18, 28, 44, int(238 * a_card)), outline=(*C_CYAN, int(195 * a_card)), width=1)
    ft = "RTS + N2 (<500 ppm) + 15% PASTE -> 100% IPC CLASS 3"
    fw = draw.textlength(ft, font=fonts["rule_m"])
    draw.text(((x0 + x1 - fw) * 0.5, y1 - 68), ft, font=fonts["rule_m"], fill=(*C_GOLD, int(250 * a_card)))


def draw_centered_outro(draw, gdraw, fonts, t: float):
    if t < T_OUTRO_0 - 0.15:
        return
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t) * (1.0 - smoothstep(DURATION - 0.45, DURATION, t))
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(4, 7, 13, int(218 * a)))
    cx, cy = W * 0.5, H * 0.46
    for i in range(4):
        u_r = ((t - T_OUTRO_0) * 0.55 + i * 0.25) % 1.0
        r = 36 + u_r * 380
        ra = (1.0 - u_r) * a
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*C_GOLD, int(185 * ra)), width=2)
        glow_circle(gdraw, cx, cy, r * 0.5, C_GOLD, 0.12 * ra)
    draw.ellipse((cx - 46, cy - 46, cx + 46, cy + 46), outline=(*C_GOLD, int(250 * a)), width=4)
    draw.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(*C_GOLD, int(255 * a)))
    glow_circle(gdraw, cx, cy, 88, C_GOLD, 0.48 * a)

    bw = draw.textlength("SMTINSIDER", font=fonts["outro_b"])
    draw.text((cx - bw * 0.5, cy + 74), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(252 * a)))
    sub = "PCB · SMT · FAILURE PHYSICS"
    sw = draw.textlength(sub, font=fonts["outro_s"])
    draw.text((cx - sw * 0.5, cy + 132), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(238 * a)))
    cta = "FOLLOW FOR DEEP HARDWARE ENGINEERING"
    cw = draw.textlength(cta, font=fonts["card_xs"])
    draw.text((cx - cw * 0.5, cy + 178), cta, font=fonts["card_xs"], fill=(*C_CYAN, int(235 * a)))


# -----------------------------------------------------------------------------
# SHOT WORLD RENDERERS (ALL 5 INTERACTIVE TRUE-PHYSICS ACTS!)
# -----------------------------------------------------------------------------
def render_shot_world(shot_idx: int, t: float, scenes: dict, fonts: dict, vig: np.ndarray, hud_alpha: float = 1.0) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    glow_q = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_q)

    # -------------------------------------------------------------------------
    # SHOT 0 (ACT 1): INTERACTIVE ICT & THERMAL-CYCLE CHAMBER + CORNER A1 LOUPE
    # -------------------------------------------------------------------------
    if shot_idx == 0:
        u = clamp(t / 23.05, 0.0, 1.0)
        zoom = 1.01 + 0.045 * smoothstep(0.0, 1.0, u)
        dx = -10.0 * math.sin(u * math.pi)
        dy = -8.0 * smoothstep(0.25, 0.90, u)
        base = cam_transform(scenes["s1_bga"], zoom, dx, dy)

        is_fail = (t >= 9.45)
        is_cyc = (t >= 7.90)
        col_a1 = C_CRIMSON if is_fail else (C_AMBER if is_cyc else C_EMERALD)
        draw_bokeh(draw, gdraw, t, col_a1)

        # Corner Ball A1 Kelvin Reticle right on the real photographed corner ball (540, 1046)!
        p_ball = pt_cam(540.0, 1046.0, zoom, dx, dy)
        pulse = 0.72 + 0.28 * math.sin(t * (9.5 if is_fail else 3.5))
        r_ring = 58.0 + 4.0 * pulse
        draw.ellipse((p_ball[0] - r_ring, p_ball[1] - r_ring, p_ball[0] + r_ring, p_ball[1] + r_ring),
                     outline=(*col_a1, int(238 * hud_alpha)), width=3)
        glow_circle(gdraw, p_ball[0], p_ball[1], r_ring * 1.15, col_a1, 0.36 * pulse * hud_alpha)

        # Corner Ball A1 Status Pill
        st_lbl = "CORNER A1 · OPEN (>10 MOhm)" if is_fail else ("CORNER A1 · CHATTERING..." if is_cyc else "CORNER A1 · 14.2 mOhm PASS")
        stw = int(draw.textlength(st_lbl, font=fonts["card_xs"])) + 26
        sx_p = clamp(p_ball[0] - stw * 0.5, 44, W - 44 - stw)
        sy_p = p_ball[1] - 102
        draw.rounded_rectangle((sx_p, sy_p, sx_p + stw, sy_p + 34), radius=8,
                               fill=(*C_PANEL, int(238 * hud_alpha)), outline=(*col_a1, int(230 * hud_alpha)), width=2)
        draw.text((sx_p + 13, sy_p + 8), st_lbl, font=fonts["card_xs"], fill=(*col_a1, int(252 * hud_alpha)))

        # Real Circular Optical Inspection Loupe (activates on cursor click @ 15.20 s -> shows hip_s2 dimple!)
        a_lp = smoothstep(15.25, 16.00, t) * hud_alpha
        if a_lp > 0.02:
            lcx, lcy, lrad = 842.0, 1218.0, 108.0
            sc_l = ease_out_back(a_lp)
            # Leader line from Corner Ball A1 reticle to the optical loupe!
            draw.line([p_ball, (lcx - lrad * 0.65, lcy - lrad * 0.65)], fill=(*C_AMBER, int(235 * a_lp)), width=2)
            # Composite crisp circular micro-crop directly into base image!
            if sc_l > 0.2:
                cr = scenes["loupe_crop"]
                mk = scenes["loupe_mask"]
                if a_lp < 0.99:
                    mk = mk.point(lambda v: int(v * a_lp))
                base.paste(cr, (int(lcx - 108), int(lcy - 108)), mk)
            draw.ellipse((lcx - lrad, lcy - lrad, lcx + lrad, lcy + lrad), outline=(*C_AMBER, int(248 * a_lp)), width=4)
            draw.ellipse((lcx - lrad - 6, lcy - lrad - 6, lcx + lrad + 6, lcy + lrad + 6), outline=(*C_CRIMSON, int(150 * a_lp)), width=1)
            # Subtle label pill underneath loupe
            draw.rounded_rectangle((lcx - 116, lcy + lrad + 8, lcx + 116, lcy + lrad + 38), radius=7,
                                   fill=(*C_PANEL, int(240 * a_lp)), outline=(*C_CRIMSON, int(225 * a_lp)), width=1)
            draw.text((lcx - 102, lcy + lrad + 14), "500× COLD HiP DIMPLE", font=fonts["card_xs"], fill=(*C_AMBER, int(252 * a_lp)))

        a0 = smoothstep(0.25, 0.85, t) * hud_alpha
        draw_layer_switcher(draw, gdraw, fonts, [("FACTORY ICT", C_EMERALD), ("THERMAL CYCLE", C_AMBER), ("HiP LOUPE", C_CRIMSON)],
                            2 if t >= 15.20 else (1 if t >= 7.90 else 0), alpha=a0)
        draw_act1_console(draw, gdraw, fonts, t, alpha=a0)
        draw_act1_kelvin_scope(draw, gdraw, fonts, t, alpha=a0)

        # Animated precision engineer cursor clicking the 3 reliability tests in exact lockstep!
        kf1 = [
            (0.00,  310.0, 290.0, None),
            (1.40,  215.0, 244.0, 1.40),   # Click [1] Factory ICT + 2D X-ray
            (6.80,  215.0, 244.0, None),
            (7.90,  235.0, 316.0, 7.90),   # Click [2] Run Thermal Cycle (-40/+125 C)!
            (14.10, 235.0, 316.0, None),
            (15.20, 225.0, 386.0, 15.20),  # Click [3] Inspect Corner A1 Loupe!
            (16.60, p_ball[0] + 18, p_ball[1] + 16, None),
            (22.80, 760.0, 1140.0, None),
        ]
        cx_c, cy_c, cu_c, pr_c = cursor_path(t, kf1)
        draw_engineer_cursor(draw, gdraw, cx_c, cy_c, cu_c, pr_c, col_a1, alpha=a0)

        # Bottom scrubber showing Week 1 -> Week 3 field cycle age
        cyc_u = smoothstep(7.90, 13.50, t)
        t_ch = 25.0 if t < 7.90 else (42.5 + 82.5 * math.sin((t - 7.90) * 3.8))
        draw_sim_scrubber(draw, gdraw, fonts, "FIELD TC-G (-40/+125°C)", cyc_u, t_ch, 18.0 + 38.0 * cyc_u, 14.0, col_a1, alpha=a0)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 1 (ACT 2): LIVE 7-BALL PBR REFLOW WARPAGE SIMULATOR + 500x LAB ZOOM
    # -------------------------------------------------------------------------
    if shot_idx == 1:
        # Synchronize oven transit u_cyc to exact narrator beats:
        #   23.45..32.8s: 25->155 C (CTE mismatch)
        #   32.80..43.0s: 155->244 C (bowing +165 um lift out of paste!)
        #   43.00..61.5s: Hold near peak / air soak -> Flux drains 100->14%, SnO2 grows 1.2->14.2 nm!
        #   61.50..66.2s: Cooling 244->125 C -> package un-bows, oxidized balls press into concave pillows!
        #   66.20..70.5s: Click corner ball -> smooth optical zoom into real 500x lab metallograph (hip_s2)!
        if t < 32.80:
            u_cyc = lerp(0.04, 0.28, smoothstep(23.45, 32.80, t))
        elif t < 43.20:
            u_cyc = lerp(0.28, 0.74, smoothstep(32.80, 43.20, t))
        elif t < 61.50:
            u_cyc = lerp(0.74, 0.78, smoothstep(43.20, 61.50, t))
        else:
            u_cyc = lerp(0.78, 0.96, smoothstep(61.50, 66.20, t))

        temp_c, warp_um, flux_pct, sno2_nm, gap_um, _ = reflow_state(u_cyc, 0.0, 0.0, 0.0)
        # Extra oxidation dwell visibility during 44..61 s narration
        if t > 43.0:
            sno2_nm = max(sno2_nm, lerp(3.5, 14.2, smoothstep(44.0, 59.5, t)))
            flux_pct = min(flux_pct, lerp(48.0, 14.0, smoothstep(43.5, 52.5, t)))
        cooling_ph = smoothstep(61.40, 65.20, t)
        cte_on = (24.80 <= t <= 44.00)
        zoom_lab_u = smoothstep(66.25, 67.35, t)

        # Render full dark cleanroom canvas + LIVE 7-ball 3D-shaded PBR chamber!
        base = Image.new("RGB", (W, H), C_BG)
        if zoom_lab_u < 0.995:
            pbr_im = scenes["pbr"].render(
                temp_c=temp_c,
                warp_um=warp_um,
                flux_pct=flux_pct,
                sno2_nm=sno2_nm,
                paste_boost=0.0,
                coalesced_override=0.0,
                n2_flow=0.0,
                t=t,
                show_cte_strain=1.0 if cte_on else 0.0,
                cooling_phase=cooling_ph,
            )
            base.paste(pbr_im, (0, PBR_Y0))

        # Smooth click-to-zoom microscope transition into REAL 500x lab metallograph (hip_s2) at t=66.25..70.5s!
        if zoom_lab_u > 0.005:
            s2_zoomed = cam_transform(scenes["s2_hip"], 1.0 + 0.04 * (1.0 - zoom_lab_u), 0.0, 0.0)
            if zoom_lab_u >= 0.995:
                base = s2_zoomed
            else:
                a_p = np.asarray(base, dtype=np.float32)
                a_l = np.asarray(s2_zoomed, dtype=np.float32)
                base = Image.fromarray(np.clip(a_p * (1.0 - zoom_lab_u) + a_l * zoom_lab_u, 0, 255).astype(np.uint8))

        draw_bokeh(draw, gdraw, t, C_CRIMSON if sno2_nm > 6.5 else C_AMBER)

        # Direct physical dimension calipers pinned to the LIVE PBR 7-ball chamber!
        if zoom_lab_u < 0.5:
            a_sim = (1.0 - zoom_lab_u * 2.0) * hud_alpha
            # Material callouts pinned cleanly to Silicon Die & BT Substrate during CTE explanation (24.5..39s)
            a_cte = smoothstep(24.8, 25.6, t) * (1.0 - smoothstep(38.5, 40.0, t)) * a_sim
            if a_cte > 0.02:
                # Silicon Die badge (top-center above die)
                draw.rounded_rectangle((334, 622, 746, 656), radius=7,
                                       fill=(12, 22, 36, int(236 * a_cte)), outline=(*C_CYAN, int(230 * a_cte)), width=1)
                draw.text((352, 631), "SILICON DIE · CTE = 2.6 ppm/°C", font=fonts["card_xs"], fill=(*C_CYAN, int(252 * a_cte)))
                draw.line([(540, 656), (540, 795)], fill=(*C_CYAN, int(190 * a_cte)), width=2)

                # BT Substrate badge (left side pointing to curved outer BT wing)
                draw.rounded_rectangle((44, 690, 384, 724), radius=7,
                                       fill=(32, 20, 12, int(236 * a_cte)), outline=(*C_AMBER, int(230 * a_cte)), width=1)
                draw.text((58, 699), "BT SUBSTRATE · 15.0 ppm/°C (5.8×)", font=fonts["card_xs"], fill=(*C_AMBER, int(252 * a_cte)))
                draw.line([(210, 724), (160, 862)], fill=(*C_AMBER, int(190 * a_cte)), width=2)

            # Live Micrometer Lift Caliper on RIGHT OUTER CORNER BALL (bx = 924) — badge cleanly ABOVE wing!
            if warp_um > 55.0:
                a_cal = smoothstep(55.0, 95.0, warp_um) * a_sim
                lift_px = (max(0.0, warp_um - 15.0) / 150.0) * 52.0
                y_bot_c = PBR_Y0 + 506.0
                y_top_c = PBR_Y0 + 426.0 - lift_px + 78.0
                cx_cal = 1008.0
                draw.line([(cx_cal, y_top_c), (cx_cal, y_bot_c)], fill=(*C_CRIMSON, int(242 * a_cal)), width=2)
                draw.line([(cx_cal - 10, y_top_c), (cx_cal + 10, y_top_c)], fill=(*C_CRIMSON, int(242 * a_cal)), width=2)
                draw.line([(cx_cal - 10, y_bot_c), (cx_cal + 10, y_bot_c)], fill=(*C_CRIMSON, int(242 * a_cal)), width=2)
                cal_lbl = f"+{warp_um:3.0f} µm LIFT" if gap_um > 5 else f"+{warp_um:3.0f} µm"
                draw.rounded_rectangle((776, 686, 1036, 722), radius=7,
                                       fill=(68, 16, 26, int(240 * a_cal)), outline=(*C_CRIMSON, int(235 * a_cal)), width=1)
                draw.text((792, 695), f"CORNER: {cal_lbl}", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_cal)))
                draw.line([(cx_cal, 722), (cx_cal, y_top_c)], fill=(*C_CRIMSON, int(155 * a_cal)), width=1)

            # Live SnO2 Oxide crust tag on LEFT OUTER CORNER BALL (bx = 156) during oxidation & cooling!
            if sno2_nm > 6.0:
                a_ox = smoothstep(6.0, 10.5, sno2_nm) * a_sim
                ox_txt = "CONCAVE HiP DENT · 0% FUSION" if cooling_ph > 0.5 else f"SnO2 OXIDE SKIN: {sno2_nm:4.1f} nm"
                ox_w = int(draw.textlength(ox_txt, font=fonts["card_xs"])) + 28
                draw.rounded_rectangle((44, 1254, 44 + ox_w, 1290), radius=8,
                                       fill=(68, 16, 26, int(240 * a_ox)), outline=(*C_CRIMSON, int(235 * a_ox)), width=2)
                draw.text((58, 1263), ox_txt, font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_ox)))
                draw.line([(156, 1254), (156, 1068)], fill=(*C_CRIMSON, int(205 * a_ox)), width=2)
                draw.ellipse((150, 1062, 162, 1074), fill=(*C_WHITE, int(248 * a_ox)), outline=(*C_CRIMSON, int(248 * a_ox)), width=2)

            # Chamber floor telemetry strip right below PBR chamber (y=1254..1290 right side)
            st_msg = "CENTER 5: FUSED · CORNERS: COLD HiP!" if cooling_ph > 0.45 else ("CENTER: MOLTEN · CORNERS: LIFTED!" if temp_c > 217 else "PREHEAT RAMPING...")
            smw = int(draw.textlength(st_msg, font=fonts["card_xs"])) + 26
            draw.rounded_rectangle((W - 44 - smw, 1254, W - 44, 1290), radius=8,
                                   fill=(*C_PANEL, int(236 * a_sim)), outline=(*(C_CRIMSON if temp_c > 217 else C_AMBER), int(210 * a_sim)), width=1)
            draw.text((W - 44 - smw + 13, 1263), st_msg, font=fonts["card_xs"], fill=(*C_WHITE, int(248 * a_sim)))
        else:
            # 500x Real Lab Metallograph Confirmation overlay (t=66.8..70.5s)!
            a_lb = smoothstep(0.5, 1.0, zoom_lab_u) * hud_alpha
            draw.rounded_rectangle((44, 1254, 488, 1292), radius=8,
                                   fill=(68, 16, 26, int(242 * a_lb)), outline=(*C_CRIMSON, int(238 * a_lb)), width=2)
            draw.text((60, 1264), "REAL 500× LAB METALLOGRAPH · HiP COLD SEAM", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_lb)))
            # Clean 100 um microscope scale bar!
            draw.line([(840, 1278), (990, 1278)], fill=(*C_WHITE, int(245 * a_lb)), width=3)
            draw.line([(840, 1271), (840, 1285)], fill=(*C_WHITE, int(245 * a_lb)), width=2)
            draw.line([(990, 1271), (990, 1285)], fill=(*C_WHITE, int(245 * a_lb)), width=2)
            draw.text((882, 1254), "100 µm", font=fonts["card_xs"], fill=(*C_WHITE, int(245 * a_lb)))

        a1 = smoothstep(23.4, 24.1, t) * hud_alpha
        tab_i = 2 if t >= 61.5 else (1 if t >= 43.0 else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("CTE WARP", C_AMBER), ("SnO2 OXIDE", C_CRIMSON), ("500× COLD SEAM", C_CRIMSON)], tab_i, alpha=a1)
        draw_act2_chamber_panel(draw, gdraw, fonts, t, temp_c, warp_um, flux_pct, sno2_nm, cte_on, zoom_lab_u > 0.2, alpha=a1)
        draw_reflow_warpage_hud(draw, gdraw, fonts, u_cyc, 0.0, 0.0, 0.0, "LONG-SOAK AIR", alpha=a1)
        kx_sc, ky_sc = draw_sim_scrubber(draw, gdraw, fonts, "LIVE PBR REFLOW", u_cyc, temp_c, warp_um, flux_pct,
                                         C_CRIMSON if (warp_um > 100 or sno2_nm > 6) else C_AMBER, alpha=a1)

        # Animated precision cursor: clicks CTE strain -> drags live scrubber through peak -> clicks corner ball for 500x lab zoom!
        if 32.80 <= t <= 43.20:
            cx2, cy2, cu2, pr2 = kx_sc, ky_sc, 0.0, True
        else:
            kf2 = [
                (23.45, 300.0, 260.0, None),
                (24.80, 396.0, 236.0, 24.80),   # Click [CTE STRAIN MAP] toggle!
                (31.40, 396.0, 236.0, None),
                (32.80, 72.0 + 0.28 * 936.0, 1464.0, None),
                (43.20, 72.0 + 0.74 * 936.0, 1464.0, None),
                (46.00, 924.0, 980.0, None),    # Hover right lifted oxidized corner ball!
                (61.50, 924.0, 1020.0, None),
                (66.20, 235.0, 440.0, 66.20),   # Click [500x LAB ZOOM] button!
                (70.40, 540.0, 1086.0, None),
            ]
            cx2, cy2, cu2, pr2 = cursor_path(t, kf2)
        draw_engineer_cursor(draw, gdraw, cx2, cy2, cu2, pr2, C_CRIMSON if sno2_nm > 6 else C_AMBER, alpha=a1)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 2 (ACT 3): INTERACTIVE ICT POGO-PIN + LIVE 0->55 deg 3D AXI TILT!
    # -------------------------------------------------------------------------
    if shot_idx == 2:
        u = clamp((t - 70.50) / (97.90 - 70.50), 0.0, 1.0)
        zoom = 1.008 + 0.024 * math.sin(u * math.pi)
        dx, dy = 0.0, 0.0

        # Live interactive ICT Pogo-Pin Force actuation (79.6 -> 85.5 s)!
        pin_u = smoothstep(79.65, 80.35, t) * (1.0 - smoothstep(85.20, 85.90, t))
        # Live interactive AXI Oblique Tilt Slider drag (0 deg -> 55 deg during 88.4 -> 92.6 s)!
        tilt_u = smoothstep(88.40, 92.60, t)
        tilt_deg = 55.0 * tilt_u

        # Realistic rotating X-ray gantry optical swing on RIGHT panel ONLY (left 0 deg stays rock-solid!)
        if tilt_u <= 0.002:
            raw_x = scenes["s3_xray_0"]
        elif tilt_u >= 0.998:
            raw_x = scenes["s3_xray_55"]
        else:
            raw_x = scenes["s3_xray_0"].copy()
            r_box = (547, 694, 1079, 1226)
            p0 = scenes["s3_xray_0"].crop(r_box)
            p5 = scenes["s3_xray_55"].crop(r_box)
            rw, rh = p0.size
            # Physical X-ray gantry focus rack & perspective shift as tube swings 0 -> 55 deg!
            mix_u = smoothstep(0.28, 0.72, tilt_u)
            bell_t = math.sin(math.pi * tilt_u)
            # Subtle affine skew/parallax simulating oblique tube rotation
            sh0 = 0.14 * tilt_u
            sh5 = -0.14 * (1.0 - tilt_u)
            p0_t = p0.transform((rw, rh), Image.Transform.AFFINE, (1.0, sh0, -sh0 * rh * 0.5, 0.0, 1.0 + 0.08 * tilt_u, -0.04 * tilt_u * rh), resample=Image.Resampling.BILINEAR)
            p5_t = p5.transform((rw, rh), Image.Transform.AFFINE, (1.0, sh5, -sh5 * rh * 0.5, 0.0, 1.0 + 0.08 * (1.0 - tilt_u), -0.04 * (1.0 - tilt_u) * rh), resample=Image.Resampling.BILINEAR)
            if bell_t > 0.15:
                sig = 3.2 * (bell_t ** 1.3)
                p0_t = p0_t.filter(ImageFilter.GaussianBlur(radius=sig))
                p5_t = p5_t.filter(ImageFilter.GaussianBlur(radius=sig))
            rp = Image.fromarray(np.clip(np.asarray(p0_t, dtype=np.float32) * (1.0 - mix_u) + np.asarray(p5_t, dtype=np.float32) * mix_u, 0, 255).astype(np.uint8))
            raw_x.paste(rp, (547, 694))
        base = cam_transform(raw_x, zoom, dx, dy)
        axi_caught = (tilt_deg >= 42.0)
        col_a3 = C_CRIMSON if axi_caught else (C_AMBER if pin_u > 0.1 else C_CYAN)
        draw_bokeh(draw, gdraw, t, col_a3)

        a2 = smoothstep(70.9, 71.7, t) * hud_alpha
        # Scanning beam on Left 0 deg 2D panel
        sy_l = 708.0 + ((t * 140.0) % 500.0)
        pl0, pl1 = pt_cam(12.0, sy_l, zoom, dx, dy), pt_cam(522.0, sy_l, zoom, dx, dy)
        draw.line([pl0, pl1], fill=(*C_CYAN, int(180 * a2)), width=2)
        glow_line(gdraw, pl0, pl1, C_CYAN, width=10, strength=0.30 * a2)

        # Panel headers right above left & right radiographs!
        p_lh = pt_cam(266.0, 662.0, zoom, dx, dy)
        draw.rounded_rectangle((36, p_lh[1] - 20, 506, p_lh[1] + 20), radius=8,
                               fill=(12, 42, 52, int(238 * a2)), outline=(*C_CYAN, int(230 * a2)), width=2)
        draw.text((54, p_lh[1] - 11), "0° 2D X-RAY · 99.4% ROUND (FALSE PASS)", font=fonts["card_xs"], fill=(*C_CYAN, int(252 * a2)))

        p_rh = pt_cam(814.0, 662.0, zoom, dx, dy)
        rh_col = C_CRIMSON if axi_caught else C_AMBER
        rh_bg = (72, 16, 28, int(240 * a2)) if axi_caught else (36, 30, 18, int(238 * a2))
        draw.rounded_rectangle((574, p_rh[1] - 20, 1044, p_rh[1] + 20), radius=8,
                               fill=rh_bg, outline=(*rh_col, int(235 * a2)), width=2)
        rh_txt = f"{tilt_deg:4.1f}° OBLIQUE 3D AXI · HiP CAUGHT!" if axi_caught else f"3D AXI SCANNER · TILT = {tilt_deg:4.1f}°"
        draw.text((592, p_rh[1] - 11), rh_txt, font=fonts["card_xs"], fill=(*rh_col, int(252 * a2)))

        # Scanning beam on Right AXI panel + crimson peanut locks once tilt > 42 deg!
        sy_r = 708.0 + ((t * 165.0 + 180.0) % 500.0)
        pr0, pr1 = pt_cam(558.0, sy_r, zoom, dx, dy), pt_cam(1068.0, sy_r, zoom, dx, dy)
        draw.line([pr0, pr1], fill=(*rh_col, int(195 * a2)), width=2)
        glow_line(gdraw, pr0, pr1, rh_col, width=10, strength=0.34 * a2)

        a_lock = smoothstep(42.0, 53.0, tilt_deg) * a2
        if a_lock > 0.02:
            for hx, hy, rad in [(782.0, 1116.0, 54.0), (694.0, 1018.0, 46.0), (924.0, 1044.0, 48.0)]:
                sp = pt_cam(hx, hy, zoom, dx, dy)
                pulse = 0.75 + 0.25 * math.sin(t * 7.5 + hx * 0.02)
                draw.ellipse((sp[0] - rad, sp[1] - rad * 0.85, sp[0] + rad, sp[1] + rad * 0.85),
                             outline=(*C_CRIMSON, int(242 * a_lock)), width=3)
                glow_circle(gdraw, sp[0], sp[1], rad * 1.1, C_CRIMSON, 0.36 * a_lock * pulse)

        # Clean bottom diagnostic takeaway strip below X-ray panels
        draw.rounded_rectangle((44, 1264, 524, 1378), radius=10,
                               fill=(*C_PANEL, int(238 * a2)), outline=(*C_CYAN, int(195 * a2)), width=1)
        draw.text((62, 1276), "WHY 2D X-RAY & ICT MISS HiP", font=fonts["card_xs"], fill=(*C_CYAN, int(245 * a2)))
        draw.text((62, 1304), "0° shadow stays 100% circular.", font=fonts["card_s"], fill=(*C_WHITE, int(238 * a2)))
        draw.text((62, 1332), "1.8 N test pin closes cold gap!", font=fonts["card_s"], fill=(*C_AMBER, int(238 * a2)))

        draw.rounded_rectangle((556, 1264, 1036, 1378), radius=10,
                               fill=(*C_PANEL, int(238 * a2)), outline=(*rh_col, int(215 * a2)), width=2)
        draw.text((574, 1276), "55° OBLIQUE 3D AXI / DYE & PRY", font=fonts["card_xs"], fill=(*rh_col, int(248 * a2)))
        draw.text((574, 1304), "Separates Head & Pillow lobes ->", font=fonts["card_s"], fill=(*C_WHITE, int(238 * a2)))
        draw.text((574, 1332), "sharp -42% peanut neck dip!", font=fonts["card_s"], fill=(*C_GOLD, int(242 * a2)))

        draw_layer_switcher(draw, gdraw, fonts, [("0° 2D X-RAY", C_CYAN), ("ICT PIN TRAP", C_AMBER), ("55° 3D AXI", C_CRIMSON)],
                            2 if tilt_u > 0.3 else (1 if pin_u > 0.05 else 0), alpha=a2)
        kx_t, ky_t = draw_act3_interactive_panel(draw, gdraw, fonts, pin_u, tilt_deg, alpha=a2)
        draw_act3_radiograph_scope(draw, gdraw, fonts, tilt_deg, alpha=a2)

        # Animated precision engineer cursor: holds ICT pogo pin button (79.6..85.5s), then DRAGS AXI TILT slider 0->55 deg!
        if 88.40 <= t <= 92.60:
            cx3, cy3, cu3, pr3 = kx_t, ky_t, 0.0, True
        else:
            kf3 = [
                (70.90, 266.0, 960.0, None),
                (78.60, 290.0, 355.0, None),
                (79.80, 310.0, 354.0, 79.80),   # Press & hold [ICT POGO PIN: 1.8 N]!
                (85.40, 310.0, 354.0, 85.40),   # Release pogo pin -> snaps back OPEN!
                (88.40, 66.0,  420.0, 88.40),   # Grab [3D AXI TILT] slider @ 0 deg!
                (92.60, 424.0, 420.0, None),    # End drag @ 55 deg!
                (95.00, 782.0, 1116.0, None),   # Point straight at caught foreground peanut defect!
                (97.80, 782.0, 1116.0, None),
            ]
            cx3, cy3, cu3, pr3 = cursor_path(t, kf3)
            if 79.80 <= t <= 85.20:
                pr3 = True
        draw_engineer_cursor(draw, gdraw, cx3, cy3, cu3, pr3, col_a3, alpha=a2)
        draw_sim_scrubber(draw, gdraw, fonts, f"INSPECTION · AXI {tilt_deg:4.1f}°", u, 25.0, 18.0, 14.0, col_a3, alpha=a2)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 3 (ACT 4): INTERACTIVE 3-STEP SMT PROCESS OPTIMIZER + 500x CALIPER!
    # -------------------------------------------------------------------------
    if shot_idx == 3:
        u = clamp((t - 97.90) / (141.40 - 97.90), 0.0, 1.0)

        # 3 INDEPENDENT, STEP-BY-STEP INTERACTIVE PROCESS CONTROLS CLICKED IN SYNC WITH SPEECH:
        #   Click 1 @ 100.20 s: [RTS 0.9 C/s + Anti-HiP Flux]  -> Flux surges 14% -> 74%!
        #   Click 2 @ 109.20 s: [N2 Purge <500 ppm O2]         -> Laminar N2 dissolves SnO2 14.2 -> 0.8 nm (mirror chrome!)
        #   Click 3 @ 119.00 s: [+15% Corner Paste Overprint]  -> Taller corner domes bridge gap & snap into barrels!
        #   Click 4 @ 128.50 s: [500x Lab X-Section Verify]    -> Clean cursor-dragged optical caliper on hip_s2 vs hip_s4!
        rts_u   = smoothstep(100.20, 102.20, t)
        n2_u    = smoothstep(109.20, 112.40, t)
        paste_u = smoothstep(119.00, 121.60, t)
        snap_u  = smoothstep(121.80, 124.80, t)    # Surface tension barrel coalescence snap!
        cool_u  = smoothstep(124.80, 128.10, t)    # Cooling into 7 uniform Class 3 collapsed barrels!
        lab_u   = smoothstep(128.55, 129.55, t)    # Smooth transition to 500x real lab metallography!
        cal_u   = smoothstep(130.60, 134.80, t)    # Cursor drags calibrated optical caliper 0% -> 100%!

        u_cyc_4 = lerp(0.76, 0.94, cool_u)
        temp_c, warp_um, flux_pct, sno2_nm, gap_um, o2_ppm = reflow_state(u_cyc_4, rts_u, n2_u, paste_u)

        # Build Center Stage: Live 7-Ball PBR Chamber (97.9..129.5s) -> Real 500x Caliper (128.6..141.4s)!
        base_pbr = None
        if lab_u < 0.995:
            base_pbr = Image.new("RGB", (W, H), C_BG)
            pbr_im = scenes["pbr"].render(
                temp_c=temp_c,
                warp_um=warp_um,
                flux_pct=flux_pct,
                sno2_nm=sno2_nm,
                paste_boost=paste_u,
                coalesced_override=snap_u,
                n2_flow=n2_u,
                t=t,
                show_cte_strain=0.0,
                cooling_phase=cool_u,
            )
            base_pbr.paste(pbr_im, (0, PBR_Y0))

        base_lab = None
        cal_x = 120.0 + cal_u * (W - 240.0)
        if lab_u > 0.005:
            im_s2 = scenes["s2_hip"]
            im_s4 = scenes["s4_good"]
            if cal_u <= 0.001:
                base_lab = im_s2.copy()
            elif cal_u >= 0.999:
                base_lab = im_s4.copy()
            else:
                a2_l = np.asarray(im_s2, dtype=np.float32)
                a4_l = np.asarray(im_s4, dtype=np.float32)
                xx_l = np.arange(W, dtype=np.float32)[None, :, None]
                m_l = np.clip((cal_x - xx_l) / 3.0 + 0.5, 0.0, 1.0)
                base_lab = Image.fromarray(np.clip(a4_l * m_l + a2_l * (1.0 - m_l), 0, 255).astype(np.uint8))

        if base_lab is None:
            base = base_pbr
        elif base_pbr is None:
            base = base_lab
        else:
            ap = np.asarray(base_pbr, dtype=np.float32)
            al = np.asarray(base_lab, dtype=np.float32)
            base = Image.fromarray(np.clip(ap * (1.0 - lab_u) + al * lab_u, 0, 255).astype(np.uint8))

        col_a4 = C_EMERALD if (snap_u > 0.5 or lab_u > 0.5) else (C_CYAN if n2_u > 0.5 else (C_GOLD if rts_u > 0.5 else C_CRIMSON))
        draw_bokeh(draw, gdraw, t, col_a4)

        # Live Chamber Physical Response Callouts below the 7-Ball PBR stage!
        if lab_u < 0.5:
            a_pbr = (1.0 - lab_u * 2.0) * hud_alpha
            if paste_u > 0.1:
                msg = "SURFACE TENSION SNAP -> 7/7 IPC CLASS 3 BARRELS!" if snap_u > 0.65 else "+15% CORNER PASTE DOMES BRIDGING LIFT GAP..."
                mc = C_EMERALD
            elif n2_u > 0.1:
                msg = f"N2 PURGE ({int(o2_ppm):,} ppm O2) -> SnO2 DISSOLVED ({sno2_nm:3.1f} nm)!"
                mc = C_CYAN
            elif rts_u > 0.1:
                msg = f"RTS 0.9°C/s ACTIVE -> FLUX PRESERVED ({flux_pct:2.0f}% ALIVE)!"
                mc = C_GOLD
            else:
                msg = "BASELINE AIR SOAK: OXIDIZED CORNERS · 0% FUSION"
                mc = C_CRIMSON
            mw_p = int(draw.textlength(msg, font=fonts["card_xs"])) + 32
            mx_p = (W - mw_p) * 0.5
            draw.rounded_rectangle((mx_p, 1254, mx_p + mw_p, 1292), radius=8,
                                   fill=(*C_PANEL, int(240 * a_pbr)), outline=(*mc, int(230 * a_pbr)), width=2)
            draw.text((mx_p + 16, 1264), msg, font=fonts["card_xs"], fill=(*mc, int(252 * a_pbr)))
        else:
            # CLEAN CALIBRATED 500x OPTICAL CALIPER SLIDER (ZERO cheesy neon glow blob!)
            a_lb = smoothstep(0.5, 1.0, lab_u) * hud_alpha
            # Crisp thin surgical Cu6Sn5 IMC pad ticks on left (revealed coalesced barrel)
            if cal_x > 340.0:
                x_t1 = min(754.0, cal_x - 4.0)
                draw.line([(326.0, 741.0), (x_t1, 741.0)], fill=(*C_EMERALD, int(215 * a_lb)), width=3)
                x_b1 = min(794.0, cal_x - 4.0)
                draw.line([(286.0, 1182.0), (x_b1, 1182.0)], fill=(*C_EMERALD, int(215 * a_lb)), width=3)

            # Calibrated chrome optical split line + circular drag handle while comparing
            if cal_u < 0.995:
                draw.line([(cal_x, 590), (cal_x, 1340)], fill=(*C_WHITE, int(242 * a_lb)), width=3)
                draw.ellipse((cal_x - 22, 940, cal_x + 22, 984), fill=(16, 26, 40, int(245 * a_lb)), outline=(*C_EMERALD, int(248 * a_lb)), width=3)
                draw.line([(cal_x - 8, 954), (cal_x - 8, 970)], fill=(*C_WHITE, int(245 * a_lb)), width=2)
                draw.line([(cal_x + 8, 954), (cal_x + 8, 970)], fill=(*C_WHITE, int(245 * a_lb)), width=2)
                if cal_x > 245:
                    draw.rounded_rectangle((cal_x - 236, 598, cal_x - 14, 630), radius=7,
                                           fill=(10, 48, 34, int(240 * a_lb)), outline=(*C_EMERALD, int(235 * a_lb)), width=1)
                    draw.text((cal_x - 222, 605), "RTS + N2 +15% · FUSED", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_lb)))
                if cal_x < W - 235:
                    draw.rounded_rectangle((cal_x + 14, 598, cal_x + 222, 630), radius=7,
                                           fill=(68, 16, 26, int(240 * a_lb)), outline=(*C_CRIMSON, int(235 * a_lb)), width=1)
                    draw.text((cal_x + 26, 605), "AIR SOAK · COLD HiP", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_lb)))

            # Clean calibrated 500x lab footer + 100 um scale bar + surgical Cu6Sn5 IMC micro-label!
            a_pass = smoothstep(134.2, 135.2, t) * a_lb
            if a_pass > 0.02:
                draw.rounded_rectangle((44, 1254, 636, 1294), radius=8,
                                       fill=(10, 48, 34, int(242 * a_pass)), outline=(*C_EMERALD, int(238 * a_pass)), width=2)
                draw.text((62, 1265), "500× VERIFIED: 2.8 µm Cu6Sn5 IMC · >3,000 CYCLES PASS", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_pass)))
                # Clean top IMC indicator pill (right side, zero overlap with ball!)
                draw.rounded_rectangle((794, 724, 1044, 758), radius=7,
                                       fill=(10, 48, 34, int(236 * a_pass)), outline=(*C_EMERALD, int(230 * a_pass)), width=1)
                draw.text((810, 733), "2.8 µm Cu6Sn5 IMC", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_pass)))
                draw.line([(794, 741), (756, 741)], fill=(*C_EMERALD, int(210 * a_pass)), width=2)
            draw.line([(840, 1280), (990, 1280)], fill=(*C_WHITE, int(245 * a_lb)), width=3)
            draw.line([(840, 1273), (840, 1287)], fill=(*C_WHITE, int(245 * a_lb)), width=2)
            draw.line([(990, 1273), (990, 1287)], fill=(*C_WHITE, int(245 * a_lb)), width=2)
            draw.text((882, 1256), "100 µm", font=fonts["card_xs"], fill=(*C_WHITE, int(245 * a_lb)))

        a3 = smoothstep(98.3, 99.0, t) * hud_alpha
        tab4 = 2 if lab_u > 0.5 else (1 if rts_u > 0.5 else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("AIR BASELINE", C_CRIMSON), ("LIVE OPTIMIZER", C_CYAN), ("500× IMC PASS", C_EMERALD)], tab4, alpha=a3)
        draw_act4_optimizer(draw, gdraw, fonts, rts_u, n2_u, paste_u, lab_u, alpha=a3)
        hud_t4 = "RTS + N2 +15%" if paste_u > 0.5 else ("RTS + N2 (350 ppm)" if n2_u > 0.5 else ("RTS 0.9°C/s" if rts_u > 0.5 else "LONG-SOAK AIR"))
        draw_reflow_warpage_hud(draw, gdraw, fonts, u_cyc_4, rts_u, n2_u, paste_u, hud_t4, alpha=a3)

        # Animated precision engineer cursor clicking all 4 steps + dragging the 500x optical caliper!
        if 130.60 <= t <= 134.80:
            cx4, cy4, cu4, pr4 = cal_x, 962.0, 0.0, True
        else:
            kf4 = [
                (98.30,  260.0, 260.0, None),
                (100.20, 395.0, 242.0, 100.20),  # Click Toggle 1: RTS 0.9 C/s!
                (107.60, 395.0, 242.0, None),
                (109.20, 395.0, 306.0, 109.20),  # Click Toggle 2: N2 350 ppm!
                (117.40, 395.0, 306.0, None),
                (119.00, 395.0, 370.0, 119.00),  # Click Toggle 3: +15% Corner Paste!
                (123.50, 924.0, 980.0, None),    # Hover right corner as it snaps into a molten chrome barrel!
                (128.50, 245.0, 434.0, 128.50),  # Click Button 4: 500x Lab X-Section Verify!
                (130.60, 120.0, 962.0, None),    # Grab optical caliper handle!
                (134.80, 960.0, 962.0, None),    # Finish dragging across coalesced barrel!
                (137.00, 540.0, 1182.0, None),   # Point at continuous 2.8 um Cu6Sn5 IMC bond!
                (141.30, 540.0, 1182.0, None),
            ]
            cx4, cy4, cu4, pr4 = cursor_path(t, kf4)
        draw_engineer_cursor(draw, gdraw, cx4, cy4, cu4, pr4, col_a4, alpha=a3)

        draw_sim_scrubber(draw, gdraw, fonts, f"OPTIMIZER · {hud_t4}", u, temp_c, warp_um, flux_pct, col_a4, alpha=a3)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 4 (ACT 5): HERO AI ACCELERATOR BGA PCB + RULE CARD + SONAR OUTRO
    # -------------------------------------------------------------------------
    u = clamp((t - 141.40) / (DURATION - 141.40), 0.0, 1.0)
    zoom = 1.01 + 0.045 * smoothstep(0.0, 1.0, u)
    dx = -10.0 * u
    dy = -10.0 * u
    base = cam_transform(scenes["s5_hero"], zoom, dx, dy)
    draw_bokeh(draw, gdraw, t, C_GOLD)

    if t < T_OUTRO_0 + 0.4:
        hp = (t * 0.44) % 1.0
        glow_circle(gdraw, 300 + hp * 520, 1280 + hp * 260, 52, C_CYAN, 0.28)
        glow_circle(gdraw, 210 + hp * 520, 1335 + hp * 260, 38, C_GOLD, 0.22)

    draw_rule_card(draw, gdraw, fonts, t, alpha=hud_alpha)
    draw_centered_outro(draw, gdraw, fonts, t)
    return composite_glow_and_ov(base, ov, glow_q, vig)


# -----------------------------------------------------------------------------
# REAL 0.84 s DUAL-SCENE SMOOTH OPTICAL TRANSITION BLENDER (v5.6 STANDARD)
# -----------------------------------------------------------------------------
def blend_transition_optical(img_a: Image.Image, img_b: Image.Image, u_lin: float, style: str) -> Image.Image:
    u = smootherstep(u_lin)
    bell = math.sin(math.pi * clamp(u_lin, 0.0, 1.0))

    if style == "dolly_dive":
        za, dxa, dya = 1.0 + 0.22 * u, 0.0, 0.0
        zb, dxb, dyb = 1.18 - 0.18 * u, 0.0, 0.0
    elif style == "pull_glide":
        za, dxa, dya = 1.0 + 0.07 * u, -88.0 * u, 0.0
        zb, dxb, dyb = 1.08 - 0.08 * u, 88.0 * (1.0 - u), 0.0
    elif style == "focus_zoom":
        za, dxa, dya = 1.0 + 0.14 * u, 0.0, -32.0 * u
        zb, dxb, dyb = 1.14 - 0.14 * u, 0.0, 32.0 * (1.0 - u)
    else:
        za, dxa, dya = 1.0 + 0.08 * u, 0.0, -78.0 * u
        zb, dxb, dyb = 1.09 - 0.09 * u, 0.0, 78.0 * (1.0 - u)

    fa = cam_transform(img_a, za, dxa, dya)
    fb = cam_transform(img_b, zb, dxb, dyb)

    sigma = 7.0 * (bell ** 1.35)
    if sigma > 0.35:
        fa = fa.resize((W // 2, H // 2), Image.Resampling.BILINEAR).filter(
            ImageFilter.GaussianBlur(radius=sigma * 0.5)
        ).resize((W, H), Image.Resampling.BILINEAR)
        fb = fb.resize((W // 2, H // 2), Image.Resampling.BILINEAR).filter(
            ImageFilter.GaussianBlur(radius=sigma * 0.5)
        ).resize((W, H), Image.Resampling.BILINEAR)

    mix = np.asarray(fa, dtype=np.float32) * (1.0 - u) + np.asarray(fb, dtype=np.float32) * u
    bridge = (np.array([20.0, 15.0, 7.0], dtype=np.float32) if style == "tilt_bloom" else np.array([9.0, 13.0, 17.0], dtype=np.float32)) * (bell ** 1.65)
    return Image.fromarray(np.clip(mix + bridge[None, None, :], 0.0, 255.0).astype(np.uint8))


def accent_for_time(t: float):
    if t < 23.05:
        return C_CRIMSON if t >= 9.45 else C_CYAN
    if t < 70.50:
        return C_CRIMSON if t >= 43.0 else C_AMBER
    if t < 97.90:
        return C_CRIMSON if t >= 91.5 else (C_AMBER if 79.6 <= t <= 85.8 else C_CYAN)
    if t < 141.40:
        return C_EMERALD if t >= 121.8 else (C_CYAN if t >= 109.2 else (C_GOLD if t >= 100.2 else C_CRIMSON))
    return C_GOLD


def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> Image.Image:
    t = fi / FPS

    trans_hit = None
    for t_cut, sa, sb, style in TRANS_SPECS:
        if (t_cut - TRANS_HALF) <= t <= (t_cut + TRANS_HALF):
            trans_hit = (t_cut, sa, sb, style)
            break

    if trans_hit is not None:
        t_cut, sa, sb, style = trans_hit
        u_lin = clamp((t - (t_cut - TRANS_HALF)) / (2.0 * TRANS_HALF), 0.0, 1.0)
        wa = render_shot_world(sa, t, scenes, fonts, vig, hud_alpha=clamp(1.0 - u_lin * 1.8, 0.0, 1.0))
        wb = render_shot_world(sb, t, scenes, fonts, vig, hud_alpha=clamp((u_lin - 0.45) * 1.8, 0.0, 1.0))
        world = blend_transition_optical(wa, wb, u_lin, style)
    else:
        s_idx = 4
        for idx, (s0, s1) in enumerate(SHOTS):
            if s0 <= t < s1:
                s_idx = idx
                break
        world = render_shot_world(s_idx, t, scenes, fonts, vig, hud_alpha=1.0)

    ov_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(ov_g)
    gq = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    gdg = ImageDraw.Draw(gq)

    draw_global_chrome(dg, gdg, fonts, t, accent_for_time(t))
    if t < T_OUTRO_0 + 0.25:
        draw_subtitle(dg, gdg, fonts, t)
    return composite_chrome_strips(world, ov_g, gq)


# -----------------------------------------------------------------------------
# PREVIEW QA (16 KEYFRAMES COVERING EVERY SINGLE INTERACTIVE STATE!) & RENDERER
# -----------------------------------------------------------------------------
def run_preview():
    out_dir = Path("/tmp/hip_v2_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    preview_spec = [
        (4.00,   "01_a1_day1_pass"),
        (11.50,  "02_a1_week3_open"),
        (17.50,  "03_a1_corner_loupe"),
        (28.50,  "04_a2_pbr_cte_map"),
        (40.50,  "05_a2_pbr_lift_drag"),
        (55.00,  "06_a2_pbr_sno2_crust"),
        (64.50,  "07_a2_pbr_hip_dent"),
        (68.80,  "08_a2_500x_lab_zoom"),
        (82.50,  "09_a3_ict_pogo_pin"),
        (90.50,  "10_a3_axi_tilt_drag"),
        (94.50,  "11_a3_axi_55_caught"),
        (104.00, "12_a4_step1_rts"),
        (113.50, "13_a4_step2_n2_purge"),
        (123.50, "14_a4_step3_paste_snap"),
        (132.50, "15_a4_step4_500x_caliper"),
        (150.50, "16_a5_rule_card"),
    ]
    thumbs = []
    t0 = time.time()
    for t_sec, tag in preview_spec:
        fi = int(round(t_sec * FPS))
        im = render_frame(fi, scenes, fonts, vig)
        p = out_dir / f"{tag}.jpg"
        im.save(p, quality=92)
        thumbs.append(im.resize((360, 640), Image.Resampling.LANCZOS))
    print(f"Rendered {len(preview_spec)} v2 keyframes in {time.time() - t0:.2f}s")

    # Save two 4x2 contact sheets (high legibility!)
    for si, subset in enumerate((thumbs[:8], thumbs[8:])):
        sheet = Image.new("RGB", (360 * 4, 640 * 2))
        for i, th in enumerate(subset):
            sheet.paste(th, ((i % 4) * 360, (i // 4) * 640))
        sp = out_dir / f"sheet_v2_part{si+1}.jpg"
        sheet.save(sp, quality=91)
        print(f"Saved {sp}")


_WORKER_STATE = {}


def _render_worker(fi: int) -> bytes:
    st = _WORKER_STATE
    return render_frame(fi, st["scenes"], st["fonts"], st["vig"]).tobytes()


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering Interactive Cinema Sound Design + voice-00 (-14.0 LUFS, {DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading Masked PCBs, 500x plates & PBRBgaChamber; streaming {N_FRAMES} frames (2 workers)...")
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()
    _WORKER_STATE.update({"scenes": scenes, "fonts": fonts, "vig": vig})

    cmd = [
        FFMPEG, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0", "-b:a", "192k", "-ar", str(SR),
        "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t_ren = time.time()
    ctx = mp.get_context("fork")
    with ctx.Pool(processes=2) as pool:
        for fi, raw_bytes in enumerate(pool.imap(_render_worker, range(N_FRAMES), chunksize=8)):
            proc.stdin.write(raw_bytes)
            if (fi + 1) % 300 == 0 or fi == N_FRAMES - 1:
                el = time.time() - t_ren
                fps_now = (fi + 1) / max(0.01, el)
                eta = (N_FRAMES - fi - 1) / max(0.01, fps_now)
                print(f"  Frame {fi+1:4d}/{N_FRAMES} ({100*(fi+1)/N_FRAMES:5.1f}%) · {fps_now:4.2f} fps · elapsed {el:5.1f}s · ETA {eta:3.0f}s", flush=True)

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed with exit code {ret}")
    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"[3/3] DONE! Wrote {OUT_MP4} ({sz_mb:.2f} MB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="Render 16 interactive v2 keyframes + 2 contact sheets")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
