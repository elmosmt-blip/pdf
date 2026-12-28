#!/usr/bin/env python3
"""
SMTInsider Reel #6 — High-Voltage Creepage, Clearance & Carbon Tracking (Cinema-Interactive v5)
===============================================================================================
Flagship certified physics from src/engine/calculators/ext_iec_creepage.js (IEC 60664-1 Ed. 2/3):
  - 800 V DC EV Inverter / GaN Power Stage (Basic Insulation, 4 kV impulse, PD2, <= 2000 m)
  - Parallel ENIG HV busbars: 5.0 mm conductor gap, 8.0 mm pad length, standard FR-4 (CTI 175, Group IIIa)
  - AIR CLEARANCE:  Required 3.0 mm (Table F.2 @ 4 kV) vs Actual 5.0 mm  -> PASS (passes lab hi-pot!)
  - SURFACE CREEPAGE:
      * BAD  (FR-4 CTI 175, No Slot):       Required 8.0 mm vs Actual 5.0 mm  -> FAIL (-3.0 mm, Carbon Tracking!)
      * FIX1 (1.5 mm Milled Air Slot, L=16): Required 8.0 mm vs Actual 10.2 mm -> PASS (+2.2 mm, W >= X=1.0 mm)
      * FIX2 (High-CTI >= 600, Group I):     Required 4.0 mm vs Actual 10.2 mm -> 2.5x SAFETY MARGIN!
  - Bonus rule: Standard solder mask != certified insulation; Altitude > 2000 m applies k_alt (5000 m: x1.48).

Cinema-Interactive v5 Locked Standard (demos/SMTINSIDER_PRODUCTION_STANDARD.md):
  - 100% Unified Glossy Midnight-Blue PCB aesthetic across all 7 studio 3D scenes
  - Live IEC 60664-1 Dual-Bar Telemetry Card (Clearance + Creepage bars + live CTI Group & Margin)
  - Live floating Air Clearance arc vs creeping surface tracking discharge + growing carbon dendrite
  - Double Interactive Emerald Split-Scanner:
      * Slider #1 (65.20..71.50s): Milled 1.5 mm Air Slot (5.0 mm -> 10.2 mm Creepage detour around slot end!)
      * Slider #2 (82.40..87.20s): High-CTI 600 Ceramic Substrate (8.0 mm -> 4.0 mm Required Creepage!)
  - Locked voice-00 baritone narration + tactile SFX mastered to EBU R128 -14.0 LUFS
  - 1080x1920 @ 30fps, 108.50 s (3,255 frames), H.264 High CRF 16
"""
import argparse
import math
import os
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/home/user/pdf")
REEL_DIR = ROOT / "demos/reel_hv_creepage"
SCENES_DIR = REEL_DIR / "scenes"
AUDIO_DIR = REEL_DIR / "audio"
BUILD_DIR = REEL_DIR / "build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_MP4 = REEL_DIR / "SMTInsider_HV_Creepage_9x16.mp4"
FFMPEG = "/tmp/c2v-bin/ffmpeg"

W, H = 1080, 1920
FPS = 30
DURATION = 108.50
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
C_HV_ARC = (180, 235, 255)
C_PANEL_BG = (8, 13, 21)

# Exact 5-Act Timeline synced to voice-00 RMS bursts (105.97 s speech -> 108.50 s master)
SHOTS = [
    (0.00,  14.95),  # Shot 0: s01a -> 6-Month Field Carbon Tracking Scanner -> s01b
    (14.95, 49.30),  # Shot 1: s02a (Air Clearance 5.0/3.0 PASS vs Surface Creepage 5.0/8.0 FAIL + Mask Warning)
    (49.30, 61.40),  # Shot 2: s03  (Cross-section humidity/dust leakage -> Carbon Graphite Tree -> Flashover)
    (61.40, 90.90),  # Shot 3: s02a -> Slider #1 (1.5mm Slot: 10.2mm) -> s02b -> Slider #2 (CTI 600: 4.0mm req) -> s02c
    (90.90, 108.50), # Shot 4: s04  (Progressive Design Rule Card + Centered SMTINSIDER Outro)
]

# Interactive transition windows
T_BURN_SCAN_0, T_BURN_SCAN_1 = 10.00, 12.65
T_SLIDER1_0, T_SLIDER1_1 = 65.20, 71.50   # Milled 1.5 mm Air Slot reveal
T_SLIDER2_0, T_SLIDER2_1 = 82.40, 87.20   # High-CTI 600 Laminate reveal
T_OUTRO_0 = 104.20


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
        "card_t":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 23),
        "hud_lbl": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 17),
        "hud_val": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 27),
        "hud_sm":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 16),
        "badge":   ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 17),
        "sub":     ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 33),
        "rule_k":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 18),
        "rule_h":  ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 35),
        "rule_b":  ImageFont.truetype("/tmp/ttf/Inter-Medium.ttf", 25),
        "rule_m":  ImageFont.truetype("/tmp/ttf/JetBrainsMono-Bold.ttf", 20),
        "outro_b": ImageFont.truetype("/tmp/ttf/Inter-Bold.ttf", 56),
        "outro_s": ImageFont.truetype("/tmp/ttf/JetBrainsMono-Medium.ttf", 22),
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
    """Smooth Ken Burns crop + exact normalized->screen coordinate mapper."""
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
# AUDIO SYNTHESIS (voice-00 + tactile HV SFX -> EBU R128 -14.0 LUFS)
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
        x_old = np.linspace(0.0, 1.0, len(raw))
        x_new = np.linspace(0.0, 1.0, new_n)
        raw = np.interp(x_new, x_old, raw)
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


def synth_hv_crackle(dur=1.4, intensity=1.0, seed=11):
    """Crisp high-voltage corona / carbon-tracking arc crackle (60Hz/120Hz hum + sharp micro-arcs)."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 0.7
    # Subtle 120 Hz + 240 Hz HV buzz
    buzz = 0.25 * np.sin(2 * np.pi * 120 * t) + 0.18 * np.sin(2 * np.pi * 240 * t) + 0.10 * np.sin(2 * np.pi * 600 * t)
    # Sharp bandpass crackle bursts
    noise = rng.standard_normal(n)
    # Differentiate twice for crisp high-frequency electric snap
    snap = np.diff(noise, prepend=0.0)
    # Sparse micro-spark envelope
    sparks = np.zeros(n)
    for _ in range(int(18 * dur)):
        p = int(rng.integers(int(0.05 * n), max(int(0.06 * n), int(0.95 * n))))
        w = int(rng.integers(45, 220))
        sp = np.exp(-np.arange(w) / (w * 0.22)) * rng.uniform(0.5, 1.0)
        end = min(n, p + w)
        sparks[p:end] += sp[: end - p]
    sig = (buzz * 0.35 + snap * sparks * 1.1) * env * intensity
    return sig


def synth_sweep(dur=1.2, f0=180.0, f1=720.0, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 1.1
    f = f0 * ((f1 / f0) ** (t / dur))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (0.55 * np.sin(ph) + 0.25 * np.sin(2 * ph)) * env * gain


def synth_chime(freqs=(523.25, 659.25, 783.99), dur=0.95, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k, f in enumerate(freqs):
        env = np.exp(-t * (3.2 + k * 0.7)) * np.clip(t / 0.015, 0.0, 1.0)
        sig += np.sin(2 * np.pi * f * t) * env
    return sig * (gain / max(1, len(freqs)))


def synth_alert_pulse(dur=0.55, f0=310.0, gain=1.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 5.2) * np.clip(t / 0.01, 0.0, 1.0)
    return (0.7 * np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(2 * np.pi * (f0 * 1.5) * t)) * env * gain


def synth_ambient_bed(dur=DURATION):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # Ultra-subtle low cinema-tech drone (-32 dB under voice)
    bed = (
        0.45 * np.sin(2 * np.pi * 55.0 * t)
        + 0.25 * np.sin(2 * np.pi * 110.0 * t + 0.4 * np.sin(2 * np.pi * 0.12 * t))
        + 0.16 * np.sin(2 * np.pi * 165.0 * t)
        + 0.10 * np.sin(2 * np.pi * 220.0 * t + 0.3 * np.sin(2 * np.pi * 0.08 * t))
    )
    fade_in = np.clip(t / 1.5, 0.0, 1.0)
    fade_out = np.clip((dur - t) / 2.2, 0.0, 1.0)
    return bed * fade_in * fade_out


def build_audio_master() -> Path:
    mix = np.zeros((int(round(DURATION * SR)), 2), dtype=np.float64)
    # Ambient cinema bed
    bed = synth_ambient_bed(DURATION)
    mix[:, 0] += bed * 0.018
    mix[:, 1] += bed * 0.018

    # Voice-00 stems placed at exact act starts
    vo_placements = [
        (0.00,  AUDIO_DIR / "vo_01_hook.wav"),
        (14.95, AUDIO_DIR / "vo_02_physics.wav"),
        (49.30, AUDIO_DIR / "vo_03_tracking.wav"),
        (61.40, AUDIO_DIR / "vo_04_fix.wav"),
        (90.90, AUDIO_DIR / "vo_05_rule.wav"),
    ]
    for t0, path in vo_placements:
        sig = read_wav_mono(path)
        add_stereo(mix, t0, sig, gain=0.92, pan=0.0)

    # Tactile HV SFX precisely locked to visual events
    # 1) 6-Month Field Failure Burn Scan + HV Arc Crackle (10.00..12.8s)
    add_stereo(mix, 10.00, synth_sweep(2.4, 240.0, 140.0, 0.11), pan=0.0)
    add_stereo(mix, 10.60, synth_hv_crackle(2.2, 0.16, seed=7), pan=0.08)

    # 2) Shot 1: Air Clearance PASS ping (24.5s), Surface Creepage FAIL alert + tracking crackle (35.0s, 45.0s)
    add_stereo(mix, 24.40, synth_chime((523.25, 659.25), 0.70, 0.11), pan=0.18)
    add_stereo(mix, 35.00, synth_alert_pulse(0.60, 290.0, 0.15), pan=-0.12)
    add_stereo(mix, 38.80, synth_hv_crackle(1.8, 0.11, seed=21), pan=0.0)
    add_stereo(mix, 45.00, synth_alert_pulse(0.50, 260.0, 0.12), pan=0.0)

    # 3) Shot 2: Cross-section carbon tracking & flashover (54.5s..60.5s)
    add_stereo(mix, 54.60, synth_hv_crackle(2.6, 0.13, seed=33), pan=-0.10)
    add_stereo(mix, 58.20, synth_hv_crackle(2.1, 0.19, seed=44), pan=0.10)

    # 4) Shot 3: Slider #1 CNC Milled Slot sweep + PASS chime (65.2s, 71.2s)
    add_stereo(mix, 65.20, synth_sweep(1.5, 220.0, 680.0, 0.13), pan=-0.15)
    add_stereo(mix, 71.20, synth_chime((523.25, 659.25, 783.99), 0.85, 0.13), pan=0.15)

    # 5) Shot 3: Slider #2 High-CTI 600 sweep + bright triad chime (82.4s, 87.0s)
    add_stereo(mix, 82.40, synth_sweep(1.4, 300.0, 920.0, 0.13), pan=-0.15)
    add_stereo(mix, 87.00, synth_chime((587.33, 739.99, 880.0, 1174.66), 1.05, 0.14), pan=0.12)

    # 6) Shot 4: Design Rule reveal + Outro resolve
    add_stereo(mix, 91.20, synth_chime((440.0, 659.25), 0.75, 0.10), pan=0.0)
    add_stereo(mix, 104.20, synth_chime((523.25, 659.25, 783.99, 1046.5), 1.80, 0.14), pan=0.0)

    # Soft peak safety before EBU R128 mastering
    peak = np.max(np.abs(mix))
    if peak > 0.92:
        mix *= 0.92 / peak

    raw_wav = BUILD_DIR / "audio_raw.wav"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    master_wav = BUILD_DIR / "audio_master_14lufs.wav"
    # True 2-pass EBU R128 loudness normalization + linear true-peak safety ceiling (0.84 = -1.51 dBFS)
    p1 = subprocess.run(
        [
            FFMPEG, "-y", "-i", str(raw_wav),
            "-af", "alimiter=limit=0.84:level=disabled,loudnorm=I=-14.0:TP=-1.5:LRA=7:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    import json, re
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    st = json.loads(m.group(0))
    ln2 = (
        f"alimiter=limit=0.84:level=disabled,"
        f"loudnorm=I=-14.0:TP=-1.5:LRA=7:linear=true:"
        f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
        f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']},"
        f"alimiter=limit=0.85:level=disabled"
    )
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-i", str(raw_wav), "-af", ln2, "-ar", str(SR), "-ac", "2", str(master_wav)],
        check=True,
    )
    return master_wav


# ---------------------------------------------------------------------------
# INTERACTIVE PHYSICS & CINEMA-INTERACTIVE V5 UI PRIMITIVES
# ---------------------------------------------------------------------------
def draw_brand_corner(draw: ImageDraw.ImageDraw, fonts, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    cx, cy = 68, 76
    draw.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), outline=(*C_GOLD, a), width=2)
    draw.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(*C_GOLD, a))
    draw.text((92, 60), "SMTINSIDER", font=fonts["brand"], fill=(*C_WHITE, a))
    draw.text((93, 94), "HV · CREEPAGE & CLEARANCE", font=fonts["tag"], fill=(*C_MUTED, int(215 * alpha)))


def draw_callout(draw: ImageDraw.ImageDraw, fonts, anchor, box_pos, title, sub, accent, alpha=1.0, align="left"):
    if alpha <= 0.01:
        return
    ax, ay = anchor
    bx, by = box_pos
    tb1 = draw.textbbox((0, 0), title, font=fonts["card_t"])
    tb2 = draw.textbbox((0, 0), sub, font=fonts["card_s"])
    tw = max(tb1[2] - tb1[0], tb2[2] - tb2[0])
    bw = tw + 34
    bh = 68
    if align == "right":
        bx = bx - bw

    # Thin leader line + target dot
    ex = bx + bw if ax > bx + bw else (bx if ax < bx else bx + bw * 0.5)
    ey = by + bh * 0.5
    elbow_x = ex + (20 if ax > ex else -20)
    draw.line([(ax, ay), (elbow_x, ey), (ex, ey)], fill=(*accent, int(215 * alpha)), width=2)
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), outline=(*accent, int(190 * alpha)), width=2)
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=(*accent, int(250 * alpha)))

    # Translucent dark glass box + left accent bar
    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh), radius=10,
        fill=(*C_PANEL_BG, int(226 * alpha)), outline=(*accent, int(140 * alpha)), width=1,
    )
    draw.rectangle((bx + 2, by + 10, bx + 6, by + bh - 10), fill=(*accent, int(245 * alpha)))
    draw.text((bx + 18, by + 10), title, font=fonts["card_t"], fill=(*C_WHITE, int(252 * alpha)))
    draw.text((bx + 18, by + 40), sub, font=fonts["card_s"], fill=(*accent, int(235 * alpha)))


def draw_iec_safety_hud(draw: ImageDraw.ImageDraw, fonts,
                        act_clear_mm: float, req_clear_mm: float,
                        act_creep_mm: float, req_creep_mm: float,
                        cti_label: str, cti_color, alpha: float = 1.0,
                        highlight_clear: float = 0.0, creep_reveal: float = 1.0):
    """
    Live IEC 60664-1 Dual-Bar Safety Telemetry Card (top-right, safe above PCB).
    Shows:
      - AIR CLEARANCE bar  (Actual vs Required 3.0 mm threshold tick)
      - SURFACE CREEPAGE bar (Actual vs Required 8.0 -> 4.0 mm dynamic threshold tick!)
      - Live CTI Material Group & Margin readout
    """
    if alpha <= 0.01:
        return
    x0, y0, x1, y1 = 508, 128, 1034, 412
    a = int(255 * alpha)
    creep_ok = act_creep_mm >= req_creep_mm - 0.05
    # Before creepage is revealed (<30.2s), card reflects Air Clearance PASS; once creepage reveals, reflects full status!
    overall_ok = True if creep_reveal < 0.35 else creep_ok
    border_c = C_EMERALD if overall_ok else C_CRIMSON

    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=14,
        fill=(7, 12, 20, int(234 * alpha)),
        outline=(*border_c, int(135 * alpha)), width=2,
    )
    # Header
    draw.text((x0 + 20, y0 + 14), "IEC 60664-1 · 800V DC · PD2", font=fonts["hud_lbl"], fill=(*C_MUTED, int(235 * alpha)))
    badge_txt = "PASS" if overall_ok else "FAIL"
    badge_bg = (12, 54, 38) if overall_ok else (62, 16, 20)
    draw.rounded_rectangle((x1 - 96, y0 + 11, x1 - 18, y0 + 37), radius=6,
                           fill=(*badge_bg, int(235 * alpha)), outline=(*border_c, int(200 * alpha)), width=1)
    draw.text((x1 - 78, y0 + 15), badge_txt, font=fonts["hud_sm"], fill=(*border_c, a))

    # --- Bar 1: AIR CLEARANCE (max scale 12.0 mm) ---
    by1 = y0 + 54
    clear_col = C_CYAN if highlight_clear > 0.2 else C_EMERALD
    draw.text((x0 + 20, by1), "AIR CLEARANCE (4 kV SURGE)", font=fonts["card_s"], fill=(*C_TEXT, int(225 * alpha)))
    c_str = f"{act_clear_mm:.1f} / {req_clear_mm:.1f} mm"
    tb = draw.textbbox((0, 0), c_str, font=fonts["hud_sm"])
    draw.text((x1 - 20 - (tb[2] - tb[0]), by1), c_str, font=fonts["hud_sm"], fill=(*clear_col, a))

    bx0, bx1 = x0 + 20, x1 - 20
    bw = bx1 - bx0
    bar1_y = by1 + 26
    draw.rounded_rectangle((bx0, bar1_y, bx1, bar1_y + 16), radius=5, fill=(22, 30, 44, int(220 * alpha)))
    fill1_w = int(bw * clamp(act_clear_mm / 12.0, 0.0, 1.0))
    draw.rounded_rectangle((bx0, bar1_y, bx0 + max(10, fill1_w), bar1_y + 16), radius=5,
                           fill=(*clear_col, int(225 * alpha)))
    req1_x = bx0 + int(bw * clamp(req_clear_mm / 12.0, 0.0, 1.0))
    draw.line([(req1_x, bar1_y - 5), (req1_x, bar1_y + 21)], fill=(*C_WHITE, a), width=2)
    draw.text((req1_x + 6, bar1_y + 20), f"REQ {req_clear_mm:.1f}mm", font=fonts["card_s"], fill=(*C_MUTED, int(210 * alpha)))

    # --- Bar 2: SURFACE CREEPAGE (max scale 12.0 mm) ---
    cr_a = alpha * (0.28 + 0.72 * clamp(creep_reveal, 0.0, 1.0))
    by2 = y0 + 132
    creep_col = C_EMERALD if creep_ok else C_CRIMSON
    draw.text((x0 + 20, by2), "SURFACE CREEPAGE (PCB)", font=fonts["card_s"], fill=(*C_TEXT, int(235 * cr_a)))
    cr_str = f"{act_creep_mm:.1f} / {req_creep_mm:.1f} mm"
    tb2 = draw.textbbox((0, 0), cr_str, font=fonts["hud_sm"])
    draw.text((x1 - 20 - (tb2[2] - tb2[0]), by2), cr_str, font=fonts["hud_sm"], fill=(*creep_col, int(255 * cr_a)))

    bar2_y = by2 + 26
    draw.rounded_rectangle((bx0, bar2_y, bx1, bar2_y + 18), radius=5, fill=(22, 30, 44, int(220 * cr_a)))
    fill2_w = int(bw * clamp(act_creep_mm / 12.0, 0.0, 1.0))
    draw.rounded_rectangle((bx0, bar2_y, bx0 + max(10, fill2_w), bar2_y + 18), radius=5,
                           fill=(*creep_col, int(235 * cr_a)))
    req2_x = bx0 + int(bw * clamp(req_creep_mm / 12.0, 0.0, 1.0))
    draw.line([(req2_x, bar2_y - 6), (req2_x, bar2_y + 24)], fill=(*C_GOLD, int(255 * cr_a)), width=3)
    req_lbl = f"REQ {req_creep_mm:.1f}mm"
    ltb = draw.textbbox((0, 0), req_lbl, font=fonts["card_s"])
    lx = min(bx1 - (ltb[2] - ltb[0]), max(bx0, req2_x - (ltb[2] - ltb[0]) // 2))
    draw.text((lx, bar2_y + 23), req_lbl, font=fonts["card_s"], fill=(*C_GOLD, int(235 * cr_a)))

    # Big live numeric readout footer
    fy = y0 + 225
    draw.line([(x0 + 20, fy - 8), (x1 - 20, fy - 8)], fill=(45, 58, 78, int(175 * alpha)), width=1)
    if creep_reveal < 0.35:
        m_txt = "AIR: +2.0 mm OK"
        m_col = C_CYAN
    else:
        margin = act_creep_mm - req_creep_mm
        ratio = act_creep_mm / max(0.1, req_creep_mm)
        if margin < 0:
            m_txt = f"{margin:+.1f} mm SHORT"
        elif ratio >= 2.0:
            m_txt = f"+{margin:.1f} mm ({ratio:.1f}x)"
        else:
            m_txt = f"+{margin:.1f} mm OK"
        m_col = creep_col
    draw.text((x0 + 20, fy + 2), m_txt, font=fonts["hud_val"], fill=(*m_col, a))

    ctb = draw.textbbox((0, 0), cti_label, font=fonts["hud_sm"])
    draw.text((x1 - 20 - (ctb[2] - ctb[0]), fy + 10), cti_label, font=fonts["hud_sm"], fill=(*cti_color, int(240 * alpha)))


def draw_jagged_arc(draw: ImageDraw.ImageDraw, p0, p1, t: float, color_core, color_glow,
                    alpha: float = 1.0, jitter: float = 14.0, width: int = 3, seed_offset: int = 0):
    """Draw a realistic jagged high-voltage electric arc filament between p0 and p1."""
    if alpha <= 0.01:
        return
    segs = 14
    pts = []
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / L, dx / L
    # 15Hz flicker cadence for crisp HV arc feel
    step_t = int(t * 18) + seed_offset
    for i in range(segs + 1):
        u = i / segs
        bx = p0[0] + dx * u
        by = p0[1] + dy * u
        if 0 < i < segs:
            env = math.sin(math.pi * u)
            h = math.sin(step_t * 12.9898 + i * 78.233) * 43758.5453
            rnd = (h - math.floor(h)) * 2.0 - 1.0
            off = rnd * jitter * env
            bx += nx * off
            by += ny * off
        pts.append((bx, by))
    draw.line(pts, fill=(*color_glow, int(90 * alpha)), width=width + 8)
    draw.line(pts, fill=(*color_glow, int(170 * alpha)), width=width + 3)
    draw.line(pts, fill=(*color_core, int(252 * alpha)), width=width)


def draw_curved_clearance_arc(draw: ImageDraw.ImageDraw, p0, p1, lift_px: float,
                              color, alpha: float, label: str = None, font=None):
    """Floating arched Air Clearance line-of-sight indicator above the PCB pads."""
    if alpha <= 0.01:
        return
    pts = []
    steps = 36
    for i in range(steps + 1):
        u = i / steps
        x = p0[0] + (p1[0] - p0[0]) * u
        y = p0[1] + (p1[1] - p0[1]) * u - lift_px * math.sin(math.pi * u)
        pts.append((x, y))
    # Dashed arc + soft glow
    draw.line(pts, fill=(*color, int(65 * alpha)), width=9)
    for i in range(0, len(pts) - 1, 2):
        draw.line([pts[i], pts[i + 1]], fill=(*color, int(235 * alpha)), width=3)
    # Arrowheads at both ends
    for px, py, sgn in [(p0[0], p0[1], 1), (p1[0], p1[1], -1)]:
        draw.polygon(
            [(px, py), (px + sgn * 14, py - 11), (px + sgn * 12, py - 2)],
            fill=(*color, int(245 * alpha)),
        )
    if label and font:
        mx = int((p0[0] + p1[0]) * 0.5)
        my = int((p0[1] + p1[1]) * 0.5 - lift_px - 34)
        tb = draw.textbbox((0, 0), label, font=font)
        lw = tb[2] - tb[0]
        draw.rounded_rectangle((mx - lw // 2 - 12, my - 5, mx + lw // 2 + 12, my + 24), radius=7,
                               fill=(7, 16, 26, int(228 * alpha)), outline=(*color, int(200 * alpha)), width=1)
        draw.text((mx - lw // 2, my), label, font=font, fill=(*color, int(252 * alpha)))


def draw_polyline_animated(draw: ImageDraw.ImageDraw, pts, t: float, color_core, color_glow,
                           alpha: float, width: int = 6, pulse_speed: float = 0.55,
                           label: str = None, label_pos=None, font=None):
    """Draw a glowing continuous path with an animated traveling energy pulse along its polyline."""
    if alpha <= 0.01 or len(pts) < 2:
        return
    draw.line(pts, fill=(*color_glow, int(75 * alpha)), width=width + 10)
    draw.line(pts, fill=(*color_glow, int(195 * alpha)), width=width)
    draw.line(pts, fill=(*color_core, int(235 * alpha)), width=max(2, width - 3))

    # Compute cumulative arc length
    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total_l = max(1.0, lens[-1])

    def sample(dist):
        dist = clamp(dist, 0.0, total_l)
        for i in range(1, len(pts)):
            if dist <= lens[i]:
                seg = max(1e-6, lens[i] - lens[i - 1])
                f = (dist - lens[i - 1]) / seg
                return (
                    pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f,
                    pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f,
                )
        return pts[-1]

    # Two travelling energy packets along the surface path
    for k in range(2):
        u = (t * pulse_speed + k * 0.5) % 1.0
        d1 = u * total_l
        d0 = max(0.0, d1 - total_l * 0.14)
        sub_pts = [sample(d0 + (d1 - d0) * (j / 8.0)) for j in range(9)]
        draw.line(sub_pts, fill=(*C_WHITE, int(245 * alpha)), width=width)
        tip = sub_pts[-1]
        draw.ellipse((tip[0] - 8, tip[1] - 8, tip[0] + 8, tip[1] + 8), fill=(*C_WHITE, int(250 * alpha)))

    if label and label_pos and font:
        lx, ly = int(label_pos[0]), int(label_pos[1])
        tb = draw.textbbox((0, 0), label, font=font)
        lw = tb[2] - tb[0]
        draw.rounded_rectangle((lx - lw // 2 - 12, ly - 5, lx + lw // 2 + 12, ly + 25), radius=7,
                               fill=(8, 14, 22, int(232 * alpha)), outline=(*color_glow, int(210 * alpha)), width=1)
        draw.text((lx - lw // 2, ly), label, font=font, fill=(*color_core, int(252 * alpha)))


def draw_growing_carbon_tree(draw: ImageDraw.ImageDraw, p0, p1, progress: float, t: float, alpha: float):
    """Draw a creeping jagged black-charred carbon tracking dendrite with glowing ember tip."""
    if alpha <= 0.01 or progress <= 0.02:
        return
    segs = 22
    pts = []
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    n_vis = max(2, int(round(segs * clamp(progress, 0.0, 1.0))) + 1)
    for i in range(n_vis):
        u = i / segs
        x = p0[0] + dx * u
        # Deterministic organic zigzag
        wob = (math.sin(i * 2.15 + 0.5) * 14.0 + math.cos(i * 4.7) * 7.0) * math.sin(math.pi * u)
        y = p0[1] + dy * u + wob
        pts.append((x, y))
    # Charred soot halo + black dendritic core
    draw.line(pts, fill=(14, 10, 10, int(130 * alpha)), width=22)
    draw.line(pts, fill=(18, 12, 12, int(225 * alpha)), width=9)
    # Fine side branches
    for i in range(3, len(pts) - 1, 3):
        bx, by = pts[i]
        sgn = 1 if (i % 2 == 0) else -1
        br = [(bx, by), (bx + 12, by + sgn * 22), (bx + 26, by + sgn * 36)]
        draw.line(br, fill=(18, 14, 14, int(195 * alpha)), width=4)
    # Glowing hot tracking ember right at the growing tip
    tx, ty = pts[-1]
    pulse = 0.72 + 0.28 * math.sin(t * 16.0)
    draw.ellipse((tx - 16, ty - 16, tx + 16, ty + 16), fill=(255, 92, 32, int(125 * alpha * pulse)))
    draw.ellipse((tx - 7, ty - 7, tx + 7, ty + 7), fill=(255, 224, 145, int(245 * alpha * pulse)))


def draw_split_scanner_bar(draw: ImageDraw.ImageDraw, fonts, split_x: int,
                           left_lbl: str, right_lbl: str, accent, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    a = int(255 * alpha)
    y_top, y_bot = 438, 1410
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, int(90 * alpha)), width=12)
    draw.line([(split_x, y_top), (split_x, y_bot)], fill=(*accent, a), width=3)

    cy = 588
    # Center circular handle with vector < > chevrons (never missing TTF glyphs!)
    draw.ellipse((split_x - 21, cy - 21, split_x + 21, cy + 21),
                 fill=(10, 18, 28, int(242 * alpha)), outline=(*accent, a), width=2)
    draw.polygon([(split_x - 11, cy), (split_x - 4, cy - 6), (split_x - 4, cy + 6)], fill=(*accent, a))
    draw.polygon([(split_x + 11, cy), (split_x + 4, cy - 6), (split_x + 4, cy + 6)], fill=(*accent, a))

    # Left pill (FIXED / NEW)
    ltb = draw.textbbox((0, 0), left_lbl, font=fonts["card_s"])
    lw = ltb[2] - ltb[0]
    lx1 = split_x - 28
    lx0 = max(24, lx1 - lw - 24)
    if lx1 - lx0 > 40:
        draw.rounded_rectangle((lx0, cy - 17, lx1, cy + 17), radius=8,
                               fill=(8, 22, 18, int(235 * alpha)), outline=(*accent, int(205 * alpha)), width=1)
        draw.text((lx0 + 12, cy - 9), left_lbl, font=fonts["card_s"], fill=(*accent, a))

    # Right pill (OLD / BEFORE)
    rtb = draw.textbbox((0, 0), right_lbl, font=fonts["card_s"])
    rw = rtb[2] - rtb[0]
    rx0 = split_x + 28
    rx1 = min(W - 24, rx0 + rw + 24)
    if rx1 - rx0 > 40:
        draw.rounded_rectangle((rx0, cy - 17, rx1, cy + 17), radius=8,
                               fill=(28, 12, 15, int(235 * alpha)), outline=(*C_CRIMSON, int(195 * alpha)), width=1)
        draw.text((rx0 + 12, cy - 9), right_lbl, font=fonts["card_s"], fill=(*C_CRIMSON, a))


# ---------------------------------------------------------------------------
# SUBTITLES (100% synced to voice-00 RMS bursts, golden highlighted keywords)
# ---------------------------------------------------------------------------
SUBTITLES = [
    # Shot 0 (0.00..14.95s)
    (0.05,  5.30,  [("You left ", C_WHITE), ("5 mm", C_GOLD), (" between your ", C_WHITE), ("800 V DC", C_GOLD), (" rails —\nplenty of air clearance.", C_WHITE)]),
    (5.80,  9.55,  [("On a clean lab bench, the board passes\n", C_WHITE), ("hi-pot without a spark.", C_EMERALD)]),
    (9.90,  14.70, [("Six months later in the field, a ", C_WHITE), ("black carbon arc", C_CRIMSON), ("\nburns right across the PCB.", C_WHITE)]),

    # Shot 1 (14.95..49.30s)
    (14.95, 20.45, [("Clearance and creepage are ", C_WHITE), ("not the same distance.", C_GOLD)]),
    (20.55, 27.60, [("Clearance is through ", C_WHITE), ("air", C_CYAN), (" — for 4 kV surge,\nIEC 60664 needs ", C_WHITE), ("3 mm", C_EMERALD), (".", C_WHITE)]),
    (27.60, 29.95, [("So your ", C_WHITE), ("5 mm gap", C_EMERALD), (" passes air clearance easily.", C_WHITE)]),
    (30.10, 33.45, [("Creepage is the shortest path ", C_WHITE), ("along the PCB surface.", C_AMBER)]),
    (33.65, 41.90, [("On FR-4 (", C_WHITE), ("CTI 175", C_CRIMSON), (", PD2), 800 V requires ", C_WHITE), ("8 full mm", C_CRIMSON), (" —", C_WHITE)]),
    (42.20, 44.60, [("leaving you ", C_WHITE), ("3 millimeters short.", C_CRIMSON)]),
    (44.75, 49.00, [("And no — ", C_WHITE), ("standard solder mask", C_GOLD), ("\ndoes not count as certified insulation.", C_CRIMSON)]),

    # Shot 2 (49.30..61.40s)
    (49.30, 54.45, [("Add humidity and microscopic dust, and\n", C_WHITE), ("surface leakage heats the epoxy.", C_AMBER)]),
    (54.65, 57.75, [("Over time, FR-4 chars into ", C_WHITE), ("conductive graphite —", C_CRIMSON)]),
    (57.85, 61.10, [("growing a ", C_WHITE), ("black carbon bridge", C_CRIMSON), (" until the rails flash over.", C_WHITE)]),

    # Shot 3 (61.40..90.90s)
    (61.40, 64.50, [("Two textbook fixes stop ", C_WHITE), ("carbon tracking cold.", C_EMERALD)]),
    (64.80, 73.90, [("First, mill a ", C_WHITE), ("1.5 mm through-board air slot", C_EMERALD), ("\n— wider than the 1 mm IEC dust threshold.", C_WHITE)]),
    (74.20, 81.80, [("Clearance stays 5 mm, while creepage detours\nto ", C_WHITE), ("10.2 mm", C_EMERALD), (" — passing with margin.", C_WHITE)]),
    (82.05, 86.70, [("Second, upgrade to a ", C_WHITE), ("Group I laminate (CTI >= 600)", C_GOLD), (" —", C_WHITE)]),
    (86.80, 90.65, [("cutting required creepage in half from ", C_WHITE), ("8 mm down to 4 mm.", C_EMERALD)]),

    # Shot 4 (90.90..108.50s)
    (90.90, 93.70, [("Never trust ", C_WHITE), ("solder mask", C_CRIMSON), (" on high-voltage boards.", C_WHITE)]),
    (93.80, 98.60, [("Separate clearance from creepage, and\n", C_WHITE), ("mill slots wider than 1 mm.", C_EMERALD)]),
    (98.75, 104.10, [("Specify ", C_WHITE), ("high-CTI laminate", C_GOLD), (" — plus altitude\nderating above ", C_WHITE), ("2,000 meters.", C_CYAN)]),
    (104.30, 107.80, [("Follow ", C_WHITE), ("SMT Insider", C_GOLD), (" for more hardware engineering.", C_WHITE)]),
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

    # Split into lines preserving color segments
    lines = [[]]
    for txt, col in segs:
        parts = txt.split("\n")
        for idx, p in enumerate(parts):
            if idx > 0:
                lines.append([])
            if p:
                lines[-1].append((p, col))

    font = fonts["sub"]
    line_heights = []
    line_widths = []
    for ln in lines:
        w_sum = 0
        for p, _ in ln:
            tb = draw.textbbox((0, 0), p, font=font)
            w_sum += tb[2] - tb[0]
        line_widths.append(w_sum)
        line_heights.append(44)

    max_w = max(line_widths) if line_widths else 0
    total_h = sum(line_heights)
    cx = W // 2
    by = 1585 - total_h // 2
    pad_x, pad_y = 28, 18
    draw.rounded_rectangle(
        (cx - max_w // 2 - pad_x, by - pad_y, cx + max_w // 2 + pad_x, by + total_h + pad_y),
        radius=16, fill=(6, 10, 16, int(196 * alpha)),
    )
    cy = by
    for ln, lw, lh in zip(lines, line_widths, line_heights):
        x = cx - lw // 2
        for p, col in ln:
            draw.text((x, cy), p, font=font, fill=(*col, int(252 * alpha)))
            tb = draw.textbbox((0, 0), p, font=font)
            x += tb[2] - tb[0]
        cy += lh


def draw_design_rule_card(draw: ImageDraw.ImageDraw, fonts, t: float):
    a_card = smoothstep(91.10, 91.90, t) * (1.0 - smoothstep(103.65, 104.30, t))
    if a_card <= 0.01:
        return
    x0, y0, x1, y1 = 68, 186, 1012, 650
    draw.rounded_rectangle(
        (x0, y0, x1, y1), radius=20,
        fill=(8, 13, 21, int(236 * a_card)),
        outline=(*C_GOLD, int(155 * a_card)), width=2,
    )
    draw.rectangle((x0 + 26, y0 + 28, x0 + 32, y0 + 132), fill=(*C_GOLD, int(248 * a_card)))
    draw.text((x0 + 50, y0 + 28), "DESIGN RULE · HV CREEPAGE & CLEARANCE", font=fonts["rule_k"], fill=(*C_GOLD, int(240 * a_card)))
    draw.text((x0 + 50, y0 + 62), "Never trust solder mask at HV", font=fonts["rule_h"], fill=(*C_WHITE, int(252 * a_card)))

    # 3 progressive engineering bullets synced to voice-00
    bullets = [
        (93.80, "Separate Air Clearance (3.0 mm) from Surface Creepage (8.0 mm)"),
        (96.55, "Mill through-board air slots >= 1.5 mm wide (X >= 1.0 mm PD2)"),
        (98.80, "Specify High-CTI >= 600 laminate + altitude k_alt > 2,000 m"),
    ]
    by = y0 + 150
    for bt, btxt in bullets:
        ab = smoothstep(bt, bt + 0.45, t) * a_card
        if ab > 0.01:
            draw.ellipse((x0 + 50, by + 10, x0 + 60, by + 20), fill=(*C_EMERALD, int(245 * ab)))
            draw.text((x0 + 76, by), btxt, font=fonts["rule_b"], fill=(*C_TEXT, int(248 * ab)))
        by += 54

    # Bottom verified metrics strip
    am = smoothstep(100.80, 101.40, t) * a_card
    if am > 0.01:
        my = y0 + 336
        draw.line([(x0 + 34, my - 16), (x1 - 34, my - 16)], fill=(46, 58, 78, int(190 * am)), width=1)
        draw.text((x0 + 44, my), "FR-4 NO SLOT: 5.0/8.0 mm", font=fonts["rule_m"], fill=(*C_CRIMSON, int(245 * am)))
        draw.text((x0 + 382, my), "SLOT + CTI 600: 10.2/4.0 mm", font=fonts["rule_m"], fill=(*C_EMERALD, int(245 * am)))
        draw.rounded_rectangle((x1 - 196, my - 7, x1 - 38, my + 32), radius=8,
                               fill=(14, 58, 42, int(235 * am)), outline=(*C_EMERALD, int(215 * am)), width=1)
        draw.text((x1 - 178, my), "2.5x MARGIN", font=fonts["rule_m"], fill=(*C_EMERALD, int(252 * am)))
        draw.text((x0 + 48, my + 48), "IEC 60664-1 · 800V DC · 4 kV IMPULSE · PD2 · 5000 m k_alt = 1.48x",
                  font=fonts["card_s"], fill=(*C_MUTED, int(215 * am)))


def draw_centered_outro(draw: ImageDraw.ImageDraw, fonts, t: float):
    a = smoothstep(T_OUTRO_0, T_OUTRO_0 + 0.65, t)
    if a <= 0.01:
        return
    # Soft dark backdrop over board for crisp emblem pop
    draw.rectangle((0, 0, W, H), fill=(6, 10, 16, int(168 * a)))
    cx, cy = W // 2, H // 2 - 40
    # Emblem ring
    r = 34
    draw.ellipse((cx - r, cy - 118 - r, cx + r, cy - 118 + r), outline=(*C_GOLD, int(245 * a)), width=3)
    draw.ellipse((cx - 10, cy - 118 - 10, cx + 10, cy - 118 + 10), fill=(*C_GOLD, int(252 * a)))
    # Brand title
    tb = draw.textbbox((0, 0), "SMTINSIDER", font=fonts["outro_b"])
    bw = tb[2] - tb[0]
    draw.text((cx - bw // 2, cy - 54), "SMTINSIDER", font=fonts["outro_b"], fill=(*C_WHITE, int(255 * a)))
    # Tagline pill
    sub = "HARDWARE ENGINEERING · PCB & SMT"
    stb = draw.textbbox((0, 0), sub, font=fonts["outro_s"])
    sw = stb[2] - stb[0]
    draw.rounded_rectangle((cx - sw // 2 - 22, cy + 28, cx + sw // 2 + 22, cy + 72), radius=10,
                           fill=(10, 16, 26, int(220 * a)), outline=(*C_GOLD, int(155 * a)), width=1)
    draw.text((cx - sw // 2, cy + 38), sub, font=fonts["outro_s"], fill=(*C_GOLD, int(245 * a)))


# ---------------------------------------------------------------------------
# MASTER FRAME RENDERER
# ---------------------------------------------------------------------------
def render_frame(fi: int, scenes: dict, fonts: dict, vig: np.ndarray) -> np.ndarray:
    t = fi / FPS

    # 1) Determine active shot & gentle Ken Burns motion
    if t < SHOTS[0][1]:
        # Shot 0: s01a -> 6-Month Field Burn Scanner -> s01b
        u = clamp(t / SHOTS[0][1])
        z = 1.0 + 0.038 * u
        px = -0.008 * u
        py = 0.006 * u
        a_arr, mfn = kb_crop(scenes["s01a"], z, px, py)
        if t >= T_BURN_SCAN_0:
            b_arr, _ = kb_crop(scenes["s01b"], z, px, py)
            p_scan = ease_in_out_cubic((t - T_BURN_SCAN_0) / (T_BURN_SCAN_1 - T_BURN_SCAN_0))
            sx = int(round(W * p_scan))
            base = a_arr.copy()
            if sx > 0:
                base[:, :sx] = b_arr[:, :sx]
        else:
            base = a_arr
            sx = 0

    elif t < SHOTS[1][1]:
        # Shot 1: s02a (Air Clearance vs Surface Creepage)
        u = clamp((t - SHOTS[1][0]) / (SHOTS[1][1] - SHOTS[1][0]))
        z = 1.0 + 0.035 * u
        base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
        sx = 0

    elif t < SHOTS[2][1]:
        # Shot 2: s03 (Cross-section Carbon Tracking)
        u = clamp((t - SHOTS[2][0]) / (SHOTS[2][1] - SHOTS[2][0]))
        z = 1.02 + 0.040 * u
        base, mfn = kb_crop(scenes["s03"], z, 0.0, -0.008 * u)
        sx = 0

    elif t < SHOTS[3][1]:
        # Shot 3: Double Emerald Split-Scanner (s02a -> s02b -> s02c)
        u = clamp((t - SHOTS[3][0]) / (SHOTS[3][1] - SHOTS[3][0]))
        z = 1.0 + 0.025 * u
        if t < T_SLIDER1_0:
            base, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            sx = 0
        elif t < T_SLIDER1_1:
            arr_old, mfn = kb_crop(scenes["s02a"], z, 0.0, 0.0)
            arr_new, _ = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            p1 = ease_in_out_cubic((t - T_SLIDER1_0) / (T_SLIDER1_1 - T_SLIDER1_0))
            sx = int(round(W * p1))
            base = arr_old.copy()
            if sx > 0:
                base[:, :sx] = arr_new[:, :sx]
        elif t < T_SLIDER2_0:
            base, mfn = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            sx = W
        elif t < T_SLIDER2_1:
            arr_old, mfn = kb_crop(scenes["s02b"], z, 0.0, 0.0)
            arr_new, _ = kb_crop(scenes["s02c"], z, 0.0, 0.0)
            p2 = ease_in_out_cubic((t - T_SLIDER2_0) / (T_SLIDER2_1 - T_SLIDER2_0))
            sx = int(round(W * p2))
            base = arr_old.copy()
            if sx > 0:
                base[:, :sx] = arr_new[:, :sx]
        else:
            base, mfn = kb_crop(scenes["s02c"], z, 0.0, 0.0)
            sx = W

    else:
        # Shot 4: s04 (800V Inverter PCB + Design Rule + Outro)
        u = clamp((t - SHOTS[4][0]) / (SHOTS[4][1] - SHOTS[4][0]))
        z = 1.0 + 0.036 * u
        base, mfn = kb_crop(scenes["s04"], z, -0.008 * u, 0.006 * u)
        sx = 0

    # Smooth cross-fades between acts (0.28s)
    for k in range(1, len(SHOTS)):
        ts = SHOTS[k][0]
        if abs(t - ts) < 0.16:
            fade = 1.0 - 0.35 * (1.0 - abs(t - ts) / 0.16)
            base = (base.astype(np.float32) * fade).astype(np.uint8)

    # Subtle cinematic vignette
    base = np.clip(base.astype(np.float32) * vig, 0, 255).astype(np.uint8)

    # 2) RGBA Overlay compositing
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")

    # Top-left SMTINSIDER watermark (hides cleanly during centered outro)
    a_brand = 1.0 - smoothstep(T_OUTRO_0 - 0.1, T_OUTRO_0 + 0.4, t)
    draw_brand_corner(draw, fonts, alpha=a_brand)

    # ---------------- SHOT 0: 800V BUSBARS + 6-MONTH CARBON BURN SCAN ----------------
    if t < SHOTS[0][1]:
        a0 = smoothstep(0.35, 0.95, t) * (1.0 - smoothstep(14.40, 14.90, t))
        draw_callout(
            draw, fonts,
            anchor=mfn(0.46, 0.46), box_pos=(66, 258),
            title="800V DC BUSBARS · 5.0 mm GAP",
            sub="LAB HI-POT: PASS · NO AIR ARC",
            accent=C_GOLD, alpha=a0 * (1.0 - 0.25 * smoothstep(10.0, 11.2, t)),
        )
        # Field-failure scanner line + pill
        if T_BURN_SCAN_0 <= t <= T_BURN_SCAN_1 + 0.25:
            a_sc = smoothstep(T_BURN_SCAN_0, T_BURN_SCAN_0 + 0.2, t) * (1.0 - smoothstep(T_BURN_SCAN_1 - 0.1, T_BURN_SCAN_1 + 0.22, t))
            if a_sc > 0.01 and 15 < sx < W - 15:
                draw.line([(sx, 390), (sx, 1230)], fill=(*C_CRIMSON, int(95 * a_sc)), width=14)
                draw.line([(sx, 390), (sx, 1230)], fill=(*C_CRIMSON, int(250 * a_sc)), width=3)
                lbl = "6 MONTHS IN FIELD · PD2"
                tb = draw.textbbox((0, 0), lbl, font=fonts["card_s"])
                lw = tb[2] - tb[0]
                px0 = clamp(sx - lw // 2 - 14, 30, W - lw - 58)
                draw.rounded_rectangle((px0, 398, px0 + lw + 28, 430), radius=8,
                                       fill=(42, 10, 14, int(235 * a_sc)), outline=(*C_CRIMSON, int(225 * a_sc)), width=1)
                draw.text((px0 + 14, 405), lbl, font=fonts["card_s"], fill=(*C_CRIMSON, int(252 * a_sc)))

        # Live HV electric spark across the burned carbon bridge once revealed!
        if t > 11.05:
            a_arc = smoothstep(11.05, 11.50, t) * a0
            p_top = mfn(0.495, 0.470)
            p_bot = mfn(0.515, 0.498)
            draw_jagged_arc(draw, p_top, p_bot, t, (255, 245, 210), C_AMBER, alpha=a_arc * 0.95, jitter=11.0, width=3)
            draw_callout(
                draw, fonts,
                anchor=mfn(0.505, 0.485), box_pos=(66, 1295),
                title="SURFACE CARBON TRACKING",
                sub="FR-4 EPOXY CHARS INTO GRAPHITE!",
                accent=C_CRIMSON, alpha=a_arc,
            )

    # ---------------- SHOT 1: AIR CLEARANCE (PASS) vs SURFACE CREEPAGE (FAIL) ----------------
    elif t < SHOTS[1][1]:
        a1 = smoothstep(15.10, 15.70, t) * (1.0 - smoothstep(48.75, 49.25, t))

        # Left & right pad voltage tags (appear cleanly right on the gold pads!)
        p_hvp = mfn(0.217, 0.495)
        p_hvn = mfn(0.781, 0.495)
        for px, py, txt, col in [(p_hvp[0], p_hvp[1], "+800V DC", C_CRIMSON), (p_hvn[0], p_hvn[1], "0V RTN", C_CYAN)]:
            tb = draw.textbbox((0, 0), txt, font=fonts["badge"])
            lw = tb[2] - tb[0]
            draw.rounded_rectangle((px - lw // 2 - 12, py - 15, px + lw // 2 + 12, py + 17), radius=7,
                                   fill=(10, 14, 22, int(218 * a1)), outline=(*col, int(200 * a1)), width=1)
            draw.text((px - lw // 2, py - 8), txt, font=fonts["badge"], fill=(*col, int(250 * a1)))

        # Live IEC 60664-1 Dual-Bar HUD (fades in smoothly at 20.8s; creepage row illuminates at 30.2s!)
        a_hud = smoothstep(20.6, 21.4, t) * a1
        draw_iec_safety_hud(
            draw, fonts,
            act_clear_mm=5.0, req_clear_mm=3.0,
            act_creep_mm=5.0, req_creep_mm=8.0,
            cti_label="FR-4 · CTI 175 (IIIa)", cti_color=C_AMBER,
            alpha=a_hud,
            highlight_clear=smoothstep(20.5, 22.0, t) * (1.0 - smoothstep(29.8, 31.0, t)),
            creep_reveal=smoothstep(30.2, 31.4, t),
        )

        # 1) Floating Air Clearance Arc (20.6..49.2s)
        a_clr = smoothstep(20.6, 21.6, t) * a1
        if a_clr > 0.01:
            clr_lbl = "AIR CLEARANCE: 5.0 mm (PASS >= 3.0)" if t > 24.0 else "AIR CLEARANCE: 5.0 mm"
            draw_curved_clearance_arc(
                draw, mfn(0.323, 0.405), mfn(0.676, 0.405), lift_px=96.0,
                color=C_CYAN, alpha=a_clr, label=clr_lbl, font=fonts["badge"],
            )

        # 2) Creeping Surface Discharge + Growing Carbon Dendrite (30.2..49.2s)
        a_crp = smoothstep(30.2, 31.2, t) * a1
        if a_crp > 0.01:
            pL = mfn(0.323, 0.515)
            pR = mfn(0.676, 0.515)
            crp_pts = [pL, mfn(0.41, 0.522), mfn(0.50, 0.508), mfn(0.59, 0.520), pR]
            crp_lbl = "SURFACE CREEPAGE: 5.0 mm < 8.0 mm!" if t > 34.8 else "SURFACE CREEPAGE: 5.0 mm"
            draw_polyline_animated(
                draw, crp_pts, t, (255, 228, 175), C_CRIMSON, alpha=a_crp,
                width=6, pulse_speed=0.65,
                label=crp_lbl, label_pos=mfn(0.50, 0.578), font=fonts["badge"],
            )
            # Growing charred carbon tree starting at 35.5s
            prog = smoothstep(35.5, 44.5, t)
            draw_growing_carbon_tree(draw, mfn(0.326, 0.515), mfn(0.672, 0.515), prog, t, a_crp)

        # 3) Standard Solder Mask != Certified Insulation warning callout (44.8..49.2s)
        a_msk = smoothstep(44.8, 45.5, t) * a1
        if a_msk > 0.01:
            draw_callout(
                draw, fonts,
                anchor=mfn(0.50, 0.635), box_pos=(66, 1300),
                title="SOLDER MASK != INSULATION",
                sub="IEC 60664-1 IGNORES STANDARD MASK",
                accent=C_GOLD, alpha=a_msk,
            )

    # ---------------- SHOT 2: CROSS-SECTION CARBON TRACKING & FLASHOVER ----------------
    elif t < SHOTS[2][1]:
        a2 = smoothstep(49.50, 50.10, t) * (1.0 - smoothstep(60.85, 61.35, t))

        draw_iec_safety_hud(
            draw, fonts,
            act_clear_mm=5.0, req_clear_mm=3.0,
            act_creep_mm=5.0, req_creep_mm=8.0,
            cti_label="FR-4 · CTI 175 (IIIa)", cti_color=C_CRIMSON,
            alpha=a2,
        )

        # Top callout pointing right to the moisture/dust tracking zone on thin blue mask
        draw_callout(
            draw, fonts,
            anchor=mfn(0.51, 0.485), box_pos=(66, 428),
            title="HUMIDITY + DUST (PD2)",
            sub="SURFACE LEAKAGE HEATS FR-4 EPOXY",
            accent=C_AMBER, alpha=a2,
        )

        # Subtle glowing leakage & thermal ember at the black carbon tree on s03 (center x≈0.48, y≈0.50)
        p_burn = mfn(0.478, 0.502)
        pulse = 0.65 + 0.35 * math.sin(t * 14.0)
        a_heat = smoothstep(51.2, 54.0, t) * a2
        if a_heat > 0.01:
            for r, col, op in [(58, C_CRIMSON, 42), (34, C_AMBER, 85), (14, (255, 235, 175), 185)]:
                draw.ellipse((p_burn[0] - r, p_burn[1] - r, p_burn[0] + r, p_burn[1] + r),
                             fill=(*col, int(op * a_heat * pulse)))

        # Flashover electric arc between left & right gold busbars (57.6..61.3s)
        a_flash = smoothstep(57.6, 58.3, t) * a2
        if a_flash > 0.01:
            draw_jagged_arc(draw, mfn(0.32, 0.468), mfn(0.66, 0.505), t, (255, 250, 235), C_CYAN,
                            alpha=a_flash, jitter=22.0, width=4, seed_offset=3)
            draw_jagged_arc(draw, mfn(0.32, 0.468), mfn(0.66, 0.505), t, (255, 225, 140), C_CRIMSON,
                            alpha=a_flash * 0.85, jitter=16.0, width=3, seed_offset=19)

        # Bottom callout pointing to the carbonized tree eating into FR-4 laminate
        draw_callout(
            draw, fonts,
            anchor=mfn(0.48, 0.545), box_pos=(66, 1300),
            title="CONDUCTIVE CARBON BRIDGE",
            sub="EPOXY CHARS -> FLASHOVER SHORT",
            accent=C_CRIMSON, alpha=smoothstep(54.4, 55.2, t) * a2,
        )

    # ---------------- SHOT 3: DOUBLE EMERALD SPLIT-SCANNER (SLOT + HIGH-CTI) ----------------
    elif t < SHOTS[3][1]:
        a3 = smoothstep(61.60, 62.20, t) * (1.0 - smoothstep(90.35, 90.85, t))

        # Live interpolated metrics synchronized with BOTH sliders!
        p1 = ease_in_out_cubic(clamp((t - T_SLIDER1_0) / (T_SLIDER1_1 - T_SLIDER1_0)))
        p2 = ease_in_out_cubic(clamp((t - T_SLIDER2_0) / (T_SLIDER2_1 - T_SLIDER2_0)))

        act_creep = 5.0 + (10.2 - 5.0) * p1
        req_creep = 8.0 + (4.0 - 8.0) * p2
        if p2 > 0.5:
            cti_lbl, cti_col = "GROUP I · CTI 600", C_EMERALD
        else:
            cti_lbl, cti_col = "FR-4 · CTI 175 (IIIa)", C_AMBER

        draw_iec_safety_hud(
            draw, fonts,
            act_clear_mm=5.0, req_clear_mm=3.0,
            act_creep_mm=act_creep, req_creep_mm=req_creep,
            cti_label=cti_lbl, cti_color=cti_col,
            alpha=a3,
        )

        # Pad tags (+800V / 0V)
        for nx, ny, txt, col in [(0.217, 0.495, "+800V DC", C_GOLD), (0.781, 0.495, "0V RTN", C_CYAN)]:
            px, py = mfn(nx, ny)
            tb = draw.textbbox((0, 0), txt, font=fonts["badge"])
            lw = tb[2] - tb[0]
            draw.rounded_rectangle((px - lw // 2 - 11, py - 14, px + lw // 2 + 11, py + 16), radius=7,
                                   fill=(10, 14, 22, int(212 * a3)), outline=(*col, int(190 * a3)), width=1)
            draw.text((px - lw // 2, py - 7), txt, font=fonts["badge"], fill=(*col, int(248 * a3)))

        # Slider #1 visual bar (Milled 1.5 mm Air Slot)
        if T_SLIDER1_0 <= t <= T_SLIDER1_1:
            a_s1 = smoothstep(T_SLIDER1_0, T_SLIDER1_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER1_1 - 0.25, T_SLIDER1_1, t))
            draw_split_scanner_bar(
                draw, fonts, sx,
                "1.5mm AIR SLOT · 10.2mm", "NO SLOT · 5.0mm",
                C_EMERALD, alpha=a_s1,
            )

        # After Slider #1 completes: draw LIVE Air Clearance across slot (5.0 mm) + LIVE Emerald Creepage detour AROUND slot end (10.2 mm)!!
        if t > T_SLIDER1_1 - 0.35:
            a_detour = smoothstep(T_SLIDER1_1 - 0.35, T_SLIDER1_1 + 0.45, t) * a3
            # Hide detour briefly only if Slider #2 bar is passing right across the center? No, keep it subtly visible and brighter after Slider #2!
            dim_s2 = 1.0 - 0.55 * (smoothstep(T_SLIDER2_0, T_SLIDER2_0 + 0.4, t) * (1.0 - smoothstep(T_SLIDER2_1 - 0.4, T_SLIDER2_1, t)))
            ad = a_detour * dim_s2

            # Floating cyan air clearance line straight across the milled slot
            draw_curved_clearance_arc(
                draw, mfn(0.323, 0.445), mfn(0.676, 0.445), lift_px=26.0,
                color=C_CYAN, alpha=ad * 0.92,
                label="AIR: 5.0 mm (UNCHANGED)", font=fonts["card_s"],
            )

            # Exact geometric surface creepage detour around the rounded top end of the milled slot!
            detour_pts = [
                mfn(0.323, 0.392),
                mfn(0.398, 0.352),
                mfn(0.448, 0.338),
                mfn(0.500, 0.333),
                mfn(0.552, 0.338),
                mfn(0.602, 0.352),
                mfn(0.676, 0.392),
            ]
            det_lbl = "CREEPAGE DETOUR: 10.2 mm (PASS!)" if p2 < 0.5 else "CREEPAGE: 10.2 mm vs 4.0 mm REQ (2.5x!)"
            draw_polyline_animated(
                draw, detour_pts, t, (188, 255, 224), C_EMERALD, alpha=ad,
                width=6, pulse_speed=0.52,
                label=det_lbl, label_pos=mfn(0.50, 0.303), font=fonts["badge"],
            )

            # Slot width dimension callout (between Slider #1 and Slider #2)
            a_w = smoothstep(71.4, 72.1, t) * (1.0 - smoothstep(81.8, 82.5, t)) * a3
            if a_w > 0.01:
                draw_callout(
                    draw, fonts,
                    anchor=mfn(0.50, 0.585), box_pos=(66, 1300),
                    title="MILLED AIR SLOT >= 1.5 mm",
                    sub="EXCEEDS IEC PD2 THRESHOLD X = 1.0 mm",
                    accent=C_EMERALD, alpha=a_w,
                )

        # Slider #2 visual bar (High-CTI 600 Ceramic Substrate)
        if T_SLIDER2_0 <= t <= T_SLIDER2_1:
            a_s2 = smoothstep(T_SLIDER2_0, T_SLIDER2_0 + 0.25, t) * (1.0 - smoothstep(T_SLIDER2_1 - 0.25, T_SLIDER2_1, t))
            draw_split_scanner_bar(
                draw, fonts, sx,
                "CTI >= 600 · 4.0mm REQ", "FR-4 175 · 8.0mm REQ",
                C_GOLD, alpha=a_s2,
            )

        # After Slider #2 completes: High-CTI callout pointing to the bright white ceramic edge!
        if t > T_SLIDER2_1 - 0.2:
            a_cti = smoothstep(T_SLIDER2_1 - 0.2, T_SLIDER2_1 + 0.45, t) * a3
            draw_callout(
                draw, fonts,
                anchor=mfn(0.50, 0.684), box_pos=(66, 1300),
                title="GROUP I LAMINATE (CTI >= 600)",
                sub="CUTS REQ CREEPAGE IN HALF: 8.0 -> 4.0 mm",
                accent=C_GOLD, alpha=a_cti,
            )

    # ---------------- SHOT 4: DESIGN RULE CARD & CENTERED OUTRO ----------------
    else:
        draw_design_rule_card(draw, fonts, t)
        draw_centered_outro(draw, fonts, t)

    # Subtitles (always clean & legible above bottom safe zone)
    draw_subtitle(draw, fonts, t)

    # Alpha-composite RGBA overlay onto RGB base
    ov = np.array(overlay, dtype=np.float32)
    a = ov[:, :, 3:4] / 255.0
    out = base.astype(np.float32) * (1.0 - a) + ov[:, :, :3] * a
    return np.clip(out, 0, 255).astype(np.uint8)


def load_all_scenes() -> dict:
    return {
        "s01a": fit_frame(SCENES_DIR / "s01a_hv_bus_hero.png"),
        "s01b": fit_frame(SCENES_DIR / "s01b_hv_tracking_burn.png"),
        "s02a": fit_frame(SCENES_DIR / "s02a_gap_solid_5mm.png"),
        "s02b": fit_frame(SCENES_DIR / "s02b_gap_milled_slot.png"),
        "s02c": fit_frame(SCENES_DIR / "s02c_gap_high_cti_slot.png"),
        "s03":  fit_frame(SCENES_DIR / "s03_cross_section_tracking.png"),
        "s04":  fit_frame(SCENES_DIR / "s04_hv_inverter_board.png"),
    }


def run_preview():
    out_dir = Path("/tmp/hv_preview")
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = load_all_scenes()
    fonts = load_fonts()
    vig = make_vignette_mask()

    key_frames = [
        ("01_s01a_hero",         4.20),
        ("02_s01_burn_scan",    11.45),
        ("03_s02a_clearance",   25.50),
        ("04_s02a_creep_fail",  41.50),
        ("05_s02a_mask_warn",   46.80),
        ("06_s03_tracking",     58.80),
        ("07_s02_slider1_slot", 68.35),
        ("08_s02b_detour_10p2", 76.50),
        ("09_s02_slider2_cti",  84.80),
        ("10_s02c_cti600_4mm",  89.20),
        ("11_act5_rule",       102.20),
        ("12_outro",           106.50),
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
    sp = out_dir / "sheet_12.jpg"
    sheet.save(sp, quality=92)
    print(f"Saved {sp}")


def run_production():
    t0 = time.time()
    print(f"[1/3] Mastering EBU R128 -14 LUFS voice-00 + HV SFX stereo audio ({DURATION:.2f}s)...")
    master_wav = build_audio_master()

    print(f"[2/3] Loading unified Midnight-Blue HV PCB assets & streaming {N_FRAMES} frames...")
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
    ap.add_argument("--preview", action="store_true", help="Render 12 keyframe previews + 4x3 contact sheet")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    else:
        run_production()
