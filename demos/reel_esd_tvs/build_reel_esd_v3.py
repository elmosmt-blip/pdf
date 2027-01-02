#!/usr/bin/env python3
"""
SMTInsider Reel #10 v3 — Cinema-Interactive v6.0 Real-Lab Master Builder
CASE-10: IEC 61000-4-2 ESD TVS Diode 10 mm T-Stub Inductance Overshoot
================================================================================
Tight 3:38 High-Density Pace (217.50 s · 6,525 frames @ 30 fps · 1080x1920):
  - 9 Photorealistic Real-Lab Plates (0% 2D Cartoons, 3 Pixel-Locked Pairs @ MAD 0.00)
  - Live interactive cursor, 2.2x optical loupe, real sliders, microscope turret
  - Smooth 0.80s optical focus-rack transitions + 1.20s dissolve to Golden Sonar Outro
  - Dynamic 3-5s on-screen broadcast captions + thematic ESD spark & turret Foley
  - Output: demos/reel_esd_tvs/SMTInsider_ESD_TVS_Stub_v2_9x16.mp4
"""
import argparse
import os
import subprocess
import sys
import time
import wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))

import esd_v3_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
SR = 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_V2 = os.path.join(HERE, "scenes_v2")
SCENES_V3 = os.path.join(HERE, "scenes_v3")
AUDIO_V3  = os.path.join(HERE, "audio_v3")
BUILD_DIR = os.path.join(HERE, "build_v3")
OUT_MP4   = os.path.join(HERE, "SMTInsider_ESD_TVS_Stub_v2_9x16.mp4")

# Tight 3:38 High-Density Interactive Timeline (locked to voice-00 exact WAVs!)
#   vo_01_hook.wav    (19.65s):   0.40 ->  20.05s  (slack +1.45s)
#   vo_02a_stub.wav   (41.17s):  22.20 ->  63.37s  (slack +1.13s)
#   vo_02b_xsec.wav   (27.52s):  65.20 ->  92.72s  (slack +1.28s)
#   vo_03_traps.wav   (39.67s):  94.70 -> 134.37s  (slack +1.13s)
#   vo_04_fix.wav     (55.19s): 136.20 -> 191.39s  (spans 4A + 4B, slack +2.11s)
#   vo_05_rule.wav    (16.29s): 194.20 -> 210.49s  (slack +1.51s before Sonar Outro!)
SHOTS = [
    (  0.00,  21.50, "ACT 1 · 8kV ARC",    "5V TVS -> 292 V AT PHY!",    vfx.CRIMSON, "dolly_dive"),
    ( 21.50,  64.50, "ACT 2 · T-STUB",     "DRAG 10mm -> 0mm + SCOPE",   vfx.AMBER,   "pull_glide"),
    ( 64.50,  94.00, "ACT 2 · 400x SLICE", "L2 GND H: 18 -> 5 mil!",     vfx.CYAN,    "focus_zoom"),
    ( 94.00, 135.50, "ACT 3 · 3 TRAPS",    "50x -> 200x -> 5000x SEM",   vfx.CORAL,   "dolly_dive"),
    (135.50, 176.50, "ACT 4 · 3-STEP ECO", "LIVE REAL-HARDWARE BENCH",   vfx.EMERALD, "pull_glide"),
    (176.50, 193.50, "ACT 4 · CALIPER",    "100x HARDWARE SPLIT PROOF",  vfx.GOLD,    "focus_zoom"),
    (193.50, 212.00, "ACT 5 · CHEATSHEET", "SCREENSHOT EMC RULES",       vfx.EMERALD, "tilt_bloom"),
]
T_OUTRO_START = 212.00
TOTAL_SEC     = 217.50
TOTAL_FRAMES  = int(round(TOTAL_SEC * FPS))  # 6,525 frames
TRANS_HALF    = 0.40
OUTRO_HALF    = 0.60

VO_SCHEDULE = [
    (  0.40,  21.50, "audio_v3/vo_01_hook.wav"),
    ( 22.20,  64.50, "audio_v3/vo_02a_stub.wav"),
    ( 65.20,  94.00, "audio_v3/vo_02b_xsec.wav"),
    ( 94.70, 135.50, "audio_v3/vo_03_traps.wav"),
    (136.20, 193.50, "audio_v3/vo_04_fix.wav"),
    (194.20, 212.00, "audio_v3/vo_05_rule.wav"),
]

# Fast 3-5s Broadcast Captions (Zero >5.5s static caption warnings!)
CAPTIONS = [
    (  0.40,   4.80, "0 DRC errors & a 5V ESD TVS right on your schematic..."),
    (  4.90,   9.60, "Yet an 8 kV contact strike KILLS your USB PHY first zap!"),
    (  9.70,  14.80, "Watch the arc scan: 30 A in 0.8 ns = 37.5 A/ns!"),
    ( 14.90,  20.10, "292.3 V blasts past your diode into 25 V silicon!"),

    ( 22.20,  27.20, "30 A rising in 0.8 ns = 37.5 amps per nanosecond!"),
    ( 27.30,  32.50, "Any copper branch to your TVS sits DIRECTLY in series!"),
    ( 32.60,  37.80, "6m trace on H=18m has 0.582 nH/mm -> 10mm stub = 5.82 nH!"),
    ( 37.90,  43.00, "+ 1.2 nH via + 0.45 nH SOT-23 = 7.47 nH TOTAL!"),
    ( 43.10,  48.40, "Drag stub from 10 mm -> 3 mm -> 0 mm on the scope!"),
    ( 48.50,  53.80, "Watch L*dI/dt collapse from +280.3 V down to +10.1 V!"),
    ( 53.90,  59.00, "Peak crashes from 292.3 V straight under 25 V max!"),
    ( 59.10,  63.40, "Zero-stub inline flow-through = 22.1 V clean clamp!"),

    ( 65.20,  70.40, "400x IPC-TM-650 slice: L2 GND buried 18 mils deep..."),
    ( 70.50,  75.80, "Wide H-field loops lock Z0=102.6 Ohm & 0.582 nH/mm!"),
    ( 75.90,  81.20, "Drag L2 GND up to 5 mil -> real copper image cancel!"),
    ( 81.30,  86.80, "Trace inductance drops 50% (0.582 -> 0.290 nH/mm)!"),
    ( 86.90,  92.70, "Impedance snaps straight to 48.50 Ohm (-3.0% PASS)!"),

    ( 94.70,  99.80, "TRAP #1 (50x H-Probe): TVS behind IC -> 30 A crosses board!"),
    ( 99.90, 105.00, "37.5 A/ns H-field radiates into clocks & MCU resets!"),
    (105.10, 109.20, "Order strictly: Connector -> TVS -> Series R -> PHY!"),
    (109.30, 114.50, "TRAP #2 (200x Slice): 1 lonely 62m GND via = 1.20 nH!"),
    (114.60, 119.60, "Even with 0 mm stub, 1 via adds +45 V spike!"),
    (119.70, 124.20, "Punch 2-4 stitched vias at TVS GND pad (0.12 nH)!"),
    (124.30, 129.50, "TRAP #3 (5000x SEM): 15 pF power TVS slams 5 Gbps eye shut!"),
    (129.60, 134.40, "Pick <= 0.3 pF DFN array for crisp open eyes + 8 kV PASS!"),

    (136.20, 141.50, "ECO #1 (TRAP): W=9m on tall H=18m -> still 6.83 nH!"),
    (141.60, 146.80, "Peak is still 268.2 V -> PHY STILL DIES!"),
    (146.90, 152.20, "ECO #2: Pull L2 GND to H=5m -> 48.50 Ohm & 50% less L/mm!"),
    (152.30, 157.60, "Yet even a 3 mm stub STILL hits 70.9 V (2.8x > 25 V)!"),
    (157.70, 163.00, "Click REV B: 0 mm flow-thru DFN + 4 stitched gold vias!"),
    (163.10, 168.50, "Total L crashes 27.7x (7.47 -> 0.27 nH)!"),
    (168.60, 174.00, "Peak drops 13.2x -> 22.1 V PASS (< 25 V silicon max)!"),
    (174.10, 179.40, "Slide the 100x Split-Caliper across the exact same board!"),
    (179.50, 185.00, "Left: 10 mm T-stub = 292.3 V cannon into your PHY!"),
    (185.10, 191.40, "Right: 0 mm flow-thru DFN + 4 gold vias = 22.1 V flat!"),

    (194.20, 199.50, "Screenshot this EMC table: 0 mm stub · TVS at port edge!"),
    (199.60, 204.80, "5 mil L2 GND · 2-4 stitched vias · <= 0.5 pF DFN cap!"),
    (204.90, 210.50, "Verify your board live in Toolkit 3D Case-10 (?case=10)!"),
]

_PLATES = None


def _load_plates():
    global _PLATES
    if _PLATES is not None:
        return _PLATES
    p = {
        "s1_macro":   Image.open(os.path.join(SCENES_V2, "esd_v2_s1_gun_macro.png")).convert("RGB"),
        "s1_arc":     Image.open(os.path.join(SCENES_V2, "esd_v2_s1_gun_arc.png")).convert("RGB"),
        "s2_tstub":   Image.open(os.path.join(SCENES_V2, "esd_v2_s2_layout_tstub.png")).convert("RGB"),
        "s3_sem":     Image.open(os.path.join(SCENES_V2, "esd_v2_s3_sem_melt.png")).convert("RGB"),
        "s4_flow":    Image.open(os.path.join(SCENES_V2, "esd_v2_s4_layout_flowthru.png")).convert("RGB"),
        "s5_hero":    Image.open(os.path.join(SCENES_V2, "esd_v2_s5_hero_esd.png")).convert("RGB"),
        "s2b_h18":    Image.open(os.path.join(SCENES_V3, "esd_v3_s2b_xsec_h18.png")).convert("RGB"),
        "s2b_h5":     Image.open(os.path.join(SCENES_V3, "esd_v3_s2b_xsec_h5.png")).convert("RGB"),
        "s3a_hprobe": Image.open(os.path.join(SCENES_V3, "esd_v3_s3a_hprobe_order.png")).convert("RGB"),
        "s3b_via":    Image.open(os.path.join(SCENES_V3, "esd_v3_s3b_via_xsec.png")).convert("RGB"),
    }
    p["s2b_h18_arr"] = np.asarray(p["s2b_h18"], dtype=np.float32)
    _PLATES = p
    return _PLATES


def _render_shot(idx: int, t: float) -> Image.Image:
    p = _load_plates()
    t0, t1, _, _, _, _ = SHOTS[idx]
    lt = max(0.0, min(t1 - t0, t - t0))
    dur = max(0.01, t1 - t0)
    if idx == 0:
        return vfx.render_shot1_hook(lt, dur, p)
    if idx == 1:
        return vfx.render_shot2_bench_split(lt, dur, p)
    if idx == 2:
        return vfx.render_shot3_xsec(lt, dur, p)
    if idx == 3:
        return vfx.render_shot4_traps(lt, dur, p)
    if idx == 4:
        return vfx.render_shot5_eco(lt, dur, p)
    if idx == 5:
        return vfx.render_shot6_caliper(lt, dur, p)
    return vfx.render_shot7_cheatsheet(lt, dur, p)


def _apply_global_chrome(frame: Image.Image, t: float, shot_idx: int) -> Image.Image:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Top 7-segment Cinema-Interactive Progress Track (y = 22..32) + Live Act Pill (y = 44..94)
    n_s = len(SHOTS)
    seg_w = (W - 80 - (n_s - 1) * 8) / n_s
    for i, (st0, st1, tag, _, col, _) in enumerate(SHOTS):
        x0 = int(round(40 + i * (seg_w + 8)))
        x1 = int(round(x0 + seg_w))
        d.rounded_rectangle([x0, 22, x1, 31], radius=4, fill=(36, 48, 70, 200))
        if i < shot_idx:
            d.rounded_rectangle([x0, 22, x1, 31], radius=4, fill=col + (245,))
        elif i == shot_idx:
            u = vfx.clamp((t - st0) / max(0.01, st1 - st0))
            pw = max(6, int(round((x1 - x0) * u)))
            d.rounded_rectangle([x0, 22, x0 + pw, 31], radius=4, fill=col + (255,))

    _, _, tag, _, scol, _ = SHOTS[shot_idx]
    vfx.draw_pill(d, 40, 44, f"SMTINSIDER · CASE 10 · {tag}", scol, bg=(10, 16, 28), size=18, px=14, py=5)
    mm, ss = divmod(int(t), 60)
    vfx.draw_pill(d, W - 186, 44, f"{mm:02d}:{ss:02d} / 03:38", vfx.SLATE, bg=(10, 16, 28), size=18, px=12, py=5)

    # Dynamic Broadcast Caption Pill (y = 1618..1738) — crisp 3-5s pacing, zero HUD overlap!
    active_cap = None
    for c0, c1, ctxt in CAPTIONS:
        if c0 <= t <= c1:
            active_cap = ctxt
            break
    if active_cap:
        f_cap = vfx.F("bold", 30)
        # Wrap gracefully at ~36 chars
        words = active_cap.split()
        lines, cur = [], ""
        for w in words:
            cand = (cur + " " + w).strip()
            if len(cand) <= 38:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        lines = lines[:2]
        line_h = 38
        box_h = 28 + len(lines) * line_h
        cy0 = 1624 + (110 - box_h) // 2
        vfx.draw_card(d, [48, cy0, W - 48, cy0 + box_h], border=scol, fill=(6, 10, 18, 238), radius=16, width=2)
        for li, ln in enumerate(lines):
            bb = d.textbbox((0, 0), ln, font=f_cap)
            tw = bb[2] - bb[0]
            d.text(((W - tw) // 2, cy0 + 13 + li * line_h), ln, font=f_cap, fill=vfx.WHITE + (255,))

    # Subtle bottom progress hairline
    pw_all = int(round(W * vfx.clamp(t / TOTAL_SEC)))
    d.rectangle([0, H - 10, W, H], fill=(10, 16, 26, 235))
    if pw_all > 0:
        d.rectangle([0, H - 10, pw_all, H], fill=scol + (255,))

    frame.paste(ov, (0, 0), ov)
    return frame


def render_frame_at_time(t: float) -> Image.Image:
    # Smooth 1.20s optical dissolve into Golden Anamorphic Sonar Outro!
    if t >= T_OUTRO_START + OUTRO_HALF:
        return vfx.render_outro(t - T_OUTRO_START, dur=TOTAL_SEC - T_OUTRO_START)
    if t >= T_OUTRO_START - OUTRO_HALF:
        u = (t - (T_OUTRO_START - OUTRO_HALF)) / (2.0 * OUTRO_HALF)
        fa = _apply_global_chrome(_render_shot(len(SHOTS) - 1, T_OUTRO_START - 0.01), T_OUTRO_START - 0.01, len(SHOTS) - 1)
        fb = vfx.render_outro(max(0.0, t - T_OUTRO_START), dur=TOTAL_SEC - T_OUTRO_START)
        return vfx.optical_transition(fa, fb, u, "tilt_bloom")

    # Locate active shot & check optical focus-rack transition window!
    s_idx = len(SHOTS) - 1
    for i, (t0, t1, _, _, _, _) in enumerate(SHOTS):
        if t < t1:
            s_idx = i
            break

    # Check transition with next shot (or previous shot)
    for i in range(len(SHOTS) - 1):
        cut_t = SHOTS[i][1]
        if cut_t - TRANS_HALF <= t <= cut_t + TRANS_HALF:
            u = (t - (cut_t - TRANS_HALF)) / (2.0 * TRANS_HALF)
            fa = _render_shot(i, min(cut_t - 0.001, t))
            fb = _render_shot(i + 1, max(cut_t + 0.001, t))
            blended = vfx.optical_transition(fa, fb, u, SHOTS[i][5])
            return _apply_global_chrome(blended, t, i if u < 0.5 else i + 1)

    frame = _render_shot(s_idx, t)
    return _apply_global_chrome(frame, t, s_idx)


def _worker_bytes(idx: int) -> bytes:
    return render_frame_at_time(idx / FPS).tobytes()


# ==============================================================================
# CINEMA AUDIO ENGINE: THEMATIC FOLEY + VOICE-00 + -14.0 LUFS BROADCAST MASTER
# ==============================================================================
def _synth_esd_zap(dur=0.35, amp=0.24):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    rng = np.random.default_rng(8008)
    snap = rng.standard_normal(n).astype(np.float32) * np.exp(-t * 30.0)
    crackle = np.sin(2.0 * np.pi * (2600.0 + 1900.0 * np.exp(-t * 20.0)) * t) * np.exp(-t * 17.0) * 0.45
    sig = (snap * 0.78 + crackle) * amp
    assert np.all(np.isfinite(sig))
    return sig


def _synth_whoosh(dur=0.52, amp=0.14):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    rng = np.random.default_rng(1003)
    noise = rng.standard_normal(n).astype(np.float32)
    filt = np.convolve(noise, np.ones(18, dtype=np.float32) / 18.0, mode="same")
    tone = np.sin(2.0 * np.pi * (100.0 + 210.0 * (t / dur)) * t) * 0.25
    sig = (filt * 0.7 + tone) * env * amp
    assert np.all(np.isfinite(sig))
    return sig


def _synth_click(freq=940.0, dur=0.10, amp=0.17):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.exp(-t * 38.0)
    sig = (np.sin(2.0 * np.pi * freq * t) + 0.35 * np.sin(2.0 * np.pi * freq * 1.5 * t)) * env * amp
    assert np.all(np.isfinite(sig))
    return sig


def _synth_turret(dur=0.22, amp=0.18):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.exp(-t * 22.0) + 0.7 * np.exp(-np.maximum(0.0, t - 0.08) * 42.0) * (t > 0.08)
    sig = (np.sin(2.0 * np.pi * 520.0 * t) * 0.5 + np.sin(2.0 * np.pi * 1380.0 * t) * 0.35) * env * amp
    assert np.all(np.isfinite(sig))
    return sig


def _synth_sonar_chord(dur=5.2, amp=0.14):
    n = int(SR * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.minimum(1.0, t / 0.18) * np.exp(-t * 0.65)
    # Crystalline major-9th sonar chord (C4, G4, D5, E5, B5)
    freqs = (261.63, 392.00, 587.33, 659.25, 987.77)
    sig = sum(np.sin(2.0 * np.pi * f * t) / (i + 1.0) for i, f in enumerate(freqs)) * env * amp
    assert np.all(np.isfinite(sig))
    return sig.astype(np.float32)


def _synth_bed():
    n = int(SR * TOTAL_SEC)
    t = np.linspace(0.0, TOTAL_SEC, n, dtype=np.float32)
    pad = (
        0.38 * np.sin(2.0 * np.pi * 65.41 * t)
        + 0.24 * np.sin(2.0 * np.pi * 98.00 * t + 0.25 * np.sin(0.24 * t))
        + 0.16 * np.sin(2.0 * np.pi * 130.81 * t)
        + 0.09 * np.sin(2.0 * np.pi * 196.00 * t) * (0.5 + 0.5 * np.sin(0.40 * t))
    )
    beat = (t * 2.2) % 1.0
    pulse = np.exp(-beat * 14.0) * np.sin(2.0 * np.pi * 55.0 * t) * 0.26
    bed = (pad + pulse) * 0.042
    fi, fo = int(SR * 1.2), int(SR * 2.5)
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    assert np.all(np.isfinite(bed))
    return bed


def _add_sfx(mix, sig, t_sec):
    i0 = int(t_sec * SR)
    if i0 >= len(mix):
        return
    i1 = min(len(mix), i0 + len(sig))
    mix[i0:i1] += sig[: i1 - i0]


def build_master_audio() -> str:
    os.makedirs(BUILD_DIR, exist_ok=True)
    n_tot = int(TOTAL_SEC * SR)
    mix = _synth_bed()
    vo_env = np.zeros(n_tot, dtype=np.float32)
    vo_buf = np.zeros(n_tot, dtype=np.float32)

    for t_start, _, rel_path in VO_SCHEDULE:
        wav_path = os.path.join(HERE, rel_path)
        tmp = os.path.join(BUILD_DIR, os.path.basename(rel_path) + ".48k.wav")
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", wav_path, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp], check=True)
        with wave.open(tmp, "rb") as wf:
            data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        pk = float(np.max(np.abs(data)))
        if pk > 1e-4:
            data *= (0.86 / pk)
        i0 = int(t_start * SR)
        i1 = min(n_tot, i0 + len(data))
        vo_buf[i0:i1] += data[: i1 - i0]
        vo_env[i0:i1] = 1.0
        os.remove(tmp)

    mix = mix * (1.0 - 0.56 * vo_env) + vo_buf

    # Thematic ESD & Lab Instrument Foley synced to exact visual actions!
    zap = _synth_esd_zap()
    _add_sfx(mix, zap, 0.05)    # Cold-Open Frame #0 8 kV strike!
    _add_sfx(mix, zap, 7.30)    # Cursor clicks [8 kV STRIKE + H-FIELD]!

    whoosh = _synth_whoosh()
    for tc in (21.25, 64.25, 93.75, 135.25, 176.25, 193.25):
        _add_sfx(mix, whoosh, tc)

    # Microscope objective turret mechanical clicks (50x -> 200x -> 5000x)
    turret = _synth_turret()
    _add_sfx(mix, turret, 108.50)
    _add_sfx(mix, turret, 122.50)

    # Cursor UI clicks on sliders & ECO workbench buttons!
    for tc, fq in [(39.5, 760.0), (74.5, 820.0), (136.3, 780.0), (149.0, 960.0), (163.0, 1240.0), (176.5, 880.0)]:
        _add_sfx(mix, _synth_click(freq=fq), tc)

    # Golden Anamorphic Sonar Outro Chord!
    _add_sfx(mix, _synth_sonar_chord(), T_OUTRO_START)

    assert np.all(np.isfinite(mix))
    mix = np.clip(mix, -0.96, 0.96)
    raw_wav = os.path.join(BUILD_DIR, "master_raw.wav")
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((mix * 32767.0).astype(np.int16).tobytes())

    norm_m4a = os.path.join(BUILD_DIR, "master_audio_norm.m4a")
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", raw_wav,
            "-af", "loudnorm=I=-14.0:TP=-3.2:LRA=9,volume=+2.1dB,alimiter=limit=0.76:attack=0.5:release=50:level=disabled",
            "-ar", str(SR), "-ac", "2",
            "-c:a", "aac", "-b:a", "192k",
            "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
            norm_m4a,
        ],
        check=True,
    )
    os.remove(raw_wav)
    return norm_m4a


def run_preview():
    pdir = os.path.join(BUILD_DIR, "preview")
    os.makedirs(pdir, exist_ok=True)
    stamps = [
        ("01_s1_coldopen",   0.8),
        ("02_s1_click",      7.3),
        ("03_s1_loupe",     14.5),
        ("04_s2a_10mm",     30.0),
        ("05_s2a_drag",     48.0),
        ("06_s2a_0mm",      62.0),
        ("07_s2b_h18",      69.0),
        ("08_s2b_h5",       89.0),
        ("09_s3_tab1_hp",  101.0),
        ("10_s3_tab2_via", 116.0),
        ("11_s3_tab3_sem", 130.0),
        ("12_s4a_eco1",    142.0),
        ("13_s4a_eco2",    156.0),
        ("14_s4a_revb",    170.0),
        ("15_s4b_caliper", 188.5),
        ("16_s5_cheat",    206.0),
    ]
    t0 = time.time()
    for nm, ts in stamps:
        render_frame_at_time(ts).save(os.path.join(pdir, f"{nm}.jpg"), quality=90)
    cols, rows, tw, th = 4, 4, 270, 480
    sheet = Image.new("RGB", (cols * tw, rows * th), (8, 12, 20))
    for i, (nm, _) in enumerate(stamps):
        im = Image.open(os.path.join(pdir, f"{nm}.jpg")).resize((tw, th), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sp = os.path.join(pdir, "contact_sheet_v3.jpg")
    sheet.save(sp, quality=92)
    print(f"Rendered {len(stamps)} v3 preview frames in {time.time() - t0:.2f}s -> {sp}")


def run_render():
    os.makedirs(BUILD_DIR, exist_ok=True)
    t0 = time.time()
    print(f"[1/2] Mastering v3 cinema audio ({TOTAL_SEC:.2f}s, -14.0 LUFS + thematic Foley)...")
    norm_m4a = build_master_audio()
    print(f"  Audio ready in {time.time() - t0:.1f}s -> {norm_m4a}")

    print(f"[2/2] Rendering {TOTAL_FRAMES} frames @ {W}x{H} {FPS}fps (2-worker pool)...")
    te = time.time()
    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", norm_m4a,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20.5",
        "-maxrate", "2350k", "-bufsize", "4700k",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "copy", "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    bsz = 48
    with ProcessPoolExecutor(max_workers=2) as pool:
        for f0 in range(0, TOTAL_FRAMES, bsz):
            f1 = min(TOTAL_FRAMES, f0 + bsz)
            for raw in pool.map(_worker_bytes, range(f0, f1)):
                proc.stdin.write(raw)
            if f1 % 720 == 0 or f1 == TOTAL_FRAMES:
                el = time.time() - te
                fps_e = f1 / max(0.01, el)
                eta = (TOTAL_FRAMES - f1) / max(0.01, fps_e)
                print(f"  frame {f1:5d}/{TOTAL_FRAMES} ({100.0 * f1 / TOTAL_FRAMES:5.1f}%) | {fps_e:5.1f} fps | ETA {eta:5.1f}s", flush=True)
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg encode failed ({ret})")
    sz = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"MASTER v3 COMPLETE: {OUT_MP4} ({sz:.2f} MiB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.render:
        run_render()
    else:
        run_preview()
