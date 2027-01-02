#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #01 v2 — 4-Layer Stackup SIG-GND-GND-SIG Prepreg Coupling & Impedance (CASE-01)
Outputs:
  demos/reel_stackup_4l/SMTInsider_PCB_Stackup_SIPI_v2_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC, -14 LUFS, TP <= -2.0 dBFS, < 90 MiB)

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_stackup_4l/build_reel_stackup_4l_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_stackup_4l/build_reel_stackup_4l_v2.py --render
"""
import argparse
import multiprocessing as mp
import os
import subprocess
import sys
import time
import wave
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "demos"))
sys.path.insert(0, ROOT)

from _cinema_v6_core import render_outro_sonar
import st_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_PCB_Stackup_SIPI_v2_9x16.mp4")

# Exact shot timeline synced 1:1 to vo_01..vo_05 natural breath pauses (Total = 355.5 s)
SHOTS = [
    ("S1_Hook",      0.0,   53.5),  # vo_01_hook.wav @ 0.5s (51.79s -> 52.29s)
    ("S2_Xsec",     53.5,  114.0),  # vo_02_physics.wav @ 54.1s (58.36s -> 112.46s)
    ("S3_Traps",   114.0,  181.5),  # vo_03_traps.wav @ 114.6s (65.66s -> 180.26s)
    ("S4_ECO",     181.5,  268.0),  # vo_04_fix.wav @ 182.1s (0..85.9s pause -> 268.0s)
    ("S5_Caliper", 268.0,  283.5),  # vo_04_fix.wav tail (85.9..99.42s -> 281.52s)
    ("S6_Rules",   283.5,  350.0),  # vo_05_rule.wav @ 284.1s (64.62s -> 348.72s)
    ("S7_Outro",   350.0,  355.5),  # Branded golden sonar outro (5.5s)
]
TOTAL_DUR = 355.5

VO_SCHEDULE = [
    (0.5,   "vo_01_hook.wav"),
    (54.1,  "vo_02_physics.wav"),
    (114.6, "vo_03_traps.wav"),
    (182.1, "vo_04_fix.wav"),
    (284.1, "vo_05_rule.wav"),
]

# Broadcast captions synced across all 355.5 s (every cue <= 78 chars -> guaranteed <= 2 lines!)
CAPTIONS = [
    # S1 Hook (0..53.5s)
    (0.5,   11.5, "Your 4-layer 1.6 mm PCB passes every CAD DRC with 7.6 mil pairs..."),
    (11.7,  16.4, "Then you probe it on a TDR & near-field EMI loop — and it fails!"),
    (16.6,  35.5, "100 Ohm pairs read 135.2 Ohm (+35%, RL 16.5 dB) & radiate EMI!"),
    (35.8,  52.4, "Generic 16 mil prepreg needs 20.17 mil traces — wider than a BGA!"),
    # S2 200x Cross-Section (53.5..114.0s)
    (54.1,  72.5, "200x IPC-TM-650 polish: SI & EMI depend on L1-to-L2 height H!"),
    (72.8,  92.5, "16 mil equidistant prepreg forces 20 mil diff & 32.8 mil 50R SE!"),
    (92.8, 112.5, "Tripling H (4.8 -> 16 mil) widens 3H to 48 mil — 11x crosstalk!"),
    # S3 3 4-Layer Traps (114.0..181.5s)
    (114.6,137.5, "Trap 1: Ordering generic 4L defaults to thick 16-20 mil prepreg!"),
    (138.0,160.8, "Trap 2: Split L3 PWR breaks L4 return & 48 mil core = ~0 PDN C!"),
    (161.2,180.3, "Trap 3: 4.8 vs 16 mil asymmetry = HIGH warp -> cracked BGAs!"),
    # S4 Live 3-Step ECO (181.5..268.0s)
    (182.1,213.6, "Rev A (16 mil S-G-P-S): W=20.17 mil or fixed Z=135.2 Ohm FAIL."),
    (214.0,231.6, "ECO #1 (8.0 mil symmetric): W drops -45% to 11.01 mil (116.6R)."),
    (232.0,267.8, "Rev B (4.8 mil SIG-GND-GND-SIG): W=7.64 mil (-62%!), Warp LOW!"),
    # S5 200x Split-Caliper (268.0..283.5s)
    (268.1,281.8, "200x Caliper: 16 mil split L3 vs symmetric 4.8 mil SIG-GND-GND-SIG!"),
    # S6 7 4L Stackup Rules (283.5..350.0s)
    (284.1,289.2, "Save these 7 4-layer stackup rules before sending Gerbers to fab."),
    (289.5,306.0, "Rule 1-2: Specify 3.5-5.0 mil outer prepreg & SIG-GND-GND-SIG."),
    (306.3,322.8, "Rule 3-4: Stitch L2/L3 GND at swaps & mirror layers (bow <=0.75%)."),
    (323.1,338.8, "Rule 5-6: Audit 3-sigma Z0 & pour local PWR on L1/L4 (no split L3)."),
    (339.1,348.8, "Rule 7: Synthesize W, plies & warp live in Toolkit 3D v10 -> CASE-01!"),
]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "emi_opt": vfx.load_plate(os.path.join(SCENES_DIR, "st_v2_s1_emi_macro.png")),
        "emi_rf":  vfx.load_plate(os.path.join(SCENES_DIR, "st_v2_s1_emi_field.png")),
        "x_thick": vfx.load_plate(os.path.join(SCENES_DIR, "st_v2_s2_xsec_thick_16mil.png")),
        "x_thin":  vfx.load_plate(os.path.join(SCENES_DIR, "st_v2_s4_xsec_thin_4p8mil.png")),
        "warp":    vfx.load_plate(os.path.join(SCENES_DIR, "st_v2_s3_warped_pcb.png")),
        "hero":    vfx.load_plate(os.path.join(SCENES_DIR, "st_v2_s5_hero_4l_board.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 53.5:
        return vfx.render_s1_hook(plates["emi_opt"], plates["emi_rf"], t_global, 53.5, cap)
    elif t_global < 114.0:
        return vfx.render_s2_xsec_physics(plates["x_thick"], t_global - 53.5, 60.5, cap)
    elif t_global < 181.5:
        return vfx.render_s3_traps((plates["x_thick"], plates["warp"]), t_global - 114.0, 67.5, cap)
    elif t_global < 268.0:
        return vfx.render_s4_eco_workstation(plates["x_thick"], plates["x_thin"], t_global - 181.5, 86.5, cap)
    elif t_global < 283.5:
        return vfx.render_s5_split_caliper(plates["x_thick"], plates["x_thin"], t_global - 268.0, 15.5, cap)
    elif t_global < 350.0:
        return vfx.render_s6_rules(plates["hero"], t_global - 283.5, 66.5, cap)
    else:
        return render_outro_sonar(
            t_global - 350.0, dur=5.5,
            lab_subtitle="CASE-01 · 4L SIG-GND-GND-SIG STACKUP")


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
    rng = np.random.default_rng(101)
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

    add_mono(synth_sfx_whoosh(0.50, 200, 960, 0.080), 16.60)  # RF Near-Field + TDR scan reveal
    add_mono(synth_sfx_whoosh(0.40, 180, 720, 0.072), 53.50)  # 200x X-Sec enter
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.068), 114.00) # 3 Traps turret
    add_mono(synth_sfx_chime(660.0, 0.45, 0.064), 213.90)     # ECO #1 8.0 mil symmetric
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.084), 231.90)    # Rev B 4.8 mil SIG-GND-GND-SIG PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.068), 268.00) # 200x Split caliper
    add_mono(synth_sfx_chime(523.25, 1.40, 0.088), 350.10)    # Sonar outro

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
        "-af", "highpass=f=65,loudnorm=I=-14.0:TP=-3.2:LRA=7.0:linear=false",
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
        ("p01_s1_emi.png",      26.0),
        ("p02_s2_xsec.png",     82.0),
        ("p03_s3_16mil.png",   125.0),
        ("p04_s3_split.png",   148.0),
        ("p05_s3_warp.png",    170.0),
        ("p06_s4_eco1.png",    222.0),
        ("p07_s4_revb.png",    252.0),
        ("p08_s5_caliper.png", 274.0),
        ("p09_s6_rules.png",   344.0),
    ]
    for fn, ts in picks:
        im = render_frame_at(plates, ts)
        out = os.path.join(pdir, fn)
        im.save(out, "PNG")
        print(f"[PREVIEW] {fn:20s} @ t={ts:6.1f}s -> {out}")


def run_render():
    t_start = time.time()
    print("[AUDIO] Mixing voice-00 + SFX + EBU R128 (-14 LUFS / TP=-3.2)...")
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
        "-c:v", "libx264", "-preset", "fast", "-crf", "21.0",
        "-maxrate", "2100k", "-bufsize", "4200k",
        "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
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
