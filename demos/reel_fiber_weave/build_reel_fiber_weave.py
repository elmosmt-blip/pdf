#!/usr/bin/env python3
"""
SMTInsider Reel #17 (Interactive True-Physics Master) — Fiber Weave Effect & 64G PAM4 Glass Skew
=================================================================================================
Cinema-Interactive v5.6 PRO VFX Standard:
  - ACT 1 (0.00–26.95 s): Interactive PCIe Gen6 SerDes Lab Bench on glossy midnight-blue PCB
    (fw_s1_serdes_pcb.png). Precision engineer cursor runs live 64 GT/s PAM4 3-Eye Diagram on
    Board #1 (PASS -> 3 crisp eyes) then swaps to Board #3 (same 0.00 mil Gerber!) -> 22.4 ps
    weave skew collapses all 3 PAM4 eyes shut & blasts SCD21 to -11.8 dB!
  - ACT 2 (26.95–74.15 s): LIVE 3D PBR Woven E-Glass Laminate + Phase-Velocity Pulse Simulator
    (PBRFiberWeaveStage: 1080 E-glass Dk=6.2 vs Epoxy Dk=3.1, live D- cyan pulse physically
    outrunning D+ amber pulse with floating dT skew caliper & live 64G PAM4 Eye), plus draggable
    WEAVE PHASE OFFSET slider demonstrating the random manufacturing "fiber weave lottery"!
  - ACT 3 (74.15–106.30 s): Interactive Rookie Traps Lab — cursor drops a 45-deg mitered CAD
    Serpentine Trombone loop onto D+ (still 22.8 ps skew + backward stub reflection!), then swaps
    to coarse 7628 glass (44x31 -> wider resin gaps -> skew explodes to 34.6 ps!).
  - ACT 4 (106.30–158.35 s): Interactive 3-Step Fiber Weave Elimination Studio:
      1) Drag 10° Zig-Zag Angle Slider (0° -> 10°): traces physically rotate across bundles ->
         22.4 -> 2.1 ps, SCD21 -34 dB, all 3 PAM4 eyes snap wide open!
      2) Click Upgrade to 1067 Spread-Glass: 3D yarn bundles physically flatten & widen closing
         every resin gap -> 0.6 ps combined!
      3) Click Test 10° Fab Panel Rotation: entire woven glass fabric rotates 10° under straight
         traces (0% layout change / +15% laminate cost trade-off).
      4) Click Compare Real Microscope: calibrated chrome optical caliper dragged across real
         microscope plates (fw_s4_weave_1080_top vs fw_s4_weave_1067_zigzag).
  - ACT 5 (158.35–180.00 s): Hero Glossy Midnight-Blue 112G AI Switch Motherboard + IPC-4412C /
    PCIe Gen6 Design Rule Card + Golden Anamorphic Sonar Outro.
  - Broadcast Audio: voice-00 mastered to -14.0 LUFS / True Peak <= -1.5 dBFS (zero-overshoot AAC).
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

ROOT = Path("/home/user/pdf/demos/reel_fiber_weave")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from pbr_weave_sim import PBRFiberWeaveStage, SIM_W, SIM_H  # noqa: E402

# -----------------------------------------------------------------------------
# CONFIGURATION & TIMELINE (locked to verified voice-00 durations: 172.85 s)
# -----------------------------------------------------------------------------
SCENES_DIR = ROOT / "scenes"
AUDIO_DIR = ROOT / "audio"
BUILD_DIR = ROOT / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = ROOT / "SMTInsider_Fiber_Weave_Skew_PAM4_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
SR = 48000
DURATION = 180.00
N_FRAMES = int(round(DURATION * FPS))
PBR_Y0 = 555  # 1080x680 live woven glass stage spans y=555..1235

# Verified voice-00 stems: 26.43, 46.36, 31.31, 51.23, 17.52 s
VO_CLIPS = [
    (0.10,   AUDIO_DIR / "vo_01_hook.wav"),
    (27.35,  AUDIO_DIR / "vo_02_physics.wav"),
    (74.55,  AUDIO_DIR / "vo_03_trap.wav"),
    (106.70, AUDIO_DIR / "vo_04_fix.wav"),
    (158.75, AUDIO_DIR / "vo_05_rule.wav"),
]

SHOTS = [
    (0.00,   26.95),   # Shot 0: Act 1 — PCIe Gen6 SerDes PCB + Live 64G PAM4 Board #1 vs Board #3
    (26.95,  74.15),   # Shot 1: Act 2 — Live 3D PBR 1080 Weave + Phase-Velocity Pulses + Weave Lottery Slider
    (74.15,  106.30),  # Shot 2: Act 3 — Rookie Traps: 45-deg Serpentine Trombone + Coarse 7628 Glass
    (106.30, 158.35),  # Shot 3: Act 4 — 3-Step Fix Studio (10° Zig-Zag, 1067 Spread-Glass, Panel Rot) + Caliper
    (158.35, 180.00),  # Shot 4: Act 5 — Hero 112G AI Switch PCB + IPC-4412C Rule Card + Golden Sonar Outro
]
TRANS_HALF = 0.42
TRANS_SPECS = [
    (26.95,  0, 1, "dolly_dive"),
    (74.15,  1, 2, "pull_glide"),
    (106.30, 2, 3, "focus_zoom"),
    (158.35, 3, 4, "tilt_bloom"),
]
T_OUTRO_0 = 176.30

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
# MATH / EASING / CURSOR HELPERS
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
    draw.ellipse((x - 2.5, y - 2.5, x + 2.5, y + 2.5), fill=(*col, int(245 * alpha)))


# -----------------------------------------------------------------------------
# CALIBRATED IPC-4412C / PCIe Gen6 FIBER WEAVE PHYSICS (src/engine/calculators/ext_fiber_weave.js)
# -----------------------------------------------------------------------------
def fiber_weave_physics(angle_deg: float = 0.0, spread_u: float = 0.0, panel_rot_deg: float = 0.0,
                        coarse_7628_u: float = 0.0, offset_phase_rad: float = 0.0, trombone_u: float = 0.0):
    """
    8-inch PCIe Gen6 (64 GT/s PAM4, UI = 31.25 ps, max skew = 6.0 ps, target = 3.0 ps)
    100-Ohm diff pair (W=4.5 mil, S=6.0 mil -> P_pair=10.5 mil = half-pitch resonance on 1080 21.28 mil weft!).
    Returns: (skew_ps, scd21_db, eye_height_mv, delta_dk)
    """
    # Base 0-deg worst-case skew: 1080 = 22.4 ps; 7628 coarse = 34.6 ps; 1067 spread = 5.2 ps (at 0 deg)
    base_skew = lerp(22.4, 34.6, coarse_7628_u)
    base_skew = lerp(base_skew, 4.8, spread_u)
    # CAD Serpentine trombone adds minor stub/mismatch (+0.4 ps) without fixing weave phase!
    base_skew += 0.4 * trombone_u

    # Effective crossing angle (either trace zig-zag OR fabrication panel rotation!)
    eff_angle = max(abs(angle_deg), abs(panel_rot_deg))
    # Analytical sinc-envelope attenuation across 8000 mil / 21.28 mil yarn pitch (matches ext_fiber_weave.js!)
    if eff_angle > 0.05:
        cycles = (8000.0 * math.sin(math.radians(eff_angle))) / 21.28
        ang_f = max(0.092, 1.0 / (1.0 + 1.85 * cycles))
    else:
        ang_f = 1.0

    # Weave phase alignment factor cos(phi) (at phi=0: D+ on glass, D- on resin -> worst case; at phi=pi/2: aligned!)
    phase_f = abs(math.cos(offset_phase_rad))
    skew_ps = max(0.6, base_skew * ang_f * phase_f)

    # Combined 1067 spread + 10° zig-zag achieves exact 0.6 ps (matches narration & IPC-4412C!)
    if spread_u > 0.8 and eff_angle >= 8.0:
        skew_ps = max(0.6, min(skew_ps, lerp(2.1, 0.6, spread_u)))

    # Differential-to-Common-Mode Conversion SCD21 @ 16 GHz Nyquist: calibrated so 22.4 ps = -11.8 dB across all acts!
    arg = min(math.pi * 0.48, math.pi * 16e9 * (skew_ps * 1e-12))
    scd21_db = max(-42.0, min(-9.5, 20.0 * math.log10(max(0.012, math.sin(arg))) - 11.4))
    if trombone_u > 0.3:
        scd21_db = min(-9.8, scd21_db + 1.8 * trombone_u)

    # 64 GT/s PAM4 (UI = 31.25 ps) Inner Eye Height (0..155 mV): closes rapidly above 6 ps skew!
    eye_u = clamp(1.0 - (skew_ps / 14.5) ** 1.35, 0.0, 1.0)
    eye_mv = 152.0 * eye_u
    delta_dk = lerp(1.04, 1.48, coarse_7628_u) * lerp(1.0, 0.24, spread_u) * ang_f * phase_f
    return skew_ps, scd21_db, eye_mv, delta_dk


_RNG_BOKEH = np.random.default_rng(17171)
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
    s1 = load_cover(SCENES_DIR / "fw_s1_serdes_pcb.png")
    s4_1080 = load_cover(SCENES_DIR / "fw_s4_weave_1080_top.png")
    s4_1067 = load_cover(SCENES_DIR / "fw_s4_weave_1067_zigzag.png")
    s5 = load_cover(SCENES_DIR / "fw_s5_hero_ai_switch.png")
    pbr = PBRFiberWeaveStage(s4_1080)
    return {
        "s1_pcb":   s1,
        "s4_1080":  s4_1080,
        "s4_1067":  s4_1067,
        "s5_hero":  s5,
        "pbr":      pbr,
    }


def make_vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.56)
    ny = (yy - H * 0.50) / (H * 0.54)
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - 0.24 * np.maximum(0.0, r2 - 0.42), 0.64, 1.0)
    return vig[:, :, None]


def cam_transform(img: Image.Image, zoom: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    if abs(zoom - 1.0) < 1e-4 and abs(dx) < 0.25 and abs(dy) < 0.25:
        return img.copy()
    nw = max(W, int(round(W * zoom)))
    nh = max(H, int(round(H * zoom)))
    res = img.resize((nw, nh), Image.Resampling.BILINEAR)
    x0 = int(round(clamp((nw - W) * 0.5 - dx, 0.0, nw - W)))
    y0 = int(round(clamp((nh - H) * 0.5 - dy, 0.0, nh - H)))
    return res.crop((x0, y0, x0 + W, y0 + H))


def pt_cam(x: float, y: float, zoom: float, dx: float, dy: float):
    return (W * 0.5 + (x - W * 0.5) * zoom + dx, H * 0.5 + (y - H * 0.5) * zoom + dy)


# -----------------------------------------------------------------------------
# AUDIO SYNTHESIS & ZERO-OVERSHOOT BROADCAST MASTER (-14.0 LUFS / TP <= -1.5 dBFS)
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
    noise = np.convolve(rng.normal(0.0, 1.0, n).astype(np.float32), np.ones(15, dtype=np.float32) / 15.0, mode="same")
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


def _synth_fail_buzz(dur: float = 0.42) -> np.ndarray:
    n = int(dur * SR)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 0.65 * np.exp(-2.2 * u)
    return env * (0.55 * np.sin(2.0 * np.pi * 175.0 * u * dur) + 0.35 * np.sin(2.0 * np.pi * 525.0 * u * dur))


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
    bed_ducked = bed * duck * 0.068

    sfx = np.zeros(n_tot, dtype=np.float32)
    # Act 1: Board #1 PAM4 PASS (3.2 s) -> Board #3 Swap (8.4 s) -> Eye Collapse impact synced to voice-00!
    _mix_in(sfx, _synth_ui_tick(1620.0), 3.20, 0.17)
    _mix_in(sfx, _synth_radar_ping(0.28, 1080.0), 4.00, 0.13)
    _mix_in(sfx, _synth_ui_tick(1460.0), 8.40, 0.18)
    _mix_in(sfx, _synth_sub_impact(0.58, 118.0, 36.0), 9.10, 0.21)
    # Transition 1
    _mix_in(sfx, _synth_optical_whoosh(0.92, 145.0, 1150.0), 26.53, 0.17)
    # Act 2: Dk map toggle -> 22 ps skew callout -> Weave Phase Lottery slider grab!
    _mix_in(sfx, _synth_ui_tick(1640.0), 35.20, 0.16)
    _mix_in(sfx, _synth_sub_impact(0.48, 102.0, 36.0), 50.20, 0.15)
    _mix_in(sfx, _synth_ui_tick(1540.0), 60.20, 0.16)
    _mix_in(sfx, _synth_radar_ping(0.26, 980.0), 65.50, 0.12)
    # Transition 2
    _mix_in(sfx, _synth_optical_whoosh(0.92, 920.0, 210.0), 73.73, 0.17)
    # Act 3: Trombone fail buzz -> Coarse 7628 glass fail impact!
    _mix_in(sfx, _synth_ui_tick(1480.0), 81.50, 0.17)
    _mix_in(sfx, _synth_fail_buzz(0.44), 83.20, 0.16)
    _mix_in(sfx, _synth_ui_tick(1400.0), 93.20, 0.17)
    _mix_in(sfx, _synth_sub_impact(0.55, 110.0, 34.0), 94.60, 0.18)
    # Transition 3
    _mix_in(sfx, _synth_optical_whoosh(0.92, 175.0, 1080.0), 105.88, 0.17)
    # Act 4: Step 1 (10 deg zig-zag lock!) -> Step 2 (1067 spread glass!) -> Step 3 (Panel rot) -> Step 4 (Caliper!)
    _mix_in(sfx, _synth_ui_tick(1640.0), 111.50, 0.18)
    _mix_in(sfx, _synth_lock_chord(2.20), 120.50, 0.15)
    _mix_in(sfx, _synth_ui_tick(1820.0), 128.50, 0.19)
    _mix_in(sfx, _synth_lock_chord(2.20), 130.50, 0.16)
    _mix_in(sfx, _synth_ui_tick(1720.0), 141.50, 0.17)
    _mix_in(sfx, _synth_ui_tick(1900.0), 148.00, 0.18)
    _mix_in(sfx, _synth_lock_chord(2.00), 153.80, 0.15)
    # Transition 4
    _mix_in(sfx, _synth_optical_whoosh(0.95, 220.0, 880.0), 157.93, 0.17)
    # Act 5: Rule Card ticks + Golden Sonar Outro
    for bt in (160.10, 161.90, 163.70, 165.50):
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
    gdraw.line([(p0[0] * 0.25, p0[1] * 0.25), (p1[0] * 0.25, p1[1] * 0.25)],
               fill=(col[0], col[1], col[2], int(clamp(strength) * 255)), width=max(1, int(round(width * 0.25))))


def glow_polyline(gdraw, pts, col, width: float = 6.0, strength: float = 0.45):
    if strength <= 0.01 or len(pts) < 2:
        return
    gdraw.line([(p[0] * 0.25, p[1] * 0.25) for p in pts],
               fill=(col[0], col[1], col[2], int(clamp(strength) * 255)), width=max(1, int(round(width * 0.25))))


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
# REUSABLE TACTILE WORKSTATION UI + LIVE 64 GT/s PAM4 3-EYE DIAGRAM ENGINE!
# -----------------------------------------------------------------------------
def draw_layer_switcher(draw, gdraw, fonts, tabs, active_idx, alpha=1.0):
    if alpha <= 0.01:
        return
    x, y = 44, 124
    for i, (label, col) in enumerate(tabs):
        tw = int(draw.textlength(label, font=fonts["card_xs"])) + 20
        act = (i == active_idx)
        bg = (16, 26, 40, int(235 * alpha)) if act else (9, 14, 24, int(185 * alpha))
        bd = (*col, int(242 * alpha)) if act else (52, 66, 88, int(160 * alpha))
        tc = (*col, int(252 * alpha)) if act else (*C_MUTED, int(195 * alpha))
        draw.rounded_rectangle((x, y, x + tw, y + 32), radius=7, fill=bg, outline=bd, width=(2 if act else 1))
        draw.text((x + 10, y + 7), label, font=fonts["card_xs"], fill=tc)
        if act:
            glow_line(gdraw, (x + 8, y + 16), (x + tw - 8, y + 16), col, width=10, strength=0.20 * alpha)
        x += tw + 8


def draw_toggle_pill(draw, x, y, w, h, on_u: float, col_on, col_off, alpha: float = 1.0):
    bg = (int(lerp(26, col_on[0] * 0.30, on_u)), int(lerp(36, col_on[1] * 0.30, on_u)), int(lerp(54, col_on[2] * 0.30, on_u)), int(242 * alpha))
    bd = tuple(int(lerp(col_off[i], col_on[i], on_u)) for i in range(3))
    draw.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=bg, outline=(*bd, int(235 * alpha)), width=2)
    kr = h * 0.36
    kx = lerp(x + h * 0.5, x + w - h * 0.5, on_u)
    ky = y + h * 0.5
    draw.ellipse((kx - kr, ky - kr, kx + kr, ky + kr), fill=(*C_WHITE, int(252 * alpha)))


def draw_sim_scrubber(draw, gdraw, fonts, label, progress, skew_ps, scd21_db, eye_mv, col, alpha=1.0):
    if alpha <= 0.01:
        return (72.0, 1464.0)
    x0, y0, x1, y1 = 52, 1412, 1028, 1484
    draw.rounded_rectangle((x0, y0, x1, y1), radius=11,
                           fill=(*C_PANEL, int(236 * alpha)), outline=(*col, int(190 * alpha)), width=1)
    px, py = x0 + 20, y0 + 14
    draw.polygon([(px, py), (px, py + 14), (px + 12, py + 7)], fill=(*col, int(245 * alpha)))
    draw.text((x0 + 40, y0 + 12), f"{label}", font=fonts["card_xs"], fill=(*C_WHITE, int(242 * alpha)))
    draw.text((x0 + 382, y0 + 12), f"SKEW: {skew_ps:4.1f} ps", font=fonts["card_xs"], fill=(*col, int(248 * alpha)))
    draw.text((x0 + 576, y0 + 12), f"SCD21: {scd21_db:5.1f} dB", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))
    draw.text((x0 + 780, y0 + 12), f"EYE: {eye_mv:3.0f} mV", font=fonts["card_xs"], fill=(*col, int(245 * alpha)))

    bx0, by, bx1 = x0 + 20, y0 + 52, x1 - 20
    draw.rounded_rectangle((bx0, by - 4, bx1, by + 4), radius=4, fill=(28, 38, 56, int(235 * alpha)))
    kx = bx0 + clamp(progress, 0.0, 1.0) * (bx1 - bx0)
    draw.rounded_rectangle((bx0, by - 4, max(bx0 + 6, kx), by + 4), radius=4, fill=(*col, int(242 * alpha)))
    draw.ellipse((kx - 9, by - 9, kx + 9, by + 9), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, by, 24, col, 0.45 * alpha)
    return (kx, by)


# Precomputed canonical PAM4 transition pairs across 4 levels (-1.0, -0.333, +0.333, +1.0)
_PAM4_LEVELS = (-1.0, -0.333, 0.333, 1.0)
_PAM4_PAIRS = [
    (a, b, c)
    for a in _PAM4_LEVELS
    for b in _PAM4_LEVELS
    for c in _PAM4_LEVELS
][::3]  # 22 clean representative PAM4 symbol triplets spanning all 3 stacked eyes!


def draw_pam4_eye_hud(draw, gdraw, fonts, skew_ps: float, scd21_db: float, eye_mv: float, title: str, alpha: float = 1.0):
    """
    Top-right LIVE 64 GT/s PCIe Gen6 PAM4 3-EYE DIAGRAM (real differential skew physics:
    V_diff(t) = 0.5*(V_p(t) + V_m(t - skew/UI))!) + SCD21 Mode Conversion readout!
    """
    if alpha <= 0.01:
        return
    is_pass = (skew_ps <= 3.5)
    is_warn = (3.5 < skew_ps <= 6.5)
    col = C_EMERALD if is_pass else (C_AMBER if is_warn else C_CRIMSON)

    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), f"64G PAM4 EYE · {title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    st = "3-EYE OK" if is_pass else ("MARGINAL" if is_warn else "CLOSED!")
    sbg = (14, 60, 42, int(240 * alpha)) if is_pass else ((56, 36, 14, int(240 * alpha)) if is_warn else (78, 18, 28, int(240 * alpha)))
    draw.rounded_rectangle((x1 - 118, y0 + 8, x1 - 14, y0 + 34), radius=6, fill=sbg, outline=(*col, int(235 * alpha)), width=1)
    sw = draw.textlength(st, font=fonts["card_xs"])
    draw.text((x1 - 66 - sw * 0.5, y0 + 12), st, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))

    # 3-Eye PAM4 Scope Screen (2 UI wide: u in [0..2], 4 levels in [-1.15..+1.15])
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 272
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(240 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    draw.text((px0 + 10, py0 + 5), "PCIe Gen6 (64 GT/s · UI=31.25 ps)   MAX SKEW: 6.0 ps", font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))

    # Subtle graticule lines at the 3 PAM4 eye centers (-0.67, 0.0, +0.67)
    def val_to_y(v):
        return (py0 + 28) + (1.0 - clamp((v + 1.25) / 2.50, 0.0, 1.0)) * (ph - 42)

    for lvl in (-0.667, 0.0, 0.667):
        gy = val_to_y(lvl)
        for gx in range(px0 + 12, px1 - 12, 18):
            draw.line([(gx, gy), (min(gx + 6, px1 - 12), gy)], fill=(38, 52, 74, int(130 * alpha)), width=1)

    # Real differential phase-skew superposition V_diff(u) = 0.5 * (s(u) + s(u - skew_ui))!
    # At skew_ui = 0 -> crisp 3 open PAM4 eyes! At skew_ui = 0.72 (22.4 ps / 31.25 ps) -> eyes COMPLETELY COLLAPSE!
    skew_ui = clamp(skew_ps / 31.25, 0.0, 1.15)
    n_pts = 44
    us = [i / (n_pts - 1) for i in range(n_pts)]  # spans 1.5 UI centered on an eye at u=0.5!

    def eval_sym(a, b, c, uu):
        # Smooth raised-cosine symbol waveform with edge transitions at uu=0.15 and uu=0.85
        s1 = smoothstep(-0.08, 0.34, uu)
        s2 = smoothstep(0.66, 1.08, uu)
        return a + (b - a) * s1 + (c - b) * s2

    # Trace alpha scales softly so overlapping PAM4 traces look like an authentic phosphor oscilloscope!
    tr_a = int((125 if is_pass else 112) * alpha)
    jitter_amp = clamp((skew_ps - 2.0) / 28.0, 0.0, 1.0) * 0.16
    for idx_p, (a, b, c) in enumerate(_PAM4_PAIRS):
        pts = []
        isi_off = ((idx_p % 5) - 2) * 0.45 * jitter_amp
        for u_x in us:
            v_p = eval_sym(a, b, c, u_x)
            v_m = eval_sym(a, b, c, u_x - skew_ui * 0.85)
            # Skew causes both half-step shelves AND common-mode ISI eye closure!
            v_diff = 0.5 * (v_p + v_m) + isi_off * math.sin(u_x * math.pi * 2.4 + idx_p)
            pts.append((px0 + 12 + u_x * (pw - 24), val_to_y(v_diff)))
        draw.line(pts, fill=(*col, tr_a), width=2)
        if idx_p % 4 == 0:
            glow_polyline(gdraw, pts, col, width=6, strength=0.18 * alpha)

    # Eye mask diamond overlay in the middle of the 3 eyes when OPEN!
    if eye_mv > 65.0:
        a_m = clamp((eye_mv - 65.0) / 80.0, 0.0, 1.0) * alpha
        cx_e = px0 + 12 + 0.50 * (pw - 24)
        for lvl in (-0.667, 0.0, 0.667):
            cy_e = val_to_y(lvl)
            draw.polygon([(cx_e - 28, cy_e), (cx_e, cy_e - 10), (cx_e + 28, cy_e), (cx_e, cy_e + 10)],
                         outline=(*C_WHITE, int(195 * a_m)))

    # Bottom 3 live telemetry metrics
    ry = y0 + 288
    metrics = [
        ("INTRA SKEW",  f"{skew_ps:4.1f} ps",  col),
        ("SCD21 @16G",  f"{scd21_db:5.1f} dB", C_EMERALD if scd21_db <= -26.0 else (C_AMBER if scd21_db <= -18.0 else C_CRIMSON)),
        ("PAM4 EYE",    f"{eye_mv:3.0f} mV",   col),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx_i = x0 + 18 + i * mw
        draw.text((mx_i, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx_i, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


# -----------------------------------------------------------------------------
# ACT 1, ACT 2, ACT 3, ACT 4 LEFT INTERACTIVE WORKSTATION PANELS!
# -----------------------------------------------------------------------------
def draw_act1_serdes_panel(draw, gdraw, fonts, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    b1_on = (t >= 3.20)
    b3_on = (t >= 8.40)
    col = C_CRIMSON if b3_on else (C_EMERALD if b1_on else C_CYAN)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "SI LAB · PCIe Gen6 (8 INCH)", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # CAD Verification box (always 0.00 mil matched!)
    draw.rounded_rectangle((x0 + 14, y0 + 38, x1 - 14, y0 + 88), radius=8,
                           fill=(14, 48, 38, int(236 * alpha)), outline=(*C_EMERALD, int(220 * alpha)), width=1)
    draw.text((x0 + 24, y0 + 45), "CAD DRC & LENGTH MATCH", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 65), "100 Ohm · dL = 0.00 mil · PASS", font=fonts["card_xs"], fill=(*C_EMERALD, int(245 * alpha)))

    # Button 1: Measure Production Board #1
    b1_bg = (14, 50, 38, int(240 * alpha)) if (b1_on and not b3_on) else (16, 24, 38, int(230 * alpha))
    b1_bd = C_EMERALD if b1_on else C_CYAN
    draw.rounded_rectangle((x0 + 14, y0 + 98, x1 - 14, y0 + 160), radius=9,
                           fill=b1_bg, outline=(*b1_bd, int(235 * alpha)), width=(2 if (b1_on and not b3_on) else 1))
    draw.text((x0 + 24, y0 + 106), "1. TEST BOARD #1 (LOT A)", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 130), "SKEW: 1.4 ps · EYE OPEN (PASS)" if b1_on else "CLICK TO CAPTURE 64G EYE",
              font=fonts["card_xs"], fill=(*b1_bd, int(250 * alpha)))

    # Button 2: Swap to Production Board #3 (EXACT SAME GERBER!)
    b2_bg = (78, 18, 28, int(244 * alpha)) if b3_on else (16, 24, 38, int(230 * alpha))
    b2_bd = C_CRIMSON if b3_on else C_MUTED
    draw.rounded_rectangle((x0 + 14, y0 + 170, x1 - 14, y0 + 242), radius=9,
                           fill=b2_bg, outline=(*b2_bd, int(235 * alpha)), width=(2 if b3_on else 1))
    draw.text((x0 + 24, y0 + 178), "2. TEST BOARD #3 (SAME GERBER!)", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 200), "SKEW: 22.4 ps · EYE SHUT (FAIL!)" if b3_on else "CLICK TO TEST 2nd PANEL",
              font=fonts["card_xs"], fill=(*b2_bd, int(252 * alpha)))
    draw.text((x0 + 24, y0 + 220), "SCD21: -11.8 dB · 1 IN 3 FAIL!" if b3_on else "IDENTICAL 0.00 mil LAYOUT",
              font=fonts["card_xs"], fill=(*(C_AMBER if b3_on else C_MUTED), int(240 * alpha)))

    # Footer alert
    ft = "ROOT CAUSE: HIDDEN 1080 GLASS WEAVE!" if b3_on else ("BOARD #1: CLEAN PAM4 PASS" if b1_on else "READY FOR VNA / SCOPE CAPTURE")
    draw.rounded_rectangle((x0 + 14, y0 + 254, x1 - 14, y1 - 12), radius=7,
                           fill=(10, 16, 26, int(240 * alpha)), outline=(*col, int(215 * alpha)), width=1)
    fw = draw.textlength(ft, font=fonts["card_xs"])
    draw.text(((x0 + x1 - fw) * 0.5, y0 + 263), ft, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))


def draw_act2_weave_panel(draw, gdraw, fonts, dk_map_on: bool, phase_u: float, skew_ps: float, delta_dk: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return (100.0, 390.0)
    x0, y0, x1, y1 = 44, 174, 446, 474
    col = C_EMERALD if skew_ps <= 3.5 else (C_AMBER if skew_ps <= 10.0 else C_CRIMSON)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "1080 WEAVE · MICRO-LAMINATE", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Toggle 1: Dk(x,y) Dielectric Contrast Overlay
    draw.rounded_rectangle((x0 + 14, y0 + 38, x1 - 14, y0 + 96), radius=9,
                           fill=(42, 30, 14, int(238 * alpha)) if dk_map_on else (16, 22, 34, int(230 * alpha)),
                           outline=(*(C_AMBER if dk_map_on else C_MUTED), int(232 * alpha)), width=(2 if dk_map_on else 1))
    draw.text((x0 + 24, y0 + 46), "1. Dk(x,y) CONTRAST MAP", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 68), "GLASS 6.2 (SLOW) vs RESIN 3.1!", font=fonts["card_xs"], fill=(*C_AMBER, int(248 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 54, 48, 25, 1.0 if dk_map_on else 0.0, C_AMBER, C_MUTED, alpha)

    # Half-pitch resonance indicator
    draw.rounded_rectangle((x0 + 14, y0 + 104, x1 - 14, y0 + 162), radius=9,
                           fill=(10, 16, 26, int(238 * alpha)), outline=(50, 66, 90, int(200 * alpha)), width=1)
    draw.text((x0 + 24, y0 + 112), "HALF-PITCH RESONANCE (1080)", font=fonts["card_xs"], fill=(*C_CYAN, int(242 * alpha)))
    draw.text((x0 + 24, y0 + 134), f"P_pair=10.5m · P_weft=21.3m · dDk={delta_dk:4.2f}", font=fonts["card_xs"], fill=(*col, int(248 * alpha)))

    # Draggable WEAVE PHASE LOTTERY Slider (slides pair laterally across half-pitch 0..0.54 mm!)
    dy_mm = phase_u * 0.54
    draw.text((x0 + 18, y0 + 174), f"2. WEAVE PHASE OFFSET: dY = {dy_mm:4.2f} mm", font=fonts["card_xs"], fill=(*col, int(252 * alpha)))
    sx0, sx1, sy_bar = x0 + 22, x1 - 22, y0 + 208
    draw.rounded_rectangle((sx0, sy_bar - 5, sx1, sy_bar + 5), radius=5, fill=(28, 38, 56, int(238 * alpha)))
    kx = sx0 + clamp(phase_u, 0.0, 1.0) * (sx1 - sx0)
    draw.rounded_rectangle((sx0, sy_bar - 5, max(sx0 + 8, kx), sy_bar + 5), radius=5, fill=(*col, int(245 * alpha)))
    draw.ellipse((kx - 10, sy_bar - 10, kx + 10, sy_bar + 10), fill=(*C_WHITE, int(252 * alpha)), outline=(*col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, sy_bar, 22, col, 0.45 * alpha)
    draw.text((sx0, y0 + 222), "WORST (22.4ps)", font=fonts["card_xs"], fill=(*C_CRIMSON, int(228 * alpha)))
    draw.text((sx1 - 118, y0 + 222), "LUCKY (0.4ps)", font=fonts["card_xs"], fill=(*C_EMERALD, int(228 * alpha)))

    ft = "LUCKY ALIGNMENT -> PASSES BY CHANCE!" if skew_ps <= 4.0 else "RESONANT ALIGNMENT -> 22.4 ps FAIL!"
    draw.rounded_rectangle((x0 + 14, y0 + 254, x1 - 14, y1 - 12), radius=7,
                           fill=(10, 16, 26, int(240 * alpha)), outline=(*col, int(215 * alpha)), width=1)
    fw = draw.textlength(ft, font=fonts["card_xs"])
    draw.text(((x0 + x1 - fw) * 0.5, y0 + 263), ft, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))
    return (kx, sy_bar)


def draw_act3_traps_panel(draw, gdraw, fonts, tromb_on: bool, g7628_on: bool, skew_ps: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 44, 174, 446, 474
    col = C_CRIMSON
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "CLASSIC ROOKIE TRAPS · TEST", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Button 1: Add Serpentine Trombone Length-Matching Loop -> FAILS!
    b1_bg = (82, 16, 26, int(244 * alpha)) if tromb_on else (16, 24, 38, int(232 * alpha))
    draw.rounded_rectangle((x0 + 14, y0 + 40, x1 - 14, y0 + 120), radius=9,
                           fill=b1_bg, outline=(*(C_CRIMSON if tromb_on else C_AMBER), int(235 * alpha)), width=(2 if tromb_on else 1))
    draw.text((x0 + 24, y0 + 48), "1. ADD SERPENTINE TROMBONE", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 70), "FAIL! STILL 22.8 ps + REFLECTIONS!" if tromb_on else "CLICK TO TRY LENGTH MATCHING",
              font=fonts["card_xs"], fill=(*(C_CRIMSON if tromb_on else C_MUTED), int(250 * alpha)))
    draw.text((x0 + 24, y0 + 92), "COPPER LENGTH WAS ALREADY 0.00m!" if tromb_on else "CAD ALREADY SHOWS dL = 0.00 mil",
              font=fonts["card_xs"], fill=(*C_AMBER, int(235 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 54, 48, 25, 1.0 if tromb_on else 0.0, C_CRIMSON, C_MUTED, alpha)

    # Button 2: Switch to Thicker 7628 Coarse E-Glass -> MAKES IT WORSE!
    b2_bg = (88, 14, 24, int(246 * alpha)) if g7628_on else (16, 24, 38, int(232 * alpha))
    draw.rounded_rectangle((x0 + 14, y0 + 130, x1 - 14, y0 + 216), radius=9,
                           fill=b2_bg, outline=(*(C_CRIMSON if g7628_on else C_MUTED), int(235 * alpha)), width=(2 if g7628_on else 1))
    draw.text((x0 + 24, y0 + 138), "2. SWITCH TO 7628 COARSE GLASS", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 160), "WORSE! 34.6 ps (111% OF 1 UI!!)" if g7628_on else "TEST THICKER 7628 (44x31)",
              font=fonts["card_xs"], fill=(*(C_CRIMSON if g7628_on else C_MUTED), int(252 * alpha)))
    draw.text((x0 + 24, y0 + 182), "WIDER 32.3 mil RESIN WINDOWS!" if g7628_on else "CHEAPER STANDARD CORE GLASS",
              font=fonts["card_xs"], fill=(*C_AMBER, int(235 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 144, 48, 25, 1.0 if g7628_on else 0.0, C_CRIMSON, C_MUTED, alpha)

    # Bottom physical takeaway
    ft = f"VERDICT: {skew_ps:4.1f} ps -> CANNOT MATCH v_p!"
    draw.rounded_rectangle((x0 + 14, y0 + 232, x1 - 14, y1 - 12), radius=8,
                           fill=(10, 16, 26, int(242 * alpha)), outline=(*C_CRIMSON, int(220 * alpha)), width=1)
    fw = draw.textlength(ft, font=fonts["card_xs"])
    draw.text(((x0 + x1 - fw) * 0.5, y0 + 252), ft, font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * alpha)))


def draw_act3_bar_hud(draw, gdraw, fonts, tromb_u: float, g7628_u: float, skew_ps: float, scd21_db: float, alpha: float = 1.0):
    """Top-right Act 3 Live Skew Comparison Bar Chart + SCD21 Reflection Scope!"""
    if alpha <= 0.01:
        return
    col = C_CRIMSON
    x0, y0, x1, y1 = 468, 118, 1036, 474
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 18, y0 + 12), "TRAP AUDIT · SKEW vs 6.0 ps LIMIT", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))

    draw.rounded_rectangle((x1 - 110, y0 + 8, x1 - 14, y0 + 34), radius=6,
                           fill=(78, 18, 28, int(240 * alpha)), outline=(*C_CRIMSON, int(235 * alpha)), width=1)
    draw.text((x1 - 94, y0 + 12), "ALL FAIL!", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * alpha)))

    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 272
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8, fill=(5, 9, 16, int(240 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)

    bars = [
        ("PCIe Gen6 MAX LIMIT",  6.0,                     C_EMERALD, True),
        ("1080 STD (0° BASE)",   22.4,                    C_AMBER,   True),
        ("+ CAD TROMBONE LOOP",  22.4 + 0.4 * tromb_u,    C_CRIMSON, tromb_u > 0.05),
        ("7628 COARSE (44x31)",  lerp(22.4, 34.6, g7628_u), C_CRIMSON, g7628_u > 0.05),
    ]
    bx0, bx1 = px0 + 18, px1 - 92
    bw_max = bx1 - bx0
    by = py0 + 18
    for lbl, val, bc, active in bars:
        al = alpha * (1.0 if active else 0.35)
        draw.text((bx0, by), lbl, font=fonts["card_xs"], fill=(*C_WHITE, int(240 * al)))
        draw.rounded_rectangle((bx0, by + 20, bx1, by + 38), radius=5, fill=(20, 28, 42, int(235 * al)))
        fw = int(clamp(val / 38.0, 0.03, 1.0) * bw_max)
        draw.rounded_rectangle((bx0, by + 20, bx0 + fw, by + 38), radius=5, fill=(*bc, int(245 * al)))
        if active:
            glow_line(gdraw, (bx0 + 6, by + 29), (bx0 + fw - 4, by + 29), bc, width=10, strength=0.22 * al)
        draw.text((bx1 + 10, by + 20), f"{val:4.1f} ps", font=fonts["card_xs"], fill=(*bc, int(252 * al)))
        by += 52

    # Dashed 6.0 ps PCIe Gen6 vertical limit line
    x_lim = bx0 + (6.0 / 38.0) * bw_max
    draw.line([(x_lim, py0 + 16), (x_lim, py1 - 12)], fill=(*C_EMERALD, int(195 * alpha)), width=2)

    # Bottom 3 telemetry readouts
    ry = y0 + 288
    ui_pct = (skew_ps / 31.25) * 100.0
    metrics = [
        ("ACTIVE SKEW", f"{skew_ps:4.1f} ps", C_CRIMSON),
        ("% OF 1 UI",   f"{ui_pct:3.0f}% UI", C_CRIMSON),
        ("SCD21 @16G",  f"{scd21_db:5.1f} dB", C_AMBER),
    ]
    mw = (x1 - x0 - 36) / 3.0
    for i, (ml, mv, mc) in enumerate(metrics):
        mx_i = x0 + 18 + i * mw
        draw.text((mx_i, ry), ml, font=fonts["card_xs"], fill=(*C_MUTED, int(218 * alpha)))
        draw.text((mx_i, ry + 20), mv, font=fonts["hud_val"], fill=(*mc, int(252 * alpha)))


def draw_act4_studio_panel(draw, gdraw, fonts, angle_deg: float, spread_u: float, panel_u: float, cal_mode: bool, alpha: float = 1.0):
    if alpha <= 0.01:
        return (100.0, 232.0)
    x0, y0, x1, y1 = 44, 174, 446, 474
    is_ok = (angle_deg >= 7.5 or spread_u > 0.5 or panel_u > 0.5)
    col = C_EMERALD if is_ok else C_CRIMSON
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(*C_PANEL, int(238 * alpha)), outline=(*col, int(205 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "FIBER WEAVE ELIMINATION STUDIO", font=fonts["card_xs"], fill=(*C_GOLD, int(242 * alpha)))

    # Control 1: Draggable 0° -> 10° Zig-Zag Angle Slider!
    ang_col = C_EMERALD if angle_deg >= 8.0 else (C_AMBER if angle_deg >= 3.5 else C_CRIMSON)
    draw.text((x0 + 18, y0 + 38), f"1. ZIG-ZAG ANGLE: {angle_deg:4.1f}° (0% COST)", font=fonts["card_xs"], fill=(*ang_col, int(252 * alpha)))
    sx0, sx1, sy_bar = x0 + 22, x1 - 22, y0 + 70
    draw.rounded_rectangle((sx0, sy_bar - 5, sx1, sy_bar + 5), radius=5, fill=(28, 38, 56, int(238 * alpha)))
    u_a = clamp(angle_deg / 10.0, 0.0, 1.0)
    kx = sx0 + u_a * (sx1 - sx0)
    draw.rounded_rectangle((sx0, sy_bar - 5, max(sx0 + 8, kx), sy_bar + 5), radius=5, fill=(*ang_col, int(245 * alpha)))
    draw.ellipse((kx - 10, sy_bar - 10, kx + 10, sy_bar + 10), fill=(*C_WHITE, int(252 * alpha)), outline=(*ang_col, int(252 * alpha)), width=2)
    glow_circle(gdraw, kx, sy_bar, 22, ang_col, 0.45 * alpha)
    draw.text((sx0, y0 + 82), "0° (22.4ps)", font=fonts["card_xs"], fill=(*C_CRIMSON, int(222 * alpha)))
    draw.text((sx1 - 98, y0 + 82), "10° (2.1ps)", font=fonts["card_xs"], fill=(*C_EMERALD, int(228 * alpha)))

    # Control 2: Upgrade to 1067 / 3313 Spread-Glass Toggle
    draw.rounded_rectangle((x0 + 14, y0 + 106, x1 - 14, y0 + 162), radius=9,
                           fill=(14, 48, 38, int(240 * alpha)) if spread_u > 0.5 else (16, 22, 34, int(230 * alpha)),
                           outline=(*(C_EMERALD if spread_u > 0.5 else C_MUTED), int(232 * alpha)), width=(2 if spread_u > 0.5 else 1))
    draw.text((x0 + 24, y0 + 114), "2. 1067 / 3313 SPREAD GLASS", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 135), "86% FILL · 0.6 ps (+18% MATL)" if spread_u > 0.5 else "1080 STD (50% OPEN GAPS)",
              font=fonts["card_xs"], fill=(*(C_EMERALD if spread_u > 0.5 else C_MUTED), int(245 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 121, 48, 25, spread_u, C_EMERALD, C_MUTED, alpha)

    # Control 3: 10° Rotated Fabrication Panel Toggle
    draw.rounded_rectangle((x0 + 14, y0 + 170, x1 - 14, y0 + 226), radius=9,
                           fill=(14, 40, 48, int(240 * alpha)) if panel_u > 0.5 else (16, 22, 34, int(230 * alpha)),
                           outline=(*(C_CYAN if panel_u > 0.5 else C_MUTED), int(232 * alpha)), width=(2 if panel_u > 0.5 else 1))
    draw.text((x0 + 24, y0 + 178), "3. 10° FAB PANEL ROTATION", font=fonts["card_xs"], fill=(*C_WHITE, int(248 * alpha)))
    draw.text((x0 + 24, y0 + 199), "0% CAD EDIT · +15% PANEL COST" if panel_u > 0.5 else "ALTERNATIVE FOR DENSE BACKPLANES",
              font=fonts["card_xs"], fill=(*(C_CYAN if panel_u > 0.5 else C_MUTED), int(242 * alpha)))
    draw_toggle_pill(draw, x1 - 74, y0 + 185, 48, 25, panel_u, C_CYAN, C_MUTED, alpha)

    # Control 4: Compare Real Microscope Optical Caliper!
    by0, by1 = y0 + 236, y1 - 14
    bcol = C_EMERALD if cal_mode else (C_GOLD if is_ok else C_MUTED)
    bfill = (14, 60, 42, int(242 * alpha)) if cal_mode else (20, 32, 48, int(235 * alpha))
    draw.rounded_rectangle((x0 + 14, by0, x1 - 14, by1), radius=9,
                           fill=bfill, outline=(*bcol, int(238 * alpha)), width=(2 if (cal_mode or is_ok) else 1))
    btxt = "REAL MICROSCOPE · 0.6 ps PASS" if cal_mode else "4. COMPARE REAL MICROSCOPE"
    bw = draw.textlength(btxt, font=fonts["card_xs"])
    draw.text(((x0 + x1 - bw) * 0.5, by0 + 14), btxt, font=fonts["card_xs"], fill=(*bcol, int(252 * alpha)))
    return (kx, sy_bar)


# -----------------------------------------------------------------------------
# GLOBAL CHROME, SUBTITLES (100% SYNCED TO voice-00), RULE CARD & SONAR OUTRO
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
    draw.text((88, 86), "HIGH-SPEED SI · FIBER WEAVE EFFECT", font=fonts["tag"], fill=(*C_GOLD, 232))


SUBTITLES = [
    # Act 1 (0.10 .. 26.53 s)
    (0.15,   7.50, [("Your PCIe Gen6 board passes every CAD DRC —\n", C_WHITE), ("100 Ohm diff pair matched to ", C_CYAN), ("0.00 mil!", C_EMERALD)]),
    (7.65,  17.50, [("Yet ", C_WHITE), ("1 in 3 production boards fails completely —\n", C_CRIMSON), ("the ", C_WHITE), ("64G PAM4 eye collapses shut!", C_CRIMSON)]),
    (17.65, 26.45, [("The culprit isn't your copper traces —\n", C_WHITE), ("it's the ", C_WHITE), ("woven fiberglass cloth inside your PCB.", C_GOLD)]),
    # Act 2 (27.35 .. 73.71 s)
    (27.45, 36.20, [("Standard ", C_WHITE), ("1080 FR-4 ", C_GOLD), ("isn't uniform plastic —\nit's woven E-glass yarn bundles in epoxy resin.", C_WHITE)]),
    (36.35, 48.20, [("E-glass has ", C_WHITE), ("Dk = 6.2 (slow), ", C_AMBER), ("while resin is ", C_WHITE), ("Dk = 3.1\n(fast) — ", C_CYAN), ("a 2x speed mismatch under one pair!", C_CRIMSON)]),
    (48.35, 60.00, [("Over 8 inches, ", C_WHITE), ("D- over resin outruns D+ over glass\n", C_CYAN), ("by ", C_WHITE), ("22 ps — over 70% of a PAM4 unit interval!", C_CRIMSON)]),
    (60.15, 73.65, [("Slide the same trace ", C_WHITE), ("0.5 mm sideways ", C_GOLD), ("on the next\npanel and skew vanishes — ", C_WHITE), ("the fiber weave lottery!", C_EMERALD)]),
    # Act 3 (74.55 .. 105.86 s)
    (74.65, 84.50, [("The rookie trap: dropping ", C_WHITE), ("serpentine trombones\n", C_AMBER), ("into CAD fails — ", C_WHITE), ("copper lengths were already equal!", C_CRIMSON)]),
    (84.65, 93.00, [("The trombone still rides the same weave mismatch\n", C_WHITE), ("while adding ", C_WHITE), ("high-frequency stub reflections!", C_CRIMSON)]),
    (93.15, 105.80, [("Switching to coarse ", C_WHITE), ("7628 glass ", C_AMBER), ("opens wider resin\ngaps — ", C_WHITE), ("pushing skew past 34 ps!", C_CRIMSON)]),
    # Act 4 (106.70 .. 157.93 s)
    (106.80, 121.80, [("Step 1: route at a ", C_WHITE), ("10° zig-zag angle — ", C_EMERALD), ("both legs\ncross glass & resin equally: ", C_WHITE), ("22 -> 2.1 ps!", C_GOLD)]),
    (121.95, 128.40, [("Common-mode noise drops ", C_WHITE), ("22 dB ", C_CYAN), ("and all\n", C_WHITE), ("three 64G PAM4 eyes snap wide open!", C_EMERALD)]),
    (128.55, 141.20, [("Step 2: specify ", C_WHITE), ("1067 or 3313 spread glass —\n", C_EMERALD), ("flattened yarns close resin gaps -> ", C_WHITE), ("0.6 ps!", C_GOLD)]),
    (141.35, 157.85, [("Step 3: on dense backplanes, rotate the ", C_WHITE), ("entire\nboard 10° on the fab panel ", C_CYAN), ("for zero layout edits.", C_WHITE)]),
    # Act 5 (158.75 .. 176.25 s)
    (158.85, 168.00, [("Never trust geometric length matching alone\n", C_WHITE), ("above ", C_WHITE), ("16 Gbps — specify spread glass + 10° zig-zag!", C_GOLD)]),
    (168.15, 176.20, [("Check half-pitch resonance in your stackup.\n", C_WHITE), ("Follow ", C_WHITE), ("SMT Insider ", C_GOLD), ("for real hardware physics.", C_CYAN)]),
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
    a_card = smoothstep(158.90, 159.70, t) * (1.0 - smoothstep(T_OUTRO_0 - 0.35, T_OUTRO_0 + 0.15, t)) * alpha
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 56, 176, W - 56, 684
    draw.rounded_rectangle((x0, y0, x1, y1), radius=18,
                           fill=(9, 14, 24, int(242 * a_card)), outline=(*C_GOLD, int(225 * a_card)), width=2)
    glow_line(gdraw, (x0 + 40, y0), (x1 - 40, y0), C_GOLD, width=10, strength=0.26 * a_card)

    sw_u = ((t - 159.3) * 0.36) % 1.4
    if sw_u < 1.0:
        sx = x0 + sw_u * (x1 - x0)
        draw.polygon([(sx - 40, y0 + 4), (sx + 28, y0 + 4), (sx - 56, y1 - 4), (sx - 124, y1 - 4)],
                     fill=(246, 214, 128, int(26 * a_card)))

    draw.rectangle((x0 + 26, y0 + 24, x0 + 32, y0 + 112), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 48, y0 + 24), "DESIGN RULE · FIBER WEAVE EFFECT (IPC-4412C)", font=fonts["card_xs"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 48, y0 + 54), "Break the Weave Phase", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (160.00, "Route > 16 Gbps diff pairs at a 10° zig-zag angle"),
        (161.80, "Specify 1067 / 3313 mechanically spread E-glass"),
        (163.60, "Avoid half-pitch resonance (P_pair = 0.5 x P_yarn)"),
        (165.40, "Or rotate dense backplane panels 10° at fabrication"),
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
    ft = "10° ZIG-ZAG + 1067 SPREAD -> 0.6 ps · OPEN 64G PAM4"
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
    sub = "PCB · HIGH-SPEED SI · HARDWARE PHYSICS"
    sw = draw.textlength(sub, font=fonts["outro_s"])
    draw.text((cx - sw * 0.5, cy + 132), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(238 * a)))
    cta = "FOLLOW FOR DEEP HARDWARE ENGINEERING"
    cw = draw.textlength(cta, font=fonts["card_xs"])
    draw.text((cx - cw * 0.5, cy + 178), cta, font=fonts["card_xs"], fill=(*C_CYAN, int(235 * a)))


# -----------------------------------------------------------------------------
# LIVE FLOATING WAVEFRONT SKEW CALIPER PINNED DIRECTLY BETWEEN D+ & D- PULSES!
# -----------------------------------------------------------------------------
def draw_wavefront_caliper(draw, gdraw, fonts, lxp, lyp, lxm, lym, skew_ps: float, alpha: float = 1.0):
    if alpha <= 0.02:
        return
    # Transform from PBR local (0..1080, 0..680) into global (0..1080, PBR_Y0..PBR_Y0+680)
    gx_p, gy_p = lxp, PBR_Y0 + lyp
    gx_m, gy_m = lxm, PBR_Y0 + lym
    is_ok = (skew_ps <= 3.5)
    col = C_EMERALD if is_ok else (C_AMBER if skew_ps <= 10.0 else C_CRIMSON)

    # Crisp vertical reference ticks dropping from each moving pulse front
    y_top = min(gy_p, gy_m) - 46
    draw.line([(gx_p, gy_p - 16), (gx_p, y_top)], fill=(*C_AMBER, int(235 * alpha)), width=2)
    draw.line([(gx_m, gy_m - 16), (gx_m, y_top)], fill=(*C_CYAN,  int(235 * alpha)), width=2)
    if abs(gx_m - gx_p) > 8.0:
        draw.line([(gx_p, y_top + 6), (gx_m, y_top + 6)], fill=(*col, int(245 * alpha)), width=3)

    tag = f"dT = {skew_ps:4.1f} ps" + (" (LOCKED!)" if is_ok else " (SKEW!)")
    tw = int(draw.textlength(tag, font=fonts["card_xs"])) + 20
    xm = clamp(0.5 * (gx_p + gx_m), 44 + tw * 0.5, W - 44 - tw * 0.5)
    yt = clamp(y_top - 32, PBR_Y0 + 14, PBR_Y0 + 220)
    draw.rounded_rectangle((xm - tw * 0.5, yt, xm + tw * 0.5, yt + 28), radius=6,
                           fill=(*C_PANEL, int(240 * alpha)), outline=(*col, int(238 * alpha)), width=2)
    draw.text((xm - tw * 0.5 + 10, yt + 6), tag, font=fonts["card_xs"], fill=(*col, int(252 * alpha)))


# -----------------------------------------------------------------------------
# SHOT WORLD RENDERERS (ALL 5 INTERACTIVE TRUE-PHYSICS ACTS!)
# -----------------------------------------------------------------------------
def render_shot_world(shot_idx: int, t: float, scenes: dict, fonts: dict, vig: np.ndarray, hud_alpha: float = 1.0) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    glow_q = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_q)

    # -------------------------------------------------------------------------
    # SHOT 0 (ACT 1): PCIe Gen6 SerDes PCB + LIVE BOARD #1 vs BOARD #3 PAM4!
    # -------------------------------------------------------------------------
    if shot_idx == 0:
        u = clamp(t / 26.95, 0.0, 1.0)
        zoom = 1.01 + 0.042 * smoothstep(0.0, 1.0, u)
        dx = -8.0 * math.sin(u * math.pi)
        dy = -4.0 * smoothstep(0.2, 0.9, u)
        base = cam_transform(scenes["s1_pcb"], zoom, dx, dy)

        b3_u = smoothstep(8.45, 9.55, t)
        skew_1 = lerp(1.4, 22.4, b3_u)
        scd_1  = lerp(-36.2, -11.8, b3_u)
        eye_1  = lerp(146.0, 0.0, smoothstep(8.50, 9.70, t))
        col1 = C_CRIMSON if b3_u > 0.35 else (C_EMERALD if t >= 3.20 else C_CYAN)

        draw_bokeh(draw, gdraw, t, col1)

        # Propagating live differential pulse glow streaming along the gleaming gold 100-Ohm diff pair on fw_s1!
        p_l = pt_cam(180.0, 945.0, zoom, dx, dy)
        p_r = pt_cam(810.0, 945.0, zoom, dx, dy)
        p_l2 = pt_cam(180.0, 976.0, zoom, dx, dy)
        p_r2 = pt_cam(810.0, 976.0, zoom, dx, dy)
        pu = (t * 0.65) % 1.0
        # On Board #3 (b3_u > 0.5), lower trace pulse visibly pulls ahead of upper trace pulse!
        pu_m = (pu + 0.14 * b3_u) % 1.0
        xp1, yp1 = lerp(p_l[0], p_r[0], pu),   lerp(p_l[1], p_r[1], pu)
        xm1, ym1 = lerp(p_l2[0], p_r2[0], pu_m), lerp(p_l2[1], p_r2[1], pu_m)
        glow_circle(gdraw, xp1, yp1, 24.0, C_AMBER, 0.65 * hud_alpha)
        glow_circle(gdraw, xm1, ym1, 24.0, C_CYAN,  0.65 * hud_alpha)

        # Clean hardware callout pinned cleanly BELOW the 100-Ohm diff pair
        lbl1 = "BOARD #3: SAME 0.00 mil PAIR · 22.4 ps SKEW!" if b3_u > 0.5 else "100 Ohm DIFF PAIR · dL = 0.00 mil (CAD PASS)"
        lw1 = int(draw.textlength(lbl1, font=fonts["card_xs"])) + 28
        draw.rounded_rectangle(((W - lw1) * 0.5, 1140, (W + lw1) * 0.5, 1176), radius=8,
                               fill=(*C_PANEL, int(238 * hud_alpha)), outline=(*col1, int(232 * hud_alpha)), width=2)
        draw.text(((W - lw1) * 0.5 + 14, 1149), lbl1, font=fonts["card_xs"], fill=(*col1, int(252 * hud_alpha)))

        a0 = smoothstep(0.25, 0.85, t) * hud_alpha
        draw_layer_switcher(draw, gdraw, fonts, [("CAD 0.00m", C_EMERALD), ("BOARD #1", C_CYAN), ("BOARD #3 FAIL", C_CRIMSON)],
                            2 if t >= 8.40 else (1 if t >= 3.20 else 0), alpha=a0)
        draw_act1_serdes_panel(draw, gdraw, fonts, t, alpha=a0)
        draw_pam4_eye_hud(draw, gdraw, fonts, skew_1, scd_1, eye_1, "BOARD #3" if b3_u > 0.5 else "BOARD #1", alpha=a0)

        kf1 = [
            (0.00,  260.0, 240.0, None),
            (3.20,  235.0, 304.0, 3.20),    # Click [1] Test Board #1 (PASS!)
            (7.20,  235.0, 304.0, None),
            (8.40,  235.0, 382.0, 8.40),    # Click [2] Swap to Board #3 (FAIL!) synced to voice-00!
            (15.50, 910.0, 880.0, None),    # Hover SMPM coaxial test launches!
            (26.50, 520.0, 960.0, None),    # Point right onto 100-Ohm diff pair!
        ]
        cx1, cy1, cu1, pr1 = cursor_path(t, kf1)
        draw_engineer_cursor(draw, gdraw, cx1, cy1, cu1, pr1, col1, alpha=a0)

        draw_sim_scrubber(draw, gdraw, fonts, "SERDES 64G AUDIT", u, skew_1, scd_1, eye_1, col1, alpha=a0)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 1 (ACT 2): LIVE 3D PBR 1080 WEAVE + PHASE-VELOCITY PULSES + LOTTERY!
    # -------------------------------------------------------------------------
    if shot_idx == 1:
        u = clamp((t - 26.95) / (74.15 - 26.95), 0.0, 1.0)
        dk_map_u = smoothstep(35.20, 36.20, t) * (1.0 - 0.65 * smoothstep(58.0, 60.0, t))

        # Draggable WEAVE PHASE LOTTERY Slider (60.2..71.0 s):
        # Slides pair laterally 0 -> 0.54 mm (60.2..65.8 s, skew drops 22.4->0.4 ps!) then back to worst-case (66.5..71.5 s)!
        if t < 60.20:
            phase_u = 0.0
        elif t < 65.80:
            phase_u = smoothstep(60.20, 65.80, t)
        elif t < 67.20:
            phase_u = 1.0
        elif t < 71.80:
            phase_u = 1.0 - smoothstep(67.20, 71.80, t)
        else:
            phase_u = 0.0

        offset_y_px = phase_u * 33.0  # quarter-pitch = 33 px -> shifts both traces onto identical symmetric glass edges!
        phase_rad = phase_u * (math.pi * 0.5)
        skew_ps, scd21_db, eye_mv, delta_dk = fiber_weave_physics(angle_deg=0.0, spread_u=0.0, offset_phase_rad=phase_rad)

        base = Image.new("RGB", (W, H), C_BG)
        pbr_im, (lxp, lyp, lxm, lym) = scenes["pbr"].render(
            t=t,
            pitch_x=132.0,
            pitch_y=132.0,
            fill_ratio=0.48,
            panel_rot_deg=0.0,
            offset_y_px=offset_y_px,
            angle_deg=0.0,
            trombone_u=0.0,
            dk_heatmap_u=dk_map_u,
            pulse_active=1.0,
            skew_ps_display=skew_ps,
        )
        base.paste(pbr_im, (0, PBR_Y0))

        col2 = C_EMERALD if skew_ps <= 3.5 else (C_AMBER if skew_ps <= 10.0 else C_CRIMSON)
        draw_bokeh(draw, gdraw, t, col2)

        # Clean trace callouts parked cleanly ABOVE D+ and BELOW D- (zero overlap with moving pulse corridor!)
        y_dp_tr = PBR_Y0 + 312.0 + offset_y_px
        y_dm_tr = PBR_Y0 + 378.0 + offset_y_px
        draw.rounded_rectangle((18, PBR_Y0 + 188, 286, PBR_Y0 + 218), radius=6,
                               fill=(*C_PANEL, int(236 * hud_alpha)), outline=(*C_AMBER, int(230 * hud_alpha)), width=1)
        draw.text((28, PBR_Y0 + 195), "D+ · E-GLASS (Dk=6.2 SLOW)", font=fonts["card_xs"], fill=(*C_AMBER, int(252 * hud_alpha)))
        draw.line([(80, PBR_Y0 + 218), (80, y_dp_tr - 18)], fill=(*C_AMBER, int(190 * hud_alpha)), width=2)

        draw.rounded_rectangle((18, PBR_Y0 + 462, 286, PBR_Y0 + 492), radius=6,
                               fill=(*C_PANEL, int(236 * hud_alpha)), outline=(*C_CYAN, int(230 * hud_alpha)), width=1)
        draw.text((28, PBR_Y0 + 469), "D- · RESIN (Dk=3.1 FAST!)", font=fonts["card_xs"], fill=(*C_CYAN, int(252 * hud_alpha)))
        draw.line([(80, PBR_Y0 + 462), (80, y_dm_tr + 18)], fill=(*C_CYAN, int(190 * hud_alpha)), width=2)

        # Floating live wavefront skew caliper pinned directly between moving D+ & D- pulses!
        draw_wavefront_caliper(draw, gdraw, fonts, lxp, lyp, lxm, lym, skew_ps, alpha=hud_alpha)

        # Bottom chamber physics banner
        msg2 = "LUCKY BOARD: BOTH TRACES SEE EQUAL GLASS -> 0.4 ps PASS!" if skew_ps <= 3.5 else \
               "HALF-PITCH RESONANCE: D- OUTRUNS D+ BY 22.4 ps (72% OF 1 UI!)"
        mw2 = int(draw.textlength(msg2, font=fonts["card_xs"])) + 32
        draw.rounded_rectangle(((W - mw2) * 0.5, 1252, (W + mw2) * 0.5, 1290), radius=8,
                               fill=(*C_PANEL, int(242 * hud_alpha)), outline=(*col2, int(235 * hud_alpha)), width=2)
        draw.text(((W - mw2) * 0.5 + 16, 1262), msg2, font=fonts["card_xs"], fill=(*col2, int(252 * hud_alpha)))

        a1 = smoothstep(27.35, 28.05, t) * hud_alpha
        tab2 = 2 if t >= 60.20 else (1 if t >= 35.20 else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("1080 CLOTH", C_GOLD), ("Dk 6.2 vs 3.1", C_AMBER), ("PHASE LOTTERY", C_EMERALD)], tab2, alpha=a1)
        kx_ph, ky_ph = draw_act2_weave_panel(draw, gdraw, fonts, dk_map_u > 0.25, phase_u, skew_ps, delta_dk, alpha=a1)
        draw_pam4_eye_hud(draw, gdraw, fonts, skew_ps, scd21_db, eye_mv, "1080 WEAVE", alpha=a1)
        draw_sim_scrubber(draw, gdraw, fonts, "PHASE-VELOCITY SIM", u, skew_ps, scd21_db, eye_mv, col2, alpha=a1)

        if 60.20 <= t <= 71.80:
            cx2, cy2, cu2, pr2 = kx_ph, ky_ph, 0.0, True
        else:
            kf2 = [
                (27.35, 260.0, 260.0, None),
                (35.20, 395.0, 240.0, 35.20),   # Click [1] Dk(x,y) Contrast Map!
                (44.00, 540.0, 895.0, None),    # Hover bright E-glass vs dark resin gap!
                (54.00, 540.0, 935.0, None),    # Track racing D+ / D- pulse fronts!
                (60.20, 66.0,  382.0, 60.20),   # Grab WEAVE PHASE OFFSET slider!
                (71.80, 66.0,  382.0, None),    # Release after demonstrating weave lottery!
                (74.00, 420.0, 382.0, None),
            ]
            cx2, cy2, cu2, pr2 = cursor_path(t, kf2)
        draw_engineer_cursor(draw, gdraw, cx2, cy2, cu2, pr2, col2, alpha=a1)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 2 (ACT 3): ROOKIE TRAPS — SERPENTINE TROMBONE + COARSE 7628 GLASS!
    # -------------------------------------------------------------------------
    if shot_idx == 2:
        u = clamp((t - 74.15) / (106.30 - 74.15), 0.0, 1.0)
        tromb_u = smoothstep(81.50, 83.20, t) * (1.0 - smoothstep(92.40, 93.20, t))
        g7628_u = smoothstep(93.20, 95.00, t)

        pitch_3 = lerp(132.0, 178.0, g7628_u)  # 7628 coarse 44x31 glass -> huge wide resin windows!
        fill_3  = lerp(0.48,  0.40,  g7628_u)
        skew_ps, scd21_db, eye_mv, _ = fiber_weave_physics(angle_deg=0.0, spread_u=0.0, coarse_7628_u=g7628_u, trombone_u=tromb_u)

        base = Image.new("RGB", (W, H), C_BG)
        pbr_im, (lxp, lyp, lxm, lym) = scenes["pbr"].render(
            t=t,
            pitch_x=pitch_3,
            pitch_y=pitch_3,
            fill_ratio=fill_3,
            panel_rot_deg=0.0,
            offset_y_px=0.0,
            angle_deg=0.0,
            trombone_u=tromb_u,
            dk_heatmap_u=0.0,
            pulse_active=1.0,
            skew_ps_display=skew_ps,
        )
        base.paste(pbr_im, (0, PBR_Y0))

        draw_bokeh(draw, gdraw, t, C_CRIMSON)
        draw_wavefront_caliper(draw, gdraw, fonts, lxp, lyp, lxm, lym, skew_ps, alpha=hud_alpha)

        # Callout over serpentine trombone or coarse 7628 windows!
        if g7628_u > 0.35:
            msg3 = "7628 COARSE GLASS (44x31): HUGE RESIN GAPS -> 34.6 ps (111% UI!!)"
        elif tromb_u > 0.35:
            msg3 = "CAD TROMBONE FAILS: SAME GLASS/RESIN MISMATCH + STUB REFLECTIONS!"
        else:
            msg3 = "BASELINE 1080 WEAVE: 0.00 mil CAD LENGTH YET 22.4 ps SKEW!"
        mw3 = int(draw.textlength(msg3, font=fonts["card_xs"])) + 32
        draw.rounded_rectangle(((W - mw3) * 0.5, 1252, (W + mw3) * 0.5, 1290), radius=8,
                               fill=(72, 16, 26, int(242 * hud_alpha)), outline=(*C_CRIMSON, int(238 * hud_alpha)), width=2)
        draw.text(((W - mw3) * 0.5 + 16, 1262), msg3, font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * hud_alpha)))

        a2 = smoothstep(74.55, 75.25, t) * hud_alpha
        tab3 = 2 if g7628_u > 0.4 else (1 if tromb_u > 0.4 else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("1080 BASE", C_AMBER), ("TROMBONE FAIL", C_CRIMSON), ("7628 WORSE!", C_CRIMSON)], tab3, alpha=a2)
        draw_act3_traps_panel(draw, gdraw, fonts, tromb_u > 0.3, g7628_u > 0.3, skew_ps, alpha=a2)
        draw_act3_bar_hud(draw, gdraw, fonts, max(tromb_u, 1.0 if t >= 83.2 else 0.0), g7628_u, skew_ps, scd21_db, alpha=a2)

        kf3 = [
            (74.55,  260.0, 240.0, None),
            (81.50,  395.0, 240.0, 81.50),   # Click [1] Add Serpentine Trombone -> FAILS!
            (87.00,  540.0, 830.0, None),    # Hover 45-deg serpentine bumps!
            (93.20,  395.0, 330.0, 93.20),   # Click [2] Switch to 7628 Coarse Glass -> WORSE!
            (99.00,  540.0, 955.0, None),    # Point at giant dark resin window!
            (106.10, 540.0, 955.0, None),
        ]
        cx3, cy3, cu3, pr3 = cursor_path(t, kf3)
        draw_engineer_cursor(draw, gdraw, cx3, cy3, cu3, pr3, C_CRIMSON, alpha=a2)

        draw_sim_scrubber(draw, gdraw, fonts, "TRAP BENCH AUDIT", u, skew_ps, scd21_db, eye_mv, C_CRIMSON, alpha=a2)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 3 (ACT 4): 3-STEP FIBER WEAVE ELIMINATION STUDIO + REAL MICROSCOPE!
    # -------------------------------------------------------------------------
    if shot_idx == 3:
        u = clamp((t - 106.30) / (158.35 - 106.30), 0.0, 1.0)

        # 4 INTERACTIVE STEPS LOCKED TO voice-00:
        #   Step 1 (111.50..120.50 s): Drag 10° ZIG-ZAG ANGLE slider 0° -> 10° -> 22.4 -> 2.1 ps, PAM4 EYES SNAP OPEN!
        #   Step 2 (128.50..130.50 s): Click [2. 1067 SPREAD GLASS] -> 3D yarn bundles flatten (fill 0.48->0.86) -> 0.6 ps!
        #   Step 3 (141.50..143.50 s): Click [3. 10° FAB PANEL ROTATION] -> entire glass cloth rotates 10° under straight traces!
        #   Step 4 (148.00..158.35 s): Click [4. COMPARE REAL MICROSCOPE] -> chrome optical caliper on fw_s4_1080 vs fw_s4_1067!
        if t < 111.50:
            angle_deg = 0.0
        elif t < 120.50:
            angle_deg = 10.0 * smoothstep(111.50, 120.50, t)
        elif t < 141.50:
            angle_deg = 10.0
        elif t < 143.00:
            # Straighten traces while rotating underlying fab panel 10° to demonstrate Step 3 trade-off!
            angle_deg = 10.0 * (1.0 - smoothstep(141.50, 143.00, t))
        elif t < 148.00:
            angle_deg = 0.0
        else:
            # Step 4 Real Microscope Comparison shows final combined 10° Zig-Zag + 1067 Spread Glass!
            angle_deg = 10.0

        spread_u = smoothstep(128.50, 130.50, t)
        panel_u  = smoothstep(141.50, 143.50, t) * (1.0 - smoothstep(147.80, 148.20, t))
        panel_rot_deg = 10.0 * panel_u

        cal_mode_u = smoothstep(148.05, 149.00, t)
        cal_drag_u = smoothstep(149.60, 154.00, t)
        cal_x = 120.0 + cal_drag_u * (W - 240.0)

        # In Step 4 real microscope comparison, display final combined 1067 + 10° metrics (0.6 ps!)
        skew_ps, scd21_db, eye_mv, _ = fiber_weave_physics(
            angle_deg=(10.0 if cal_mode_u > 0.5 else angle_deg),
            spread_u=spread_u,
            panel_rot_deg=(0.0 if cal_mode_u > 0.5 else panel_rot_deg),
        )

        base_pbr = None
        lxp = lyp = lxm = lym = 540.0
        if cal_mode_u < 0.995:
            base_pbr = Image.new("RGB", (W, H), C_BG)
            pbr_im, (lxp, lyp, lxm, lym) = scenes["pbr"].render(
                t=t,
                pitch_x=lerp(132.0, 112.0, spread_u),
                pitch_y=lerp(132.0, 112.0, spread_u),
                fill_ratio=lerp(0.48, 0.86, spread_u),
                panel_rot_deg=panel_rot_deg,
                offset_y_px=0.0,
                angle_deg=angle_deg,
                trombone_u=0.0,
                dk_heatmap_u=0.0,
                pulse_active=1.0,
                skew_ps_display=skew_ps,
            )
            base_pbr.paste(pbr_im, (0, PBR_Y0))

        base_cal = None
        if cal_mode_u > 0.005:
            im_bad  = scenes["s4_1080"]
            im_good = scenes["s4_1067"]
            if cal_drag_u <= 0.001:
                base_cal = im_bad.copy()
            elif cal_drag_u >= 0.999:
                base_cal = im_good.copy()
            else:
                ab = np.asarray(im_bad, dtype=np.float32)
                ag = np.asarray(im_good, dtype=np.float32)
                xx_c = np.arange(W, dtype=np.float32)[None, :, None]
                mc = np.clip((cal_x - xx_c) / 3.0 + 0.5, 0.0, 1.0)
                base_cal = Image.fromarray(np.clip(ag * mc + ab * (1.0 - mc), 0, 255).astype(np.uint8))

        if base_cal is None:
            base = base_pbr
        elif base_pbr is None:
            base = base_cal
        else:
            base = Image.fromarray(np.clip(
                np.asarray(base_pbr, dtype=np.float32) * (1.0 - cal_mode_u) +
                np.asarray(base_cal, dtype=np.float32) * cal_mode_u, 0, 255).astype(np.uint8))

        is_pass_4 = (skew_ps <= 3.5)
        col4 = C_EMERALD if is_pass_4 else (C_AMBER if skew_ps <= 10.0 else C_CRIMSON)
        draw_bokeh(draw, gdraw, t, col4)

        if cal_mode_u < 0.5:
            a_p = (1.0 - cal_mode_u * 2.0) * hud_alpha
            draw_wavefront_caliper(draw, gdraw, fonts, lxp, lyp, lxm, lym, skew_ps, alpha=a_p)

            if panel_u > 0.45:
                msg4 = "STEP 3: 10° FAB PANEL ROTATION -> 0% CAD EDITS (+15% PANEL COST)"
            elif spread_u > 0.45:
                msg4 = "STEP 2: 1067 SPREAD GLASS (86% FILL) + 10° ZIG-ZAG -> 0.6 ps PASS!"
            elif angle_deg >= 7.5:
                msg4 = f"STEP 1: {angle_deg:4.1f}° ZIG-ZAG -> BOTH LEGS CROSS GLASS EQUALLY ({skew_ps:4.1f} ps!)"
            elif angle_deg >= 0.5:
                msg4 = f"DRAGGING ZIG-ZAG: {angle_deg:4.1f}° -> SKEW COLLAPSING ({skew_ps:4.1f} ps!)"
            else:
                msg4 = f"BASELINE 0° ON 1080 GLASS: {skew_ps:4.1f} ps SKEW -> DRAG ANGLE TO 10°"
            mw4 = int(draw.textlength(msg4, font=fonts["card_xs"])) + 32
            draw.rounded_rectangle(((W - mw4) * 0.5, 1252, (W + mw4) * 0.5, 1290), radius=8,
                                   fill=(*C_PANEL, int(242 * a_p)), outline=(*col4, int(235 * a_p)), width=2)
            draw.text(((W - mw4) * 0.5 + 16, 1262), msg4, font=fonts["card_xs"], fill=(*col4, int(252 * a_p)))
        else:
            # CLEAN CALIBRATED OPTICAL CALIPER ON REAL MICROSCOPE PLATES (1080 0° vs 1067 10° ZIG-ZAG)!
            a_c = smoothstep(0.5, 1.0, cal_mode_u) * hud_alpha
            if cal_drag_u < 0.995:
                draw.line([(cal_x, 496), (cal_x, 1385)], fill=(*C_WHITE, int(244 * a_c)), width=3)
                draw.ellipse((cal_x - 22, 940, cal_x + 22, 984), fill=(16, 26, 40, int(245 * a_c)), outline=(*C_EMERALD, int(248 * a_c)), width=3)
                draw.line([(cal_x - 8, 954), (cal_x - 8, 970)], fill=(*C_WHITE, int(245 * a_c)), width=2)
                draw.line([(cal_x + 8, 954), (cal_x + 8, 970)], fill=(*C_WHITE, int(245 * a_c)), width=2)
                if cal_x > 280:
                    draw.rounded_rectangle((cal_x - 270, 502, cal_x - 14, 534), radius=7,
                                           fill=(10, 48, 34, int(242 * a_c)), outline=(*C_EMERALD, int(238 * a_c)), width=1)
                    draw.text((cal_x - 256, 509), "1067 SPREAD + 10° · 0.6 ps", font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_c)))
                if cal_x < W - 260:
                    draw.rounded_rectangle((cal_x + 14, 502, cal_x + 250, 534), radius=7,
                                           fill=(68, 16, 26, int(242 * a_c)), outline=(*C_CRIMSON, int(238 * a_c)), width=1)
                    draw.text((cal_x + 28, 509), "1080 STD 0° · 22.4 ps", font=fonts["card_xs"], fill=(*C_CRIMSON, int(252 * a_c)))

            a_rev = smoothstep(152.5, 154.0, t) * a_c
            if a_rev > 0.02:
                draw.rounded_rectangle((66, 1140, 1014, 1180), radius=9,
                                       fill=(10, 48, 34, int(242 * a_rev)), outline=(*C_EMERALD, int(238 * a_rev)), width=2)
                rev_txt = "1067 SPREAD GLASS (ZERO RESIN GAPS) + 10° ZIG-ZAG -> 0.6 ps · OPEN 64G PAM4!"
                rw = draw.textlength(rev_txt, font=fonts["card_xs"])
                draw.text(((W - rw) * 0.5, 1151), rev_txt, font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * a_rev)))

        a3 = smoothstep(106.70, 107.40, t) * hud_alpha
        tab4 = 2 if cal_mode_u > 0.5 else (1 if (angle_deg > 1.0 or spread_u > 0.5) else 0)
        draw_layer_switcher(draw, gdraw, fonts, [("0° BASE", C_CRIMSON), ("FIX STUDIO", C_CYAN), ("MICROSCOPE", C_EMERALD)], tab4, alpha=a3)
        kx_a, ky_a = draw_act4_studio_panel(draw, gdraw, fonts, angle_deg, spread_u, panel_u, cal_mode_u > 0.5, alpha=a3)
        hud_t4 = "1067 + 10°" if (spread_u > 0.5 and (angle_deg >= 8.0 or cal_mode_u > 0.5)) else \
                 ("10° PANEL" if panel_u > 0.5 else (f"{angle_deg:3.0f}° ZIG-ZAG" if angle_deg >= 2.0 else "1080 0°"))
        draw_pam4_eye_hud(draw, gdraw, fonts, skew_ps, scd21_db, eye_mv, hud_t4, alpha=a3)

        if 111.50 <= t <= 120.50:
            cx4, cy4, cu4, pr4 = kx_a, ky_a, 0.0, True
        elif 149.60 <= t <= 154.00:
            cx4, cy4, cu4, pr4 = cal_x, 962.0, 0.0, True
        else:
            kf4 = [
                (106.70, 260.0, 250.0, None),
                (111.50, 66.0,  244.0, 111.50),  # Grab 10° Zig-Zag Angle slider!
                (120.50, 424.0, 244.0, None),    # Release at 10.0°!
                (126.50, 424.0, 244.0, None),
                (128.50, 395.0, 307.0, 128.50),  # Click 2: 1067 / 3313 Spread Glass!
                (136.00, 540.0, 880.0, None),    # Hover flattened spread glass yarns!
                (141.50, 395.0, 371.0, 141.50),  # Click 3: 10° Fab Panel Rotation!
                (146.50, 395.0, 371.0, None),
                (148.00, 245.0, 434.0, 148.00),  # Click 4: Compare Real Microscope!
                (149.60, 120.0, 962.0, None),    # Grab optical caliper handle!
                (154.00, 960.0, 962.0, None),    # Reveal full 1067 + 10° microscope plate!
                (158.00, 540.0, 920.0, None),    # Point at crisp 10° chevron gold pair!
            ]
            cx4, cy4, cu4, pr4 = cursor_path(t, kf4)
        draw_engineer_cursor(draw, gdraw, cx4, cy4, cu4, pr4, col4, alpha=a3)

        draw_sim_scrubber(draw, gdraw, fonts, f"STUDIO · {hud_t4}", u, skew_ps, scd21_db, eye_mv, col4, alpha=a3)
        return composite_glow_and_ov(base, ov, glow_q, vig)

    # -------------------------------------------------------------------------
    # SHOT 4 (ACT 5): HERO 112G AI SWITCH PCB + IPC-4412C RULE CARD + OUTRO!
    # -------------------------------------------------------------------------
    u = clamp((t - 158.35) / (DURATION - 158.35), 0.0, 1.0)
    zoom = 1.01 + 0.045 * smoothstep(0.0, 1.0, u)
    dx, dy = -10.0 * u, -10.0 * u
    base = cam_transform(scenes["s5_hero"], zoom, dx, dy)
    draw_bokeh(draw, gdraw, t, C_GOLD)

    if t < T_OUTRO_0 + 0.4:
        hp = (t * 0.44) % 1.0
        glow_circle(gdraw, 280 + hp * 520, 1260 + hp * 240, 52, C_CYAN, 0.28)
        glow_circle(gdraw, 220 + hp * 480, 1340 + hp * 220, 38, C_GOLD, 0.22)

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
    if t < 26.95:
        return C_CRIMSON if t >= 8.40 else (C_EMERALD if t >= 3.20 else C_CYAN)
    if t < 74.15:
        return C_EMERALD if (63.5 <= t <= 69.0) else C_CRIMSON
    if t < 106.30:
        return C_CRIMSON
    if t < 158.35:
        return C_EMERALD if t >= 117.0 else C_CRIMSON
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
# PREVIEW QA (16 INTERACTIVE KEYFRAMES) & PRODUCTION MULTIPROCESSING RENDERER
# -----------------------------------------------------------------------------
def run_preview():
    out_dir = Path("/tmp/fw_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    preview_spec = [
        (1.50,   "01_a1_cad_pass"),
        (5.50,   "02_a1_board1_open"),
        (12.50,  "03_a1_board3_shut"),
        (26.95,  "04_trans_0to1_dolly"),
        (39.00,  "05_a2_dk_contrast"),
        (53.00,  "06_a2_22ps_skew"),
        (66.20,  "07_a2_lottery_lucky"),
        (86.00,  "08_a3_trombone_fail"),
        (99.00,  "09_a3_7628_34ps"),
        (116.50, "10_a4_zigzag_drag"),
        (124.00, "11_a4_10deg_open"),
        (134.00, "12_a4_1067_spread"),
        (145.00, "13_a4_panel_rot10"),
        (151.80, "14_a4_caliper_mid"),
        (156.00, "15_a4_caliper_done"),
        (169.00, "16_a5_rule_card"),
    ]
    thumbs = []
    t0 = time.time()
    for t_sec, tag in preview_spec:
        fi = int(round(t_sec * FPS))
        im = render_frame(fi, scenes, fonts, vig)
        im.save(out_dir / f"{tag}.jpg", quality=92)
        thumbs.append(im.resize((360, 640), Image.Resampling.LANCZOS))
    print(f"Rendered {len(preview_spec)} Reel #17 keyframes in {time.time() - t0:.2f}s ({len(preview_spec)/(time.time()-t0):.2f} fps single-core!)")

    for si, subset in enumerate((thumbs[:8], thumbs[8:])):
        sheet = Image.new("RGB", (360 * 4, 640 * 2))
        for i, th in enumerate(subset):
            sheet.paste(th, ((i % 4) * 360, (i // 4) * 640))
        sp = out_dir / f"sheet_fw_part{si+1}.jpg"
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

    print(f"[2/3] Loading Microscope Plates & PBRFiberWeaveStage; streaming {N_FRAMES} frames (2 workers)...")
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
    ap.add_argument("--preview", action="store_true", help="Render 16 interactive Reel #17 keyframes + 2 contact sheets")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
