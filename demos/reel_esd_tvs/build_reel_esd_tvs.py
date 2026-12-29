#!/usr/bin/env python3
"""
SMTInsider Reel #10 — ESD / TVS Diode Stub Inductance (IEC 61000-4-2 · Cinema-Interactive v5.5 PRO VFX)
======================================================================================================
Exact verified EMC / ESD physics (IEC 61000-4-2 Level 4, 8 kV Contact Discharge):
  - IEC 61000-4-2 8 kV Contact Strike:
      * First peak current:       I_peak = 30.0 A
      * 10%-90% rise time:        t_r    = 0.8 ns
      * Slew rate:                dI/dt  = 30 A / 0.8 ns = 37.5 A/ns (3.75e10 A/s)
  - Fatal Routing Trap (10 mm T-Stub + 4 mm GND Trace + 1 Isolated Via):
      * 10 mm T-stub (~0.8 nH/mm):        8.0 nH
      * 4 mm GND trace + 1 via:           4.0 nH
      * Total parasitic loop inductance:  L_bad = 12.0 nH
      * Faraday inductive overshoot:      V_L = L * dI/dt = 12 nH * 37.5 A/ns = 450.0 V!
      * Plus 5V USB TVS clamp (~13 V):    V_pin = 463.0 V peak -> 23x over 20 V SoC gate abs max!
  - Placement Trap (TVS near SoC instead of Connector):
      * 30 A @ 0.8 ns runs full board width as a transmitting antenna -> severe EMI crosstalk on CLK/RESET
  - Production-Safe Fix (Zero-Stub Flow-Through TVS at Connector + 4 Direct GND Vias):
      * TVS placed <= 2 mm from USB-C pins, trace flows straight through pads (0 mm stub)
      * 4 parallel GND micro-vias (<0.5 mm) directly into solid L2 reference plane
      * Loop inductance collapses 20x:    L_good = 0.60 nH
      * Inductive overshoot drops to:     V_L = 22.5 V -> V_pin = 35.5 V (<1 ns) -> 13 V steady clamp!

Cinema-Interactive v5.5 PRO VFX Standard (demos/SMTINSIDER_PRODUCTION_STANDARD.md):
  - 100% Unified Glossy Midnight-Blue PCB + ENIG Gold + Brushed Steel USB-C + Matte-Black QFN aesthetic
  - Multi-Scale 1/4-Res Additive Optical Bloom + Anamorphic Flares + Chromatic Aberration + Impact Shake
  - Live High-Speed IEC 61000-4-2 Oscilloscope Telemetry HUD (V_PIN(t) waveform + L_loop + V_peak)
  - Procedural 30fps Branching ESD Lightning Arcs, Magnetic Inductance Rings, Radiated EMI Crosstalk Waves,
    Holographic Emerald Laser-Plasma Split-Scanner (10 mm T-Stub -> 0 mm Flow-Through), Safe Shunt Vortices
  - Cinema Sound Design + locked voice-00 mastered via 2-pass EBU R128 (-14.0 LUFS, TP <= -1.2 dBFS)
  - 1080x1920 @ 30fps, 120.00 s (3,600 frames), H.264 High CRF 16
"""
import argparse
import json
import math
import re
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/home/user/pdf")
REEL_DIR = ROOT / "demos/reel_esd_tvs"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_ESD_TVS_Stub_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
GW, GH = W // 4, H // 4
FPS = 30
DURATION = 120.00
N_FRAMES = int(round(DURATION * FPS))
SR = 48000

# Cinema-Interactive v5.5 PRO VFX Color Palette
C_WHITE = (246, 249, 255)
C_TEXT = (224, 232, 244)
C_MUTED = (144, 158, 178)
C_GOLD = (248, 200, 96)
C_AMBER = (255, 168, 58)
C_HEAT = (255, 108, 42)
C_CRIMSON = (255, 76, 82)
C_EMERALD = (64, 242, 166)
C_CYAN = (84, 226, 255)
C_ELECTRIC = (140, 242, 255)
C_PANEL_BG = (8, 13, 21)

# Exact 5-Act Timeline synced to verified voice-00 RMS bursts (116.73 s speech -> 120.00 s master)
SHOTS = [
    (0.00,   17.30),  # Shot 0: s01a -> 8 kV ESD plasma lightning strike + QFN die meltdown -> s01b
    (17.30,  56.50),  # Shot 1: s02a (30 A / 0.8 ns = 37.5 A/ns, 10mm T-stub + 4mm GND + 1 via = 12 nH -> 463 V!)
    (56.50,  74.10),  # Shot 2: s03  (Placement trap: TVS near SoC -> 30 A antenna radiating EMI crosstalk to CLK/RESET)
    (74.10, 107.40),  # Shot 3: s02a -> Emerald Laser-Plasma Split-Scanner -> s02b (0mm Flow-Through + 4 GND vias -> 35 V!)
    (107.40, 120.00), # Shot 4: s04  (Glass-Sheen Design Rule Card + Golden Anamorphic Outro)
]

T_STRIKE = 5.30
T_SLIDER_0, T_SLIDER_1 = 78.20, 87.00
T_OUTRO_0 = 115.65

# Exact pixel-measured normalized coordinates from scenes
P_S01B_ARC_TIP = (0.388, 0.553)
P_S01B_QFN_HOT = (0.758, 0.476)

# s02a & s02b (pixel-aligned 0.00 px)
Y_MAIN_TRACE = 0.5005
X_USBC_PIN = 0.195
X_TSTUB = 0.5003
Y_TVS_BAD = 0.409
Y_GND_BAD = 0.385
X_VIA_BAD = 0.876
X_QFN_PIN = 0.780

X_TVS_GOOD = 0.313
GOOD_VIAS = [
    (0.292, 0.455),
    (0.335, 0.455),
    (0.292, 0.550),
    (0.335, 0.550),
]

# s03 (antenna crosstalk)
Y_S03_MAIN = 0.5001
Y_S03_CLK = 0.4792
Y_S03_RST = 0.5188

# Deterministic particle tables
_RNG = np.random.default_rng(61000)
AMBIENT_DUST = [
    (
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(0.04, 0.96)),
        float(_RNG.uniform(-0.008, 0.008)),
        float(_RNG.uniform(-0.014, -0.004)),
        float(_RNG.uniform(2.0, 5.8)),
        float(_RNG.uniform(0.0, 6.28)),
        i % 3,
    )
    for i in range(30)
]

LASER_SPARKS = [
    (
        float(_RNG.uniform(0.34, 0.66)),
        float(_RNG.uniform(0.0, 1.0)),
        float(_RNG.uniform(45.0, 175.0)),
        float(_RNG.uniform(-60.0, 60.0)),
        float(_RNG.uniform(2.0, 5.4)),
    )
    for _ in range(32)
]

QFN_SPARKS = [
    (
        float(_RNG.uniform(-0.9, 0.9)),
        float(_RNG.uniform(-1.0, 1.0)),
        float(_RNG.uniform(0.0, 1.0)),
        float(_RNG.uniform(30.0, 115.0)),
        float(_RNG.uniform(2.0, 4.5)),
    )
    for _ in range(22)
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


def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 28),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "card_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "card_s":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "card_xs": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 14),
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 25),
        "hud_sm":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 15),
        "badge":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 16),
        "sub":     ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 33),
        "rule_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "rule_h":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 34),
        "rule_b":  ImageFont.truetype("/tmp/ttf/Inter-Medium.ttf", 24),
        "rule_m":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 19),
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
    im = im.crop((x0, y0, x0 + W, y0 + H))
    return np.array(im, dtype=np.uint8)


def make_vignette_mask() -> np.ndarray:
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    top_fade = np.clip((y - 0.03) / 0.16, 0.0, 1.0)
    bot_fade = np.clip((0.97 - y) / 0.18, 0.0, 1.0)
    rad = 1.0 - 0.11 * (x * x)
    m = (0.64 + 0.36 * (top_fade * bot_fade)) * rad
    return m[:, :, None].astype(np.float32)


def kb_crop(arr: np.ndarray, z: float, px: float = 0.0, py: float = 0.0):
    cw = W / z
    ch = H / z
    cx = W * 0.5 + px * W
    cy = H * 0.5 + py * H
    x0 = clamp(cx - cw * 0.5, 0.0, W - cw)
    y0 = clamp(cy - ch * 0.5, 0.0, H - ch)
    box = (x0, y0, x0 + cw, y0 + ch)
    im = Image.fromarray(arr).resize((W, H), Image.BILINEAR, box=box)

    def mfn(nx, ny):
        return ((nx * W - x0) / cw * W, (ny * H - y0) / ch * H)

    return np.array(im, dtype=np.uint8), mfn


def apply_chromatic_aberration(arr: np.ndarray, shift_px: int) -> np.ndarray:
    if shift_px <= 0:
        return arr
    out = arr.copy()
    out[:, shift_px:, 0] = arr[:, :-shift_px, 0]
    out[:, :-shift_px, 2] = arr[:, shift_px:, 2]
    return out


def compute_camera_shake(t: float) -> tuple[float, float, float, int]:
    """
    Impact micro-shake, punch zoom & optical RGB split synced to physical ESD strikes:
      - 5.30s:  8 kV ESD plasma lightning hits USB-C!
      - 7.45s:  QFN silicon die thermal breakdown flash!
      - 44.50s: 450 V inductive spike slams into QFN SoC!
      - 62.60s: 30 A antenna EMI crosstalk burst!
      - 86.95s: Flow-Through TVS lock-in!
    """
    impacts = [
        (5.30,  0.75, 0.0055, 0.020, 7),
        (7.45,  0.55, 0.0036, 0.012, 4),
        (44.50, 0.72, 0.0046, 0.016, 6),
        (62.60, 0.50, 0.0030, 0.010, 4),
        (86.95, 0.55, 0.0014, 0.012, 2),
    ]
    sx = sy = pz = 0.0
    ca = 0
    for ti, dur, amp, zamp, camp in impacts:
        dt = t - ti
        if 0.0 <= dt <= dur:
            env = math.exp(-dt * (5.8 / dur)) * math.sin(math.pi * clamp(dt / 0.045))
            sx += amp * env * math.sin(dt * 110.0)
            sy += amp * env * math.cos(dt * 86.0) * 0.75
            pz += zamp * math.exp(-dt * (4.6 / dur)) * math.sin(math.pi * clamp(dt / 0.11))
            ca = max(ca, int(round(camp * math.exp(-dt * (6.5 / dur)))))
    for ts in [SHOTS[1][0], SHOTS[2][0], SHOTS[3][0], SHOTS[4][0]]:
        ad = abs(t - ts)
        if ad < 0.16:
            p = 1.0 - ad / 0.16
            ca = max(ca, int(round(6 * p * p)))
            pz += 0.020 * p * p
    return sx, sy, pz, ca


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
    filt = ((freqs >= f_lo) & (freqs <= f_hi)).astype(np.float64)
    return np.fft.irfft(spec * filt, n=n)


def synth_esd_zap(dur=0.95, gain=1.0, seed=77):
    """High-voltage 8 kV electrostatic discharge crack + plasma crackle + sub-bass punch."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    # Sharp spark snap
    snap = bandpass_noise(dur, 1800.0, 9500.0, seed=seed)
    snap /= max(1e-6, np.max(np.abs(snap)))
    snap_env = np.exp(-t * 28.0) * np.clip(t / 0.002, 0.0, 1.0)
    # High-voltage 120 Hz + harmonic plasma buzz trailing off
    buzz = (0.5 * np.sin(2 * np.pi * 120.0 * t) + 0.35 * np.sin(2 * np.pi * 360.0 * t)
            + 0.25 * np.sin(2 * np.pi * 840.0 * t)) * np.exp(-t * 7.5)
    # Secondary micro-crackles
    crackle = bandpass_noise(dur, 2400.0, 8000.0, seed=seed + 1)
    crackle /= max(1e-6, np.max(np.abs(crackle)))
    crackle *= (np.sin(2 * np.pi * 24.0 * t) ** 6) * np.exp(-t * 5.2) * 0.45
    # Sub-bass punch
    f = 125.0 * ((36.0 / 125.0) ** np.clip(t / 0.22, 0.0, 1.0))
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5.5) * 0.72
    return (0.85 * snap * snap_env + 0.25 * buzz + crackle + sub) * gain


def synth_sub_impact(dur=0.80, f0=108.0, f1=38.0, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    f = f0 * ((f1 / f0) ** np.clip(t / 0.24, 0.0, 1.0))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t * 4.8) * np.clip(t / 0.008, 0.0, 1.0)
    click = bandpass_noise(dur, 900.0, 3500.0, seed=13)
    click /= max(1e-6, np.max(np.abs(click)))
    return (sub + 0.22 * click * np.exp(-t * 36.0)) * gain


def synth_whoosh(dur=0.58, f_lo=240.0, f_hi=2800.0, gain=1.0, seed=5):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 1.6
    nz = bandpass_noise(dur, f_lo, f_hi, seed=seed)
    nz /= max(1e-6, np.max(np.abs(nz)))
    tone = 0.26 * np.sin(2 * np.pi * np.cumsum(np.linspace(150.0, 440.0, n)) / SR)
    return (0.78 * nz + tone) * env * gain


def synth_em_pulse(dur=1.4, f0=220.0, f1=640.0, gain=1.0, seed=31):
    """Electromagnetic inductive coupling hum + rising static sweep."""
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    f = f0 * ((f1 / f0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = 0.45 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    stat = bandpass_noise(dur, 1800.0, 5600.0, seed=seed)
    stat /= max(1e-6, np.max(np.abs(stat)))
    return (tone + 0.30 * stat) * env * gain


def synth_ai_ping(dur=0.16, f0=1120.0, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.exp(-t * 24.0) * np.clip(t / 0.004, 0.0, 1.0)
    return (0.72 * np.sin(2 * np.pi * f0 * t) + 0.28 * np.sin(2 * np.pi * (f0 * 1.5) * t)) * env * gain


def synth_laser_wipe(dur=3.4, gain=1.0, seed=47):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 0.9
    f = 240.0 * ((980.0 / 240.0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    shim = 0.42 * np.sin(ph) + 0.28 * np.sin(1.5 * ph) + 0.18 * np.sin(2.0 * ph)
    air = bandpass_noise(dur, 2000.0, 7200.0, seed=seed)
    air /= max(1e-6, np.max(np.abs(air)))
    return (shim + 0.26 * air) * env * gain


def synth_chime(freqs=(523.25, 659.25, 783.99, 1046.5), dur=1.40, gain=1.0):
    n = int(round(dur * SR))
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        env = np.exp(-t * (2.5 + k * 0.55)) * np.clip(t / 0.012, 0.0, 1.0)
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
    return bed * np.clip(t / 1.5, 0.0, 1.0) * np.clip((dur - t) / 2.2, 0.0, 1.0)


def build_audio_master() -> Path:
    n_tot = int(round(DURATION * SR))
    vo_bus = np.zeros((n_tot, 2), dtype=np.float64)
    sfx_bus = np.zeros((n_tot, 2), dtype=np.float64)

    for t0, path in [
        (0.00,   AUDIO_DIR / "vo_01_hook.wav"),
        (17.30,  AUDIO_DIR / "vo_02_stub_physics.wav"),
        (56.50,  AUDIO_DIR / "vo_03_antenna_trap.wav"),
        (74.10,  AUDIO_DIR / "vo_04_flowthrough_fix.wav"),
        (107.40, AUDIO_DIR / "vo_05_rule.wav"),
    ]:
        add_stereo(vo_bus, t0, read_wav_mono(path), gain=0.95, pan=0.0)

    # Automatic sidechain ducking of ambient bed under voice-00
    vo_mono = np.abs(vo_bus[:, 0])
    win = int(0.12 * SR)
    vo_env = np.convolve(vo_mono, np.ones(win) / win, mode="same")
    duck = 1.0 - 0.54 * np.clip(vo_env / 0.06, 0.0, 1.0)

    bed = synth_ambient_bed(DURATION) * duck
    sfx_bus[:, 0] += bed * 0.023
    sfx_bus[:, 1] += bed * 0.023

    # Optical whooshes at act transitions
    for idx, ts in enumerate([17.10, 56.30, 73.90, 107.20]):
        add_stereo(sfx_bus, ts, synth_whoosh(0.55, 240.0, 2700.0, 0.095, seed=20 + idx), pan=(-0.12 if idx % 2 else 0.12))

    # Act 1: 8 kV ESD plasma lightning strike + QFN die thermal breakdown
    add_stereo(sfx_bus, 5.28, synth_esd_zap(1.05, 0.18, seed=71), pan=-0.18)
    add_stereo(sfx_bus, 7.45, synth_sub_impact(0.75, 112.0, 38.0, 0.15), pan=0.18)
    add_stereo(sfx_bus, 7.48, synth_ai_ping(0.18, 920.0, 0.07), pan=0.18)

    # Act 2: Stub bracket ticks + inductive wall hum + 463 V breakdown arc into QFN
    add_stereo(sfx_bus, 32.80, synth_ai_ping(0.15, 1060.0, 0.06), pan=0.0)
    add_stereo(sfx_bus, 35.80, synth_ai_ping(0.15, 1240.0, 0.06), pan=0.15)
    add_stereo(sfx_bus, 41.20, synth_em_pulse(2.8, 180.0, 580.0, 0.09, seed=31), pan=0.0)
    add_stereo(sfx_bus, 44.48, synth_esd_zap(0.95, 0.165, seed=88), pan=0.20)
    add_stereo(sfx_bus, 50.80, synth_esd_zap(0.75, 0.12, seed=89), pan=0.20)

    # Act 3: Antenna EMI crosstalk wave pulses + glitch pings on CLK/RESET
    add_stereo(sfx_bus, 62.20, synth_em_pulse(3.2, 260.0, 740.0, 0.10, seed=35), pan=0.0)
    for k in range(5):
        add_stereo(sfx_bus, 62.60 + k * 0.65, synth_ai_ping(0.14, 940.0 + (k % 2) * 260.0, 0.06), pan=-0.22 + 0.11 * k)

    # Act 4: Holographic Emerald Laser-Plasma Split-Scanner + Flow-Through Lock-In Chord!
    add_stereo(sfx_bus, 78.20, synth_laser_wipe(4.2, 0.125, seed=41), pan=-0.14)
    add_stereo(sfx_bus, 82.40, synth_laser_wipe(4.4, 0.115, seed=42), pan=0.10)
    add_stereo(sfx_bus, 86.90, synth_sub_impact(0.68, 92.0, 42.0, 0.13), pan=0.0)
    add_stereo(sfx_bus, 86.92, synth_chime((523.25, 659.25, 783.99, 1174.66), 1.55, 0.16), pan=0.10)
    # Clean shunted ESD zap safely entering ground!
    add_stereo(sfx_bus, 96.20, synth_em_pulse(1.6, 520.0, 180.0, 0.08, seed=55), pan=-0.15)

    # Act 5: Design Rule tactile bullet ticks + Golden Outro shimmer
    for bt in [108.90, 110.80, 112.70]:
        add_stereo(sfx_bus, bt, synth_ai_ping(0.11, 1340.0, 0.055), pan=0.0)
    add_stereo(sfx_bus, T_OUTRO_0, synth_chime((440.0, 523.25, 659.25, 783.99, 1046.5), 2.20, 0.15), pan=0.0)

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
        f"alimiter=limit=0.81:level=disabled"
    )
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", ln2, "-ar", str(SR), "-ac", "2", str(master_wav)],
        check=True,
    )
    return master_wav


# ---------------------------------------------------------------------------
# PRO VFX OPTICAL BLOOM + PROCEDURAL LIGHTNING ENGINE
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


def glow_anamorphic_flare(gdraw: ImageDraw.ImageDraw, cx: float, cy: float, half_w: float,
                          color, intensity: float):
    if intensity <= 0.01:
        return
    glow_line(gdraw, cx - half_w, cy, cx + half_w, cy, 10, color, intensity * 0.60)
    glow_line(gdraw, cx - half_w * 0.45, cy, cx + half_w * 0.45, cy, 18, color, intensity * 0.80)
    glow_circle(gdraw, cx, cy, 30, C_WHITE, intensity * 0.55)


def draw_procedural_lightning(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                              p0: tuple[float, float], p1: tuple[float, float],
                              color, fi: int, alpha: float, jitter: float = 22.0,
                              segs: int = 10, branches: int = 2, seed_off: int = 0):
    """Crisp 30fps procedural branching high-voltage lightning arc with optical bloom."""
    if alpha <= 0.01:
        return
    rng = np.random.default_rng((fi // 2) * 97 + seed_off)
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / L, dx / L

    pts = [(x0, y0)]
    for i in range(1, segs):
        u = i / segs
        j = rng.uniform(-jitter, jitter) * math.sin(math.pi * u)
        pts.append((x0 + dx * u + nx * j, y0 + dy * u + ny * j))
    pts.append((x1, y1))

    # Glow + crisp cyan/crimson outer + white-hot core
    for i in range(len(pts) - 1):
        glow_line(gdraw, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 28, color, 0.52 * alpha)
    draw.line(pts, fill=(*color, int(195 * alpha)), width=6)
    draw.line(pts, fill=(*C_WHITE, int(252 * alpha)), width=2)

    # Secondary micro-branches
    for b in range(branches):
        bi = int(rng.integers(2, max(3, segs - 1)))
        bx, by = pts[bi]
        ang = math.atan2(dy, dx) + rng.uniform(-0.85, 0.85)
        blen = L * rng.uniform(0.14, 0.28)
        bpts = [(bx, by)]
        for k in range(1, 4):
            u = k / 3.0
            bpts.append((
                bx + math.cos(ang) * blen * u + rng.uniform(-9, 9),
                by + math.sin(ang) * blen * u + rng.uniform(-9, 9),
            ))
        draw.line(bpts, fill=(*color, int(175 * alpha)), width=3)
        draw.line(bpts, fill=(*C_WHITE, int(220 * alpha)), width=1)
        glow_line(gdraw, bpts[0][0], bpts[0][1], bpts[-1][0], bpts[-1][1], 14, color, 0.30 * alpha)


def draw_ambient_bokeh(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, act_tint):
    for x0, y0, vx, vy, r, ph, kind in AMBIENT_DUST:
        nx = (x0 + vx * t) % 1.0
        ny = (y0 + vy * t) % 1.0
        if 0.05 < ny < 0.25 and nx > 0.40:
            continue
        if 0.78 < ny < 0.87:
            continue
        tw = 0.45 + 0.55 * math.sin(t * 1.4 + ph)
        px, py = nx * W, ny * H
        col = act_tint if kind == 0 else (C_GOLD if kind == 1 else C_CYAN)
        draw.ellipse((px - r, py - r, px + r, py + r), fill=(*col, int(34 * tw)))
        if r > 4.0:
            glow_circle(gdraw, px, py, r * 3.4, col, 0.13 * tw)


def draw_progress_bar(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    x0, x1, y = 44, W - 44, 24
    px = x0 + (x1 - x0) * clamp(t / DURATION)
    draw.rounded_rectangle((x0, y, x1, y + 4), radius=2, fill=(36, 48, 66, int(145 * alpha)))
    col = C_CYAN if t < 17.3 else (C_CRIMSON if t < 74.1 else (C_EMERALD if t < 107.4 else C_GOLD))
    draw.rounded_rectangle((x0, y, max(x0 + 4, int(px)), y + 4), radius=2, fill=(*col, int(235 * alpha)))
    for ts, _ in SHOTS[1:]:
        tx = x0 + int((x1 - x0) * (ts / DURATION))
        draw.line([(tx, y - 2), (tx, y + 6)], fill=(12, 18, 28, int(220 * alpha)), width=2)
    draw.ellipse((px - 5, y - 3, px + 5, y + 7), fill=(*C_WHITE, int(250 * alpha)))
    glow_circle(gdraw, px, y + 2, 18, col, 0.55 * alpha)


def draw_transition_flare(gdraw: ImageDraw.ImageDraw, t: float):
    for ts, col in [
        (SHOTS[1][0], C_CYAN),
        (SHOTS[2][0], C_CRIMSON),
        (SHOTS[3][0], C_EMERALD),
        (SHOTS[4][0], C_GOLD),
    ]:
        dt = t - ts
        if abs(dt) < 0.22:
            p = 1.0 - abs(dt) / 0.22
            sx = W * (0.5 + (dt / 0.22) * 0.55)
            glow_line(gdraw, sx, 0, sx, H, 85, col, 0.50 * p * p)
            glow_anamorphic_flare(gdraw, sx, H * 0.48, 400 * p, col, 0.62 * p * p)


def draw_tactical_reticle(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                          cx: float, cy: float, r: float, color, alpha: float,
                          label: str = "", font=None, sonar_p: float = 1.0, label_pos: str = "above"):
    if alpha <= 0.01:
        return
    a = int(245 * alpha)
    arm = max(8.0, r * 0.34)
    x0, y0, x1, y1 = cx - r, cy - r, cx + r, cy + r
    for (px, py, dx, dy) in [
        (x0, y0, arm, arm), (x1, y0, -arm, arm),
        (x0, y1, arm, -arm), (x1, y1, -arm, -arm),
    ]:
        draw.line([(px, py), (px + dx, py)], fill=(*color, a), width=2)
        draw.line([(px, py), (px, py + dy)], fill=(*color, a), width=2)
    draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(*color, a))
    glow_circle(gdraw, cx, cy, r * 0.9, color, 0.22 * alpha)
    if 0.0 < sonar_p < 1.0:
        sr = r * (1.0 + 1.6 * sonar_p)
        draw.ellipse((cx - sr, cy - sr, cx + sr, cy + sr), outline=(*color, int(215 * (1.0 - sonar_p) * alpha)), width=2)
    if label and font is not None:
        tb = draw.textbbox((0, 0), label, font=font)
        lw, lh = tb[2] - tb[0], tb[3] - tb[1]
        lx = int(cx - lw * 0.5)
        ly = int(y1 + 8) if label_pos == "below" else int(y0 - lh - 10)
        draw.rounded_rectangle((lx - 6, ly - 3, lx + lw + 6, ly + lh + 4), radius=4,
                               fill=(10, 14, 22, int(232 * alpha)), outline=(*color, int(195 * alpha)), width=1)
        draw.text((lx, ly), label, font=font, fill=(*color, a))


# ---------------------------------------------------------------------------
# LIVE IEC 61000-4-2 HIGH-SPEED OSCILLOSCOPE HUD (V_PIN(t) + L_LOOP)
# ---------------------------------------------------------------------------
def draw_esd_oscilloscope_hud(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                              mode_title: str, l_nh: float, v_peak: float,
                              status_ok: bool, t: float, alpha: float = 1.0):
    """
    Live IEC 61000-4-2 (8 kV / 30 A / 0.8 ns) SoC Pin Voltage Oscilloscope HUD (top-right).
    Plots real-time V_PIN(t) = V_clamp + L * dI/dt + damped 1.2 GHz stub ringing vs 20 V SoC abs max!
    """
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 468, 120, 1036, 448
    a = int(255 * alpha)
    bc = C_EMERALD if status_ok else C_CRIMSON
    alert_p = 0.65 + 0.35 * math.sin(t * 7.5) if not status_ok else 0.45

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(242 * alpha)),
        outline=(*bc, int((135 + 75 * alert_p) * alpha)), width=2,
    )
    glow_line(gdraw, x0 + 20, y0, x1 - 20, y0, 18, bc, 0.32 * alert_p * alpha)

    draw.text((x0 + 18, y0 + 13), f"IEC 61000-4-2 · {mode_title}", font=fonts["hud_lbl"], fill=(*C_GOLD, int(245 * alpha)))
    badge = "PASS" if status_ok else "FAIL"
    bg = (12, 54, 38) if status_ok else (62, 16, 20)
    draw.rounded_rectangle((x1 - 88, y0 + 10, x1 - 14, y0 + 35), radius=6,
                           fill=(*bg, int(240 * alpha)), outline=(*bc, int(215 * alpha)), width=1)
    draw.text((x1 - 71, y0 + 14), badge, font=fonts["hud_sm"], fill=(*bc, a))
    glow_circle(gdraw, x1 - 51, y0 + 22, 30, bc, 0.28 * alert_p * alpha)

    # Oscilloscope plot box (0..10 ns horizontal, 0..500 V vertical)
    px0, py0, px1, py1 = x0 + 18, y0 + 48, x1 - 18, y0 + 208
    pw, ph = px1 - px0, py1 - py0
    draw.rounded_rectangle((px0, py0, px1, py1), radius=8,
                           fill=(5, 9, 15, int(238 * alpha)), outline=(34, 48, 68, int(195 * alpha)), width=1)

    # Subtle scope graticule
    for k in range(1, 4):
        gy = py0 + int(ph * k / 4)
        draw.line([(px0 + 2, gy), (px1 - 2, gy)], fill=(24, 36, 52, int(150 * alpha)), width=1)
    for k in range(1, 5):
        gx = px0 + int(pw * k / 5)
        draw.line([(gx, py0 + 2), (gx, py1 - 2)], fill=(24, 36, 52, int(150 * alpha)), width=1)

    # SoC ABS MAX 20 V dashed reference line (cleanly above 0 ns / 10 ns axis labels!)
    y_zero = py1 - 24
    y_max20 = y_zero - 14
    for dx in range(px0 + 6, px1 - 6, 14):
        draw.line([(dx, y_max20), (min(px1 - 6, dx + 7), y_max20)], fill=(*C_AMBER, int(175 * alpha)), width=1)
    draw.text((px1 - 166, y_max20 - 18), "SoC ABS MAX (20 V)", font=fonts["card_xs"], fill=(*C_AMBER, int(220 * alpha)))

    # Axis labels cleanly below waveform baseline
    draw.text((px0 + 8, py0 + 6), "V_PIN(t)  0..500 V", font=fonts["card_xs"], fill=(*C_MUTED, int(210 * alpha)))
    draw.text((px0 + 8, py1 - 17), "0 ns", font=fonts["card_xs"], fill=(*C_MUTED, int(190 * alpha)))
    draw.text((px1 - 48, py1 - 17), "10 ns", font=fonts["card_xs"], fill=(*C_MUTED, int(190 * alpha)))

    # Real-time ESD V_PIN(t) waveform (0.8 ns rise, inductive overshoot peak = v_peak, settling to 13 V clamp!)
    n_pts = 110
    pts = []
    v_overshoot = max(0.0, v_peak - 13.0)
    # Subtle animated phase jitter on ringing so scope feels alive at 30fps
    ring_ph = 0.25 * math.sin(t * 9.0)
    for i in range(n_pts):
        u = i / (n_pts - 1)
        t_ns = u * 10.0  # 0..10 ns
        if t_ns < 0.6:
            v = 0.0
        else:
            dt = t_ns - 0.6
            # Base IEC 61000-4-2 TVS clamp plateau (~13 V)
            v_base = 13.0 * (1.0 - math.exp(-dt / 0.25)) * math.exp(-dt / 24.0)
            # Inductive spike L * dI/dt (peaks right around dt = 0.8 ns!) + LC stub ringing
            spike = v_overshoot * (dt / 0.72) * math.exp(1.0 - dt / 0.72)
            ring = 0.16 * v_overshoot * math.exp(-dt * 0.65) * math.sin(dt * 4.6 + ring_ph) * clamp(dt / 0.8)
            v = max(0.0, v_base + spike + ring)
        vx = px0 + 4 + u * (pw - 8)
        vy = y_zero - clamp(v / 500.0, 0.0, 1.0) * (ph - 44)
        pts.append((vx, vy))

    # Glow trace + crisp oscilloscope beam
    for i in range(0, len(pts) - 2, 2):
        glow_line(gdraw, pts[i][0], pts[i][1], pts[i + 2][0], pts[i + 2][1], 14, bc, 0.42 * alpha)
    draw.line(pts, fill=(*bc, a), width=3)

    # Moving oscilloscope trigger dot along waveform
    dot_i = int(((t * 0.75) % 1.0) * (n_pts - 1))
    dx, dy = pts[dot_i]
    draw.ellipse((dx - 4, dy - 4, dx + 4, dy + 4), fill=(*C_WHITE, a))
    glow_circle(gdraw, dx, dy, 18, bc, 0.50 * alpha)

    # Metrics row: L_LOOP & dI/dt
    my = y0 + 220
    draw.text((x0 + 18, my), "PARASITIC L_LOOP", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 218, my), "IEC dI/dt (8 kV)", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))
    draw.text((x0 + 402, my), "TVS CLAMP", font=fonts["card_xs"], fill=(*C_MUTED, int(215 * alpha)))

    l_col = C_EMERALD if l_nh <= 1.2 else C_CRIMSON
    draw.text((x0 + 18, my + 18), f"{l_nh:.2f} nH" if l_nh < 2.0 else f"{l_nh:.1f} nH",
              font=fonts["hud_val"], fill=(*l_col, a))
    draw.text((x0 + 218, my + 18), "37.5 A/ns", font=fonts["hud_val"], fill=(*C_CYAN, a))
    draw.text((x0 + 402, my + 18), "13 V", font=fonts["hud_val"], fill=(*C_GOLD, a))

    # Footer big V_PIN headline readout
    fy = y0 + 278
    draw.line([(x0 + 18, fy - 8), (x1 - 18, fy - 8)], fill=(45, 58, 78, int(190 * alpha)), width=1)
    if status_ok:
        ftxt = f"V_PIN: {v_peak:.0f} V -> 13 V SAFE"
        rtxt = "0 mm STUB"
        rcol = C_CYAN
    elif "ANTENNA" in mode_title:
        ftxt = "EMI CROSSTALK: +28 V"
        rtxt = "FAR TVS"
        rcol = C_AMBER
    else:
        ftxt = f"V_PIN: {v_peak:.0f} V PEAK!"
        rtxt = "23x OVER MAX"
        rcol = C_AMBER
    draw.text((x0 + 18, fy + 2), ftxt, font=fonts["hud_val"], fill=(*bc, a))
    rtb = draw.textbbox((0, 0), rtxt, font=fonts["hud_sm"])
    draw.text((x1 - 18 - (rtb[2] - rtb[0]), fy + 9), rtxt, font=fonts["hud_sm"], fill=(*rcol, int(245 * alpha)))


# ---------------------------------------------------------------------------
# ACT-SPECIFIC PRO VFX RENDERERS (ESD LIGHTNING, INDUCTIVE WALL, EMI, SHUNT)
# ---------------------------------------------------------------------------
def draw_act1_esd_strike_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                             mfn, fi: int, t: float, alpha: float):
    """Act 1 PRO VFX: Live 8 kV procedural plasma arc into USB-C + traveling surge + QFN thermal breakdown."""
    if alpha <= 0.01:
        return
    p_arc = mfn(*P_S01B_ARC_TIP)
    p_qfn = mfn(*P_S01B_QFN_HOT)
    p_src = (max(0.0, p_arc[0] - 340), min(H - 60.0, p_arc[1] + 290))

    # Continuous crackling cyan-white 8 kV lightning arc feeding USB-C
    dt = t - T_STRIKE
    flash = math.exp(-max(0.0, dt) * 2.2)
    arc_a = alpha * (0.65 + 0.35 * math.sin(t * 28.0))
    draw_procedural_lightning(draw, gdraw, p_src, p_arc, C_ELECTRIC, fi, arc_a, jitter=26.0, segs=11, branches=3, seed_off=101)
    glow_circle(gdraw, p_arc[0], p_arc[1], 75 + 55 * flash, C_CYAN, (0.45 + 0.45 * flash) * alpha)
    if flash > 0.08:
        glow_anamorphic_flare(gdraw, p_arc[0], p_arc[1], 360 * flash, C_CYAN, 0.72 * flash * alpha)

    # Surge bolt racing along board from USB-C -> QFN SoC
    p_mid = mfn(0.56, 0.51)
    su = (t * 2.2) % 1.0
    if su < 0.75:
        u = su / 0.75
        sx = p_arc[0] + (p_qfn[0] - p_arc[0]) * u
        sy = p_arc[1] + (p_qfn[1] - p_arc[1]) * u
        glow_circle(gdraw, sx, sy, 34, C_CRIMSON if u > 0.5 else C_CYAN, 0.55 * alpha)

    # QFN silicon thermal die breakdown pulse & reticle (t >= 7.2s)
    if t >= 7.20:
        ah = smoothstep(7.20, 7.80, t) * alpha
        pulse = 0.68 + 0.32 * math.sin(t * 9.0)
        glow_circle(gdraw, p_qfn[0], p_qfn[1], 110, C_HEAT, 0.34 * pulse * ah)
        sonar = clamp((t - 7.45) / 0.90)
        draw_tactical_reticle(draw, gdraw, p_qfn[0], p_qfn[1], 72, C_CRIMSON, ah, sonar_p=sonar)
        dt2 = t - 7.45
        if 0.0 <= dt2 <= 0.75:
            p2 = 1.0 - dt2 / 0.75
            glow_anamorphic_flare(gdraw, p_qfn[0], p_qfn[1], 290 * p2, C_CRIMSON, 0.65 * p2 * ah)


def draw_act2_stub_inductance_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                                  fonts, mfn, fi: int, t: float, alpha: float):
    """
    Act 2 PRO VFX:
      - Laser-growing dimension brackets: 10 mm T-STUB (8 nH) & 4 mm GND + 1 VIA (4 nH)
      - Pulsing magnetic flux rings around the 12 nH stub wall blocking high-dI/dt current
      - High-voltage 30 A plasma packets bouncing off the T-stub and slamming 463 V into QFN SoC with sparks!
    """
    if alpha <= 0.01:
        return

    # 1. Laser-growing 10 mm T-Stub vertical bracket (32.4..48.5s)
    a_b1 = smoothstep(32.2, 33.0, t) * (1.0 - smoothstep(48.5, 49.5, t)) * alpha
    if a_b1 > 0.01:
        p0 = mfn(X_TSTUB - 0.048, Y_TVS_BAD + 0.020)
        p1 = mfn(X_TSTUB - 0.048, Y_MAIN_TRACE - 0.005)
        draw.line([p0, p1], fill=(*C_AMBER, int(245 * a_b1)), width=2)
        draw.line([(p0[0] - 8, p0[1]), (p0[0] + 8, p0[1])], fill=(*C_AMBER, int(245 * a_b1)), width=2)
        draw.line([(p1[0] - 8, p1[1]), (p1[0] + 8, p1[1])], fill=(*C_AMBER, int(245 * a_b1)), width=2)
        lbl = "10 mm STUB (8.0 nH)"
        tb = draw.textbbox((0, 0), lbl, font=fonts["card_xs"])
        lw = tb[2] - tb[0]
        ym = int((p0[1] + p1[1]) * 0.5)
        lx = int(p0[0] - lw - 24)
        draw.rounded_rectangle((lx - 8, ym - 13, lx + lw + 8, ym + 13), radius=6,
                               fill=(12, 16, 24, int(235 * a_b1)), outline=(*C_AMBER, int(215 * a_b1)), width=1)
        draw.text((lx, ym - 8), lbl, font=fonts["card_xs"], fill=(*C_AMBER, int(250 * a_b1)))

    # 2. Laser-growing 4 mm GND + 1 VIA horizontal bracket (35.4..48.5s)
    a_b2 = smoothstep(35.2, 36.0, t) * (1.0 - smoothstep(48.5, 49.5, t)) * alpha
    if a_b2 > 0.01:
        g0 = mfn(X_TSTUB + 0.035, Y_GND_BAD - 0.025)
        g1 = mfn(X_VIA_BAD, Y_GND_BAD - 0.025)
        draw.line([g0, g1], fill=(*C_CRIMSON, int(245 * a_b2)), width=2)
        draw.line([(g0[0], g0[1] - 8), (g0[0], g0[1] + 8)], fill=(*C_CRIMSON, int(245 * a_b2)), width=2)
        draw.line([(g1[0], g1[1] - 8), (g1[0], g1[1] + 8)], fill=(*C_CRIMSON, int(245 * a_b2)), width=2)
        lbl2 = "4 mm GND + 1 VIA (4.0 nH)"
        tb2 = draw.textbbox((0, 0), lbl2, font=fonts["card_xs"])
        lw2 = tb2[2] - tb2[0]
        xm = int((g0[0] + g1[0]) * 0.5)
        draw.rounded_rectangle((xm - lw2 // 2 - 10, int(g0[1]) - 32, xm + lw2 // 2 + 10, int(g0[1]) - 8), radius=6,
                               fill=(18, 10, 14, int(238 * a_b2)), outline=(*C_CRIMSON, int(215 * a_b2)), width=1)
        draw.text((xm - lw2 // 2, int(g0[1]) - 27), lbl2, font=fonts["card_xs"], fill=(*C_CRIMSON, int(250 * a_b2)))

    # 3. Magnetic inductance barrier rings pulsing around the 10 mm T-stub (t >= 37.5s)
    a_mag = smoothstep(37.5, 38.8, t) * alpha
    if a_mag > 0.01:
        p_t0 = mfn(X_TSTUB, 0.455)
        p_t1 = mfn(0.690, Y_GND_BAD)
        for k in range(3):
            u = (t * 1.15 + k * 0.33) % 1.0
            rx = 18 + 38 * u
            ry = 9 + 14 * u
            fa = (1.0 - u) * a_mag
            draw.ellipse((p_t0[0] - rx, p_t0[1] - ry, p_t0[0] + rx, p_t0[1] + ry),
                         outline=(*C_AMBER, int(210 * fa)), width=2)
            draw.ellipse((p_t1[0] - ry, p_t1[1] - rx * 0.7, p_t1[0] + ry, p_t1[1] + rx * 0.7),
                         outline=(*C_CRIMSON, int(195 * fa)), width=2)
        glow_line(gdraw, mfn(X_TSTUB, Y_MAIN_TRACE)[0], mfn(X_TSTUB, Y_MAIN_TRACE)[1],
                  mfn(X_TSTUB, Y_TVS_BAD)[0], mfn(X_TSTUB, Y_TVS_BAD)[1], 36, C_AMBER, 0.38 * a_mag)

    # 4. High-voltage 30 A surge racing from USB-C -> blocked by T-stub -> 463 V arc slamming QFN SoC! (t >= 41.0s)
    a_surge = smoothstep(41.0, 42.2, t) * alpha
    if a_surge > 0.01:
        p_usb = mfn(X_USBC_PIN, Y_MAIN_TRACE)
        p_jnc = mfn(X_TSTUB, Y_MAIN_TRACE)
        p_qfn = mfn(X_QFN_PIN, Y_MAIN_TRACE)

        # Continuous glowing surge path along main trace
        glow_line(gdraw, p_usb[0], p_usb[1], p_jnc[0], p_jnc[1], 24, C_CYAN, 0.38 * a_surge)
        glow_line(gdraw, p_jnc[0], p_jnc[1], p_qfn[0], p_qfn[1], 30, C_CRIMSON, 0.52 * a_surge)

        # Live lightning arc crackling along the trace into QFN SoC!
        draw_procedural_lightning(draw, gdraw, p_usb, p_jnc, C_CYAN, fi, a_surge * 0.85,
                                  jitter=10.0, segs=7, branches=1, seed_off=201)
        draw_procedural_lightning(draw, gdraw, p_jnc, p_qfn, C_CRIMSON, fi, a_surge * 0.95,
                                  jitter=14.0, segs=8, branches=2, seed_off=202)

        # Moving 30 A energy packets shooting left -> right straight into silicon!
        for k in range(3):
            u = (t * 1.65 + k * 0.33) % 1.0
            nx = X_USBC_PIN + (X_QFN_PIN - X_USBC_PIN) * u
            pp = mfn(nx, Y_MAIN_TRACE)
            col = C_CYAN if nx < X_TSTUB else C_CRIMSON
            draw.ellipse((pp[0] - 8, pp[1] - 8, pp[0] + 8, pp[1] + 8), fill=(*C_WHITE, int(250 * a_surge)))
            glow_circle(gdraw, pp[0], pp[1], 32, col, 0.55 * a_surge)

        # Crimson breakdown sparks exploding at QFN input pin (t >= 44.3s)
        a_hit = smoothstep(44.2, 44.6, t) * a_surge
        if a_hit > 0.01:
            glow_circle(gdraw, p_qfn[0], p_qfn[1], 68, C_CRIMSON, 0.42 * a_hit)
            for dx, dy, ph, dist, rad in QFN_SPARKS:
                su = (t * 2.1 + ph) % 1.0
                sx = p_qfn[0] + abs(dx) * dist * su
                sy = p_qfn[1] + dy * dist * su
                fa = (1.0 - su) * a_hit
                draw.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=(255, 220, 175, int(245 * fa)))
                if rad > 3.0:
                    glow_circle(gdraw, sx, sy, rad * 3.0, C_CRIMSON, 0.25 * fa)
            dt = t - 44.50
            if 0.0 <= dt <= 0.85:
                p = 1.0 - dt / 0.85
                glow_anamorphic_flare(gdraw, p_qfn[0], p_qfn[1], 300 * p, C_CRIMSON, 0.65 * p * a_hit)


def draw_act3_antenna_emi_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                              fonts, mfn, fi: int, t: float, alpha: float):
    """
    Act 3 PRO VFX:
      - 30 A @ 0.8 ns current surging across the entire PCB width toward the misplaced far-right TVS
      - Expanding concentric EM radiation waves coupling into parallel CLK & RESET neighbor traces
      - Induced crosstalk glitch spikes flashing on adjacent traces!
    """
    if alpha <= 0.01:
        return
    p_l = mfn(0.185, Y_S03_MAIN)
    p_r = mfn(0.765, Y_S03_MAIN)

    # Active 30 A antenna surge across full board
    glow_line(gdraw, p_l[0], p_l[1], p_r[0], p_r[1], 28, C_CRIMSON, 0.48 * alpha)
    draw_procedural_lightning(draw, gdraw, p_l, p_r, C_AMBER, fi, alpha * 0.88, jitter=11.0, segs=12, branches=2, seed_off=303)

    # Expanding EM radiation arcs along 3 points of the long trace!
    a_emi = smoothstep(59.5, 61.0, t) * alpha
    if a_emi > 0.01:
        for idx, nx in enumerate((0.32, 0.48, 0.64)):
            pc = mfn(nx, Y_S03_MAIN)
            for k in range(3):
                u = (t * 1.15 + k * 0.33 + idx * 0.14) % 1.0
                rx = 22 + 95 * u
                ry = 14 + 108 * u
                fa = (1.0 - u) * a_emi
                draw.ellipse((pc[0] - rx, pc[1] - ry, pc[0] + rx, pc[1] + ry),
                             outline=(*C_CRIMSON, int(205 * fa)), width=2)
                if k == 0:
                    glow_circle(gdraw, pc[0], pc[1], 45, C_HEAT, 0.22 * a_emi)

        # Crosstalk glitch highlights on parallel CLK (top) & RESET (bottom) traces
        for ny_v, lbl, x_pos, lpos in [
            (Y_S03_CLK, "CLK +28V GLITCH", 0.38, "above"),
            (Y_S03_RST, "RESET +24V GLITCH", 0.58, "below"),
        ]:
            pv0 = mfn(0.24, ny_v)
            pv1 = mfn(0.73, ny_v)
            fl = 0.50 + 0.50 * math.sin(t * 14.0 + x_pos * 10.0)
            draw.line([pv0, pv1], fill=(*C_CRIMSON, int(195 * fl * a_emi)), width=3)
            glow_line(gdraw, pv0[0], pv0[1], pv1[0], pv1[1], 18, C_CRIMSON, 0.30 * fl * a_emi)
            pt = mfn(x_pos, ny_v)
            draw_tactical_reticle(draw, gdraw, pt[0], pt[1], 24, C_AMBER, a_emi * 0.92,
                                  label=lbl if t > 62.5 else "", font=fonts["card_xs"], label_pos=lpos)


def draw_act4_laser_split_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                              fonts, split_x: int, t: float, alpha: float):
    """Act 4 PRO VFX: Holographic Emerald Laser-Plasma Split-Scanner + Anamorphic Flare + 32 Sparks."""
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 605, 1300

    glow_line(gdraw, split_x, y_top, split_x, y_bot, 64, C_EMERALD, 0.78 * alpha)
    glow_line(gdraw, split_x, y_top, split_x, y_bot, 20, C_WHITE, 0.52 * alpha)
    glow_anamorphic_flare(gdraw, split_x, 960, 290, C_EMERALD, 0.62 * alpha)

    for ny, ph, dx_max, dy_max, rad in LASER_SPARKS:
        u = (t * 1.45 + ph) % 1.0
        sx = split_x - u * dx_max
        sy = ny * H + u * dy_max
        if 15 < sx < split_x - 2:
            fade = math.sin(math.pi * u) * alpha
            col = C_WHITE if u < 0.25 else (C_EMERALD if u < 0.70 else C_CYAN)
            draw.ellipse((sx - rad, sy - rad, sx + rad, sy + rad), fill=(*col, int(245 * fade)))
            if rad > 3.2:
                glow_circle(gdraw, sx, sy, rad * 3.4, C_EMERALD, 0.28 * fade)

    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_EMERALD, int(130 * alpha)), width=12)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*C_WHITE, a), width=3)

    cy = 638
    draw.ellipse((split_x - 22, cy - 22, split_x + 22, cy + 22),
                 fill=(10, 22, 26, int(245 * alpha)), outline=(*C_EMERALD, a), width=2)
    glow_circle(gdraw, split_x, cy, 38, C_EMERALD, 0.42 * alpha)
    draw.polygon([(split_x - 11, cy), (split_x - 4, cy - 6), (split_x - 4, cy + 6)], fill=(*C_EMERALD, a))
    draw.polygon([(split_x + 11, cy), (split_x + 4, cy - 6), (split_x + 4, cy + 6)], fill=(*C_EMERALD, a))

    left_lbl = "FLOW-THROUGH · 0.6 nH"
    right_lbl = "10 mm T-STUB · 12 nH"
    ltb = draw.textbbox((0, 0), left_lbl, font=fonts["card_s"])
    lw = ltb[2] - ltb[0]
    lx1 = split_x - 28
    lx0 = max(24, lx1 - lw - 24)
    if lx1 - lx0 > 45:
        draw.rounded_rectangle((lx0, cy - 17, lx1, cy + 17), radius=8,
                               fill=(8, 26, 20, int(238 * alpha)), outline=(*C_EMERALD, int(220 * alpha)), width=1)
        draw.text((lx0 + 12, cy - 9), left_lbl, font=fonts["card_s"], fill=(*C_EMERALD, a))

    rtb = draw.textbbox((0, 0), right_lbl, font=fonts["card_s"])
    rw = rtb[2] - rtb[0]
    rx0 = split_x + 28
    rx1 = min(W - 24, rx0 + rw + 24)
    if rx1 - rx0 > 45:
        draw.rounded_rectangle((rx0, cy - 17, rx1, cy + 17), radius=8,
                               fill=(28, 12, 15, int(238 * alpha)), outline=(*C_CRIMSON, int(205 * alpha)), width=1)
        draw.text((rx0 + 12, cy - 9), right_lbl, font=fonts["card_s"], fill=(*C_CRIMSON, a))


def draw_act4_safe_shunt_vfx(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw,
                             mfn, fi: int, t: float, alpha: float):
    """
    Act 4 Post-Slider PRO VFX:
      - Emerald healing lock-in pulse right when Flow-Through TVS completes (86.90s)
      - 30 A ESD strike hits USB-C -> enters 0 mm Flow-Through TVS -> drains straight into 4 gold GND vias!
      - Calm emerald clamped signal (<= 13 V) flowing safely into QFN SoC!
    """
    if alpha <= 0.01:
        return
    p_usb = mfn(X_USBC_PIN, Y_MAIN_TRACE)
    p_tvs = mfn(X_TVS_GOOD, Y_MAIN_TRACE)
    p_qfn = mfn(X_QFN_PIN, Y_MAIN_TRACE)

    # 1. Healing Lock-In Wave (86.90..88.80s)
    dt = t - 86.90
    if 0.0 <= dt <= 1.85:
        p = dt / 1.85
        r = 55 + 310 * ease_in_out_cubic(p)
        wa = (1.0 - p) * alpha
        draw.ellipse((p_tvs[0] - r, p_tvs[1] - r, p_tvs[0] + r, p_tvs[1] + r),
                     outline=(*C_EMERALD, int(235 * wa)), width=3)
        glow_circle(gdraw, p_tvs[0], p_tvs[1], 110 * (1.0 - 0.3 * p), C_EMERALD, 0.32 * wa)
        glow_anamorphic_flare(gdraw, p_tvs[0], p_tvs[1], 320 * wa, C_EMERALD, 0.55 * wa)

    # 2. Safe 30 A ESD Strike entering USB-C -> shunted straight into the 4 direct GND vias!
    draw_procedural_lightning(draw, gdraw, p_usb, p_tvs, C_CYAN, fi, alpha * 0.90,
                              jitter=7.0, segs=5, branches=1, seed_off=404)
    glow_line(gdraw, p_usb[0], p_usb[1], p_tvs[0], p_tvs[1], 24, C_CYAN, 0.42 * alpha)

    # Shunt energy streams pouring from Flow-Through TVS into all 4 gold GND vias!
    for idx, (vx, vy) in enumerate(GOOD_VIAS):
        pv = mfn(vx, vy)
        u = (t * 1.85 + idx * 0.25) % 1.0
        px = p_tvs[0] + (pv[0] - p_tvs[0]) * u
        py = p_tvs[1] + (pv[1] - p_tvs[1]) * u
        draw.line([p_tvs, pv], fill=(*C_EMERALD, int(170 * alpha)), width=3)
        draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(*C_WHITE, int(245 * alpha)))
        # Sinking vortex ring into L2 GND plane at each via!
        vr = 10 + 18 * (1.0 - u)
        draw.ellipse((pv[0] - vr, pv[1] - vr, pv[0] + vr, pv[1] + vr),
                     outline=(*C_EMERALD, int(215 * u * alpha)), width=2)
        glow_circle(gdraw, pv[0], pv[1], 24, C_EMERALD, 0.30 * alpha)

    # 3. Clean calm protected emerald signal reaching QFN SoC (<= 13 V!)
    draw.line([p_tvs, p_qfn], fill=(*C_EMERALD, int(195 * alpha)), width=4)
    glow_line(gdraw, p_tvs[0], p_tvs[1], p_qfn[0], p_qfn[1], 18, C_EMERALD, 0.26 * alpha)
    for k in range(2):
        su = (t * 0.90 + k * 0.50) % 1.0
        sx = p_tvs[0] + (p_qfn[0] - p_tvs[0]) * su
        sy = p_tvs[1]
        draw.ellipse((sx - 5, sy - 5, sx + 5, sy + 5), fill=(*C_EMERALD, int(240 * alpha)))
        glow_circle(gdraw, sx, sy, 20, C_EMERALD, 0.32 * alpha)


# ---------------------------------------------------------------------------
# UI, CALLOUTS, KINETIC SUBTITLES, DESIGN RULE & OUTRO
# ---------------------------------------------------------------------------
def draw_brand_corner(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts, t: float, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    cx, cy = 68, 76
    pulse = 0.72 + 0.28 * math.sin(t * 2.4)
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, a), width=2)
    draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(*C_GOLD, a))
    glow_circle(gdraw, cx, cy, 24, C_GOLD, 0.30 * pulse * alpha)
    draw.text((92, 60), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((93, 94), "EMC & ESD · TVS ROUTING", font=fonts["tag"], fill=(*C_MUTED, int(215 * alpha)))


def draw_callout(draw: ImageDraw.ImageDraw, gdraw: ImageDraw.ImageDraw, fonts,
                 anchor, box_pos, title, sub, accent, alpha=1.0, align="left"):
    if alpha <= 0.01:
        return
    ax, ay = anchor
    slide = (1.0 - ease_out_back(alpha)) * (16 if align == "left" else -16)
    bx, by = box_pos[0] + slide, box_pos[1]
    tb1 = draw.textbbox((0, 0), title, font=fonts["card_t"])
    tb2 = draw.textbbox((0, 0), sub, font=fonts["card_s"])
    tw = max(tb1[2] - tb1[0], tb2[2] - tb2[0])
    bw = tw + 34
    bh = 66
    if align == "right":
        bx = bx - bw

    ex = bx + bw if ax > bx + bw else (bx if ax < bx else bx + bw * 0.5)
    ey = by + bh * 0.5
    elbow_x = ex + (18 if ax > ex else -18)
    draw.line([(ax, ay), (elbow_x, ey), (ex, ey)], fill=(*accent, int(220 * alpha)), width=2)
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), outline=(*accent, int(195 * alpha)), width=2)
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(*accent, int(252 * alpha)))
    glow_circle(gdraw, ax, ay, 22, accent, 0.36 * alpha)

    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh), radius=10,
        fill=(*C_PANEL_BG, int(234 * alpha)), outline=(*accent, int(160 * alpha)), width=1,
    )
    draw.rectangle((bx + 2, by + 10, bx + 6, by + bh - 10), fill=(*accent, int(250 * alpha)))
    glow_line(gdraw, bx + 4, by + 10, bx + 4, by + bh - 10, 14, accent, 0.28 * alpha)
    draw.text((bx + 18, by + 9), title, font=fonts["card_t"], fill=(*C_WHITE, int(252 * alpha)))
    draw.text((bx + 18, by + 39), sub, font=fonts["card_s"], fill=(*accent, int(242 * alpha)))


# 100% synced to verified voice-00 RMS bursts!
SUBTITLES = [
    # Shot 0 (0.00..17.30s)
    (0.05,  4.30,  [("You placed an expensive ", C_WHITE), ("TVS diode", C_GOLD), ("\nright beside your USB-C port.", C_WHITE)]),
    (4.65,  10.80, [("Hit it with an ", C_WHITE), ("8 kV ESD strike", C_CYAN), (" — and your\n$20 processor ", C_WHITE), ("dies on the first zap.", C_CRIMSON)]),
    (10.90, 16.40, [("Why? A ", C_WHITE), ("10 mm routing stub", C_AMBER), (" just turned\nyour protection diode into an ", C_WHITE), ("open circuit.", C_CRIMSON)]),

    # Shot 1 (17.30..56.50s)
    (17.30, 23.80, [("An ", C_WHITE), ("IEC 61000-4-2 Level 4", C_CYAN), (" contact strike\ninjects ", C_WHITE), ("30 A in 0.8 nanoseconds", C_GOLD), (" —", C_WHITE)]),
    (24.00, 26.80, [("that's ", C_WHITE), ("37.5 amps per nanosecond.", C_AMBER)]),
    (27.35, 32.25, [("Every millimeter of PCB trace adds\nroughly ", C_WHITE), ("0.8 nH of inductance.", C_GOLD)]),
    (32.70, 40.60, [("A ", C_WHITE), ("10 mm T-stub", C_AMBER), (" + 4 mm ground trace +\n1 via adds ", C_WHITE), ("12 nanohenries.", C_CRIMSON)]),
    (41.00, 51.60, [("12 nH × 37.5 A/ns = a ", C_WHITE), ("450 V inductive spike", C_CRIMSON), ("\nright across your TVS diode —", C_WHITE)]),
    (51.70, 55.80, [("slamming ", C_WHITE), ("463 volts", C_CRIMSON), (" straight into your silicon.", C_WHITE)]),

    # Shot 2 (56.50..74.10s)
    (56.50, 61.50, [("Placing the TVS next to the processor\ninstead of the connector is ", C_WHITE), ("just as fatal.", C_CRIMSON)]),
    (62.00, 67.40, [("That ", C_WHITE), ("30 A sub-nanosecond surge", C_AMBER), (" races across\nthe board like a ", C_WHITE), ("transmitting antenna —", C_CRIMSON)]),
    (67.55, 73.20, [("coupling violent voltage spikes into\nadjacent ", C_WHITE), ("clocks, reset lines, and rails.", C_AMBER)]),

    # Shot 3 (74.10..107.40s)
    (74.10, 76.70, [("The fix is ", C_WHITE), ("flow-through ESD routing.", C_EMERALD)]),
    (77.10, 85.20, [("Place the TVS within ", C_WHITE), ("2 mm of the port", C_GOLD), ("\nand route ", C_WHITE), ("straight through the pads (0 mm stub).", C_EMERALD)]),
    (85.75, 91.20, [("Drop ", C_WHITE), ("multiple direct GND vias", C_CYAN), (" beside the\nground pad into the solid L2 plane.", C_WHITE)]),
    (91.75, 98.90, [("Loop inductance collapses ", C_WHITE), ("20x", C_EMERALD), (" —\ndown to just ", C_WHITE), ("0.6 nanohenries.", C_EMERALD)]),
    (99.00, 106.80, [("The 463 V spike drops to ", C_WHITE), ("35 V -> 13 V clamp,", C_EMERALD), ("\nshunting the full 30 A strike safely to GND.", C_WHITE)]),

    # Shot 4 (107.40..120.00s)
    (107.40, 115.90, [("Always place TVS diodes at the connector with\n", C_WHITE), ("0 mm flow-through traces & direct GND vias.", C_EMERALD)]),
    (116.15, 119.30, [("Follow ", C_WHITE), ("SMT Insider", C_GOLD), (" for more hardware engineering.", C_WHITE)]),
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
    by = 1585 - total_h // 2 + y_slide
    draw.rounded_rectangle(
        (cx - max_w // 2 - 28, by - 18, cx + max_w // 2 + 28, by + total_h + 18),
        radius=16, fill=(6, 10, 16, int(206 * alpha)),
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
    p_in = smoothstep(107.55, 108.35, t)
    p_out = 1.0 - smoothstep(115.10, 115.75, t)
    a_card = p_in * p_out
    if a_card <= 0.01:
        return
    y_off = int(round((1.0 - ease_out_back(p_in)) * 32))
    x0, y0, x1, y1 = 64, 182 + y_off, 1016, 650 + y_off

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(242 * a_card)),
        outline=(*C_GOLD, int(175 * a_card)), width=2,
    )
    glow_line(gdraw, x0 + 30, y0, x1 - 30, y0, 20, C_GOLD, 0.30 * a_card)

    for ts in (108.7, 113.3):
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

    draw.rectangle((x0 + 26, y0 + 28, x0 + 32, y0 + 132), fill=(*C_GOLD, int(250 * a_card)))
    draw.text((x0 + 50, y0 + 28), "DESIGN RULE · ESD / TVS LAYOUT (IEC 61000-4-2)", font=fonts["rule_k"], fill=(*C_GOLD, int(242 * a_card)))
    draw.text((x0 + 50, y0 + 62), "Never Route TVS Diodes on a Stub", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (108.90, "Place TVS <= 2 mm from connector pins (never near SoC)"),
        (110.80, "Use 0 mm stub flow-through traces straight through pads"),
        (112.70, "Stitch multiple direct GND vias into solid L2 GND plane"),
    ]
    by = y0 + 150
    for bt, btxt in bullets:
        pb = smoothstep(bt, bt + 0.42, t)
        ab = pb * a_card
        if ab > 0.01:
            bx_s = int(round((1.0 - ease_out_back(pb)) * -22))
            draw.ellipse((x0 + 50 + bx_s, by + 10, x0 + 60 + bx_s, by + 20), fill=(*C_EMERALD, int(250 * ab)))
            glow_circle(gdraw, x0 + 55 + bx_s, by + 15, 22, C_EMERALD, 0.42 * ab)
            draw.text((x0 + 76 + bx_s, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(250 * ab)))
        by += 54

    am = smoothstep(113.30, 113.95, t) * a_card
    if am > 0.01:
        my = y0 + 336
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(195 * am)), width=1)
        draw.text((x0 + 44, my), "10mm STUB: 12 nH / 463 V", font=fonts["rule_m"], fill=(*C_CRIMSON, int(248 * am)))
        draw.text((x0 + 392, my), "FLOW-THROUGH: 0.6 nH / 35 V", font=fonts["rule_m"], fill=(*C_EMERALD, int(248 * am)))
        draw.rounded_rectangle((x1 - 178, my - 7, x1 - 36, my + 32), radius=8,
                               fill=(14, 58, 42, int(240 * am)), outline=(*C_EMERALD, int(230 * am)), width=1)
        draw.text((x1 - 160, my), "IEC PASS", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        glow_circle(gdraw, x1 - 107, my + 12, 50, C_EMERALD, 0.34 * am)
        draw.text((x0 + 44, my + 48), "IEC 61000-4-2 LEVEL 4 (8 kV CONTACT) · 30 A / 0.8 ns · dI/dt = 37.5 A/ns",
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
    bw = tb[2] - tb[0]
    draw.text((cx - bw // 2, cy - 54), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(255 * a)))
    sub = "EMC & ESD HARDWARE ENGINEERING"
    stb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = stb[2] - stb[0]
    draw.rounded_rectangle((cx - sw // 2 - 22, cy + 28, cx + sw // 2 + 22, cy + 72), radius=10,
                           fill=(10, 16, 26, int(228 * a)), outline=(*C_GOLD, int(185 * a)), width=1)
    draw.text((cx - sw // 2, cy + 38), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(248 * a)))


# ---------------------------------------------------------------------------
# MASTER FRAME RENDERER (Cinema-Interactive v5.5 PRO VFX)
# ---------------------------------------------------------------------------
def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> np.ndarray:
    t = fi / FPS
    shx, shy, pz, ca_px = compute_camera_shake(t)

    if t < SHOTS[0][1]:
        u = clamp(t / SHOTS[0][1])
        z = 1.0 + 0.042 * u + pz
        px, py = -0.005 * u + shx, 0.004 * u + shy
        a_arr, mfn = kb_crop(scenes["s01a"], z, px, py)
        if t >= T_STRIKE:
            b_arr, _ = kb_crop(scenes["s01b"], z, px, py)
            p_st = smoothstep(T_STRIKE, T_STRIKE + 0.14, t)
            base = np.clip(a_arr.astype(np.float32) * (1.0 - p_st) + b_arr.astype(np.float32) * p_st, 0, 255).astype(np.uint8)
        else:
            base = a_arr
        sx = 0
        act_tint = C_CYAN

    elif t < SHOTS[1][1]:
        u = clamp((t - SHOTS[1][0]) / (SHOTS[1][1] - SHOTS[1][0]))
        z = 1.0 + 0.026 * u + pz
        base, mfn = kb_crop(scenes["s02a"], z, shx, shy)
        sx = 0
        act_tint = C_AMBER

    elif t < SHOTS[2][1]:
        u = clamp((t - SHOTS[2][0]) / (SHOTS[2][1] - SHOTS[2][0]))
        z = 1.0 + 0.032 * u + pz
        base, mfn = kb_crop(scenes["s03"], z, shx, shy)
        sx = 0
        act_tint = C_CRIMSON

    elif t < SHOTS[3][1]:
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.026 * u + pz
        if t < T_SLIDER_0:
            base, mfn = kb_crop(scenes["s02a"], z, shx, shy)
            sx = 0
        elif t < T_SLIDER_1:
            a_old, mfn = kb_crop(scenes["s02a"], z, shx, shy)
            a_new, _ = kb_crop(scenes["s02b"], z, shx, shy)
            p_sl = ease_in_out_cubic((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0))
            sx = int(round(W * p_sl))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
        else:
            base, mfn = kb_crop(scenes["s02b"], z, shx, shy)
            sx = W
        act_tint = C_EMERALD

    else:
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.038 * u + pz
        base, mfn = kb_crop(scenes["s04"], z, -0.005 * u + shx, 0.005 * u + shy)
        sx = 0
        act_tint = C_GOLD

    if ca_px > 0:
        base = apply_chromatic_aberration(base, ca_px)

    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    glow_im = Image.new("RGB", (GW, GH), (0, 0, 0))
    gdraw = ImageDraw.Draw(glow_im, "RGB")

    draw_ambient_bokeh(draw, gdraw, t, act_tint)
    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_progress_bar(draw, gdraw, t, alpha=a_brand)
    draw_brand_corner(draw, gdraw, fonts, t, alpha=a_brand)

    # ---------------- SHOT 0: USB-C HERO -> 8 kV ESD LIGHTNING STRIKE + QFN DIE MELTDOWN ----------------
    if t < SHOTS[0][1]:
        a0 = smoothstep(0.35, 0.95, t) * (1.0 - smoothstep(16.75, 17.25, t))

        if 0.8 <= t <= 4.6:
            su = (t - 0.8) / 3.8
            sp = mfn(0.22 + 0.56 * su, 0.52)
            glow_anamorphic_flare(gdraw, sp[0], sp[1], 190, C_GOLD, 0.42 * math.sin(math.pi * su))

        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(0.22, 0.50), box_pos=(66, 236),
            title="USB-C PORT + TVS DIODE",
            sub="RATED 15 kV · YET SILICON STILL DIES",
            accent=C_GOLD, alpha=a0,
        )

        if t >= T_STRIKE:
            a_st = smoothstep(T_STRIKE, T_STRIKE + 0.18, t) * a0
            draw_act1_esd_strike_vfx(draw, gdraw, mfn, fi, t, a_st)
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(*P_S01B_ARC_TIP), box_pos=(66, 1340),
                title="8 kV IEC 61000-4-2 STRIKE",
                sub="30 A PEAK · 0.8 ns RISE (37.5 A/ns)",
                accent=C_CYAN, alpha=a_st,
            )
        if t >= 7.45:
            a_die = smoothstep(7.45, 8.10, t) * a0
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(*P_S01B_QFN_HOT), box_pos=(1014, 340),
                title="SILICON GATE BLOWN",
                sub="463 V SPIKE BYPASSED TVS",
                accent=C_CRIMSON, alpha=a_die, align="right",
            )

    # ---------------- SHOT 1: 10 mm T-STUB INDUCTANCE PHYSICS (12 nH * 37.5 A/ns = 450 V -> 463 V!) ----------------
    elif t < SHOTS[1][1]:
        a1 = smoothstep(17.50, 18.10, t) * (1.0 - smoothstep(55.95, 56.45, t))

        # Progressive inductance climb as narrator adds 10 mm stub (8 nH) + 4 mm GND/via (4 nH) -> 12 nH!
        p_l1 = smoothstep(32.5, 35.0, t)
        p_l2 = smoothstep(35.5, 39.5, t)
        l_now = 0.6 + 7.4 * p_l1 + 4.0 * p_l2
        v_now = 13.0 + l_now * 37.5

        draw_esd_oscilloscope_hud(
            draw, gdraw, fonts,
            mode_title="10 mm T-STUB",
            l_nh=l_now, v_peak=v_now,
            status_ok=False, t=t, alpha=smoothstep(18.0, 18.8, t) * a1,
        )

        draw_act2_stub_inductance_vfx(draw, gdraw, fonts, mfn, fi, t, a1)

        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(X_TSTUB, Y_TVS_BAD), box_pos=(60, 266),
            title="10 mm T-STUB + 1 VIA",
            sub="12.0 nH -> 450 V WALL",
            accent=C_AMBER, alpha=smoothstep(32.6, 33.4, t) * a1,
        )
        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(X_QFN_PIN, Y_MAIN_TRACE), box_pos=(1014, 1345),
            title="463 V INTO SoC PIN!",
            sub="V = L * dI/dt (23x OVER 20 V MAX)",
            accent=C_CRIMSON, alpha=smoothstep(44.2, 45.0, t) * a1, align="right",
        )

    # ---------------- SHOT 2: PLACEMENT TRAP (TVS NEAR SoC -> 30 A TRANSMITTING ANTENNA) ----------------
    elif t < SHOTS[2][1]:
        a2 = smoothstep(56.70, 57.30, t) * (1.0 - smoothstep(73.55, 74.05, t))
        draw_esd_oscilloscope_hud(
            draw, gdraw, fonts,
            mode_title="EMI ANTENNA",
            l_nh=14.0, v_peak=410.0,
            status_ok=False, t=t, alpha=a2,
        )
        draw_act3_antenna_emi_vfx(draw, gdraw, fonts, mfn, fi, t, a2)

        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(0.768, Y_S03_MAIN), box_pos=(60, 266),
            title="TVS PLACED TOO FAR",
            sub="30 A RUNS FULL PCB WIDTH",
            accent=C_CRIMSON, alpha=a2,
        )
        draw_callout(
            draw, gdraw, fonts,
            anchor=mfn(0.48, Y_S03_RST), box_pos=(66, 1345),
            title="INDUCTIVE EMI CROSSTALK",
            sub="COUPLES SPIKES INTO CLK, RESET & RAILS",
            accent=C_AMBER, alpha=smoothstep(61.5, 62.4, t) * a2,
        )

    # ---------------- SHOT 3: HOLOGRAPHIC EMERALD LASER-PLASMA FLOW-THROUGH SPLIT-SCANNER ----------------
    elif t < SHOTS[3][1]:
        a3 = smoothstep(74.30, 74.90, t) * (1.0 - smoothstep(106.85, 107.35, t))
        p_sl = ease_in_out_cubic(clamp((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0)))

        l_now = 12.0 + (0.60 - 12.0) * p_sl
        v_now = 463.0 + (35.0 - 463.0) * p_sl

        draw_esd_oscilloscope_hud(
            draw, gdraw, fonts,
            mode_title="FLOW-THROUGH TVS" if p_sl > 0.5 else "10 mm T-STUB",
            l_nh=l_now, v_peak=v_now,
            status_ok=(p_sl > 0.55), t=t, alpha=a3,
        )

        if T_SLIDER_0 <= t <= T_SLIDER_1:
            a_bar = smoothstep(T_SLIDER_0, T_SLIDER_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER_1 - 0.25, T_SLIDER_1, t))
            draw_act4_laser_split_vfx(draw, gdraw, fonts, sx, t, a_bar)

        if t > T_SLIDER_1 - 0.35:
            a_ok = smoothstep(T_SLIDER_1 - 0.35, T_SLIDER_1 + 0.45, t) * a3
            draw_act4_safe_shunt_vfx(draw, gdraw, mfn, fi, t, a_ok)

            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(X_TVS_GOOD, Y_MAIN_TRACE), box_pos=(60, 266),
                title="0 mm FLOW-THROUGH TVS",
                sub="<= 2 mm FROM USB-C · 0.6 nH",
                accent=C_EMERALD, alpha=a_ok,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(0.314, 0.552), box_pos=(60, 1345),
                title="4x DIRECT GND MICRO-VIAS",
                sub="30 A SHUNTED STRAIGHT TO L2 GND",
                accent=C_CYAN, alpha=smoothstep(88.2, 89.0, t) * a_ok,
            )
            draw_callout(
                draw, gdraw, fonts,
                anchor=mfn(X_QFN_PIN, Y_MAIN_TRACE), box_pos=(1014, 1345),
                title="SoC SAFE: 13 V CLAMP",
                sub="35 V <1 ns TRANSIENT · 20x LOWER L",
                accent=C_EMERALD, alpha=smoothstep(94.5, 95.4, t) * a_ok, align="right",
            )

    # ---------------- SHOT 4: GLASS-SHEEN DESIGN RULE & GOLDEN ANAMORPHIC OUTRO ----------------
    else:
        draw_design_rule_card(draw, gdraw, fonts, t)
        draw_centered_outro(draw, gdraw, fonts, t)

    draw_transition_flare(gdraw, t)
    draw_subtitle(draw, gdraw, fonts, t)

    # Multi-scale 1/4-res Additive Optical Bloom composite
    glow_soft = glow_im.filter(ImageFilter.GaussianBlur(radius=7.5)).resize((W, H), Image.BILINEAR)
    glow_core = glow_im.filter(ImageFilter.GaussianBlur(radius=2.2)).resize((W, H), Image.BILINEAR)
    bloom = np.array(glow_soft, dtype=np.float32) * 0.85 + np.array(glow_core, dtype=np.float32) * 0.45

    ov = np.array(overlay, dtype=np.float32)
    a = ov[:, :, 3:4] / 255.0
    comp = base.astype(np.float32) + bloom
    out = comp * (1.0 - a) + ov[:, :, :3] * a + bloom * 0.16 * a
    return np.clip(out, 0, 255).astype(np.uint8)


def load_all_scenes() -> dict:
    return {
        "s01a": fit_frame(SCENES_DIR / "s01a_esd_hero.png"),
        "s01b": fit_frame(SCENES_DIR / "s01b_esd_strike.png"),
        "s02a": fit_frame(SCENES_DIR / "s02a_esd_bad_stub.png"),
        "s02b": fit_frame(SCENES_DIR / "s02b_esd_good_flowthrough.png"),
        "s03":  fit_frame(SCENES_DIR / "s03_esd_antenna_crosstalk.png"),
        "s04":  fit_frame(SCENES_DIR / "s04_esd_clean_board.png"),
    }


def run_preview():
    out_dir = Path("/tmp/esd_vfx_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    key_frames = [
        ("01_s01a_hero",        2.40),
        ("02_s01b_strike",      5.45),
        ("03_s01b_die_blown",   9.20),
        ("04_s02a_brackets",   37.20),
        ("05_s02a_463v_arc",   44.75),
        ("06_s03_antenna_emi", 65.50),
        ("07_s02_laser_mid",   82.60),
        ("08_s02b_lockin",     87.25),
        ("09_s02b_safe_shunt", 98.50),
        ("10_act5_rule_sheen", 113.80),
        ("11_transition_cut",  74.12),
        ("12_outro_flare",    117.80),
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
    sp = out_dir / "sheet_12_esd_vfx.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering PRO Cinema Sound Design + voice-00 (-14.0 LUFS, {DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading Midnight-Blue ESD/TVS scenes & streaming {N_FRAMES} PRO VFX frames...")
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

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
    for fi in range(N_FRAMES):
        fr = render_frame(fi, scenes, fonts, vig)
        proc.stdin.write(fr.tobytes())
        if (fi + 1) % 250 == 0 or fi == N_FRAMES - 1:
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
    ap.add_argument("--preview", action="store_true", help="Render 12 PRO VFX keyframe previews + 6x2 contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
