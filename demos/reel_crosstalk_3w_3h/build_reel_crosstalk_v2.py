#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #13 v2 — Crosstalk 3W vs 3H: Why S/H (Not S/W) Controls NEXT & FEXT (CASE-13)
Output:
  demos/reel_crosstalk_3w_3h/SMTInsider_Crosstalk_3W_vs_3H_v2_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC twoloop, -14 LUFS, TP <= -2.0 dBFS, < 90 MiB)
"""
import argparse
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "demos"))
sys.path.insert(0, ROOT)

from _cinema_v6_core import render_outro_sonar
import xt_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes_v2")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_Crosstalk_3W_vs_3H_v2_9x16.mp4")
CFG_PATH   = os.path.join(ROOT, "pack_config_v2.json")

TOTAL_DUR = 388.0

VO_SCHEDULE = [
    (0.50,   "vo_01_hook.wav"),
    (61.10,  "vo_02_physics.wav"),
    (139.60, "vo_03_traps.wav"),
    (219.60, "vo_04_fix.wav"),
    (312.10, "vo_05_rule.wav"),
]

with open(CFG_PATH, "r", encoding="utf-8") as _f:
    CAPTIONS = json.load(_f)["captions"]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "macro":  vfx.load_plate(os.path.join(SCENES_DIR, "xt_v2_s1_bus_macro.png")),
        "efield": vfx.load_plate(os.path.join(SCENES_DIR, "xt_v2_s1_bus_efield.png")),
        "tall":   vfx.load_plate(os.path.join(SCENES_DIR, "xt_v2_s2_xsec_tall_12mil.png")),
        "guard":  vfx.load_plate(os.path.join(SCENES_DIR, "xt_v2_s3_guard_trap.png")),
        "thin":   vfx.load_plate(os.path.join(SCENES_DIR, "xt_v2_s4_xsec_thin_4p5mil.png")),
        "hero":   vfx.load_plate(os.path.join(SCENES_DIR, "xt_v2_s5_hero_bus.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 60.5:
        return vfx.render_s1_hook(plates["macro"], plates["efield"], t_global, 60.5, cap)
    elif t_global < 139.0:
        return vfx.render_s2_physics(plates["tall"], t_global - 60.5, 78.5, cap)
    elif t_global < 219.0:
        return vfx.render_s3_traps(plates["tall"], plates["guard"], t_global - 139.0, 80.0, cap)
    elif t_global < 299.5:
        return vfx.render_s4_eco(plates["tall"], plates["thin"], t_global - 219.0, 80.5, cap)
    elif t_global < 311.5:
        return vfx.render_s5_caliper(plates["tall"], plates["thin"], t_global - 299.5, 12.0, cap)
    elif t_global < 382.5:
        return vfx.render_s6_rules(plates["hero"], t_global - 311.5, 71.0, cap)
    else:
        return render_outro_sonar(
            t_global - 382.5, dur=5.5,
            lab_subtitle="CASE-13 · CROSSTALK 3W vs 3H")


def read_wav_mono_48k(path):
    cmd = [FFMPEG, "-y", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()


def synth_sfx_whoosh(dur=0.45, f0=180.0, f1=900.0, gain=0.10):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    freq = np.linspace(f0, f1, n, dtype=np.float32)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    rng = np.random.default_rng(1313)
    noise = np.convolve(rng.standard_normal(n).astype(np.float32) * 0.25,
                        np.ones(18, dtype=np.float32) / 18.0, mode="same")
    return (0.65 * np.sin(phase) + noise) * env * gain


def synth_sfx_chime(freq=880.0, dur=0.55, gain=0.09):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.exp(-t * 6.5) * np.minimum(1.0, t / 0.015)
    return (0.7 * np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 1.5 * t)) * env * gain


def build_audio_track():
    os.makedirs(BUILD_DIR, exist_ok=True)
    total_n = int(SR * TOTAL_DUR)
    mix_l = np.zeros(total_n, dtype=np.float32)
    mix_r = np.zeros(total_n, dtype=np.float32)

    t_all = np.linspace(0, TOTAL_DUR, total_n, dtype=np.float32)
    pad = (
        0.015 * np.sin(2 * np.pi * 65.41 * t_all) +
        0.009 * np.sin(2 * np.pi * 98.00 * t_all + 0.5) +
        0.005 * np.sin(2 * np.pi * 130.81 * t_all + 1.1)
    ) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.08 * t_all))
    fi = int(SR * 1.5); fo = int(SR * 2.5)
    pad[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    pad[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    mix_l += pad
    mix_r += pad

    for t0, fn in VO_SCHEDULE:
        vo = read_wav_mono_48k(os.path.join(AUDIO_DIR, fn))
        vo *= (0.78 / (np.max(np.abs(vo)) + 1e-6))
        i0 = int(t0 * SR)
        i1 = min(total_n, i0 + len(vo))
        mix_l[i0:i1] += vo[:i1 - i0]
        mix_r[i0:i1] += vo[:i1 - i0]

    def add_mono(sig, t0):
        i0 = int(t0 * SR)
        i1 = min(total_n, i0 + len(sig))
        if i0 < total_n:
            mix_l[i0:i1] += sig[:i1 - i0]
            mix_r[i0:i1] += sig[:i1 - i0]

    add_mono(synth_sfx_whoosh(0.50, 200, 960, 0.080), 23.60)  # Near-field E-field reveal
    add_mono(synth_sfx_whoosh(0.40, 180, 720, 0.072), 60.50)  # 200x X-Sec enter
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.068), 139.00) # 3 Traps
    add_mono(synth_sfx_chime(660.0, 0.45, 0.060), 240.90)     # ECO #1 Widen gap
    add_mono(synth_sfx_chime(784.0, 0.45, 0.064), 261.10)     # ECO #2 Shrink H=4.5 mil
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.080), 281.50)    # Rev B 4.0H FULL PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.068), 299.50) # 200x Split caliper
    add_mono(synth_sfx_chime(523.25, 1.40, 0.082), 382.60)    # Sonar outro

    assert np.isfinite(mix_l).all() and np.isfinite(mix_r).all(), "Non-finite samples in mix!"
    stereo = np.stack([mix_l, mix_r], axis=1)
    pk = np.max(np.abs(stereo))
    if pk > 0.88:
        stereo *= (0.88 / pk)

    raw_wav = os.path.join(BUILD_DIR, "mix_raw.wav")
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    master_wav = os.path.join(BUILD_DIR, "mix_master.wav")
    subprocess.run([
        FFMPEG, "-y", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14.0:TP=-2.2:LRA=6.0:linear=false,alimiter=limit=0.76:attack=0.5:release=50:level=disabled",
        "-ar", str(SR), "-ac", "2", master_wav,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return master_wav


_W_PLATES = None

def _worker_init():
    global _W_PLATES
    _W_PLATES = load_all_plates()

def _worker_render(fi):
    return render_frame_at(_W_PLATES, fi / FPS).tobytes()


def run_preview(plates):
    pdir = os.path.join(BUILD_DIR, "preview")
    os.makedirs(pdir, exist_ok=True)
    picks = [
        ("p01_s1_efield.png",   34.0),
        ("p02_s2_xsec.png",     92.0),
        ("p03_s3_trap1.png",   150.0),
        ("p04_s3_trap2.png",   176.0),
        ("p05_s3_guard.png",   204.0),
        ("p06_s4_eco1.png",    250.0),
        ("p07_s4_revb.png",    290.0),
        ("p08_s5_caliper.png", 304.0),
        ("p09_s6_rules.png",   378.0),
    ]
    for fn, ts in picks:
        im = render_frame_at(plates, ts)
        out = os.path.join(pdir, fn)
        im.save(out, "PNG")
        print(f"[PREVIEW] {fn:22s} @ t={ts:6.1f}s -> {out}")


def run_render():
    t_start = time.time()
    print("[AUDIO] Mixing voice-00 + SFX + EBU R128 (-14 LUFS / TP<=-2.0 dBFS)...")
    master_wav = build_audio_track()

    total_frames = int(round(TOTAL_DUR * FPS))
    n_workers = max(2, min(4, os.cpu_count() or 2))
    print(f"[VIDEO] Piping {total_frames} frames ({TOTAL_DUR:.1f}s @ {FPS}fps, {n_workers} workers) -> {OUT_MP4}")

    cmd = [
        FFMPEG, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", master_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21.5",
        "-maxrate", "1900k", "-bufsize", "3800k",
        "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
        "-aac_coder", "twoloop", "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        with mp.Pool(processes=n_workers, initializer=_worker_init) as pool:
            for fi, raw_bytes in enumerate(pool.imap(_worker_render, range(total_frames), chunksize=15)):
                proc.stdin.write(raw_bytes)
                if fi % (FPS * 30) == 0:
                    el = time.time() - t_start
                    print(f"  frame {fi:5d}/{total_frames} (t={fi/FPS:5.1f}s) | elapsed={el:5.1f}s", flush=True)
    finally:
        proc.stdin.close()
        stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
        rc = proc.wait()
        if rc != 0:
            print(stderr_out[-2000:])
            raise RuntimeError(f"ffmpeg failed with exit {rc}")

    mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"[DONE] {OUT_MP4} ({mb:.2f} MiB) rendered in {time.time() - t_start:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.preview:
        run_preview(load_all_plates())
    if args.render:
        run_render()
    if not args.preview and not args.render:
        ap.print_help()


if __name__ == "__main__":
    main()
