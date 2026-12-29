#!/usr/bin/env python3
"""
SMTInsider Reel #12 — MLCC DC Bias Derating (X5R / X7R · 0402 vs 0805 · C0G/NP0)
=================================================================================
True Ferroelectric Physics + Authentic Masked PCBs + REAL SMOOTH 0.80 s OPTICAL TRANSITIONS:
  1. ZERO hard cuts: True dual-scene 0.80 s optical camera-dolly, focus-zoom, lateral-glide,
     and directional motion-blur cross-dissolve transitions between ALL 5 Acts!
  2. Real BaTiO3 Ferroelectric Physics & TDK/Murata-Calibrated C(V) Saturation Engine:
       - 0402 10 uF 6.3V X5R (d = 1.00 um): E = 5.00 kV/mm @ 5V -> 2.2 uF (-78% collapse!)
       - 0402 10 uF  16V X5R (d = 1.12 um): E = 4.46 kV/mm @ 5V -> 2.5 uF (-75% — voltage rating myth!)
       - 0805 10 uF  16V X7R (d = 3.40 um): E = 1.47 kV/mm @ 5V -> 7.4 uF (-26% — 8x ceramic volume!)
       - Class I C0G / NP0 (paraelectric): 0.0% DC bias loss across full rated voltage!
  3. Live 30 fps Animated BaTiO3 Perovskite Dipole Lattice inside Real Metallographic Ni-Plate Cross-Section:
       - 84 animated ferroelectric dipole vectors nested between alternating +V / GND Ni plates
       - Smooth live voltage sweep 0.0 V -> 5.0 V visibly torques & locks dipoles rigid as E hits 5.0 kV/mm!
  4. Live Causally-Synced Buck Converter Oscilloscope (2.2 MHz Ripple + Load-Step Transient Droop):
       - Ripple explodes 4.5x (4.5 mV -> 20.7 mV + 112 mV ringing droop) as C_eff collapses under DC bias
       - Act 4 Interactive DFM Workbench + Emerald Laser Swap (0402 -> 0805 X7R @ 0.00 px drift) restores
         7.4 uF, 6.1 mV ripple, and 62 deg Phase Margin live on screen!

Broadcast Master: 1080x1920 @ 30fps, 130.00 s (3,900 frames), H.264 High CRF 16, voice-00 (-14.0 LUFS, TP <= -1.2 dBFS).
"""
import argparse
import json
import math
import multiprocessing as mp
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/home/user/pdf")
REEL_DIR = ROOT / "demos/reel_mlcc_dcbias"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_MLCC_DC_Bias_Derating_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
GW, GH = W // 4, H // 4
FPS = 30
DURATION = 130.00
N_FRAMES = int(round(DURATION * FPS))
SR = 48000

# Cinema-Interactive v5.6 PRO VFX Palette
C_WHITE = (246, 249, 255)
C_TEXT = (224, 232, 244)
C_MUTED = (144, 158, 178)
C_GOLD = (248, 200, 96)
C_AMBER = (255, 168, 58)
C_HEAT = (255, 108, 42)
C_CRIMSON = (255, 76, 82)
C_EMERALD = (64, 242, 166)
C_CYAN = (84, 226, 255)
C_COOL = (96, 196, 255)
C_VIOLET = (176, 128, 255)
C_PANEL_BG = (8, 13, 21)

# Exact 5-Act Timeline synced to verified voice-00 clips (123.41 s speech -> 130.00 s master)
SHOTS = [
    (0.00,   16.65),  # Shot 0: Oblique Masked PCB 0402 -> Live 0->5V DC Bias Sweep -> C_eff 10->2.2 uF + Ripple Explosion
    (16.65,  52.75),  # Shot 1: Metallographic BaTiO3 Ni-Plate Cross-Section -> Live 30fps Dipole Locking + E-Field 5 kV/mm
    (52.75,  76.75),  # Shot 2: 3-Part Side-by-Side Masked PCB (0402 6.3V vs 0402 16V Myth vs 0805 16V) + 3-Curve C(V) HUD
    (76.75, 111.90),  # Shot 3: Interactive DFM Workbench (Laser Swap 0402->0805 X7R + C0G Option + Live Buck Transient Re-Sim!)
    (111.90, 130.00), # Shot 4: Real Masked Production Buck Power Rail Hero + Glass-Sheen Rule Card + Golden Anamorphic Outro
]
TRANS_HALF = 0.42  # 0.84 s smooth dual-scene optical transitions across EVERY act boundary!

T_LASER_0, T_LASER_1 = 82.80, 90.40
T_OUTRO_0 = 124.40

# Deterministic particle & dipole phase tables
_RNG = np.random.default_rng(120805)
AMBIENT_DUST = [
    (
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(-0.008, 0.008)),
        float(_RNG.uniform(-0.015, -0.004)),
        float(_RNG.uniform(2.0, 5.2)),
        float(_RNG.uniform(0.0, 6.28)),
        i % 3,
    )
    for i in range(26)
]

LASER_SPARKS = [
    (
        float(_RNG.uniform(0.38, 0.62)),
        float(_RNG.uniform(0.0, 1.0)),
        float(_RNG.uniform(45.0, 180.0)),
        float(_RNG.uniform(-55.0, 55.0)),
        float(_RNG.uniform(2.0, 5.0)),
    )
    for _ in range(34)
]

# 14 cols x 6 rows = 84 BaTiO3 crystal domains inside interdigitated Ni electrode stack
DIPOLE_GRID = [
    (
        c, r,
        float(_RNG.uniform(-1.0, 1.0) * 1.15),  # natural zero-bias orientation (rad)
        float(_RNG.uniform(0.0, 6.28)),         # AC phase offset
        float(_RNG.uniform(0.82, 1.18)),        # domain mobility factor
    )
    for r in range(6)
    for c in range(14)
]


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def smoothstep(a, b, x):
    if b <= a:
        return 1.0 if x >= b else 0.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def ease_in_out_cubic(t):
    t = clamp(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t):
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


# ---------------------------------------------------------------------------
# REAL CLASS II BaTiO3 FERROELECTRIC C(V) & BUCK RIPPLE PHYSICS ENGINE
# ---------------------------------------------------------------------------
def mlcc_capacitance_uf(v_dc: float, kind: str) -> float:
    """
    Murata/TDK-calibrated Landau-Devonshire DC bias saturation curve C_eff(V) for 10.0 uF MLCCs:
      - '0402_6v3': d = 1.00 um -> @ 5.0 V: 2.2 uF (-78.0%)
      - '0402_16v': d = 1.12 um -> @ 5.0 V: 2.5 uF (-75.0% — same tiny 0.18 mm^3 case!)
      - '0805_16v': d = 3.40 um -> @ 5.0 V: 7.4 uF (-26.0% — 8x ceramic volume!)
      - 'c0g':      Class I paraelectric -> 10.0 uF (0.0% loss!)
    """
    v = max(0.0, float(v_dc))
    if kind == "c0g":
        return 10.0
    if kind == "0402_6v3":
        # Exact fit: C(0)=10.0, C(5.0)=2.20 uF (-78.0%)
        return 10.0 * (0.110 + 0.890 / (1.0 + (v / 1.99) ** 2.15))
    if kind == "0402_16v":
        # Exact fit: C(0)=10.0, C(5.0)=2.50 uF (-75.0%)
        return 10.0 * (0.120 + 0.880 / (1.0 + (v / 2.17) ** 2.12))
    # '0805_16v' X7R (3.4x thicker BaTiO3 layers -> E drops 5.0 -> 1.47 kV/mm!)
    # Exact fit: C(0)=10.0, C(5.0)=7.40 uF (-26.0%)
    return 10.0 * (0.180 + 0.820 / (1.0 + (v / 7.58) ** 1.85))


def mlcc_efield_kv_mm(v_dc: float, kind: str) -> float:
    d_um = {"0402_6v3": 1.00, "0402_16v": 1.12, "0805_16v": 3.40, "c0g": 12.0}.get(kind, 1.00)
    return max(0.0, v_dc) / d_um


def buck_ripple_mv(c_uf: float, kind: str = "0402_6v3") -> float:
    """2.2 MHz synchronous buck converter (dI_L = 0.8 A): dV_pp = dI_L / (8 * f_sw * C_eff) + dI_L * ESR."""
    esr = 0.0018 if kind == "0805_16v" else 0.0022
    c_f = max(0.5, c_uf) * 1e-6
    dv = (0.8 / (8.0 * 2.2e6 * c_f)) + (0.8 * esr)
    return dv * 1000.0


def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 28),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "card_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "card_s":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "card_xs": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 14),
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 24),
        "hud_sm":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 15),
        "badge":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 15),
        "sub":     ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 33),
        "rule_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "rule_h":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "rule_b":  ImageFont.truetype("/tmp/ttf/Inter-Medium.ttf", 23),
        "rule_m":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "outro_b": ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 56),
        "outro_s": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 21),
    }


def fit_frame(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    scale = max(W / iw, H / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    x0 = (nw - W) // 2
    y0 = (nh - H) // 2
    return np.array(im.crop((x0, y0, x0 + W, y0 + H)), dtype=np.uint8)


def make_vignette_mask() -> np.ndarray:
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    top_fade = np.clip((y - 0.03) / 0.16, 0.0, 1.0)
    bot_fade = np.clip((0.97 - y) / 0.18, 0.0, 1.0)
    rad = 1.0 - 0.10 * (x * x)
    return ((0.66 + 0.34 * (top_fade * bot_fade)) * rad)[:, :, None].astype(np.float32)


def kb_crop(arr: np.ndarray, z: float, px: float = 0.0, py: float = 0.0):
    z = max(1.0, z)
    cw = W / z
    ch = H / z
    cx = W * 0.5 + px * W
    cy = H * 0.5 + py * H
    x0 = clamp(cx - cw * 0.5, 0.0, W - cw)
    y0 = clamp(cy - ch * 0.5, 0.0, H - ch)
    im = Image.fromarray(arr).resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))

    def mfn(nx, ny):
        return ((nx * W - x0) / cw * W, (ny * H - y0) / ch * H)

    return np.array(im, dtype=np.uint8), mfn


def zoom_pan_frame(arr: np.ndarray, scale: float, dx: float = 0.0, dy: float = 0.0, blur_r: float = 0.0) -> np.ndarray:
    """Smooth optical camera transform used during real 0.84s dual-scene transitions!"""
    im = Image.fromarray(arr)
    if blur_r > 0.35:
        im = im.filter(ImageFilter.GaussianBlur(radius=blur_r))
    if abs(scale - 1.0) < 0.002 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return np.array(im, dtype=np.uint8)
    # Affine transform mapping output (x, y) -> source (sx, sy) centered at (W/2, H/2)
    inv_s = 1.0 / max(0.35, scale)
    cx, cy = W * 0.5, H * 0.5
    a = inv_s
    c = cx - cx * inv_s - dx * inv_s
    e = inv_s
    f = cy - cy * inv_s - dy * inv_s
    im = im.transform((W, H), Image.AFFINE, (a, 0.0, c, 0.0, e, f), resample=Image.BILINEAR)
    return np.array(im, dtype=np.uint8)


def apply_chromatic_aberration(arr: np.ndarray, shift_px: int) -> np.ndarray:
    if shift_px <= 0:
        return arr
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]
    return out


# ---------------------------------------------------------------------------
# CINEMA SOUND DESIGN + 2-PASS EBU R128 -14.0 LUFS MASTERING (voice-00)
# ---------------------------------------------------------------------------
def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        n = w.getnframes()
        ch = w.getnchannels()
        raw = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768.0
        if ch == 2:
            raw = raw.reshape(-1, 2).mean(axis=1)
    if sr != SR:
        new_n = int(round(len(raw) * SR / sr))
        raw = np.interp(np.linspace(0, 1, new_n), np.linspace(0, 1, len(raw)), raw)
    return raw


def add_stereo(mix, t0, sig, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    if i0 >= len(mix) or len(sig) == 0:
        return
    i1 = min(len(mix), i0 + len(sig))
    seg = sig[: i1 - i0] * gain
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    mix[i0:i1, 0] += seg * gl
    mix[i0:i1, 1] += seg * gr


def bandpass_noise(dur: float, f_lo: float, f_hi: float, seed: int = 1) -> np.ndarray:
    n = int(round(dur * SR))
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(spec * ((freqs >= f_lo) & (freqs <= f_hi)).astype(np.float64), n=n)


def synth_field_hum(dur=3.6, f0=110.0, f1=340.0, gain=1.0, seed=11):
    """Electric-field charge sweep & ceramic piezo resonance shimmer as V_DC ramps 0 -> 5V."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    f = f0 * ((f1 / f0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    hum = 0.45 * np.sin(ph) + 0.28 * np.sin(2.0 * ph) + 0.16 * np.sin(3.0 * ph)
    air = bandpass_noise(dur, 1800.0, 6200.0, seed=seed)
    air /= max(1e-6, np.max(np.abs(air)))
    return (hum + 0.18 * air) * env * gain


def synth_smooth_whoosh(dur=0.84, f_lo=180.0, f_hi=2400.0, gain=1.0, seed=5):
    """Silky low-mid optical dolly-zoom transition breath matching 0.84 s smooth dissolves."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 1.8
    nz = bandpass_noise(dur, f_lo, f_hi, seed=seed)
    nz /= max(1e-6, np.max(np.abs(nz)))
    tone = 0.30 * np.sin(2 * np.pi * np.cumsum(np.linspace(110.0, 310.0, n)) / SR)
    return (0.72 * nz + tone) * env * gain


def synth_ui_click(dur=0.09, f0=1440.0, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.exp(-t * 50.0) * np.clip(t / 0.002, 0.0, 1.0)
    return (0.65 * np.sin(2 * np.pi * f0 * t) + 0.35 * np.sin(2 * np.pi * (f0 * 1.48) * t)) * env * gain


def synth_laser_wipe(dur=3.8, gain=1.0, seed=47):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    f = 220.0 * ((880.0 / 220.0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    shim = 0.42 * np.sin(ph) + 0.28 * np.sin(1.5 * ph) + 0.18 * np.sin(2.0 * ph)
    air = bandpass_noise(dur, 2000.0, 7200.0, seed=seed)
    air /= max(1e-6, np.max(np.abs(air)))
    return (shim + 0.24 * air) * env * gain


def synth_chime(freqs=(523.25, 659.25, 783.99, 1046.5), dur=1.55, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        env = np.exp(-t * (2.4 + k * 0.52)) * np.clip(t / 0.012, 0.0, 1.0)
        sig += (0.8 * np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * env
    return sig * (gain / max(1, len(freqs)))


def synth_ambient_bed(dur=DURATION):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    bed = (
        0.44 * np.sin(2 * np.pi * 55.0 * t)
        + 0.24 * np.sin(2 * np.pi * 110.0 * t + 0.35 * np.sin(2 * np.pi * 0.11 * t))
        + 0.16 * np.sin(2 * np.pi * 165.0 * t + 0.20 * np.sin(2 * np.pi * 0.06 * t))
        + 0.10 * np.sin(2 * np.pi * 220.0 * t)
        + 0.06 * np.sin(2 * np.pi * 329.63 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t))
    )
    return bed * np.clip(t / 1.5, 0.0, 1.0) * np.clip((dur - t) / 2.6, 0.0, 1.0)


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo_bus = np.zeros((n_tot, 2), dtype=np.float64)
    sfx_bus = np.zeros((n_tot, 2), dtype=np.float64)

    for t0, path in [
        (0.00,   AUDIO_DIR / "vo_01_hook.wav"),
        (16.65,  AUDIO_DIR / "vo_02_physics.wav"),
        (52.75,  AUDIO_DIR / "vo_03_trap.wav"),
        (76.75,  AUDIO_DIR / "vo_04_fix.wav"),
        (111.90, AUDIO_DIR / "vo_05_rule.wav"),
    ]:
        add_stereo(vo_bus, t0, read_wav_mono(path), gain=0.95, pan=0.0)

    vo_mono = np.abs(vo_bus[:, 0])
    win = int(0.12 * SR)
    vo_env = np.convolve(vo_mono, np.ones(win) / win, mode="same")
    duck = 1.0 - 0.54 * np.clip(vo_env / 0.06, 0.0, 1.0)

    bed = synth_ambient_bed(DURATION) * duck
    sfx_bus[:, 0] += bed * 0.023
    sfx_bus[:, 1] += bed * 0.023

    # Silky 0.84 s optical transition whooshes centered precisely on each smooth act cross-dissolve!
    for idx, ts in enumerate([16.65, 52.75, 76.75, 111.90]):
        add_stereo(sfx_bus, ts - 0.42, synth_smooth_whoosh(0.84, 180.0, 2400.0, 0.092, seed=20 + idx), pan=(-0.10 if idx % 2 else 0.10))

    # Act 1: Smooth DC bias ramp 0 -> 5V electric charge hum
    add_stereo(sfx_bus, 2.20, synth_field_hum(4.2, 110.0, 320.0, 0.075, seed=11), pan=0.0)

    # Act 2: Mode switcher clicks + Dipole saturation electric-field ramp
    add_stereo(sfx_bus, 25.50, synth_ui_click(0.09, 1340.0, 0.070), pan=-0.15)
    add_stereo(sfx_bus, 33.00, synth_field_hum(4.5, 125.0, 420.0, 0.078, seed=22), pan=0.0)
    add_stereo(sfx_bus, 41.50, synth_ui_click(0.09, 1520.0, 0.070), pan=-0.12)

    # Act 3: 3-Part DC Bias Sweep
    add_stereo(sfx_bus, 57.50, synth_field_hum(3.8, 120.0, 360.0, 0.070, seed=33), pan=0.05)

    # Act 4: Emerald CAD Laser Package Upgrade (0402 -> 0805) + Interactive Workbench Toggles + Clean Chime!
    add_stereo(sfx_bus, T_LASER_0, synth_laser_wipe(3.8, 0.115, seed=41), pan=-0.10)
    add_stereo(sfx_bus, T_LASER_0 + 3.8, synth_laser_wipe(3.8, 0.110, seed=42), pan=0.10)
    add_stereo(sfx_bus, T_LASER_1, synth_chime((523.25, 659.25, 783.99, 1174.66), 1.55, 0.145), pan=0.0)
    for tc in [91.50, 94.80, 97.60, 105.00]:
        add_stereo(sfx_bus, tc, synth_ui_click(0.09, 1480.0, 0.068), pan=-0.14)
    add_stereo(sfx_bus, 100.50, synth_chime((587.33, 739.99, 880.0, 1174.66), 1.45, 0.135), pan=0.0)

    # Act 5: Rule bullets + Golden Sonar Outro
    for bt in [113.20, 115.20, 117.20, 119.20]:
        add_stereo(sfx_bus, bt, synth_ui_click(0.09, 1340.0, 0.060), pan=0.0)
    add_stereo(sfx_bus, T_OUTRO_0, synth_chime((440.0, 523.25, 659.25, 783.99, 1046.5), 2.30, 0.150), pan=0.0)

    mix = vo_bus + sfx_bus
    peak = np.max(np.abs(mix))
    if peak > 0.90:
        mix *= 0.90 / peak

    raw_wav = BUILD_DIR / "audio_raw.wav"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    master_wav = BUILD_DIR / "audio_master_14lufs.wav"
    p1 = subprocess.run(
        [
            FFMPEG, "-y", "-i", str(raw_wav),
            "-af", "alimiter=limit=0.82:level=disabled,loudnorm=I=-14.0:TP=-1.5:LRA=7:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    st = json.loads(m.group(0))
    ln2 = (
        f"alimiter=limit=0.82:level=disabled,"
        f"loudnorm=I=-14.0:TP=-1.5:LRA=7:linear=true:"
        f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
        f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']},"
        f"alimiter=limit=0.79:attack=0.5:release=50:level=disabled"
    )
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", ln2, "-ar", str(SR), "-ac", "2", str(master_wav)],
        check=True,
    )
    return master_wav


# ---------------------------------------------------------------------------
# PRO VFX OPTICAL BLOOM + INTERACTIVE WORKBENCH UI + FERROELECTRIC VISUALIZERS
# ---------------------------------------------------------------------------
def glow_circle(gdraw: ImageDraw.ImageDraw, x: float, y: float, r: float, color, intensity: float):
    if intensity <= 0.01 or r <= 0.5:
        return
    gx, gy, gr = x * 0.25, y * 0.25, max(1.0, r * 0.25)
    c = tuple(int(clamp(v * intensity, 0, 255)) for v in color)
    gdraw.ellipse((gx - gr, gy - gr, gx + gr, gy + gr), fill=c)


def glow_line(gdraw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, w: float, color, intensity: float):
    if intensity <= 0.01:
        return
    c = tuple(int(clamp(v * intensity, 0, 255)) for v in color)
    gdraw.line([(x0 * 0.25, y0 * 0.25), (x1 * 0.25, y1 * 0.25)], fill=c, width=max(1, int(round(w * 0.25))))


def glow_anamorphic_flare(gdraw: ImageDraw.ImageDraw, cx: float, cy: float, half_w: float, color, intensity: float):
    if intensity <= 0.01:
        return
    glow_line(gdraw, cx - half_w, cy, cx + half_w, cy, 10, color, intensity * 0.58)
    glow_line(gdraw, cx - half_w * 0.45, cy, cx + half_w * 0.45, cy, 18, color, intensity * 0.78)
    glow_circle(gdraw, cx, cy, 28, C_WHITE, intensity * 0.50)


def draw_layer_switcher(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                        modes: list[tuple[str, tuple]], active_mode: str, alpha: float):
    if alpha <= 0.01:
        return
    x, y = 46, 128
    for name, col in modes:
        is_on = (name == active_mode)
        tb = draw.textbbox((0, 0), name, font=fonts["card_xs"])
        pw = (tb[2] - tb[0]) + 22
        bg = (16, 28, 42) if is_on else (10, 14, 22)
        bd = col if is_on else (46, 58, 76)
        tc = col if is_on else C_MUTED
        draw.rounded_rectangle((x, y, x + pw, y + 30), radius=7,
                               fill=(*bg, int(238 * alpha)), outline=(*bd, int((235 if is_on else 135) * alpha)), width=(2 if is_on else 1))
        draw.text((x + 11, y + 7), name, font=fonts["card_xs"], fill=(*tc, int(250 * alpha)))
        if is_on:
            glow_line(gdraw, x + 6, y + 15, x + pw - 6, y + 15, 16, col, 0.34 * alpha)
        x += pw + 8


def draw_dc_bias_scrubber(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                          v_dc: float, c_uf: float, e_kv: float, rip_mv: float,
                          label: str, status_ok: bool, alpha: float):
    """Interactive DC Bias Voltage Scrubber locked 1:1 to every visual & HUD curve (y = 1412..1482)."""
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 56, 1412, 1024, 1482
    bc = C_EMERALD if status_ok else (C_CRIMSON if c_uf < 4.5 else C_GOLD)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=12,
                           fill=(8, 13, 21, int(238 * alpha)), outline=(*bc, int(175 * alpha)), width=1)

    py_c = y0 + 21
    draw.polygon([(x0 + 16, py_c - 6), (x0 + 16, py_c + 6), (x0 + 26, py_c)], fill=(*bc, int(248 * alpha)))
    draw.text((x0 + 36, y0 + 12), f"{label}  V_DC = {v_dc:4.2f} V", font=fonts["card_xs"], fill=(*C_WHITE, int(245 * alpha)))

    pct = (c_uf / 10.0 - 1.0) * 100.0
    c_col = C_EMERALD if c_uf >= 6.5 else (C_AMBER if c_uf >= 4.0 else C_CRIMSON)
    e_col = C_EMERALD if e_kv < 2.2 else (C_AMBER if e_kv < 3.6 else C_CRIMSON)
    draw.text((x0 + 372, y0 + 12), f"C_EFF: {c_uf:4.1f} µF ({pct:+4.0f}%)", font=fonts["card_xs"], fill=(*c_col, int(248 * alpha)))
    draw.text((x0 + 615, y0 + 12), f"E: {e_kv:4.2f} kV/mm", font=fonts["card_xs"], fill=(*e_col, int(248 * alpha)))
    draw.text((x0 + 812, y0 + 12), f"RIPPLE: {rip_mv:4.1f} mV", font=fonts["card_xs"], fill=(*c_col, int(248 * alpha)))

    bx0, bx1, by = x0 + 18, x1 - 18, y0 + 48
    draw.rounded_rectangle((bx0, by, bx1, by + 8), radius=4, fill=(24, 34, 50, int(225 * alpha)))
    # 5.0 V nominal rail tick
    u_v = clamp(v_dc / 6.3, 0.0, 1.0)
    x5v = bx0 + int((bx1 - bx0) * (5.0 / 6.3))
    draw.line([(x5v, by - 4), (x5v, by + 12)], fill=(*C_GOLD, int(195 * alpha)), width=2)
    px = bx0 + int((bx1 - bx0) * u_v)
    draw.rounded_rectangle((bx0, by, max(bx0 + 6, px), by + 8), radius=4, fill=(*bc, int(235 * alpha)))
    draw.ellipse((px - 7, by - 3, px + 7, by + 11), fill=(*C_WHITE, int(252 * alpha)), outline=(*bc, int(250 * alpha)), width=2)
    glow_circle(gdraw, px, by + 4, 20, bc, 0.45 * alpha)


def draw_cv_and_scope_hud(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                          v_dc: float, active_kind: str, show_all_3: bool, show_c0g: bool,
                          mode_title: str, status_ok: bool, t: float, alpha: float = 1.0):
    """
    Top-Right Live Dual-Mode Instrument HUD (468..1036, 118..462):
      - Top half: Real Murata/TDK DC Bias C(V) Curve(s) with LIVE tracking cursor @ V_DC!
      - Bottom half: Live 2.2 MHz Buck Output Voltage Ripple + Load-Step Transient Oscilloscope!
    """
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 468, 118, 1036, 466
    a = int(255 * alpha)
    bc = C_EMERALD if status_ok else C_CRIMSON
    alert_p = 0.65 + 0.35 * math.sin(t * 7.0) if not status_ok else 0.45

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(244 * alpha)),
        outline=(*bc, int((135 + 75 * alert_p) * alpha)), width=2,
    )
    glow_line(gdraw, x0 + 20, y0, x1 - 20, y0, 18, bc, 0.32 * alert_p * alpha)

    draw.text((x0 + 18, y0 + 12), f"MLCC ANALYZER · {mode_title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(245 * alpha)))
    badge = "PASS" if status_ok else "FAIL"
    bg = (12, 54, 38) if status_ok else (62, 16, 20)
    draw.rounded_rectangle((x1 - 88, y0 + 9, x1 - 14, y0 + 34), radius=6,
                           fill=(*bg, int(240 * alpha)), outline=(*bc, int(215 * alpha)), width=1)
    draw.text((x1 - 71, y0 + 13), badge, font=fonts["hud_sm"], fill=(*bc, a))

    # --- SUBPLOT 1: REAL C(V) DC BIAS CURVE (0 V .. 6.3 V) ---
    px0, py0, px1, py1 = x0 + 18, y0 + 44, x1 - 18, y0 + 182
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8,
                           fill=(5, 9, 15, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)

    for k in range(1, 4):
        gy = py0 + int(ph * k / 4)
        draw.line([(px0 + 2, gy), (px1 - 2, gy)], fill=(24, 36, 52, int(145 * alpha)), width=1)

    def v_to_x(v): return px0 + 6 + clamp(v / 6.3, 0.0, 1.0) * (pw - 12)
    def c_to_y(c): return (py1 - 20) - clamp(c / 10.8, 0.0, 1.0) * (ph - 30)

    # 5.0 V rail reference dashed line
    x5 = int(v_to_x(5.0))
    for dy in range(py0 + 6, py1 - 18, 10):
        draw.line([(x5, dy), (x5, min(py1 - 18, dy + 5))], fill=(*C_GOLD, int(155 * alpha)), width=1)
    draw.text((x5 - 48, py0 + 4), "5V RAIL", font=fonts["card_xs"], fill=(*C_GOLD, int(215 * alpha)))

    curves = []
    if show_c0g:
        curves.append(("c0g", C_CYAN, 2, "C0G 0%"))
    if show_all_3:
        curves.extend([
            ("0805_16v", C_EMERALD, 3, "0805 16V"),
            ("0402_16v", C_AMBER,   2, "0402 16V"),
            ("0402_6v3", C_CRIMSON, 3, "0402 6.3V"),
        ])
    else:
        if active_kind == "0805_16v":
            curves.append(("0402_6v3", (120, 62, 68), 2, ""))
            curves.append(("0805_16v", C_EMERALD, 3, "0805 X7R"))
        else:
            curves.append(("0402_6v3", C_CRIMSON, 3, "0402 X5R"))

    for kind, col, lw, _ in curves:
        pts = [(v_to_x(6.3 * i / 70.0), c_to_y(mlcc_capacitance_uf(6.3 * i / 70.0, kind))) for i in range(71)]
        draw.line(pts, fill=(*col, int(242 * alpha)), width=lw)

    # Live cursor at exact V_DC
    cx_v = v_to_x(v_dc)
    c_now = mlcc_capacitance_uf(v_dc, active_kind)
    cy_c = c_to_y(c_now)
    draw.line([(cx_v, py0 + 4), (cx_v, py1 - 18)], fill=(255, 255, 255, int(85 * alpha)), width=1)
    draw.ellipse((cx_v - 5, cy_c - 5, cx_v + 5, cy_c + 5), fill=(*C_WHITE, a), outline=(*bc, a), width=2)
    glow_circle(gdraw, cx_v, cy_c, 18, bc, 0.45 * alpha)

    draw.text((px0 + 8, py0 + 5), "10 µF (100%)", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((px0 + 8, py1 - 17), "0 V", font=fonts["card_xs"], fill=(*C_MUTED, int(190 * alpha)))
    draw.text((px1 - 54, py1 - 17), "6.3 V", font=fonts["card_xs"], fill=(*C_MUTED, int(190 * alpha)))

    # --- SUBPLOT 2: LIVE 2.2 MHz BUCK RIPPLE & LOAD-STEP TRANSIENT OSCILLOSCOPE ---
    sx0, sy0, sx1, sy1 = x0 + 18, y0 + 194, x1 - 18, y0 + 286
    sw, sh = sx1 - sx0, sy1 - sy0
    draw.rounded_rectangle((sx0, sy0, sx1, sy1), radius=8,
                           fill=(5, 9, 15, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)
    ymid = sy0 + sh * 0.58
    draw.line([(sx0 + 4, ymid), (sx1 - 4, ymid)], fill=(38, 52, 72, int(155 * alpha)), width=1)

    rip_mv = buck_ripple_mv(c_now, active_kind)
    # Continuous animated 2.2 MHz triangle ripple + underdamped ringing when C_eff drops low!
    instab = clamp((5.5 - c_now) / 3.5, 0.0, 1.0)
    w_pts = []
    n_s = 130
    for i in range(n_s):
        u = i / (n_s - 1)
        wx = sx0 + 4 + u * (sw - 8)
        ph = u * 18.0 - t * 6.5
        tri = 2.0 * abs(2.0 * (ph - math.floor(ph + 0.5))) - 1.0
        amp = clamp(rip_mv / 24.0, 0.10, 0.88) * (sh * 0.24)
        step_u = (u - 0.36)
        ring = 0.0
        if step_u > 0.0:
            zeta = 12.0 - 9.2 * instab
            freq = 28.0 + 26.0 * instab
            ring_amp = (0.12 + 0.56 * instab) * (sh * 0.34)
            ring = -ring_amp * math.exp(-step_u * zeta) * math.sin(step_u * freq)
        wy = clamp(ymid + tri * amp + ring, sy0 + 22, sy1 - 4)
        w_pts.append((wx, wy))

    w_col = C_EMERALD if status_ok else (C_CRIMSON if c_now < 4.5 else C_AMBER)
    draw.line(w_pts, fill=(*w_col, int(245 * alpha)), width=2)
    draw.text((sx0 + 8, sy0 + 5), f"VOUT 5V SCOPE · {rip_mv:.1f} mVpp", font=fonts["card_xs"], fill=(*w_col, int(240 * alpha)))
    pm_deg = 24.0 + 38.0 * clamp((c_now - 2.2) / 5.2, 0.0, 1.0)
    pm_lbl = f"PM: {pm_deg:.0f}°"
    ptb = draw.textbbox((0, 0), pm_lbl, font=fonts["card_xs"])
    draw.text((sx1 - 10 - (ptb[2] - ptb[0]), sy0 + 5), pm_lbl, font=fonts["card_xs"], fill=(*w_col, int(235 * alpha)))

    # --- LIVE METRICS ROW ---
    my = y0 + 298
    e_kv = mlcc_efield_kv_mm(v_dc, active_kind)
    pct = (c_now / 10.0 - 1.0) * 100.0
    draw.text((x0 + 18, my), "EFFECTIVE C", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 214, my), "DC BIAS LOSS", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 394, my), "FIELD E=V/d", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))

    draw.text((x0 + 18, my + 18), f"{c_now:4.1f} µF", font=fonts["hud_val"], fill=(*w_col, a))
    draw.text((x0 + 214, my + 18), f"{pct:+5.0f} %", font=fonts["hud_val"], fill=(*w_col, a))
    draw.text((x0 + 394, my + 18), f"{e_kv:4.1f} kV/mm", font=fonts["hud_val"], fill=(*(C_EMERALD if e_kv < 2.2 else C_AMBER), a))


def draw_ferroelectric_dipoles(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                               mfn, v_dc: float, dipole_alpha: float, efield_alpha: float, t: float):
    """
    LIVE 30 FPS FERROELECTRIC BaTiO3 DIPOLE LATTICE + E-FIELD SIMULATOR inside the real
    metallographic Ni-electrode stack (x=128..950, y=768..1122 of mlcc_s2_xsec_bato3.png)!
    """
    if dipole_alpha <= 0.01 and efield_alpha <= 0.01:
        return
    e_kv = mlcc_efield_kv_mm(v_dc, "0402_6v3")
    sat = math.tanh(e_kv / 1.85)  # 0.0 @ 0V (free switching) -> 0.99 @ 5 kV/mm (rigidly locked!)

    # Active interior rectangle mapped through current camera zoom
    p_tl = mfn(138 / W, 772 / H)
    p_br = mfn(942 / W, 1118 / H)
    ix0, iy0 = p_tl
    ix1, iy1 = p_br
    iw, ih = ix1 - ix0, iy1 - iy0

    # 1. E-Field Stress Overlay (glowing alternating electric field bands between +V and GND Ni plates!)
    if efield_alpha > 0.01:
        ea = efield_alpha * (0.25 + 0.75 * sat)
        n_rows = 6
        rh = ih / n_rows
        for r in range(n_rows):
            ry0 = iy0 + r * rh
            ry1 = ry0 + rh
            col = C_CRIMSON if sat > 0.6 else (C_AMBER if sat > 0.3 else C_CYAN)
            draw.rectangle((ix0, ry0 + 3, ix1, ry1 - 3), fill=(*col, int(52 * ea)))
            # Crisp alternating polarity markers (+V on left-connected plates, GND on right-connected plates)
            if r % 2 == 0:
                draw.text((ix0 - 44, ry0 - 7), "+5V", font=fonts["card_xs"], fill=(*C_CRIMSON, int(235 * efield_alpha)))
            else:
                draw.text((ix1 + 10, ry0 - 7), "GND", font=fonts["card_xs"], fill=(*C_CYAN, int(235 * efield_alpha)))

    # 2. 84 Animated Perovskite BaTiO3 Dipole Arrows!
    if dipole_alpha > 0.01:
        # Subtle dark contrast veil over tan ceramic so glowing dipoles pop with surgical precision
        draw.rectangle((ix0 - 4, iy0 - 4, ix1 + 4, iy1 + 4), fill=(8, 12, 18, int(118 * dipole_alpha)))
        n_cols, n_rows = 14, 6
        dx_s = iw / n_cols
        dy_s = ih / n_rows
        arm = min(dx_s, dy_s) * 0.36
        ac_sig = math.sin(t * 7.8)  # visible AC ripple drive!

        for c, r, base_ang, ph, mob in DIPOLE_GRID:
            cx = ix0 + (c + 0.5) * dx_s
            cy = iy0 + (r + 0.5) * dy_s
            # Alternating interdigitated E-field direction: even rows DOWN (+pi/2), odd rows UP (-pi/2)!
            lock_ang = (math.pi * 0.5) if (r % 2 == 0) else (-math.pi * 0.5)
            # Free dipoles oscillate strongly with AC ripple; DC-saturated dipoles lock rigid along E-field!
            free_ang = base_ang + 0.68 * mob * math.sin(t * 7.8 + ph * 0.35)
            # Shortest angular blend toward lock_ang as sat -> 1.0
            diff = (lock_ang - free_ang + math.pi) % (2.0 * math.pi) - math.pi
            ang = free_ang + sat * diff + (1.0 - 0.88 * sat) * 0.25 * ac_sig

            # Smooth color transition: vibrant emerald-cyan (free switchable) -> fiery amber/crimson (locked!)
            rc = int(C_EMERALD[0] * (1 - sat) + C_CRIMSON[0] * sat)
            gc = int(C_EMERALD[1] * (1 - sat) + C_CRIMSON[1] * sat)
            bc = int(C_EMERALD[2] * (1 - sat) + C_CRIMSON[2] * sat)
            col = (rc, gc, bc)

            ux, uy = math.cos(ang), math.sin(ang)
            px, py = -uy, ux
            x0, y0 = cx - ux * arm, cy - uy * arm
            x1, y1 = cx + ux * arm, cy + uy * arm
            draw.line([(x0, y0), (x1, y1)], fill=(*col, int(242 * dipole_alpha)), width=3)
            # Arrowhead (+ dipole pole)
            bx, by = x1 - ux * 8.0, y1 - uy * 8.0
            draw.polygon([(x1, y1), (bx + px * 5.0, by + py * 5.0), (bx - px * 5.0, by - py * 5.0)],
                         fill=(*col, int(250 * dipole_alpha)))
            # Small circular tail (- dipole pole)
            draw.ellipse((x0 - 2.5, y0 - 2.5, x0 + 2.5, y0 + 2.5), fill=(*C_WHITE, int(190 * dipole_alpha)))
            if (c + r) % 4 == 0:
                glow_circle(gdraw, cx, cy, 16, col, 0.22 * dipole_alpha)

        # Live Dipole Lock Status Pill right above the cross-section
        lock_pct = int(round(sat * 86.0))
        st_lbl = f"BaTiO3 DIPOLES LOCKED: {lock_pct:2d}%  ·  E = {e_kv:4.2f} kV/mm (d = 1.0 µm)"
        scol = C_CRIMSON if lock_pct > 55 else (C_AMBER if lock_pct > 25 else C_EMERALD)
        tb = draw.textbbox((0, 0), st_lbl, font=fonts["card_xs"])
        lw = tb[2] - tb[0]
        lx = int(W * 0.5 - lw * 0.5)
        ly = int(iy0 - 46)
        draw.rounded_rectangle((lx - 12, ly - 5, lx + lw + 12, ly + 22), radius=7,
                               fill=(8, 12, 20, int(240 * dipole_alpha)), outline=(*scol, int(225 * dipole_alpha)), width=1)
        draw.text((lx, ly), st_lbl, font=fonts["card_xs"], fill=(*scol, int(252 * dipole_alpha)))


def draw_workbench_controls_mlcc(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                                 pkg_0805: bool, x7r_on: bool, c0g_note: bool, sim_running: bool, alpha: float):
    """Interactive MLCC DFM Optimization Workbench Controls (Act 4 top-left)."""
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 46, 174, 444, 466
    draw.rounded_rectangle((x0, y0, x1, y1), radius=14,
                           fill=(8, 13, 21, int(242 * alpha)),
                           outline=(*(C_EMERALD if sim_running else C_CYAN), int(185 * alpha)), width=2)
    draw.text((x0 + 16, y0 + 12), "DFM WORKBENCH · MLCC SIZING", font=fonts["card_xs"], fill=(*C_GOLD, int(245 * alpha)))

    items = [
        ("CASE PACKAGE", "0805 (8× VOL)" if pkg_0805 else "0402 (1× VOL)", pkg_0805),
        ("DIELECTRIC",   "X7R · 16V" if x7r_on else "X5R · 6.3V",         x7r_on),
        ("LAYER d_BaTiO3", "3.4 µm (LOW E)" if pkg_0805 else "1.0 µm (HIGH E)", pkg_0805),
        ("PLL / RF <=100n", "C0G/NP0 (0%)" if c0g_note else "CLASS II",   c0g_note),
    ]
    ry = y0 + 44
    for lbl, val, is_on in items:
        col = C_EMERALD if is_on else C_CRIMSON
        if lbl.startswith("PLL") and is_on:
            col = C_CYAN
        draw.rounded_rectangle((x0 + 14, ry, x1 - 14, ry + 40), radius=8,
                               fill=(12, 22, 30, int(225 * alpha)), outline=(*col, int(135 * alpha)), width=1)
        draw.text((x0 + 24, ry + 12), lbl, font=fonts["card_xs"], fill=(*C_TEXT, int(235 * alpha)))
        vtb = draw.textbbox((0, 0), val, font=fonts["card_xs"])
        draw.text((x1 - 24 - (vtb[2] - vtb[0]), ry + 12), val, font=fonts["card_xs"], fill=(*col, int(250 * alpha)))
        if is_on:
            glow_circle(gdraw, x1 - 36, ry + 20, 18, col, 0.22 * alpha)
        ry += 48

    by0 = y1 - 46
    bcol = C_EMERALD if sim_running else C_MUTED
    bg = (14, 62, 44) if sim_running else (16, 22, 32)
    draw.rounded_rectangle((x0 + 14, by0, x1 - 14, y1 - 10), radius=8,
                           fill=(*bg, int(242 * alpha)), outline=(*bcol, int(235 * alpha)), width=2)
    btxt = "5.0V BUCK RE-SIM · PASS" if sim_running else "UPGRADE PACKAGE TO RE-SIM"
    btb = draw.textbbox((0, 0), btxt, font=fonts["card_xs"])
    draw.text(((x0 + x1 - (btb[2] - btb[0])) // 2, by0 + 10), btxt, font=fonts["card_xs"], fill=(*bcol, int(252 * alpha)))
    if sim_running:
        glow_line(gdraw, x0 + 30, by0 + 18, x1 - 30, by0 + 18, 22, C_EMERALD, 0.36 * alpha)


def draw_callout(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                 anchor: tuple[float, float], box_pos: tuple[int, int],
                 title: str, sub: str, accent, alpha: float, align: str = "left"):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    tb1 = draw.textbbox((0, 0), title, font=fonts["card_t"])
    tb2 = draw.textbbox((0, 0), sub, font=fonts["card_s"])
    bw = max(tb1[2] - tb1[0], tb2[2] - tb2[0]) + 34
    bh = 72
    bx, by = box_pos
    if align == "right":
        bx -= bw
    bx = int(clamp(bx, 34, W - bw - 34))
    by = int(clamp(by, 125, H - bh - 120))

    ax, ay = anchor
    lx0 = bx + bw if ax > bx + bw else (bx if ax < bx else bx + bw * 0.5)
    ly0 = by + bh if ay > by + bh else (by if ay < by else by + bh * 0.5)
    mid_x = lx0 + (ax - lx0) * 0.45
    draw.line([(lx0, ly0), (mid_x, ly0), (ax, ay)], fill=(*accent, int(210 * alpha)), width=2)
    draw.ellipse((ax - 6, ay - 6, ax + 6, ay + 6), fill=(*accent, a), outline=(*C_WHITE, a), width=2)
    glow_circle(gdraw, ax, ay, 24, accent, 0.42 * alpha)

    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh), radius=12,
        fill=(*C_PANEL_BG, int(238 * alpha)),
        outline=(*accent, int(205 * alpha)), width=2,
    )
    draw.rectangle((bx + 2, by + 10, bx + 7, by + bh - 10), fill=(*accent, a))
    glow_line(gdraw, bx + 4, by + 10, bx + 4, by + bh - 10, 14, accent, 0.34 * alpha)
    draw.text((bx + 18, by + 10), title, font=fonts["card_t"], fill=(*C_WHITE, a))
    draw.text((bx + 18, by + 40), sub, font=fonts["card_s"], fill=(*accent, int(242 * alpha)))


def draw_cap_live_badge(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                        cx: float, cy: float, title: str, c_uf: float, pct: float, accent, alpha: float,
                        above: bool = True):
    """Crisp live readout card tethered cleanly above or below each capacitor in Act 3 comparison."""
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    l1 = title
    l2 = f"{c_uf:4.1f} µF ({pct:+4.0f}%)"
    tb1 = draw.textbbox((0, 0), l1, font=fonts["card_xs"])
    tb2 = draw.textbbox((0, 0), l2, font=fonts["hud_val"])
    bw = max(tb1[2] - tb1[0], tb2[2] - tb2[0]) + 28
    bh = 62
    bx = int(clamp(cx - bw * 0.5, 36, W - bw - 36))
    by = int(cy - 188) if above else int(cy + 128)
    ly = by + bh if above else by
    draw.line([(cx, ly), (cx, cy + (-56 if above else 56))], fill=(*accent, int(215 * alpha)), width=2)
    draw.ellipse((cx - 5, cy + (-56 if above else 56) - 5, cx + 5, cy + (-56 if above else 56) + 5),
                 fill=(*accent, a), outline=(*C_WHITE, a), width=1)
    draw.rounded_rectangle((bx, by, bx + bw, by + bh), radius=10,
                           fill=(8, 13, 21, int(240 * alpha)), outline=(*accent, int(215 * alpha)), width=2)
    draw.text((bx + 14, by + 8), l1, font=fonts["card_xs"], fill=(*C_TEXT, int(235 * alpha)))
    draw.text((bx + 14, by + 28), l2, font=fonts["hud_val"], fill=(*accent, a))
    glow_circle(gdraw, cx, by + bh * 0.5, 32, accent, 0.22 * alpha)


def draw_act4_laser_upgrade_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                                fonts, split_x: int, t: float, alpha: float):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 720, 1200

    glow_line(gdraw, split_x, y_top, split_x, y_bot, 60, C_EMERALD, 0.72 * alpha)
    glow_line(gdraw, split_x, y_top, split_x, y_bot, 18, C_WHITE, 0.48 * alpha)
    glow_anamorphic_flare(gdraw, split_x, 960, 260, C_EMERALD, 0.55 * alpha)

    for ny, ph, dx_max, dy_max, rad in LASER_SPARKS:
        u = (t * 1.45 + ph) % 1.0
        sx = split_x - u * dx_max
        sy = ny * H + u * dy_max
        if 15 < sx < split_x - 2:
            fade = math.sin(math.pi * u) * alpha
            col = C_WHITE if u < 0.25 else (C_EMERALD if u < 0.70 else C_CYAN)
            draw.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=(*col, int(245 * fade)))
            if rad > 3.2:
                glow_circle(gdraw, sx, sy, rad * 3.2, C_EMERALD, 0.24 * fade)

    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_EMERALD, int(130 * alpha)), width=10)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_WHITE, a), width=3)

    cy = 740
    draw.ellipse((split_x - 20, cy - 20, split_x + 20, cy + 20),
                 fill=(10, 22, 26, int(245 * alpha)), outline=(*C_EMERALD, a), width=2)
    draw.polygon([(split_x - 9, cy), (split_x - 2, cy - 5), (split_x - 2, cy + 5)], fill=(*C_WHITE, a))
    draw.polygon([(split_x + 9, cy), (split_x + 2, cy - 5), (split_x + 2, cy + 5)], fill=(*C_WHITE, a))

    if split_x > 220:
        lbl = "0805 X7R · 7.4 µF"
        tb = draw.textbbox((0, 0), lbl, font=fonts["badge"])
        rx1 = split_x - 30
        rx0 = rx1 - (tb[2] - tb[0]) - 20
        draw.rounded_rectangle((rx0, cy - 15, rx1, cy + 15), radius=8,
                               fill=(10, 44, 34, int(235 * alpha)), outline=(*C_EMERALD, a), width=1)
        draw.text((rx0 + 10, cy - 8), lbl, font=fonts["badge"], fill=(*C_EMERALD, a))
    if split_x < W - 215:
        lbl = "0402 X5R · 2.2 µF"
        tb = draw.textbbox((0, 0), lbl, font=fonts["badge"])
        rx0 = split_x + 30
        rx1 = rx0 + (tb[2] - tb[0]) + 20
        draw.rounded_rectangle((rx0, cy - 15, rx1, cy + 15), radius=8,
                               fill=(54, 14, 18, int(235 * alpha)), outline=(*C_CRIMSON, a), width=1)
        draw.text((rx0 + 10, cy - 8), lbl, font=fonts["badge"], fill=(*C_CRIMSON, a))


# ---------------------------------------------------------------------------
# GLOBAL PERSISTENT CHROME (NEVER FLICKERS OR DOUBLE-FADES DURING TRANSITIONS!)
# ---------------------------------------------------------------------------
def draw_ambient_bokeh(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, act_tint):
    for x0, y0, vx, vy, r, ph, kind in AMBIENT_DUST:
        nx = (x0 + vx * t) % 1.0
        ny = (y0 + vy * t) % 1.0
        if 0.05 < ny < 0.25 and nx > 0.40:
            continue
        if 0.74 < ny < 0.87:
            continue
        tw = 0.45 + 0.55 * math.sin(t * 1.4 + ph)
        px, py = nx * W, ny * H
        col = act_tint if kind == 0 else (C_GOLD if kind == 1 else C_CYAN)
        draw.ellipse((px - r, py - r, px + r, py + r), fill=(*col, int(28 * tw)))
        if r > 4.0:
            glow_circle(gdraw, px, py, r * 3.0, col, 0.11 * tw)


def draw_progress_bar(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, x1, y = 44, W - 44, 24
    px = x0 + (x1 - x0) * clamp(t / DURATION)
    draw.rounded_rectangle((x0, y, x1, y + 4), radius=2, fill=(36, 48, 66, int(145 * alpha)))
    col = C_AMBER if t < 16.65 else (C_CRIMSON if t < 76.75 else (C_EMERALD if t < 111.90 else C_GOLD))
    draw.rounded_rectangle((x0, y, max(x0 + 4, int(px)), y + 4), radius=2, fill=(*col, int(235 * alpha)))
    for ts, _ in SHOTS[1:]:
        tx = x0 + int((x1 - x0) * (ts / DURATION))
        draw.line([(tx, y - 2), (tx, y + 6)], fill=(12, 18, 28, int(220 * alpha)), width=2)
    draw.ellipse((px - 5, y - 3, px + 5, y + 7), fill=(*C_WHITE, int(250 * alpha)))
    glow_circle(gdraw, px, y + 2, 18, col, 0.55 * alpha)


def draw_brand_corner(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    x0, y0 = 46, 50
    draw.ellipse((x0, y0 + 2, x0 + 26, y0 + 28), outline=(*C_GOLD, a), width=3)
    draw.ellipse((x0 + 8, y0 + 10, x0 + 18, y0 + 20), fill=(*C_GOLD, a))
    glow_circle(gdraw, x0 + 13, y0 + 15, 22, C_GOLD, 0.34 * alpha)
    draw.text((x0 + 38, y0 - 1), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((x0 + 38, y0 + 33), "MLCC PHYSICS · DC BIAS", font=fonts["tag"], fill=(*C_GOLD, int(230 * alpha)))


# RMS-SYNCED PILL SUBTITLES (VERBATIM TO voice-00 CLIPS)
SUBTITLES = [
    (0.05,   5.10, [("You soldered a ", C_WHITE), ("10 µF 0402 MLCC", C_GOLD), ("\nonto your ", C_WHITE), ("5.0 V power rail.", C_CYAN)]),
    (5.20,  10.30, [("So why does your board measure just\n", C_WHITE), ("2.2 µF under power?", C_CRIMSON)]),
    (10.45, 16.10, [("You didn't get a bad reel — ", C_WHITE), ("78% of capacitance\nvanished under DC bias.", C_CRIMSON)]),

    (16.70, 20.80, [("Here is the ", C_WHITE), ("ferroelectric physics", C_GOLD), ("\ninside every ", C_WHITE), ("Class II MLCC.", C_AMBER)]),
    (20.95, 28.40, [("Factories stack hundreds of ", C_WHITE), ("1 µm BaTiO3 layers", C_GOLD), ("\nbetween nickel plates to fit ", C_WHITE), ("10 µF in 0402.", C_CYAN)]),
    (28.55, 34.40, [("At 5 V DC, the internal electric field hits\n", C_WHITE), ("5.0 kV/mm.", C_CRIMSON)]),
    (34.55, 42.60, [("That intense DC field ", C_WHITE), ("twists and locks", C_CRIMSON), ("\nthe ferroelectric dipoles ", C_WHITE), ("rigidly in place.", C_AMBER)]),
    (42.75, 52.20, [("With no dipoles free to switch AC ripple,\n", C_WHITE), ("10 µF collapses to 2.2 µF.", C_CRIMSON)]),

    (52.80, 56.80, [("And here is the trap that burns\n", C_WHITE), ("even senior engineers.", C_AMBER)]),
    (56.95, 64.20, [("Swapping ", C_WHITE), ("6.3 V", C_CRIMSON), (" for ", C_WHITE), ("16 V in the same 0402", C_AMBER), ("\npackage barely helps.", C_WHITE)]),
    (64.35, 70.60, [("Both share the same ", C_WHITE), ("microscopic ceramic volume", C_CYAN), ("\n— capacitance still crashes ", C_WHITE), ("-75%.", C_CRIMSON)]),
    (70.75, 76.30, [("Exploding buck ripple ", C_WHITE), ("4× higher", C_CRIMSON), ("\nand destabilizing your ", C_WHITE), ("feedback loop.", C_AMBER)]),

    (76.80, 81.90, [("The fix is driven by ", C_WHITE), ("dielectric volume,", C_EMERALD), ("\nnot just voltage rating.", C_WHITE)]),
    (82.05, 88.80, [("Step up from ", C_WHITE), ("0402 -> 0805 X7R (8× volume)", C_EMERALD), ("\nfor layers ", C_WHITE), ("over 3× thicker.", C_GOLD)]),
    (88.95, 96.40, [("Cutting internal field from ", C_WHITE), ("5.0 -> 1.5 kV/mm,", C_CYAN), ("\nboosting effective C to ", C_WHITE), ("7.4 µF @ 5 V.", C_EMERALD)]),
    (96.55, 103.50, [("Slashing buck output ripple ", C_WHITE), ("4× lower", C_EMERALD), ("\nand restoring ", C_WHITE), ("clean phase margin.", C_EMERALD)]),
    (103.65, 111.40, [("For timing, PLL, or RF filters, always use\n", C_WHITE), ("Class I C0G / NP0 -> 0% DC bias loss.", C_CYAN)]),

    (111.95, 115.60, [("Never trust the ", C_WHITE), ("datasheet headline capacitance.", C_GOLD)]),
    (115.75, 120.40, [("Check the vendor ", C_WHITE), ("DC bias curve", C_EMERALD), (" at voltage\nand ", C_WHITE), ("size your package for real C.", C_EMERALD)]),
    (120.55, 124.80, [("Follow ", C_WHITE), ("SMT Insider", C_GOLD), (" for real hardware physics.", C_WHITE)]),
]


def draw_subtitle(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    active = None
    for s0, s1, segs in SUBTITLES:
        if s0 <= t <= s1:
            active = (s0, s1, segs)
            break
    if not active:
        return
    s0, s1, segs = active
    p_in = smoothstep(s0, s0 + 0.16, t)
    p_out = 1.0 - smoothstep(s1 - 0.14, s1, t)
    alpha = p_in * p_out
    if alpha <= 0.01:
        return

    y_slide = int(round((1.0 - ease_out_back(p_in)) * 14))
    lines = [[]]
    for txt, col in segs:
        for idx, p in enumerate(txt.split("\n")):
            if idx > 0:
                lines.append([])
            if p:
                lines[-1].append((p, col))

    font = fonts["sub"]
    lws = [sum(draw.textbbox((0, 0), p, font=font)[2] - draw.textbbox((0, 0), p, font=font)[0] for p, _ in ln) for ln in lines]
    max_w = max(lws) if lws else 0
    total_h = 44 * len(lines)
    cx = W // 2
    by = 1612 - total_h // 2 + y_slide
    draw.rounded_rectangle(
        (cx - max_w // 2 - 28, by - 18, cx + max_w // 2 + 28, by + total_h + 18),
        radius=16, fill=(6, 10, 16, int(212 * alpha)),
        outline=(54, 72, 98, int(92 * alpha)), width=1,
    )
    cy = by
    for ln, lw in zip(lines, lws):
        x = cx - lw // 2
        for p, col in ln:
            tb = draw.textbbox((0, 0), p, font=font)
            pw = tb[2] - tb[0]
            if col != C_WHITE:
                glow_line(gdraw, x + 4, cy + 20, x + pw - 4, cy + 20, 24, col, 0.20 * alpha)
            draw.text((x, cy), p, font=font, fill=(*col, int(252 * alpha)))
            x += pw
        cy += 44


def draw_design_rule_card(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    p_in = smoothstep(112.10, 112.90, t)
    p_out = 1.0 - smoothstep(123.70, 124.35, t)
    a_card = p_in * p_out
    if a_card <= 0.01:
        return
    y_off = int(round((1.0 - ease_out_back(p_in)) * 32))
    x0, y0, x1, y1 = 56, 174 + y_off, 1024, 686 + y_off

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(244 * a_card)),
        outline=(*C_GOLD, int(175 * a_card)), width=2,
    )
    glow_line(gdraw, x0 + 30, y0, x1 - 30, y0, 20, C_GOLD, 0.30 * a_card)

    for ts in (113.5, 119.5):
        u = (t - ts) / 1.15
        if 0.0 <= u <= 1.0:
            sx = x0 + (x1 - x0) * u
            fa = math.sin(math.pi * u) * a_card
            pts = [
                (clamp(sx - 55, x0 + 6, x1 - 6), y0 + 4),
                (clamp(sx + 15, x0 + 6, x1 - 6), y0 + 4),
                (clamp(sx - 75, x0 + 6, x1 - 6), y1 - 4),
                (clamp(sx - 145, x0 + 6, x1 - 6), y1 - 4),
            ]
            draw.polygon(pts, fill=(255, 245, 210, int(36 * fa)))
            glow_line(gdraw, sx - 20, y0 + 10, sx - 105, y1 - 10, 32, C_GOLD, 0.24 * fa)

    draw.rectangle((x0 + 26, y0 + 26, x0 + 32, y0 + 128), fill=(*C_GOLD, int(250 * a_card)))
    draw.text((x0 + 50, y0 + 26), "DESIGN RULE · MLCC DC BIAS DERATING (X5R / X7R / C0G)", font=fonts["rule_k"], fill=(*C_GOLD, int(242 * a_card)))
    draw.text((x0 + 50, y0 + 60), "Dielectric Volume Beats Voltage Label", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (113.20, "Always verify vendor C(V) DC bias + temperature curve"),
        (115.20, "Increase package volume (0402 -> 0805/1206) to lower E=V/d"),
        (117.20, "Size buck output bulk for C_eff @ VOUT (never nominal C)"),
        (119.20, "Use Class I C0G / NP0 for PLL, timing & RF (0.0% DC loss)"),
    ]
    by = y0 + 144
    for bt, btxt in bullets:
        pb = smoothstep(bt, bt + 0.42, t)
        ab = pb * a_card
        if ab > 0.01:
            bx_s = int(round((1.0 - ease_out_back(pb)) * -22))
            draw.ellipse((x0 + 50 + bx_s, by + 9, x0 + 60 + bx_s, by + 19), fill=(*C_EMERALD, int(250 * ab)))
            glow_circle(gdraw, x0 + 55 + bx_s, by + 14, 22, C_EMERALD, 0.42 * ab)
            draw.text((x0 + 76 + bx_s, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(250 * ab)))
        by += 52

    am = smoothstep(119.0, 119.8, t) * a_card
    if am > 0.01:
        my = y0 + 382
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(195 * am)), width=1)
        draw.text((x0 + 40, my), "0402 X5R: 2.2 µF (-78%)", font=fonts["rule_m"], fill=(*C_CRIMSON, int(248 * am)))
        draw.text((x0 + 392, my), "0805 X7R: 7.4 µF (-26%)", font=fonts["rule_m"], fill=(*C_EMERALD, int(248 * am)))
        draw.rounded_rectangle((x1 - 180, my - 7, x1 - 34, my + 32), radius=8,
                               fill=(14, 58, 42, int(240 * am)), outline=(*C_EMERALD, int(230 * am)), width=1)
        draw.text((x1 - 162, my), "DFM PASS", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        glow_circle(gdraw, x1 - 107, my + 12, 50, C_EMERALD, 0.34 * am)
        draw.text((x0 + 40, my + 48), "5.0 V RAIL · BaTiO3 CLASS II vs CLASS I C0G · RIPPLE 22.6 -> 7.6 mVpp",
                  font=fonts["card_s"], fill=(*C_MUTED, int(218 * am)))


def draw_centered_outro(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float):
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t)
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(176 * a)))
    cx, cy = W // 2, H // 2 - 40
    r = 34
    dt = max(0.0, t - T_OUTRO_0)
    for k in range(2):
        su = (dt * 0.55 + k * 0.5) % 1.0
        sr = r + 135 * su
        draw.ellipse((cx - sr, cy - 118 - sr, cx + sr, cy - 118 + sr),
                     outline=(*C_GOLD, int(165 * (1.0 - su) * a)), width=2)
    glow_anamorphic_flare(gdraw, cx, cy - 118, 340 * a, C_GOLD, 0.55 * a)
    draw.ellipse((cx - r, cy - 118 - r, cx + r, cy - 118 + r), outline=(*C_GOLD, int(250 * a)), width=3)
    draw.ellipse((cx - 10, cy - 118 - 10, cx + 10, cy - 118 + 10), fill=(*C_GOLD, int(255 * a)))

    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_b"])
    draw.text((cx - (tb[2] - tb[0]) // 2, cy - 54), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(255 * a)))
    sub = "POWER INTEGRITY & MLCC PHYSICS"
    stb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = stb[2] - stb[0]
    draw.rounded_rectangle((cx - sw // 2 - 22, cy + 28, cx + sw // 2 + 22, cy + 72), radius=10,
                           fill=(10, 16, 26, int(228 * a)), outline=(*C_GOLD, int(185 * a)), width=1)
    draw.text((cx - sw // 2, cy + 38), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(248 * a)))


# ---------------------------------------------------------------------------
# INDEPENDENT PER-SHOT RENDERER (ALLOWS TRUE DUAL-SCENE 0.84 s SMOOTH TRANSITIONS!)
# ---------------------------------------------------------------------------
def render_shot_layer(shot_idx: int, t: float, scenes: dict, fonts: dict, vig: np.ndarray) -> tuple[np.ndarray, tuple]:
    """
    Renders a single complete shot (RGB uint8) with its own scene-locked physics, interactive HUD,
    and optical bloom — WITHOUT global chrome (brand/progress/subtitles) so two shots can blend
    silky-smooth across 0.84 s optical camera transitions with ZERO double-HUD ghosting!
    """
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    glow_im = Image.new("RGB", (GW, GH), (0, 0, 0))
    gdraw = ImageDraw.Draw(glow_im, "RGB")

    # =========================================================================
    # SHOT 0 (0.00..16.65s): OBLIQUE MASKED PCB 0402 -> LIVE 0->5V BIAS SWEEP -> RIPPLE EXPLOSION!
    # =========================================================================
    if shot_idx == 0:
        u = clamp((t - SHOTS[0][0]) / (SHOTS[0][1] - SHOTS[0][0]))
        z = 1.0 + 0.055 * u
        base, mfn = kb_crop(scenes["s1_oblique"], z, 0.0, 0.002 * u)
        act_tint = C_AMBER

        # Live DC Bias Voltage ramps smoothly 0.0 V -> 5.0 V between t = 2.0s .. 6.8s, holds @ 5.0 V!
        v_dc = 5.0 * ease_in_out_cubic(clamp((t - 2.0) / 4.8))
        c_uf = mlcc_capacitance_uf(v_dc, "0402_6v3")
        e_kv = mlcc_efield_kv_mm(v_dc, "0402_6v3")
        rip_mv = buck_ripple_mv(c_uf, "0402_6v3")

        # Subtle warm electric-field internal dielectric stress glow on the 0402 ceramic body as V -> 5V!
        stress = clamp(v_dc / 5.0, 0.0, 1.0)
        p_cap = mfn(540 / W, 936 / H)
        if stress > 0.05:
            glow_circle(gdraw, p_cap[0], p_cap[1], 115 * stress + 25, C_CRIMSON if stress > 0.65 else C_AMBER, 0.34 * stress)
            # Subtle dielectric electric field shimmer lines across left/right end caps
            for k in range(-2, 3):
                yy = p_cap[1] + k * 14 * z
                draw.line([(p_cap[0] - 85 * z, yy), (p_cap[0] + 85 * z, yy)],
                          fill=(*(C_CRIMSON if stress > 0.65 else C_AMBER), int(75 * stress)), width=1)

        a0 = smoothstep(0.25, 0.85, t) * (1.0 - smoothstep(SHOTS[0][1] - 0.55, SHOTS[0][1] + 0.15, t))
        draw_layer_switcher(draw, gdraw, fonts, [("OPTICAL", C_CYAN), ("DIPOLE SIM", C_GOLD), ("E-FIELD", C_CRIMSON)], "OPTICAL", a0)
        draw_cv_and_scope_hud(draw, gdraw, fonts, v_dc, "0402_6v3", False, False,
                              "0402 · 10 µF · 6.3V X5R", status_ok=(c_uf >= 6.0), t=t, alpha=a0)
        draw_dc_bias_scrubber(draw, gdraw, fonts, v_dc, c_uf, e_kv, rip_mv,
                              "LIVE DC BIAS SWEEP", status_ok=(c_uf >= 6.0), alpha=a0)

        draw_callout(draw, gdraw, fonts, anchor=p_cap, box_pos=(46, 210),
                     title="0402 · 10 µF · X5R",
                     sub=f"MEASURED @ {v_dc:.1f}V: {c_uf:.1f} µF ({(c_uf/10-1)*100:+.0f}%)",
                     accent=(C_CRIMSON if c_uf < 4.5 else C_GOLD), alpha=a0)

        if t >= 6.4:
            draw_callout(draw, gdraw, fonts, anchor=mfn(0.72, 0.50), box_pos=(1020, 1280),
                         title="RIPPLE EXPLODES 4.5×",
                         sub=f"2.2 MHz VOUT RIPPLE: {rip_mv:.1f} mVpp",
                         accent=C_CRIMSON, alpha=smoothstep(6.4, 7.1, t) * a0, align="right")

    # =========================================================================
    # SHOT 1 (16.65..52.75s): METALLOGRAPHIC BaTiO3 Ni-PLATE X-SEC + LIVE 30FPS DIPOLE LOCKING!
    # =========================================================================
    elif shot_idx == 1:
        u = clamp((t - SHOTS[1][0]) / (SHOTS[1][1] - SHOTS[1][0]))
        z = 1.0 + 0.032 * u
        base, mfn = kb_crop(scenes["s2_xsec"], z, 0.0, 0.0)
        act_tint = C_GOLD

        # Smooth mode transitions inside Act 2 (ZERO hard jumps!):
        # 16.65..25.5s: OPTICAL X-SEC (inspect real alternating Ni plates & 1 um BaTiO3 ceramic)
        # 25.5..41.5s:  DIPOLE SIM (V_DC starts 0.0 V -> ramps smoothly 0 -> 5.0 V @ t=32.5..39.5s locking 84 dipoles!)
        # 41.5..52.75s: E-FIELD V/d (shows intense 5.0 kV/mm field bands + frozen dipoles -> 2.2 uF collapse!)
        dip_a = smoothstep(25.2, 26.2, t)
        ef_a = smoothstep(41.2, 42.2, t)
        active_mode = "E-FIELD" if t >= 41.5 else ("DIPOLE SIM" if t >= 25.5 else "OPTICAL X-SEC")

        v_dc = 5.0 * ease_in_out_cubic(clamp((t - 32.0) / 7.5))
        c_uf = mlcc_capacitance_uf(v_dc, "0402_6v3")
        e_kv = mlcc_efield_kv_mm(v_dc, "0402_6v3")
        rip_mv = buck_ripple_mv(c_uf, "0402_6v3")

        a1 = smoothstep(SHOTS[1][0] - 0.15, SHOTS[1][0] + 0.55, t) * (1.0 - smoothstep(SHOTS[1][1] - 0.55, SHOTS[1][1] + 0.15, t))
        draw_ferroelectric_dipoles(draw, gdraw, fonts, mfn, v_dc, dip_a * a1, ef_a * a1, t)
        draw_layer_switcher(draw, gdraw, fonts,
                            [("OPTICAL X-SEC", C_CYAN), ("DIPOLE SIM", C_GOLD), ("E-FIELD", C_CRIMSON)],
                            active_mode, a1)
        draw_cv_and_scope_hud(draw, gdraw, fonts, v_dc, "0402_6v3", False, False,
                              "BaTiO3 FERROELECTRIC", status_ok=(c_uf >= 6.0), t=t, alpha=a1)
        draw_dc_bias_scrubber(draw, gdraw, fonts, v_dc, c_uf, e_kv, rip_mv,
                              "DIPOLE LATTICE SIM", status_ok=(c_uf >= 6.0), alpha=a1)

        if t < 31.5:
            draw_callout(draw, gdraw, fonts, anchor=mfn(0.28, 0.44), box_pos=(46, 210),
                         title="400+ STACKED 1 µm LAYERS", sub="INTERDIGITATED Ni ELECTRODES · BaTiO3",
                         accent=C_GOLD, alpha=smoothstep(18.0, 18.8, t) * (1.0 - smoothstep(30.6, 31.4, t)) * a1)
        else:
            draw_callout(draw, gdraw, fonts, anchor=mfn(0.32, 0.48), box_pos=(46, 210),
                         title="DIPOLES LOCKED RIGID", sub=f"E = {e_kv:.1f} kV/mm -> Er COLLAPSES -78%",
                         accent=C_CRIMSON, alpha=smoothstep(33.5, 34.4, t) * a1)

        if t >= 22.0:
            draw_callout(draw, gdraw, fonts, anchor=mfn(0.88, 0.56), box_pos=(1020, 1280),
                         title="d = 1.0 µm LAYER GAP", sub="5 V / 1 µm = 5,000,000 V/m FIELD!",
                         accent=C_AMBER, alpha=smoothstep(22.0, 22.8, t) * a1, align="right")

    # =========================================================================
    # SHOT 2 (52.75..76.75s): THE VOLTAGE-RATING MYTH TRAP (0402 6.3V vs 0402 16V vs 0805 16V!)
    # =========================================================================
    elif shot_idx == 2:
        u = clamp((t - SHOTS[2][0]) / (SHOTS[2][1] - SHOTS[2][0]))
        z = 1.0 + 0.025 * u
        base, mfn = kb_crop(scenes["s3_compare"], z, 0.0, 0.0)
        act_tint = C_CRIMSON

        # Smooth live DC bias sweep from 0.0 V -> 5.0 V across ALL THREE capacitors simultaneously!
        v_dc = 5.0 * ease_in_out_cubic(clamp((t - 56.5) / 5.5))
        c1 = mlcc_capacitance_uf(v_dc, "0402_6v3")
        c2 = mlcc_capacitance_uf(v_dc, "0402_16v")
        c3 = mlcc_capacitance_uf(v_dc, "0805_16v")
        e2 = mlcc_efield_kv_mm(v_dc, "0402_16v")
        rip2 = buck_ripple_mv(c2, "0402_16v")

        p1 = mfn(215 / W, 958 / H)
        p2 = mfn(538 / W, 957 / H)
        p3 = mfn(849 / W, 954 / H)

        a2 = smoothstep(SHOTS[2][0] - 0.15, SHOTS[2][0] + 0.55, t) * (1.0 - smoothstep(SHOTS[2][1] - 0.55, SHOTS[2][1] + 0.15, t))
        draw_layer_switcher(draw, gdraw, fonts, [("OPTICAL", C_CYAN), ("3-CURVE C(V)", C_GOLD), ("VOLUME 8×", C_EMERALD)], "3-CURVE C(V)", a2)
        draw_cv_and_scope_hud(draw, gdraw, fonts, v_dc, "0402_16v", show_all_3=True, show_c0g=False,
                              mode_title="VOLTAGE RATING MYTH", status_ok=False, t=t, alpha=a2)
        draw_dc_bias_scrubber(draw, gdraw, fonts, v_dc, c2, e2, rip2,
                              "0402 16V MYTH TEST", status_ok=False, alpha=a2)

        # Live synced badges tethered cleanly above/below each of the 3 real capacitors!
        draw_cap_live_badge(draw, gdraw, fonts, p1[0], p1[1], "0402 · 6.3V X5R", c1, (c1/10-1)*100, C_CRIMSON,
                            smoothstep(54.2, 55.0, t) * a2, above=True)
        draw_cap_live_badge(draw, gdraw, fonts, p2[0], p2[1], "0402 · 16V X5R", c2, (c2/10-1)*100, C_AMBER,
                            smoothstep(57.0, 57.8, t) * a2, above=False)
        draw_cap_live_badge(draw, gdraw, fonts, p3[0], p3[1], "0805 · 16V X7R (8×)", c3, (c3/10-1)*100, C_EMERALD,
                            smoothstep(63.0, 63.8, t) * a2, above=True)

        # Highlight crimson/amber warning box on the 0402 16V trap!
        draw_callout(draw, gdraw, fonts, anchor=(p2[0], p2[1] - 42), box_pos=(46, 210),
                     title="16V 0402 STILL CRASHES!", sub="SAME 0.18 mm³ VOLUME -> -75% LOSS",
                     accent=C_AMBER, alpha=smoothstep(58.5, 59.3, t) * a2)

    # =========================================================================
    # SHOT 3 (76.75..111.90s): INTERACTIVE DFM WORKBENCH + EMERALD LASER 0402->0805 + BUCK RE-SIM!
    # =========================================================================
    elif shot_idx == 3:
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.025 * u

        # Pixel-aligned laser upgrade sweep: mlcc_s4_topdown_0402 -> mlcc_s4_topdown_0805 (0.00 px drift!)
        if t < T_LASER_0:
            base, mfn = kb_crop(scenes["s4_0402"], z, 0.0, 0.0)
            sx = -1
            is_upgraded = False
        elif t < T_LASER_1:
            a_old, mfn = kb_crop(scenes["s4_0402"], z, 0.0, 0.0)
            a_new, _ = kb_crop(scenes["s4_0805"], z, 0.0, 0.0)
            p_sl = ease_in_out_cubic((t - T_LASER_0) / (T_LASER_1 - T_LASER_0))
            sx = int(round(W * p_sl))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
            is_upgraded = (p_sl > 0.50)
        else:
            base, mfn = kb_crop(scenes["s4_0805"], z, 0.0, 0.0)
            sx = -1
            is_upgraded = True

        act_tint = C_EMERALD
        pkg_0805 = is_upgraded
        x7r_on = (t >= 91.5)
        sim_running = (t >= 94.8)
        c0g_note = (t >= 104.5)

        # Live Re-Simulation at 5.0 V rail!
        # Before upgrade: V = 5.0V on 0402 (2.2 uF, 20.7 mVpp FAIL)
        # During & after laser upgrade: smoothly ramps re-sim on 0805 X7R (0 -> 5.0 V -> 7.4 uF, 6.1 mVpp PASS!)
        if not pkg_0805:
            v_dc = 5.0
            active_kind = "0402_6v3"
        elif t < 94.8:
            v_dc = 5.0
            active_kind = "0805_16v"
        else:
            v_dc = 5.0 * ease_in_out_cubic(clamp((t - 94.8) / 4.2))
            active_kind = "0805_16v"

        c_uf = mlcc_capacitance_uf(v_dc, active_kind)
        e_kv = mlcc_efield_kv_mm(v_dc, active_kind)
        rip_mv = buck_ripple_mv(c_uf, active_kind)
        status_ok = pkg_0805

        a3 = smoothstep(SHOTS[3][0] - 0.15, SHOTS[3][0] + 0.55, t) * (1.0 - smoothstep(SHOTS[3][1] - 0.55, SHOTS[3][1] + 0.15, t))
        draw_layer_switcher(draw, gdraw, fonts,
                            [("OPTICAL", C_CYAN), ("0805 X7R", C_EMERALD), ("C0G / NP0", C_GOLD)],
                            "C0G / NP0" if c0g_note else ("0805 X7R" if pkg_0805 else "OPTICAL"), a3)
        draw_workbench_controls_mlcc(draw, gdraw, fonts, pkg_0805, x7r_on, c0g_note, sim_running, a3)
        draw_cv_and_scope_hud(draw, gdraw, fonts, v_dc, active_kind, show_all_3=False, show_c0g=c0g_note,
                              mode_title=("0805 X7R · 16V" if pkg_0805 else "0402 X5R · 6.3V"),
                              status_ok=status_ok, t=t, alpha=a3)
        draw_dc_bias_scrubber(draw, gdraw, fonts, v_dc, c_uf, e_kv, rip_mv,
                              "LIVE BUCK RE-SIM" if sim_running else "DFM PACKAGE SWAP", status_ok=status_ok, alpha=a3)

        if T_LASER_0 <= t <= T_LASER_1:
            a_bar = smoothstep(T_LASER_0, T_LASER_0 + 0.25, t) * (1.0 - smoothstep(T_LASER_1 - 0.25, T_LASER_1, t))
            draw_act4_laser_upgrade_vfx(draw, gdraw, fonts, sx, t, a_bar)

        # Healing emerald sonar ring right when 0805 locks in!
        p_mid = mfn(516 / W, 960 / H)
        dt_lk = t - T_LASER_1
        if 0.0 <= dt_lk <= 1.6:
            su = dt_lk / 1.6
            sr = 42 + 220 * ease_in_out_cubic(su)
            draw.ellipse((p_mid[0] - sr, p_mid[1] - sr, p_mid[0] + sr, p_mid[1] + sr),
                         outline=(*C_EMERALD, int(220 * (1.0 - su))), width=3)
            glow_anamorphic_flare(gdraw, p_mid[0], p_mid[1], 300 * (1.0 - su), C_EMERALD, 0.52 * (1.0 - su))

        # Subtle floating verification pills around upgraded 0805 MLCC!
        if pkg_0805 and t >= 91.0:
            ap = smoothstep(91.0, 91.8, t) * a3
            lbl = "0805 X7R · 8× VOLUME · d = 3.4 µm -> E = 1.47 kV/mm"
            tb = draw.textbbox((0, 0), lbl, font=fonts["card_xs"])
            lw = tb[2] - tb[0]
            cx_p, cy_p = int(p_mid[0] - lw * 0.5), int(p_mid[1] - 125)
            draw.rounded_rectangle((cx_p - 10, cy_p - 5, cx_p + lw + 10, cy_p + 22), radius=6,
                                   fill=(8, 30, 22, int(238 * ap)), outline=(*C_EMERALD, int(225 * ap)), width=1)
            draw.text((cx_p, cy_p), lbl, font=fonts["card_xs"], fill=(*C_EMERALD, int(252 * ap)))

        if c0g_note:
            ac0 = smoothstep(104.5, 105.3, t) * a3
            draw_callout(draw, gdraw, fonts, anchor=(p_mid[0] + 95, p_mid[1] + 55), box_pos=(1020, 1280),
                         title="CLASS I C0G / NP0 (<= 100 nF)", sub="PARAELECTRIC · 0.0% DC BIAS LOSS",
                         accent=C_CYAN, alpha=ac0, align="right")

    # =========================================================================
    # SHOT 4 (111.90..130.00s): REAL MASKED BUCK POWER RAIL HERO + GLASS-SHEEN RULE CARD + OUTRO
    # =========================================================================
    else:
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.042 * u
        base, _ = kb_crop(scenes["s5_hero"], z, -0.004 * u, 0.004 * u)
        act_tint = C_GOLD
        draw_design_rule_card(draw, gdraw, fonts, t)
        draw_centered_outro(draw, gdraw, fonts, t)

    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)

    # Multi-scale 1/4-res Additive Optical Bloom composite for this shot
    glow_soft = glow_im.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.BILINEAR)
    glow_core = glow_im.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.BILINEAR)
    bloom = np.array(glow_soft, dtype=np.float32) * 0.82 + np.array(glow_core, dtype=np.float32) * 0.42

    ov = np.array(overlay, dtype=np.float32)
    a = ov[:, :, 3:4] / 255.0
    comp = base.astype(np.float32) + bloom
    out = comp * (1.0 - a) + ov[:, :, :3] * a + bloom * 0.14 * a
    return np.clip(out, 0, 255).astype(np.uint8), act_tint


# ---------------------------------------------------------------------------
# MASTER DUAL-SCENE SMOOTH OPTICAL TRANSITION COMPOSITOR
# ---------------------------------------------------------------------------
def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> np.ndarray:
    t = fi / FPS

    # Check if we are inside one of the 4 smooth 0.84 s dual-scene optical transitions!
    cuts = [
        (SHOTS[1][0], 0, 1, "dolly_dive",   C_GOLD),     # Act 1 -> Act 2: Smooth macro dolly-dive INSIDE the 0402 ceramic!
        (SHOTS[2][0], 1, 2, "pull_glide",   C_AMBER),    # Act 2 -> Act 3: Smooth optical pull-back + glide to 3-cap board!
        (SHOTS[3][0], 2, 3, "focus_zoom",   C_EMERALD),  # Act 3 -> Act 4: Smooth focus-zoom onto DFM workbench capacitor!
        (SHOTS[4][0], 3, 4, "tilt_bloom",   C_GOLD),     # Act 4 -> Act 5: Smooth tilt-down bloom reveal of production buck rail!
    ]

    in_trans = None
    for tc, s_out, s_in, style, tint in cuts:
        if tc - TRANS_HALF <= t <= tc + TRANS_HALF:
            in_trans = (tc, s_out, s_in, style, tint)
            break

    if in_trans is None:
        # Clean single-shot frame
        shot_idx = 4
        for idx, (s0, s1) in enumerate(SHOTS):
            if t < s1:
                shot_idx = idx
                break
        frame_rgb, act_tint = render_shot_layer(shot_idx, t, scenes, fonts, vig)
    else:
        tc, s_out, s_in, style, tint = in_trans
        # Smooth S-curve transition progress p in [0.0 -> 1.0] across 0.84 s!
        raw_u = clamp((t - (tc - TRANS_HALF)) / (2.0 * TRANS_HALF))
        p = ease_in_out_cubic(raw_u)
        bell = math.sin(math.pi * raw_u)  # peaks cleanly at exact midpoint (p = 0.5)

        fr_out, tint_out = render_shot_layer(s_out, t, scenes, fonts, vig)
        fr_in, tint_in = render_shot_layer(s_in, t, scenes, fonts, vig)

        # Tailored optical camera motion + soft depth-of-field lens blur on BOTH outgoing & incoming frames!
        if style == "dolly_dive":
            # Outgoing 0402 macro smoothly pushes IN (1.0 -> 1.38x), incoming cross-section settles OUT (1.26 -> 1.0x)!
            fr_out = zoom_pan_frame(fr_out, scale=1.0 + 0.38 * p, blur_r=5.5 * p)
            fr_in = zoom_pan_frame(fr_in, scale=1.26 - 0.26 * p, blur_r=5.5 * (1.0 - p))
        elif style == "pull_glide":
            # Smooth lateral optical glide + slight pull-back
            fr_out = zoom_pan_frame(fr_out, scale=1.0 - 0.08 * p, dx=-110.0 * p, blur_r=4.2 * p)
            fr_in = zoom_pan_frame(fr_in, scale=1.10 - 0.10 * p, dx=110.0 * (1.0 - p), blur_r=4.2 * (1.0 - p))
        elif style == "focus_zoom":
            # Smooth orthographic focus zoom into workbench center
            fr_out = zoom_pan_frame(fr_out, scale=1.0 + 0.28 * p, blur_r=4.8 * p)
            fr_in = zoom_pan_frame(fr_in, scale=0.88 + 0.12 * p, blur_r=4.8 * (1.0 - p))
        else:
            # Smooth vertical tilt-glide reveal of production buck rail hero
            fr_out = zoom_pan_frame(fr_out, scale=1.0 + 0.10 * p, dy=85.0 * p, blur_r=4.5 * p)
            fr_in = zoom_pan_frame(fr_in, scale=1.12 - 0.12 * p, dy=-85.0 * (1.0 - p), blur_r=4.5 * (1.0 - p))

        # Silky true optical cross-dissolve + subtle gentle chromatic lens refraction at peak motion!
        blended = fr_out.astype(np.float32) * (1.0 - p) + fr_in.astype(np.float32) * p
        # Subtle warm/emerald optical veil at peak transition for cinema softness (never a harsh white flash!)
        veil = np.array(tint, dtype=np.float32)[None, None, :] * (0.09 * bell * bell)
        frame_rgb = np.clip(blended + veil, 0, 255).astype(np.uint8)
        ca = int(round(3 * bell * bell))
        if ca > 0:
            frame_rgb = apply_chromatic_aberration(frame_rgb, ca)
        act_tint = tint_in if p > 0.5 else tint_out

    # Composite GLOBAL PERSISTENT CHROME ONCE on top (brand corner, progress bar, ambient dust, subtitles)
    # -> 100% rock-steady across every smooth optical transition!
    g_ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    g_dr = ImageDraw.Draw(g_ov, "RGBA")
    g_gl = Image.new("RGB", (GW, GH), (0, 0, 0))
    g_gd = ImageDraw.Draw(g_gl, "RGB")

    draw_ambient_bokeh(g_dr, g_gd, t, act_tint)
    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_progress_bar(g_dr, g_gd, t, alpha=a_brand)
    draw_brand_corner(g_dr, g_gd, fonts, alpha=a_brand)
    draw_subtitle(g_dr, g_gd, fonts, t)

    gl_soft = g_gl.filter(ImageFilter.GaussianBlur(radius=6.0)).resize((W, H), Image.BILINEAR)
    ov_arr = np.array(g_ov, dtype=np.float32)
    oa = ov_arr[:, :, 3:4] / 255.0
    comp = frame_rgb.astype(np.float32) + np.array(gl_soft, dtype=np.float32) * 0.72
    final = comp * (1.0 - oa) + ov_arr[:, :, :3] * oa
    return np.clip(final, 0, 255).astype(np.uint8)


def load_all_scenes() -> dict:
    return {
        "s1_oblique": fit_frame(SCENES_DIR / "mlcc_s1_oblique_0402.png"),
        "s2_xsec":    fit_frame(SCENES_DIR / "mlcc_s2_xsec_bato3.png"),
        "s3_compare": fit_frame(SCENES_DIR / "mlcc_s3_compare_0402_0805.png"),
        "s4_0402":    fit_frame(SCENES_DIR / "mlcc_s4_topdown_0402.png"),
        "s4_0805":    fit_frame(SCENES_DIR / "mlcc_s4_topdown_0805.png"),
        "s5_hero":    fit_frame(SCENES_DIR / "mlcc_s5_hero_buck_rail.png"),
    }


def run_preview():
    out_dir = Path("/tmp/mlcc_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    # Verify exact calibrated C(V) numbers first!
    for k in ("0402_6v3", "0402_16v", "0805_16v", "c0g"):
        c5 = mlcc_capacitance_uf(5.0, k)
        e5 = mlcc_efield_kv_mm(5.0, k)
        r5 = buck_ripple_mv(c5, k)
        print(f"  [PHYSICS] {k:10s} @ 5.0V: C={c5:4.2f} uF ({(c5/10-1)*100:+5.1f}%), E={e5:4.2f} kV/mm, ripple={r5:4.1f} mVpp")

    key_frames = [
        ("01_s0_0v_clean",       1.20),
        ("02_s0_5v_collapse",    8.50),
        ("03_trans_0to1_mid",   16.65),
        ("04_s1_dipoles_0v",    28.00),
        ("05_s1_dipoles_5v",    43.50),
        ("06_trans_1to2_mid",   52.75),
        ("07_s2_3cap_myth",     66.50),
        ("08_trans_2to3_mid",   76.75),
        ("09_s3_laser_swap",    86.60),
        ("10_s3_0805_pass",    106.50),
        ("11_s4_rule_card",    120.50),
        ("12_s4_outro",        126.50),
    ]
    thumbs = []
    for name, ts in key_frames:
        fi = min(N_FRAMES - 1, int(round(ts * FPS)))
        fr = render_frame(fi, scenes, fonts, vig)
        p = out_dir / f"{name}.jpg"
        Image.fromarray(fr).save(p, quality=92)
        thumbs.append(Image.fromarray(fr).resize((270, 480), Image.LANCZOS))
        print(f"Previewed {p}")

    sheet = Image.new("RGB", (270 * 6, 480 * 2))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 6) * 270, (i // 6) * 480))
    sp = out_dir / "sheet_12_mlcc.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


_WORKER_STATE = {}


def _render_worker(fi: int) -> bytes:
    st = _WORKER_STATE
    return render_frame(fi, st["scenes"], st["fonts"], st["vig"]).tobytes()


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering Cinema Sound Design + voice-00 (-14.0 LUFS, {DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading Masked PCBs & streaming {N_FRAMES} frames with 0.84s smooth optical transitions (2 workers)...")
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
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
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
    ap.add_argument("--preview", action="store_true", help="Render 12 keyframes (including mid-transition dissolves) + 6x2 contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
