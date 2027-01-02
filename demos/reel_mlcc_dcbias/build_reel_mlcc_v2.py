#!/usr/bin/env python3
"""
Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #12 v2 — CASE-12: MLCC Class-II X5R/X7R DC Bias Capacitance Derating (-80%)
Output: demos/reel_mlcc_dcbias/SMTInsider_MLCC_DC_Bias_Derating_v2_9x16.mp4 (1080x1920, 30 fps, 384.00 s)
Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_mlcc_dcbias/build_reel_mlcc_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_mlcc_dcbias/build_reel_mlcc_v2.py --render
"""
import argparse
import os
import subprocess
import sys
import time
import wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..")))

import mlcc_v2_vfx_sim as vfx

W, H = 1080, 1920
FPS = 30
TOTAL_SEC = 384.0
TOTAL_FRAMES = int(TOTAL_SEC * FPS)  # 11,520 frames

SCENES_DIR = os.path.join(HERE, "scenes_v2")
AUDIO_DIR = os.path.join(HERE, "audio_v2")
BUILD_DIR = os.path.join(HERE, "build_v2")
OUT_MP4 = os.path.join(HERE, "SMTInsider_MLCC_DC_Bias_Derating_v2_9x16.mp4")
FFMPEG = "/tmp/c2v-bin/ffmpeg"

# Timeline boundaries (synced to exact VO WAV durations = 367.32 s)
T_ACT1 = (0.0, 59.5)      # vo_01_hook.wav    56.74s @ 0.50 -> 57.24s
T_ACT2 = (59.5, 131.5)    # vo_02_physics.wav 69.01s @ 60.50 -> 129.51s
T_ACT3 = (131.5, 207.5)   # vo_03_traps.wav   72.99s @ 132.50 -> 205.49s
T_ACT4A = (207.5, 287.5)  # vo_04_fix.wav     98.45s @ 208.50 -> 306.95s (spans 4A + 4B!)
T_ACT4B = (287.5, 309.5)  # 500x Pixel-Locked Split-Caliper Reveal
T_ACT5 = (309.5, 384.0)   # vo_05_rule.wav    70.12s @ 310.50 -> 380.62s + Sonar Outro

VO_SCHEDULE = [
    (0.50, 59.5, "audio_v2/vo_01_hook.wav"),
    (60.50, 131.5, "audio_v2/vo_02_physics.wav"),
    (132.50, 207.5, "audio_v2/vo_03_traps.wav"),
    (208.50, 309.5, "audio_v2/vo_04_fix.wav"),
    (310.50, 384.0, "audio_v2/vo_05_rule.wav"),
]

# Worker-local loaded plates
_PLATES = None


def _load_plates():
    global _PLATES
    if _PLATES is not None:
        return _PLATES
    names = {
        "s1_macro": "mlcc_v2_s1_rail_macro.png",
        "s1_thermal": "mlcc_v2_s1_rail_thermal.png",
        "s2_xsec": "mlcc_v2_s2_xsec_0402_thin.png",
        "s3_crack": "mlcc_v2_s3_flex_crack.png",
        "s4_thick": "mlcc_v2_s4_xsec_0805_thick.png",
        "s5_hero": "mlcc_v2_s5_hero_pdn.png",
    }
    _PLATES = {
        k: Image.open(os.path.join(SCENES_DIR, fn)).convert("RGB")
        for k, fn in names.items()
    }
    return _PLATES


def render_frame_at_time(t: float) -> Image.Image:
    p = _load_plates()
    gf = t / TOTAL_SEC

    if t < T_ACT1[1]:
        img = vfx.render_act1_hook(t, T_ACT1[0], T_ACT1[1], p["s1_macro"], p["s1_thermal"], gf)
    elif t < T_ACT2[1]:
        img = vfx.render_act2_physics(t, T_ACT2[0], T_ACT2[1], p["s2_xsec"], gf)
    elif t < T_ACT3[1]:
        img = vfx.render_act3_traps(t, T_ACT3[0], T_ACT3[1], p["s3_crack"], gf)
    elif t < T_ACT4A[1]:
        img = vfx.render_act4a_toolkit(t, T_ACT4A[0], T_ACT4A[1], p["s5_hero"], gf)
    elif t < T_ACT4B[1]:
        img = vfx.render_act4b_caliper(t, T_ACT4B[0], T_ACT4B[1], p["s2_xsec"], p["s4_thick"], gf)
    else:
        img = vfx.render_act5_rules(t, T_ACT5[0], T_ACT5[1], p["s5_hero"], gf)

    # Smooth 0.35s cross-dip transitions at act cuts
    cuts = [59.5, 131.5, 207.5, 287.5, 309.5]
    for c in cuts:
        dt = abs(t - c)
        if dt < 0.25:
            dim = 0.35 + 0.65 * (dt / 0.25)
            arr = (np.asarray(img, dtype=np.float32) * dim).astype(np.uint8)
            img = Image.fromarray(arr)
            break
    if t < 0.35:
        dim = t / 0.35
        img = Image.fromarray((np.asarray(img, dtype=np.float32) * dim).astype(np.uint8))
    return img


def _worker_render_bytes(idx: int) -> bytes:
    im = render_frame_at_time(idx / FPS)
    return im.tobytes()


# ==============================================================================
# AUDIO ENGINE: REAL-LAB BED + PRECISION SFX + VO MIX (NO NaNs, -14 LUFS)
# ==============================================================================
def _synth_whoosh(sr, dur=0.55, amp=0.14):
    n = int(sr * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    rng = np.random.default_rng(1202)
    noise = rng.standard_normal(n).astype(np.float32)
    # Soft low-pass sweep via cumulative moving average
    k = np.ones(18, dtype=np.float32) / 18.0
    filt = np.convolve(noise, k, mode="same")
    tone = np.sin(2.0 * np.pi * (95.0 + 180.0 * (t / dur)) * t) * 0.28
    sig = (filt * 0.7 + tone) * env * amp
    assert np.all(np.isfinite(sig)), "Non-finite whoosh SFX!"
    return sig


def _synth_click(sr, freq=880.0, dur=0.11, amp=0.16):
    n = int(sr * dur)
    t = np.linspace(0.0, dur, n, dtype=np.float32)
    env = np.exp(-t * 36.0)
    sig = (np.sin(2.0 * np.pi * freq * t) + 0.35 * np.sin(2.0 * np.pi * freq * 1.5 * t)) * env * amp
    assert np.all(np.isfinite(sig))
    return sig


def _synth_bed(sr, total_sec):
    """Subtle dark-lab ambient electronic pulse bed (low level -24 dB under VO)."""
    n = int(sr * total_sec)
    t = np.linspace(0.0, total_sec, n, dtype=np.float32)
    # Warm sub-bass drone + gentle harmonic pad (D minor / lab mood)
    pad = (
        0.38 * np.sin(2.0 * np.pi * 73.42 * t)
        + 0.24 * np.sin(2.0 * np.pi * 110.00 * t + 0.3 * np.sin(0.25 * t))
        + 0.16 * np.sin(2.0 * np.pi * 146.83 * t)
        + 0.09 * np.sin(2.0 * np.pi * 220.00 * t) * (0.5 + 0.5 * np.sin(0.4 * t))
    )
    # Subtle 120 BPM precision lab pulse
    beat = (t * 2.0) % 1.0
    pulse = np.exp(-beat * 14.0) * np.sin(2.0 * np.pi * 55.0 * t) * 0.25
    bed = (pad + pulse) * 0.042
    # Fade in & out
    fi = min(n, int(sr * 1.5))
    fo = min(n, int(sr * 2.5))
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    assert np.all(np.isfinite(bed))
    return bed


def build_master_audio() -> str:
    os.makedirs(BUILD_DIR, exist_ok=True)
    sr = 48000
    n_tot = int(TOTAL_SEC * sr)
    mix = _synth_bed(sr, TOTAL_SEC)
    vo_env = np.zeros(n_tot, dtype=np.float32)

    # Load and place each VO WAV resampled to 48k mono float32
    vo_buf = np.zeros(n_tot, dtype=np.float32)
    for t_start, t_end, rel_path in VO_SCHEDULE:
        wav_path = os.path.join(HERE, rel_path)
        tmp_48k = os.path.join(BUILD_DIR, os.path.basename(rel_path) + ".48k.wav")
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-i", wav_path, "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", tmp_48k],
            check=True,
        )
        with wave.open(tmp_48k, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        # Gentle per-clip peak normalization to 0.85 before mix
        pk = float(np.max(np.abs(data)))
        if pk > 1e-4:
            data = data * (0.85 / pk)
        i0 = int(t_start * sr)
        i1 = min(n_tot, i0 + len(data))
        vo_buf[i0:i1] += data[: i1 - i0]
        vo_env[i0:i1] = 1.0
        os.remove(tmp_48k)

    # Duck bed softly during VO
    mix = mix * (1.0 - 0.55 * vo_env) + vo_buf

    # Place transition whooshes at act boundaries & crisp clicks at ECO steps
    whoosh = _synth_whoosh(sr, dur=0.55, amp=0.12)
    for tc in (59.35, 131.35, 207.35, 287.35, 309.35):
        i0 = int(tc * sr)
        i1 = min(n_tot, i0 + len(whoosh))
        mix[i0:i1] += whoosh[: i1 - i0]

    for tc, freq in [(227.5, 760.0), (244.0, 920.0), (265.0, 1180.0), (378.5, 1320.0)]:
        ck = _synth_click(sr, freq=freq, dur=0.13, amp=0.14)
        i0 = int(tc * sr)
        i1 = min(n_tot, i0 + len(ck))
        mix[i0:i1] += ck[: i1 - i0]

    assert np.all(np.isfinite(mix)), "Non-finite master audio mix!"
    mix = np.clip(mix, -0.96, 0.96)
    raw_wav = os.path.join(BUILD_DIR, "master_raw.wav")
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((mix * 32767.0).astype(np.int16).tobytes())

    # Broadcast loudness normalization (-14.0 LUFS, TP <= -3.2 dBFS + brickwall alimiter!)
    norm_m4a = os.path.join(BUILD_DIR, "master_audio_norm.m4a")
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", raw_wav,
            "-af", "loudnorm=I=-14.0:TP=-3.2:LRA=9,volume=+2.1dB,alimiter=limit=0.76:attack=0.5:release=50:level=disabled",
            "-ar", "48000", "-ac", "2",
            "-c:a", "aac", "-b:a", "192k",
            "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
            norm_m4a,
        ],
        check=True,
    )
    os.remove(raw_wav)
    return norm_m4a


def run_preview():
    prev_dir = os.path.join(BUILD_DIR, "preview")
    os.makedirs(prev_dir, exist_ok=True)
    # Key timestamps spanning every single act, trap, ECO stage, split-caliper, rules & outro!
    stamps = [
        ("01_act1_macro", 6.0),
        ("02_act1_thermal", 38.0),
        ("03_act2_dipoles_0v", 68.0),
        ("04_act2_dipoles_5v", 112.0),
        ("05_act3_trap1_myth", 142.0),
        ("06_act3_trap2_stack", 174.0),
        ("07_act3_trap3_crack", 196.0),
        ("08_act4_eco0_reva", 216.0),
        ("09_act4_eco1_trap", 234.0),
        ("10_act4_eco2_0805", 254.0),
        ("11_act4_eco3_revb", 278.0),
        ("12_act4b_caliper", 298.0),
        ("13_act5_rules", 368.0),
        ("14_act5_outro", 381.5),
    ]
    t0 = time.time()
    for name, ts in stamps:
        im = render_frame_at_time(ts)
        im.save(os.path.join(prev_dir, f"{name}.jpg"), quality=90)
    print(f"Rendered {len(stamps)} preview frames in {time.time() - t0:.2f}s -> {prev_dir}")

    # Compose 4x4 contact sheet for rapid visual QA
    cols, rows = 4, 4
    tw, th = 270, 480
    sheet = Image.new("RGB", (cols * tw, rows * th), (8, 12, 20))
    for i, (name, _) in enumerate(stamps):
        im = Image.open(os.path.join(prev_dir, f"{name}.jpg")).resize((tw, th), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sheet_path = os.path.join(prev_dir, "contact_sheet_v2.jpg")
    sheet.save(sheet_path, quality=92)
    print(f"Contact sheet saved -> {sheet_path}")


def run_render():
    os.makedirs(BUILD_DIR, exist_ok=True)
    t0 = time.time()
    print(f"[1/2] Mastering audio track ({TOTAL_SEC:.2f}s, -14 LUFS + alimiter)...")
    norm_m4a = build_master_audio()
    print(f"  Audio ready in {time.time() - t0:.1f}s -> {norm_m4a}")

    print(f"[2/2] Rendering {TOTAL_FRAMES} frames @ {W}x{H} {FPS}fps (2-worker pool)...")
    t_enc = time.time()
    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", norm_m4a,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21.5",
        "-maxrate", "1950k", "-bufsize", "3900k",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "copy", "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    batch_sz = 48
    with ProcessPoolExecutor(max_workers=2) as pool:
        for f0 in range(0, TOTAL_FRAMES, batch_sz):
            f1 = min(TOTAL_FRAMES, f0 + batch_sz)
            for raw_bytes in pool.map(_worker_render_bytes, range(f0, f1)):
                proc.stdin.write(raw_bytes)
            if f1 % 960 == 0 or f1 == TOTAL_FRAMES:
                el = time.time() - t_enc
                fps_eff = f1 / max(0.01, el)
                eta = (TOTAL_FRAMES - f1) / max(0.01, fps_eff)
                print(f"  frame {f1:5d}/{TOTAL_FRAMES} ({100.0 * f1 / TOTAL_FRAMES:5.1f}%) | {fps_eff:5.1f} fps | ETA {eta:5.1f}s", flush=True)
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg encode failed with exit code {ret}")
    sz_mib = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"MASTER COMPLETE: {OUT_MP4} ({sz_mib:.2f} MiB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.preview:
        run_preview()
    elif args.render:
        run_render()
    else:
        run_preview()
