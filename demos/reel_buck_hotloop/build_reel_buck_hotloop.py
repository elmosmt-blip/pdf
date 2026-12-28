#!/usr/bin/env python3
"""
SMTInsider Reel #8 — Buck Converter Hot Loop & SW Node Ringing (Cinema-Interactive v5)
======================================================================================
Exact verified Power Integrity & EMI physics:
  - Synchronous Buck: Vin = 24 V, Vout = 5 V, Iout = 6 A, f_sw = 500 kHz, t_r = 4 ns -> dI/dt = 1.5 A/ns
  - BAD Hot Loop (input cap 12 mm away, long thin traces, no local PGND vias):
      * L_loop = 14.0 nH
      * Inductive spike: V_spike = L * dI/dt = 14.0 nH * 1.5 A/ns = +21.0 V
      * Switch-node peak: V_SW = 24.0 + 21.0 = 45.0 V (exceeds 30 V FET Abs Max!)
      * Parasitic ringing (C_oss = 180 pF): f_ring = 1 / (2*pi*sqrt(L*C_oss)) = 100 MHz
  - Hidden Traps:
      * Oversized SW copper polygon radiates high-dV/dt E-field onto adjacent bottom FB trace
      * MLCC DC Bias Derating: 10 uF 25V 0805 X5R at 24V DC loses -72% -> 2.8 uF eff
        (input voltage ripple jumps 3.6x: 198 mV -> 707 mV!)
  - PRO Low-EMI Fix (0402/1210 50V X7R MLCC hugging VIN/PGND + dense PGND via fence to L2 GND):
      * L_loop drops 7.8x: 14.0 nH -> 1.8 nH
      * V_spike drops: +21.0 V -> +2.7 V  (V_SW peak = 26.7 V, safely below 30 V Abs Max!)
      * Radiated EMI drops: -17.8 dB (~18 dB!)
      * 2x 10 uF 50V X7R 1210 (16 uF eff at 24V) slashes input ripple to 124 mV
      * Compact SW bridge + quiet FB routed along clean top perimeter

Cinema-Interactive v5 Locked Standard (demos/SMTINSIDER_PRODUCTION_STANDARD.md):
  - 100% Unified Glossy Midnight-Blue PCB aesthetic across all 6 studio 3D scenes
  - Live Real-Time Oscilloscope SW-Node Waveform HUD (45.0 V 100 MHz ringing -> 26.7 V clean)
  - Interactive Pixel-Aligned Split-Scanner (BAD 14 nH Buck -> PRO 1.8 nH Low-EMI Buck)
  - Locked voice-00 narration + tactile SFX mastered via 2-pass EBU R128 (-14.0 LUFS, TP <= -1.1 dBFS)
  - 1080x1920 @ 30fps, 110.50 s (3,315 frames), H.264 High CRF 16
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
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/home/user/pdf")
REEL_DIR = ROOT / "demos/reel_buck_hotloop"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_Buck_HotLoop_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
DURATION = 110.50
N_FRAMES = int(round(DURATION * FPS))
SR = 48000

# Cinema-Interactive v5 Color Palette
C_WHITE = (246, 249, 255)
C_TEXT = (224, 232, 244)
C_MUTED = (144, 158, 178)
C_GOLD = (248, 200, 96)
C_AMBER = (255, 168, 58)
C_CRIMSON = (255, 82, 82)
C_EMERALD = (64, 238, 162)
C_CYAN = (96, 224, 255)
C_PANEL_BG = (8, 13, 21)

# Exact 5-Act Timeline synced to voice-00 RMS bursts (108.10 s speech -> 110.50 s master)
SHOTS = [
    (0.00,  14.50),  # Shot 0: s01a -> EMI Hot-Loop reveal scanner -> s01b
    (14.50, 50.10),  # Shot 1: s02a (Smooth output vs 14 nH Input Hot Loop -> 45 V / 100 MHz live scope!)
    (50.10, 71.30),  # Shot 2: 2A (50.1..60.7s s02a SW antenna -> FB noise) + 2B (60.7..71.3s s03 MLCC DC-Bias cutaway)
    (71.30, 98.00),  # Shot 3: s02a -> Emerald Split-Scanner -> s02b (1.8 nH tight loop, 26.7 V clean, -18 dB EMI)
    (98.00, 110.50), # Shot 4: s04  (Progressive Design Rule Card + Centered SMTINSIDER Outro)
]

T_EMI_SCAN_0, T_EMI_SCAN_1 = 9.40, 12.10
T_SHOT2_SPLIT = 60.70  # Switch from s02a (SW/FB trap) -> s03 (MLCC DC-Bias cutaway) right on "Second, a 25-volt..."
T_SLIDER_0, T_SLIDER_1 = 75.20, 82.40
T_OUTRO_0 = 106.40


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


def load_fonts():
    return {
        "brand":   ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 28),
        "tag":     ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 19),
        "card_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "card_s":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 22),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 16),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 26),
        "hud_sm":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 16),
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
    top_fade = np.clip((y - 0.04) / 0.16, 0.0, 1.0)
    bot_fade = np.clip((0.96 - y) / 0.18, 0.0, 1.0)
    m = 0.68 + 0.32 * (top_fade * bot_fade)
    return m[:, :, None]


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


# ---------------------------------------------------------------------------
# AUDIO MASTERING (voice-00 + Buck Switching SFX -> 2-pass EBU R128 -14.0 LUFS)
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
    if i0 >= len(mix):
        return
    i1 = min(len(mix), i0 + len(sig))
    seg = sig[: i1 - i0] * gain
    gl = math.sqrt(0.5 * (1.0 - pan))
    gr = math.sqrt(0.5 * (1.0 + pan))
    mix[i0:i1, 0] += seg * gl
    mix[i0:i1, 1] += seg * gr


def synth_sweep(dur=1.2, f0=180.0, f1=720.0, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 1.1
    f = f0 * ((f1 / f0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph)) * env * gain


def synth_ringing_burst(dur=1.4, f_ring=960.0, gain=1.0):
    """Damped oscillatory ringing tone symbolizing the 100 MHz switch-node overshoot."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 3.1) * np.clip(t / 0.015, 0.0, 1.0)
    sig = 0.6 * np.sin(2 * np.pi * f_ring * t) + 0.3 * np.sin(2 * np.pi * (f_ring * 0.5) * t)
    return sig * env * gain


def synth_alert_pulse(dur=0.55, f0=290.0, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 5.0) * np.clip(t / 0.012, 0.0, 1.0)
    return (0.7 * np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(2 * np.pi * (f0 * 1.498) * t)) * env * gain


def synth_chime(freqs=(523.25, 659.25, 783.99), dur=0.95, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        env = np.exp(-t * (3.2 + k * 0.65)) * np.clip(t / 0.015, 0.0, 1.0)
        sig += np.sin(2 * np.pi * f * t) * env
    return sig * (gain / max(1, len(freqs)))


def synth_ambient_bed(dur=DURATION):
    n = int(dur * SR)
    t = np.arange(n) / SR
    bed = (
        0.45 * np.sin(2 * np.pi * 55.0 * t)
        + 0.25 * np.sin(2 * np.pi * 110.0 * t + 0.35 * np.sin(2 * np.pi * 0.11 * t))
        + 0.16 * np.sin(2 * np.pi * 165.0 * t)
        + 0.10 * np.sin(2 * np.pi * 220.0 * t + 0.30 * np.sin(2 * np.pi * 0.07 * t))
    )
    return bed * np.clip(t / 1.5, 0.0, 1.0) * np.clip((dur - t) / 2.2, 0.0, 1.0)


def build_audio_master() -> Path:
    mix = np.zeros((int(round(DURATION * SR)), 2), dtype=np.float64)
    bed = synth_ambient_bed(DURATION)
    mix[:, 0] += bed * 0.018
    mix[:, 1] += bed * 0.018

    for t0, path in [
        (0.00,  AUDIO_DIR / "vo_01_hook.wav"),
        (14.50, AUDIO_DIR / "vo_02_hotloop.wav"),
        (50.10, AUDIO_DIR / "vo_03_traps.wav"),
        (71.30, AUDIO_DIR / "vo_04_fix.wav"),
        (98.00, AUDIO_DIR / "vo_05_rule.wav"),
    ]:
        add_stereo(mix, t0, read_wav_mono(path), gain=0.92, pan=0.0)

    # Tactile Power Integrity SFX synced to visual peaks
    add_stereo(mix, 9.40,  synth_sweep(2.3, 210.0, 740.0, 0.11), pan=0.0)
    add_stereo(mix, 19.30, synth_alert_pulse(0.60, 270.0, 0.12), pan=-0.15)
    add_stereo(mix, 42.50, synth_ringing_burst(1.6, 880.0, 0.10), pan=0.12)
    add_stereo(mix, 53.00, synth_alert_pulse(0.55, 310.0, 0.11), pan=0.14)
    add_stereo(mix, 60.70, synth_sweep(1.0, 380.0, 220.0, 0.08), pan=0.0)
    add_stereo(mix, 66.40, synth_alert_pulse(0.55, 255.0, 0.11), pan=-0.12)
    add_stereo(mix, 75.20, synth_sweep(1.6, 240.0, 820.0, 0.12), pan=-0.12)
    add_stereo(mix, 82.10, synth_chime((523.25, 659.25, 783.99), 1.00, 0.13), pan=0.12)
    add_stereo(mix, 98.20, synth_chime((440.0, 659.25), 0.75, 0.10), pan=0.0)
    add_stereo(mix, 106.40, synth_chime((523.25, 659.25, 783.99, 1046.5), 1.75, 0.13), pan=0.0)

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
# CINEMA-INTERACTIVE V5 UI + LIVE SW-NODE OSCILLOSCOPE HUD
# ---------------------------------------------------------------------------
def draw_brand_corner(draw: ImageDraw.ImageDraw, fonts, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    cx, cy = 68, 76
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, a), width=2)
    draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(*C_GOLD, a))
    draw.text((92, 60), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((93, 94), "POWER INTEGRITY · BUCK EMI", font=fonts["tag"], fill=(*C_MUTED, int(215 * alpha)))


def draw_callout(draw: ImageDraw.ImageDraw, fonts, anchor, box_pos, title, sub, accent, alpha=1.0, align="left"):
    if alpha <= 0.01:
        return
    ax, ay = anchor
    bx, by = box_pos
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
    draw.line([(ax, ay), (elbow_x, ey), (ex, ey)], fill=(*accent, int(215 * alpha)), width=2)
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), outline=(*accent, int(190 * alpha)), width=2)
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(*accent, int(250 * alpha)))

    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh), radius=10,
        fill=(*C_PANEL_BG, int(228 * alpha)), outline=(*accent, int(140 * alpha)), width=1,
    )
    draw.rectangle((bx + 2, by + 10, bx + 6, by + bh - 10), fill=(*accent, int(245 * alpha)))
    draw.text((bx + 18, by + 9), title, font=fonts["card_t"], fill=(*C_WHITE, int(252 * alpha)))
    draw.text((bx + 18, by + 39), sub, font=fonts["card_s"], fill=(*accent, int(235 * alpha)))


def draw_buck_scope_hud(draw: ImageDraw.ImageDraw, fonts, t: float,
                        l_nh: float, v_peak: float, emi_delta_db: float,
                        status_ok: bool, alpha: float = 1.0):
    """
    Live Real-Time Buck SW-Node Oscilloscope + V = L*dI/dt Telemetry HUD (top-right, safe above PCB).
    Draws:
      - Real-time damped ringing waveform V_SW(t) (24V rail + L*dI/dt overshoot up to 45.0 V!)
      - Dashed crimson 30 V FET ABS MAX limit line
      - Live readouts: L_loop (14.0 -> 1.8 nH), V_SW PEAK (45.0 -> 26.7 V), EMI (+17.8 -> 0 dB)
    """
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 468, 118, 1034, 434
    a = int(255 * alpha)
    bc = C_EMERALD if status_ok else C_CRIMSON
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(238 * alpha)),
        outline=(*bc, int(142 * alpha)), width=2,
    )
    draw.text((x0 + 18, y0 + 13), "SW NODE SCOPE · V = L * dI/dt", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))
    badge = "SAFE" if status_ok else "OVERVOLT"
    bg = (12, 54, 38) if status_ok else (64, 15, 20)
    bw_b = 104 if not status_ok else 78
    draw.rounded_rectangle((x1 - bw_b - 16, y0 + 10, x1 - 16, y0 + 35), radius=6,
                           fill=(*bg, int(235 * alpha)), outline=(*bc, int(205 * alpha)), width=1)
    tb_b = draw.textbbox((0, 0), badge, font=fonts["hud_sm"])
    draw.text((x1 - 16 - bw_b // 2 - (tb_b[2] - tb_b[0]) // 2, y0 + 14), badge, font=fonts["hud_sm"], fill=(*bc, a))

    # Oscilloscope screen box
    sx0, sy0, sx1, sy1 = x0 + 18, y0 + 46, x1 - 18, y0 + 206
    draw.rounded_rectangle((sx0, sy0, sx1, sy1), radius=8,
                           fill=(5, 9, 15, int(245 * alpha)), outline=(34, 46, 66, int(210 * alpha)), width=1)
    # Graticule grid
    for k in range(1, 4):
        gy = sy0 + int((sy1 - sy0) * k / 4.0)
        draw.line([(sx0 + 1, gy), (sx1 - 1, gy)], fill=(22, 32, 46, int(155 * alpha)), width=1)
    for k in range(1, 6):
        gx = sx0 + int((sx1 - sx0) * k / 6.0)
        draw.line([(gx, sy0 + 1), (gx, sy1 - 1)], fill=(22, 32, 46, int(155 * alpha)), width=1)

    # Map voltage 0..50 V -> sy1-12 .. sy0+10
    def v_to_y(v):
        return sy1 - 12 - clamp(v / 50.0, 0.0, 1.0) * (sy1 - sy0 - 22)

    # 24V nominal dashed line
    y24 = v_to_y(24.0)
    for dx in range(sx0 + 6, sx1 - 10, 14):
        draw.line([(dx, y24), (min(dx + 7, sx1 - 6), y24)], fill=(*C_MUTED, int(120 * alpha)), width=1)
    draw.text((sx0 + 8, y24 + 4), "24V VIN", font=fonts["card_s"], fill=(*C_MUTED, int(185 * alpha)))

    # 30V FET ABS MAX dashed crimson danger ceiling
    y30 = v_to_y(30.0)
    for dx in range(sx0 + 6, sx1 - 10, 12):
        draw.line([(dx, y30), (min(dx + 7, sx1 - 6), y30)], fill=(*C_CRIMSON, int(205 * alpha)), width=2)
    draw.text((sx1 - 154, y30 - 20), "30V FET MAX", font=fonts["card_s"], fill=(*C_CRIMSON, int(235 * alpha)))

    # Compute live V_SW(t) switching waveform with damped 100 MHz oscillation proportional to L_loop!
    v_spike = max(0.0, v_peak - 24.0)
    # Frequency rises gently as L drops (f ~ 1/sqrt(L)), damped faster when L is tiny
    f_cycles = 5.5 + 3.0 * clamp((14.0 - l_nh) / 12.2, 0.0, 1.0)
    damp = 2.4 + 3.8 * clamp((14.0 - l_nh) / 12.2, 0.0, 1.0)
    jitter = 0.03 * math.sin(t * 22.0)  # subtle live scope persistence feel

    pts = []
    n_pts = 110
    for i in range(n_pts + 1):
        u = i / n_pts
        x = sx0 + 4 + u * (sx1 - sx0 - 8)
        if u < 0.14:
            v = 0.0
        elif u < 0.19:
            # 4 ns sharp rising edge
            s = (u - 0.14) / 0.05
            v = 24.0 * s
        else:
            tau = (u - 0.19) / 0.81
            # Damped sinusoidal overshoot peaking at +v_spike right after turn-on!
            ring = v_spike * math.exp(-damp * tau) * math.sin(math.pi * (0.5 + 2.0 * f_cycles * tau) + jitter)
            v = 24.0 + ring
        pts.append((x, v_to_y(v)))

    w_col = C_EMERALD if status_ok else C_CRIMSON
    draw.line(pts, fill=(*w_col, int(92 * alpha)), width=8)
    draw.line(pts, fill=(*w_col, int(245 * alpha)), width=3)
    draw.line(pts, fill=(*C_WHITE, int(190 * alpha)), width=1)

    # Peak marker pill inside top of scope
    pk_txt = f"PEAK: {v_peak:.1f} V"
    pk_col = C_EMERALD if status_ok else C_CRIMSON
    draw.rounded_rectangle((sx0 + 10, sy0 + 8, sx0 + 158, sy0 + 34), radius=6,
                           fill=(10, 16, 26, int(225 * alpha)), outline=(*pk_col, int(210 * alpha)), width=1)
    draw.text((sx0 + 20, sy0 + 12), pk_txt, font=fonts["hud_sm"], fill=(*pk_col, a))

    # Bottom numeric telemetry bar (3 clean KPI columns)
    my = y0 + 220
    draw.line([(x0 + 18, my - 6), (x1 - 18, my - 6)], fill=(40, 52, 72, int(180 * alpha)), width=1)

    col_w = (x1 - x0 - 36) // 3
    emi_str = f"-17.8 dB" if (status_ok and emi_delta_db < 1.0) else f"+{emi_delta_db:.1f} dB"
    emi_col = C_EMERALD if (status_ok and emi_delta_db < 3.0) else C_AMBER
    metrics = [
        ("HOT LOOP L", f"{l_nh:.1f} nH", C_EMERALD if l_nh < 4.0 else C_CRIMSON),
        ("dI/dt EDGE", "1.5 A/ns", C_CYAN),
        ("RADIATED EMI", emi_str, emi_col),
    ]
    for idx, (lbl, val, col) in enumerate(metrics):
        cx = x0 + 18 + idx * col_w
        draw.text((cx, my + 4), lbl, font=fonts["card_s"], fill=(*C_MUTED, int(220 * alpha)))
        draw.text((cx, my + 28), val, font=fonts["hud_val"], fill=(*col, a))


def draw_mlcc_dcbias_hud(draw: ImageDraw.ImageDraw, fonts, alpha: float = 1.0):
    """Dedicated MLCC DC-Bias Derating Comparison HUD for Shot 2B (s03 cutaway)."""
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 468, 124, 1034, 396
    a = int(255 * alpha)
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(238 * alpha)),
        outline=(*C_AMBER, int(148 * alpha)), width=2,
    )
    draw.text((x0 + 20, y0 + 14), "MLCC DC-BIAS DERATING @ 24V DC", font=fonts["hud_lbl"], fill=(*C_GOLD, int(242 * alpha)))
    bx0, bx1 = x0 + 20, x1 - 20
    bw = bx1 - bx0

    # Bar 1: 0805 25V X5R (loses 72% -> 2.8 uF!)
    y1b = y0 + 56
    draw.text((bx0, y1b), "0805 10uF / 25V X5R -> 2.8 uF (-72%!)", font=fonts["card_s"], fill=(*C_CRIMSON, a))
    draw.rounded_rectangle((bx0, y1b + 24, bx1, y1b + 40), radius=5, fill=(24, 30, 44, int(220 * alpha)))
    draw.rounded_rectangle((bx0, y1b + 24, bx0 + int(bw * 0.28), y1b + 40), radius=5, fill=(*C_CRIMSON, int(235 * alpha)))
    draw.text((bx0, y1b + 48), "INPUT RIPPLE: 707 mV (3.6x WORSE!)", font=fonts["hud_sm"], fill=(*C_AMBER, a))

    # Bar 2: 2x 1210 50V X7R (retains 80% -> 16.0 uF!)
    y2b = y0 + 146
    draw.text((bx0, y2b), "2x 1210 10uF / 50V X7R -> 16.0 uF (80%)", font=fonts["card_s"], fill=(*C_EMERALD, a))
    draw.rounded_rectangle((bx0, y2b + 24, bx1, y2b + 40), radius=5, fill=(24, 30, 44, int(220 * alpha)))
    draw.rounded_rectangle((bx0, y2b + 24, bx0 + int(bw * 0.88), y2b + 40), radius=5, fill=(*C_EMERALD, int(235 * alpha)))
    draw.text((bx0, y2b + 48), "INPUT RIPPLE: 124 mV (-82% DROP!)", font=fonts["hud_sm"], fill=(*C_EMERALD, a))


def draw_animated_loop(draw: ImageDraw.ImageDraw, pts, t: float, color_core, color_glow,
                       alpha: float, width: int = 5, speed: float = 0.55, fill_tint=None,
                       label: str = None, label_pos=None, font=None):
    if alpha <= 0.01 or len(pts) < 2:
        return
    if fill_tint and len(pts) >= 3:
        draw.polygon(pts, fill=(*fill_tint, int(42 * alpha)))
    draw.line(pts, fill=(*color_glow, int(80 * alpha)), width=width + 8)
    draw.line(pts, fill=(*color_glow, int(205 * alpha)), width=width)
    draw.line(pts, fill=(*color_core, int(242 * alpha)), width=max(2, width - 2))

    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = max(1.0, lens[-1])

    def sample(d):
        d = clamp(d, 0.0, tot)
        for i in range(1, len(pts)):
            if d <= lens[i]:
                f = (d - lens[i - 1]) / max(1e-6, lens[i] - lens[i - 1])
                return (pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f,
                        pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f)
        return pts[-1]

    for k in range(3):
        u = (t * speed + k / 3.0) % 1.0
        d1 = u * tot
        d0 = max(0.0, d1 - tot * 0.11)
        sub = [sample(d0 + (d1 - d0) * (j / 7.0)) for j in range(8)]
        draw.line(sub, fill=(*C_WHITE, int(245 * alpha)), width=width)
        tip = sub[-1]
        draw.ellipse((tip[0] - 6, tip[1] - 6, tip[0] + 6, tip[1] + 6), fill=(*C_WHITE, int(252 * alpha)))

    if label and label_pos and font:
        lx, ly = int(label_pos[0]), int(label_pos[1])
        tb = draw.textbbox((0, 0), label, font=font)
        lw = tb[2] - tb[0]
        draw.rounded_rectangle((lx - lw // 2 - 12, ly - 5, lx + lw // 2 + 12, ly + 24), radius=7,
                               fill=(8, 14, 22, int(234 * alpha)), outline=(*color_glow, int(215 * alpha)), width=1)
        draw.text((lx - lw // 2, ly), label, font=font, fill=(*color_core, int(252 * alpha)))


def draw_dim_bracket_horiz(draw: ImageDraw.ImageDraw, fonts, x0: float, x1: float, y: float,
                           label: str, color, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    draw.line([(x0, y), (x1, y)], fill=(*color, a), width=2)
    draw.line([(x0, y - 9), (x0, y + 9)], fill=(*color, a), width=2)
    draw.line([(x1, y - 9), (x1, y + 9)], fill=(*color, a), width=2)
    xm = int((x0 + x1) * 0.5)
    tb = draw.textbbox((0, 0), label, font=fonts["badge"])
    lw = tb[2] - tb[0]
    draw.rounded_rectangle((xm - lw // 2 - 12, int(y) - 38, xm + lw // 2 + 12, int(y) - 10), radius=7,
                           fill=(8, 14, 22, int(232 * alpha)), outline=(*color, int(205 * alpha)), width=1)
    draw.text((xm - lw // 2, int(y) - 32), label, font=fonts["badge"], fill=(*color, a))


def draw_split_scanner_bar(draw: ImageDraw.ImageDraw, fonts, split_x: int,
                           left_lbl: str, right_lbl: str, accent, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 550, 1340
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, int(92 * alpha)), width=12)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, a), width=3)

    cy = 602
    draw.ellipse((split_x - 21, cy - 21, split_x + 21, cy + 21),
                 fill=(10, 18, 28, int(242 * alpha)), outline=(*accent, a), width=2)
    draw.polygon([(split_x - 11, cy), (split_x - 4, cy - 6), (split_x - 4, cy + 6)], fill=(*accent, a))
    draw.polygon([(split_x + 11, cy), (split_x + 4, cy - 6), (split_x + 4, cy + 6)], fill=(*accent, a))

    ltb = draw.textbbox((0, 0), left_lbl, font=fonts["card_s"])
    lw = ltb[2] - ltb[0]
    lx1 = split_x - 28
    lx0 = max(24, lx1 - lw - 24)
    if lx1 - lx0 > 45:
        draw.rounded_rectangle((lx0, cy - 17, lx1, cy + 17), radius=8,
                               fill=(8, 22, 18, int(236 * alpha)), outline=(*accent, int(210 * alpha)), width=1)
        draw.text((lx0 + 12, cy - 9), left_lbl, font=fonts["card_s"], fill=(*accent, a))

    rtb = draw.textbbox((0, 0), right_lbl, font=fonts["card_s"])
    rw = rtb[2] - rtb[0]
    rx0 = split_x + 28
    rx1 = min(W - 24, rx0 + rw + 24)
    if rx1 - rx0 > 45:
        draw.rounded_rectangle((rx0, cy - 17, rx1, cy + 17), radius=8,
                               fill=(28, 12, 15, int(236 * alpha)), outline=(*C_CRIMSON, int(195 * alpha)), width=1)
        draw.text((rx0 + 12, cy - 9), right_lbl, font=fonts["card_s"], fill=(*C_CRIMSON, a))


# ---------------------------------------------------------------------------
# SUBTITLES (100% synced to voice-00 RMS bursts)
# ---------------------------------------------------------------------------
SUBTITLES = [
    # Shot 0 (0.00..14.50s)
    (0.05,  5.20,  [("Your buck matches the datasheet — yet\nthe switch node rings at ", C_WHITE), ("45 V", C_CRIMSON), (" and ", C_WHITE), ("fails EMI", C_CRIMSON), (".", C_WHITE)]),
    (5.25,  10.30, [("The culprit isn't the inductor or the chip —", C_WHITE)]),
    (10.50, 14.10, [("it's one ", C_WHITE), ("invisible copper loop", C_AMBER), (" hiding on your PCB.", C_WHITE)]),

    # Shot 1 (14.50..50.10s)
    (14.50, 18.80, [("Engineers focus on the output inductor,\nwhere current flows ", C_WHITE), ("smoothly.", C_CYAN)]),
    (19.00, 26.50, [("The real monster is the ", C_WHITE), ("input Hot Loop:", C_CRIMSON), ("\nCIN -> High-Side / Low-Side FET -> PGND.", C_GOLD)]),
    (26.80, 33.10, [("That current snaps from ", C_WHITE), ("0 to 6 A in 4 ns", C_CRIMSON), ("\n— ", C_WHITE), ("1.5 A per nanosecond.", C_AMBER)]),
    (33.30, 39.20, [("Put the input cap ", C_WHITE), ("12 mm away", C_AMBER), (", and the loop\nbuilds ", C_WHITE), ("14 nH of inductance.", C_CRIMSON)]),
    (39.40, 44.30, [("Multiply ", C_WHITE), ("L * dI/dt:", C_GOLD), (" a ", C_WHITE), ("+21 V inductive spike", C_CRIMSON)]),
    (44.40, 49.80, [("blasts a 24 V rail to ", C_WHITE), ("45 V", C_CRIMSON), (" — ringing at ", C_WHITE), ("100 MHz.", C_CRIMSON)]),

    # Shot 2 (50.10..71.30s)
    (50.10, 52.50, [("Two hidden mistakes make it even worse.", C_WHITE)]),
    (52.70, 60.40, [("First, an ", C_WHITE), ("oversized SW copper pour", C_AMBER), (" acts like an\nantenna — coupling noise into the ", C_WHITE), ("FB trace.", C_CRIMSON)]),
    (60.70, 66.20, [("Second, a 25 V 0805 MLCC at 24 V loses\n", C_WHITE), ("72% of its capacitance", C_CRIMSON), (" to DC bias —", C_WHITE)]),
    (66.30, 70.90, [("tripling input voltage ripple ", C_WHITE), ("(198 -> 707 mV).", C_AMBER)]),

    # Shot 3 (71.30..98.00s)
    (71.30, 75.10, [("Crush both ringing and EMI in ", C_WHITE), ("one layout pass.", C_EMERALD)]),
    (75.30, 83.40, [("Hug VIN & PGND with ", C_WHITE), ("0402 + 50 V X7R MLCCs", C_EMERALD), ("\nover an unbroken ", C_WHITE), ("Layer 2 GND plane.", C_CYAN)]),
    (83.60, 89.20, [("Loop inductance drops nearly ", C_WHITE), ("8x — from 14 nH", C_EMERALD), ("\ndown to ", C_WHITE), ("1.8 nH.", C_EMERALD)]),
    (89.30, 97.60, [("SW overshoot plunges ", C_WHITE), ("45 V -> 26.7 V", C_EMERALD), (",\ncutting radiated EMI by ", C_WHITE), ("18 dB.", C_EMERALD)]),

    # Shot 4 (98.00..110.50s)
    (98.00, 102.80, [("Shrink the ", C_WHITE), ("input Hot Loop", C_GOLD), (" first, keep ", C_WHITE), ("SW compact,", C_CYAN)]),
    (102.90, 106.50, [("route ", C_WHITE), ("FB away from the inductor", C_EMERALD), (", and derate MLCCs.", C_WHITE)]),
    (106.70, 109.80, [("Follow ", C_WHITE), ("SMT Insider", C_GOLD), (" for more hardware engineering.", C_WHITE)]),
]


def draw_subtitle(draw: ImageDraw.ImageDraw, fonts, t: float):
    active = None
    for s0, s1, segs in SUBTITLES:
        if s0 <= t <= s1:
            active = (s0, s1, segs)
            break
    if not active:
        return
    s0, s1, segs = active
    alpha = smoothstep(s0, s0 + 0.14, t) * (1.0 - smoothstep(s1 - 0.14, s1, t))
    if alpha <= 0.01:
        return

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
    by = 1585 - total_h // 2
    draw.rounded_rectangle(
        (cx - max_w // 2 - 28, by - 18, cx + max_w // 2 + 28, by + total_h + 18),
        radius=16, fill=(6, 10, 16, int(196 * alpha)),
    )
    cy = by
    for ln, lw in zip(lines, lws):
        x = cx - lw // 2
        for p, col in ln:
            draw.text((x, cy), p, font=font, fill=(*col, int(252 * alpha)))
            tb = draw.textbbox((0, 0), p, font=font)
            x += tb[2] - tb[0]
        cy += 44


def draw_design_rule_card(draw: ImageDraw.ImageDraw, fonts, t: float):
    a_card = smoothstep(98.20, 98.95, t) * (1.0 - smoothstep(105.85, 106.50, t))
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 64, 182, 1016, 650
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(236 * a_card)),
        outline=(*C_GOLD, int(155 * a_card)), width=2,
    )
    draw.rectangle((x0 + 26, y0 + 28, x0 + 32, y0 + 132), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 50, y0 + 28), "DESIGN RULE · BUCK HOT LOOP & EMI", font=fonts["rule_k"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 50, y0 + 62), "Crush V = L * dI/dt at the Source", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    bullets = [
        (99.50,  "Hug VIN & PGND pins (<1.5 mm) with 0402 + 50V X7R MLCCs"),
        (101.60, "Keep SW node pour minimal; route FB far from inductor"),
        (103.60, "Stitch dense PGND vias to solid L2 GND; derate MLCC DC bias"),
    ]
    by = y0 + 150
    for bt, btxt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            draw.ellipse((x0 + 50, by + 10, x0 + 60, by + 20), fill=(*C_EMERALD, int(245 * ab)))
            draw.text((x0 + 76, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(248 * ab)))
        by += 54

    am = smoothstep(104.20, 104.85, t) * a_card
    if am > 0.01:
        my = y0 + 336
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(190 * am)), width=1)
        draw.text((x0 + 44, my), "BAD: 14 nH -> 45.0 V SW", font=fonts["rule_m"], fill=(*C_CRIMSON, int(245 * am)))
        draw.text((x0 + 372, my), "PRO: 1.8 nH -> 26.7 V SW", font=fonts["rule_m"], fill=(*C_EMERALD, int(245 * am)))
        draw.rounded_rectangle((x1 - 178, my - 7, x1 - 36, my + 32), radius=8,
                               fill=(14, 58, 42, int(235 * am)), outline=(*C_EMERALD, int(215 * am)), width=1)
        draw.text((x1 - 162, my), "-18 dB EMI", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        draw.text((x0 + 44, my + 48), "24V->5V @ 6A BUCK · t_r=4 ns (1.5 A/ns) · 100 MHz RINGING ELIMINATED",
                  font=fonts["card_s"], fill=(*C_MUTED, int(215 * am)))


def draw_centered_outro(draw: ImageDraw.ImageDraw, fonts, t: float):
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t)
    if a <= 0.01:
        return
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(170 * a)))
    cx, cy = W // 2, H // 2 - 40
    r = 34
    draw.ellipse((cx - r, cy - 118 - r, cx + r, cy - 118 + r), outline=(*C_GOLD, int(245 * a)), width=3)
    draw.ellipse((cx - 10, cy - 118 - 10, cx + 10, cy - 118 + 10), fill=(*C_GOLD, int(252 * a)))
    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_b"])
    bw = tb[2] - tb[0]
    draw.text((cx - bw // 2, cy - 54), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(255 * a)))
    sub = "POWER INTEGRITY & BUCK EMI"
    stb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = stb[2] - stb[0]
    draw.rounded_rectangle((cx - sw // 2 - 22, cy + 28, cx + sw // 2 + 22, cy + 72), radius=10,
                           fill=(10, 16, 26, int(222 * a)), outline=(*C_GOLD, int(155 * a)), width=1)
    draw.text((cx - sw // 2, cy + 38), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(245 * a)))


# ---------------------------------------------------------------------------
# MASTER FRAME RENDERER
# ---------------------------------------------------------------------------
def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> np.ndarray:
    t = fi / FPS

    if t < SHOTS[0][1]:
        u = clamp(t / SHOTS[0][1])
        z = 1.0 + 0.038 * u
        px, py = -0.008 * u, 0.004 * u
        a_arr, mfn = kb_crop(scenes["s01a"], z, px, py)
        if t >= T_EMI_SCAN_0:
            b_arr, _ = kb_crop(scenes["s01b"], z, px, py)
            p_sc = ease_in_out_cubic((t - T_EMI_SCAN_0) / (T_EMI_SCAN_1 - T_EMI_SCAN_0))
            sx = int(round(W * p_sc))
            base = a_arr.copy()
            if sx > 0:
                base[:, :sx] = b_arr[:, :sx]
        else:
            base = a_arr
            sx = 0

    elif t < SHOTS[1][1]:
        u = clamp((t - SHOTS[1][0]) / (SHOTS[1][1] - SHOTS[1][0]))
        z = 1.0 + 0.030 * u
        base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
        sx = 0

    elif t < SHOTS[2][1]:
        if t < T_SHOT2_SPLIT:
            u = clamp((t - SHOTS[2][0]) / (T_SHOT2_SPLIT - SHOTS[2][0]))
            z = 1.03 + 0.04 * u
            base, mfn = kb_crop(scenes["s02a"], z, 0.03 * u, 0.01 * u)
        else:
            u = clamp((t - T_SHOT2_SPLIT) / (SHOTS[2][1] - T_SHOT2_SPLIT))
            z = 1.0 + 0.035 * u
            base, mfn = kb_crop(scenes["s03"], z, 0.0, 0.0)
        sx = 0

    elif t < SHOTS[3][1]:
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.025 * u
        if t < T_SLIDER_0:
            base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            sx = 0
        elif t < T_SLIDER_1:
            a_old, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            a_new, _ = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            p_sl = ease_in_out_cubic((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0))
            sx = int(round(W * p_sl))
            base = a_old.copy()
            if sx > 0:
                base[:, :sx] = a_new[:, :sx]
        else:
            base, mfn = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            sx = W

    else:
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.036 * u
        base, mfn = kb_crop(scenes["s04"], z, -0.008 * u, 0.006 * u)
        sx = 0

    # Smooth micro-dip transitions on act cuts (including 2A -> 2B)
    for ts in [SHOTS[1][0], SHOTS[2][0], T_SHOT2_SPLIT, SHOTS[3][0], SHOTS[4][0]]:
        if abs(t - ts) < 0.16:
            fade = 1.0 - 0.35 * (1.0 - abs(t - ts) / 0.16)
            base = (base.astype(np.float32) * fade).astype(np.uint8)

    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_brand_corner(draw, fonts, alpha=a_brand)

    # ---------------- SHOT 0: HERO + EMI HOT-LOOP SCANNER ----------------
    if t < SHOTS[0][1]:
        a0 = smoothstep(0.35, 0.95, t) * (1.0 - smoothstep(13.95, 14.45, t))
        draw_callout(
            draw, fonts,
            anchor=mfn(0.45, 0.50), box_pos=(66, 254),
            title="SYNCHRONOUS BUCK · 24V -> 5V @ 6A",
            sub="45 V SW RINGING · +18 dB EMI FAILURE",
            accent=C_CRIMSON, alpha=a0,
        )
        if T_EMI_SCAN_0 <= t <= T_EMI_SCAN_1 + 0.25:
            a_sc = smoothstep(T_EMI_SCAN_0, T_EMI_SCAN_0 + 0.2, t) * (1.0 - smoothstep(T_EMI_SCAN_1 - 0.1, T_EMI_SCAN_1 + 0.22, t))
            if a_sc > 0.01 and 15 < sx < W - 15:
                draw.line([(sx, 480), (sx, 1340)], fill=(*C_AMBER, int(92 * a_sc)), width=14)
                draw.line([(sx, 480), (sx, 1340)], fill=(*C_AMBER, int(250 * a_sc)), width=3)
                lbl = "NEAR-FIELD EMI SCAN · 100 MHz"
                tb = draw.textbbox((0, 0), lbl, font=fonts["card_s"])
                lw = tb[2] - tb[0]
                px0 = clamp(sx - lw // 2 - 14, 30, W - lw - 58)
                draw.rounded_rectangle((px0, 486, px0 + lw + 28, 518), radius=8,
                                       fill=(28, 16, 8, int(235 * a_sc)), outline=(*C_AMBER, int(225 * a_sc)), width=1)
                draw.text((px0 + 14, 493), lbl, font=fonts["card_s"], fill=(*C_AMBER, int(252 * a_sc)))

        if t > 10.60:
            a_hl = smoothstep(10.60, 11.20, t) * a0
            draw_callout(
                draw, fonts,
                anchor=mfn(0.58, 0.56), box_pos=(66, 1330),
                title="INVISIBLE COPPER HOT LOOP",
                sub="100 MHz RADIATED SWITCHING RINGING",
                accent=C_AMBER, alpha=a_hl,
            )

    # ---------------- SHOT 1: SMOOTH OUTPUT vs 14 nH INPUT HOT LOOP + LIVE SCOPE ----------------
    elif t < SHOTS[1][1]:
        a1 = smoothstep(14.70, 15.30, t) * (1.0 - smoothstep(49.55, 50.05, t))

        # Phase 1A (14.8..24.0s): Smooth output current through inductor (cyan)
        a_out = smoothstep(14.8, 15.6, t) * (1.0 - smoothstep(23.5, 24.8, t)) * a1
        if a_out > 0.01:
            out_pts = [mfn(0.50, 0.500), mfn(0.60, 0.500), mfn(0.89, 0.500)]
            draw_animated_loop(
                draw, out_pts, t, (185, 248, 255), C_CYAN, alpha=a_out, width=6, speed=0.40,
                label="SMOOTH OUTPUT CURRENT (INDUCTOR)", label_pos=mfn(0.68, 0.370), font=fonts["badge"],
            )

        # Phase 1B (19.2..50.0s): Giant crimson Input Hot Loop tracing the exact long gold traces on s02a!
        a_hot = smoothstep(19.2, 20.2, t) * a1
        if a_hot > 0.01:
            # Trace exact perimeter of the huge left loop in s02a:
            # Left Cap (0.125,0.50) -> up-left (0.18,0.415) -> top arm (0.20,0.395)->(0.39,0.395) -> QFN VIN (0.425,0.455)
            # -> down through HS/LS FET inside QFN (0.425,0.550) -> bot arm (0.39,0.606)->(0.20,0.606) -> (0.18,0.585) -> Cap!
            hot_pts = [
                mfn(0.125, 0.480),
                mfn(0.178, 0.455),
                mfn(0.178, 0.412),
                mfn(0.205, 0.395),
                mfn(0.392, 0.395),
                mfn(0.425, 0.430),
                mfn(0.425, 0.568),
                mfn(0.392, 0.606),
                mfn(0.205, 0.606),
                mfn(0.178, 0.588),
                mfn(0.178, 0.538),
                mfn(0.125, 0.520),
                mfn(0.125, 0.480),
            ]
            draw_animated_loop(
                draw, hot_pts, t, (255, 224, 196), C_CRIMSON,
                alpha=a_hot, width=5, speed=0.65, fill_tint=C_CRIMSON,
                label="INPUT HOT LOOP: 14.0 nH (1.5 A/ns!)", label_pos=mfn(0.285, 0.690), font=fonts["badge"],
            )

        # 12 mm Distance dimension bracket (33.0..41.5s)
        a_dist = smoothstep(33.0, 33.8, t) * (1.0 - smoothstep(41.2, 42.0, t)) * a1
        if a_dist > 0.01:
            p_l = mfn(0.125, 0.365)
            p_r = mfn(0.415, 0.365)
            draw_dim_bracket_horiz(draw, fonts, p_l[0], p_r[0], p_l[1], "12 mm LOOP DISTANCE", C_AMBER, alpha=a_dist)

        # Live SW-Node Oscilloscope HUD (appears cleanly at 26.8s; spike blasts 24 -> 45 V at 39.6s!)
        a_sc = smoothstep(26.6, 27.5, t) * a1
        p_spk = smoothstep(39.5, 42.2, t)
        draw_buck_scope_hud(
            draw, fonts, t,
            l_nh=14.0,
            v_peak=26.0 + (45.0 - 26.0) * p_spk,
            emi_delta_db=17.8 * p_spk,
            status_ok=False,
            alpha=a_sc,
        )

        # Bottom callout explaining the 21V inductive spike at 40.5..49.8s (placed cleanly on the right!)
        if t > 40.5:
            draw_callout(
                draw, fonts,
                anchor=mfn(0.445, 0.505), box_pos=(1014, 1368),
                title="V_SPIKE = 14 nH * 1.5 A/ns = +21 V",
                sub="24V + 21V = 45.0 V PEAK · 100 MHz",
                accent=C_CRIMSON, alpha=smoothstep(40.5, 41.3, t) * a1, align="right",
            )

    # ---------------- SHOT 2: TWO HIDDEN TRAPS (2A: SW ANTENNA -> FB NOISE | 2B: MLCC DC-BIAS) ----------------
    elif t < SHOTS[2][1]:
        if t < T_SHOT2_SPLIT:
            a2a = smoothstep(50.30, 50.85, t) * (1.0 - smoothstep(T_SHOT2_SPLIT - 0.35, T_SHOT2_SPLIT, t))
            draw_buck_scope_hud(
                draw, fonts, t, l_nh=14.0, v_peak=45.0, emi_delta_db=17.8, status_ok=False, alpha=a2a,
            )

            # Pulsing crimson E-field overlay strictly over the exposed gold SW polygon (not covering QFN or inductor!)
            a_ant = smoothstep(52.8, 53.6, t) * a2a
            if a_ant > 0.01:
                pulse = 0.65 + 0.35 * math.sin(t * 10.0)
                sw_poly = [mfn(0.488, 0.445), mfn(0.515, 0.402), mfn(0.625, 0.402), mfn(0.625, 0.595), mfn(0.515, 0.595), mfn(0.488, 0.555)]
                draw.polygon(sw_poly, fill=(*C_AMBER, int(72 * a_ant * pulse)))
                draw.line(sw_poly + [sw_poly[0]], fill=(*C_AMBER, int(220 * a_ant)), width=3)

                # Highlight the vulnerable bottom FB trace getting blasted by capacitive noise from SW!
                fb_pts = [mfn(0.885, 0.545), mfn(0.885, 0.585), mfn(0.840, 0.608), mfn(0.495, 0.608), mfn(0.430, 0.565)]
                draw_animated_loop(
                    draw, fb_pts, t, (255, 225, 195), C_CRIMSON, alpha=a_ant, width=4, speed=0.80,
                )

                # Capacitive coupling arrows shooting down from SW pour into bottom FB trace!
                for nx in (0.525, 0.570, 0.615):
                    p0 = mfn(nx, 0.568)
                    p1 = mfn(nx, 0.605)
                    draw.line([p0, p1], fill=(*C_CRIMSON, int(235 * a_ant * pulse)), width=3)
                    draw.polygon([(p1[0], p1[1] + 2), (p1[0] - 6, p1[1] - 8), (p1[0] + 6, p1[1] - 8)],
                                 fill=(*C_CRIMSON, int(245 * a_ant * pulse)))

                draw_callout(
                    draw, fonts,
                    anchor=mfn(0.555, 0.435), box_pos=(60, 268),
                    title="OVERSIZED SW POUR",
                    sub="45V / 4ns DIPOLE ANTENNA",
                    accent=C_AMBER, alpha=a_ant,
                )
                draw_callout(
                    draw, fonts,
                    anchor=mfn(0.62, 0.608), box_pos=(66, 1345),
                    title="NOISY FEEDBACK (FB) TRACE",
                    sub="CAPACITIVE COUPLING DESTABILIZES LOOP",
                    accent=C_CRIMSON, alpha=smoothstep(55.5, 56.3, t) * a_ant,
                )
        else:
            a2b = smoothstep(T_SHOT2_SPLIT + 0.15, T_SHOT2_SPLIT + 0.70, t) * (1.0 - smoothstep(70.75, 71.25, t))
            draw_mlcc_dcbias_hud(draw, fonts, alpha=a2b)

            # Left 0805 25V X5R cutaway callout
            draw_callout(
                draw, fonts,
                anchor=mfn(0.24, 0.435), box_pos=(66, 286),
                title="0805 25V X5R @ 24V",
                sub="THIN DIELECTRIC: -72% CAP (2.8 uF!)",
                accent=C_CRIMSON, alpha=a2b,
            )
            # Right 1210 50V X7R + PGND vias into L2 GND callout
            draw_callout(
                draw, fonts,
                anchor=mfn(0.73, 0.415), box_pos=(66, 1300),
                title="1210 50V X7R + L2 PGND VIAS",
                sub="16 uF EFF · 124 mV RIPPLE · LOW ESL",
                accent=C_EMERALD, alpha=smoothstep(65.0, 65.8, t) * a2b,
            )

    # ---------------- SHOT 3: INTERACTIVE EMERALD SPLIT-SCANNER (BAD 14nH -> PRO 1.8nH) ----------------
    elif t < SHOTS[3][1]:
        a3 = smoothstep(71.50, 72.05, t) * (1.0 - smoothstep(97.45, 97.95, t))
        p_sl = ease_in_out_cubic(clamp((t - T_SLIDER_0) / (T_SLIDER_1 - T_SLIDER_0)))

        l_now = 14.0 + (1.8 - 14.0) * p_sl
        v_now = 45.0 + (26.7 - 45.0) * p_sl
        emi_now = 17.8 * (1.0 - p_sl)

        draw_buck_scope_hud(
            draw, fonts, t,
            l_nh=l_now, v_peak=v_now, emi_delta_db=emi_now,
            status_ok=(p_sl > 0.55), alpha=a3,
        )

        if T_SLIDER_0 <= t <= T_SLIDER_1:
            a_bar = smoothstep(T_SLIDER_0, T_SLIDER_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER_1 - 0.25, T_SLIDER_1, t))
            draw_split_scanner_bar(
                draw, fonts, sx,
                "PRO BUCK: 1.8 nH · 26.7 V", "BAD BUCK: 14 nH · 45.0 V",
                C_EMERALD, alpha=a_bar,
            )

        # Post-slider victory overlays directly on s02b_buck_good_top!
        if t > T_SLIDER_1 - 0.35:
            a_ok = smoothstep(T_SLIDER_1 - 0.35, T_SLIDER_1 + 0.45, t) * a3

            # Tiny emerald tight Hot Loop hugging VIN/PGND right next to QFN (x=0.25..0.41, y=0.45..0.55)
            tight_pts = [
                mfn(0.265, 0.458), mfn(0.398, 0.458),
                mfn(0.398, 0.542), mfn(0.265, 0.542),
                mfn(0.265, 0.458),
            ]
            draw_animated_loop(
                draw, tight_pts, t, (190, 255, 224), C_EMERALD,
                alpha=a_ok, width=4, speed=0.95, fill_tint=C_EMERALD,
                label="TIGHT HOT LOOP: 1.8 nH (7.8x SMALLER!)", label_pos=mfn(0.285, 0.690), font=fonts["badge"],
            )

            # Calm cyan top FB trace routed far away from SW & inductor!
            top_fb = [mfn(0.885, 0.495), mfn(0.910, 0.480), mfn(0.910, 0.372), mfn(0.885, 0.356),
                      mfn(0.470, 0.356), mfn(0.432, 0.382), mfn(0.432, 0.452)]
            draw_animated_loop(
                draw, top_fb, t, (185, 248, 255), C_CYAN, alpha=smoothstep(86.5, 87.3, t) * a_ok, width=4, speed=0.45,
            )

            draw_callout(
                draw, fonts,
                anchor=mfn(0.295, 0.420), box_pos=(60, 268),
                title="HUGGED MLCC + PGND VIAS",
                sub="1.8 nH LOOP · -18 dB EMI",
                accent=C_EMERALD, alpha=a_ok,
            )
            draw_callout(
                draw, fonts,
                anchor=mfn(0.555, 0.500), box_pos=(1014, 1368),
                title="COMPACT SW + QUIET TOP FB",
                sub="MINIMAL dV/dt ANTENNA · CLEAN FB",
                accent=C_CYAN, alpha=smoothstep(88.5, 89.3, t) * a_ok, align="right",
            )

    # ---------------- SHOT 4: DESIGN RULE CARD & CENTERED OUTRO ----------------
    else:
        draw_design_rule_card(draw, fonts, t)
        draw_centered_outro(draw, fonts, t)

    draw_subtitle(draw, fonts, t)

    ov = np.array(overlay, dtype=np.float32)
    a = ov[:, :, 3:4] / 255.0
    out = base.astype(np.float32) * (1.0 - a) + ov[:, :, :3] * a
    return np.clip(out, 0, 255).astype(np.uint8)


def load_all_scenes() -> dict:
    return {
        "s01a": fit_frame(SCENES_DIR / "s01a_buck_hero.png"),
        "s01b": fit_frame(SCENES_DIR / "s01b_buck_thermal_emi.png"),
        "s02a": fit_frame(SCENES_DIR / "s02a_buck_bad_top.png"),
        "s02b": fit_frame(SCENES_DIR / "s02b_buck_good_top.png"),
        "s03":  fit_frame(SCENES_DIR / "s03_buck_cross_section.png"),
        "s04":  fit_frame(SCENES_DIR / "s04_buck_pro_board.png"),
    }


def run_preview():
    out_dir = Path("/tmp/buck_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    key_frames = [
        ("01_s01a_hero",        4.20),
        ("02_s01_emi_scan",    10.90),
        ("03_s02a_smooth_out", 17.00),
        ("04_s02a_hotloop_12", 35.50),
        ("05_s02a_45v_spike",  46.50),
        ("06_s02a_sw_fb_trap", 57.20),
        ("07_s03_mlcc_dcbias", 67.50),
        ("08_s02_slider_mid",  78.80),
        ("09_s02b_pro_fixed",  92.50),
        ("10_act5_rule",      105.00),
        ("11_outro",          108.60),
    ]
    thumbs = []
    for name, ts in key_frames:
        fi = min(N_FRAMES - 1, int(round(ts * FPS)))
        fr = render_frame(fi, scenes, fonts, vig)
        p = out_dir / f"{name}.jpg"
        Image.fromarray(fr).save(p, quality=92)
        thumbs.append(Image.fromarray(fr).resize((270, 480), Image.LANCZOS))
        print(f"Previewed {p}")

    sheet = Image.new("RGB", (270 * 4, 480 * 3))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % 4) * 270, (i // 4) * 480))
    sp = out_dir / "sheet_11.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering 2-pass EBU R128 -14.0 LUFS voice-00 + Buck PI SFX stereo audio ({DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading unified Midnight-Blue Buck assets & streaming {N_FRAMES} frames...")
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
    ap.add_argument("--preview", action="store_true", help="Render 11 keyframe previews + 4x3 contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
