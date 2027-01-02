#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #03 v2 — 62 mil Via Stub Quarter-Wave Resonance & Controlled-Depth Backdrilling (CASE-03)
Outputs:
  demos/reel_via_backdrill/SMTInsider_Via_Stubs_Backdrilling_v2_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC twoloop, -14 LUFS, TP <= -2.0 dBFS, < 90 MiB)

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_via_backdrill/build_reel_via_backdrill_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_via_backdrill/build_reel_via_backdrill_v2.py --render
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
import bd_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes_v2")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_Via_Stubs_Backdrilling_v2_9x16.mp4")

# Exact shot timeline synced 1:1 to vo_01..vo_05 natural breath pauses (Total = 370.0 s)
SHOTS = [
    ("S1_Hook",      0.0,   54.5),  # vo_01_hook.wav @ 0.5s (52.66s -> 53.16s)
    ("S2_Xsec",     54.5,  116.0),  # vo_02_physics.wav @ 55.1s (59.77s -> 114.87s)
    ("S3_Traps",   116.0,  181.5),  # vo_03_traps.wav @ 116.6s (63.61s -> 180.21s)
    ("S4_ECO",     181.5,  274.0),  # vo_04_fix.wav @ 182.1s (0..91.7s pause -> 273.8s)
    ("S5_Caliper", 274.0,  291.5),  # vo_04_fix.wav tail (91.7..107.51s -> 289.61s)
    ("S6_Rules",   291.5,  364.5),  # vo_05_rule.wav @ 292.1s (70.88s -> 362.98s)
    ("S7_Outro",   364.5,  370.0),  # Branded golden sonar outro (5.5s)
]
TOTAL_DUR = 370.0

VO_SCHEDULE = [
    (0.5,   "vo_01_hook.wav"),
    (55.1,  "vo_02_physics.wav"),
    (116.6, "vo_03_traps.wav"),
    (182.1, "vo_04_fix.wav"),
    (292.1, "vo_05_rule.wav"),
]

# Broadcast captions synced across all 370.0 s (every cue <= 78 chars -> guaranteed <= 2 lines!)
CAPTIONS = [
    # S1 Hook (0..54.5s)
    (0.5,   12.4, "Your 16-layer 93 mil backplane passes every CAD DRC & open/short test..."),
    (12.6,  19.0, "Yet land 40 GHz GSG probes & your 28 Gbps SerDes eye collapses!"),
    (19.2,  36.8, "VNA Scan: -15 dB S21 suckout notch erupts right at 22.19 GHz!"),
    (37.1,  53.2, "62 mils of unused copper via barrel act like a lambda/4 stub antenna!"),
    # S2 200x Cross-Section (54.5..116.0s)
    (55.1,  73.0, "200x IPC-TM-650 polish: signal exits L4 (31m), leaving 62m dead stub!"),
    (73.3,  96.5, "Open stub reflects 180 deg out of phase at f_stub = v / (4 x L_stub)!"),
    (96.8, 114.9, "At Er=4.6, 62m resonates at 22.19 GHz — crushing 14 GHz Nyquist!"),
    # S3 3 Backdrilling Traps (116.0..181.5s)
    (116.6,143.5, "Trap 1: +/-2 mil Z-tol + 130 deg cone leave 6-10 mil residual stub!"),
    (143.8,164.5, "Trap 2: 8 mil via needs 18 mil bit -> AP < 38 mil clips GND planes!"),
    (164.8,180.3, "Trap 3: +4 mil Z-depth over-drill severs active L4 trace -> OPEN!"),
    # S4 Live 4-Step ECO (181.5..274.0s)
    (182.1,215.5, "Rev A (62m stub, AP 32m, 2 vias): 22.19 GHz notch & 0.273 nH FAIL."),
    (215.8,235.8, "ECO #1 (20m backdrill): f_stub -> 68.8 GHz, but AP 32 < 38 mil FAIL!"),
    (236.1,251.3, "ECO #2 (8m backdrill + AP 38m): 172 GHz & DFM OK, stitch > lam/10!"),
    (251.6,273.8, "Rev B (+4 GND vias @ 19.6m <= lam/20): L_ret -45% (7.18R) PASS!"),
    # S5 200x Split-Caliper (274.0..291.5s)
    (274.1,289.8, "200x Caliper: 62 mil dead barrel vs surgical 8 mil CNC backdrill!"),
    # S6 7 Backdrill Rules (291.5..364.5s)
    (292.1,298.4, "Save these 7 backdrilling & high-speed via rules before fab release."),
    (298.7,316.8, "Rule 1-2: Stub <= 10 mil (f > 2.5x Nyq) & route HS on lower layers."),
    (317.1,336.5, "Rule 3-4: AP >= bit + 20 mil (>=38m) & specify Must-Not-Cut layer."),
    (336.8,352.5, "Rule 5-6: Add 2-4 GND vias <= lam/20 & epoxy plug near BGA pads."),
    (352.8,363.2, "Rule 7: Verify f_stub, DFM & L_ret live in Toolkit 3D v10 -> CASE-03!"),
]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "opt":   vfx.load_plate(os.path.join(SCENES_DIR, "bd_v2_s1_serdes_macro.png")),
        "vna":   vfx.load_plate(os.path.join(SCENES_DIR, "bd_v2_s1_serdes_vna.png")),
        "stub":  vfx.load_plate(os.path.join(SCENES_DIR, "bd_v2_s2_xsec_stub_62mil.png")),
        "bd":    vfx.load_plate(os.path.join(SCENES_DIR, "bd_v2_s4_xsec_backdrilled_8mil.png")),
        "over":  vfx.load_plate(os.path.join(SCENES_DIR, "bd_v2_s3_overdrill_defect.png")),
        "hero":  vfx.load_plate(os.path.join(SCENES_DIR, "bd_v2_s5_hero_backplane.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 54.5:
        return vfx.render_s1_hook(plates["opt"], plates["vna"], t_global, 54.5, cap)
    elif t_global < 116.0:
        return vfx.render_s2_xsec_physics(plates["stub"], t_global - 54.5, 61.5, cap)
    elif t_global < 181.5:
        return vfx.render_s3_traps((plates["bd"], plates["stub"], plates["over"]), t_global - 116.0, 65.5, cap)
    elif t_global < 274.0:
        return vfx.render_s4_eco_workstation(plates["stub"], plates["bd"], t_global - 181.5, 92.5, cap)
    elif t_global < 291.5:
        return vfx.render_s5_split_caliper(plates["stub"], plates["bd"], t_global - 274.0, 17.5, cap)
    elif t_global < 364.5:
        return vfx.render_s6_rules(plates["hero"], t_global - 291.5, 73.0, cap)
    else:
        return render_outro_sonar(
            t_global - 364.5, dur=5.5,
            lab_subtitle="CASE-03 · 62 mil VIA STUB BACKDRILL")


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
    rng = np.random.default_rng(303)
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

    add_mono(synth_sfx_whoosh(0.50, 200, 960, 0.080), 19.20)  # VNA reflection scan reveal
    add_mono(synth_sfx_whoosh(0.40, 180, 720, 0.072), 54.50)  # 200x X-Sec enter
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.068), 116.00) # 3 Traps turret
    add_mono(synth_sfx_chime(660.0, 0.45, 0.060), 215.60)     # ECO #1 20 mil backdrill
    add_mono(synth_sfx_chime(784.0, 0.45, 0.064), 235.90)     # ECO #2 8 mil + 38 mil AP DFM PASS
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.080), 251.40)    # Rev B 4 GND vias PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.068), 274.00) # 200x Split caliper
    add_mono(synth_sfx_chime(523.25, 1.40, 0.082), 364.60)    # Sonar outro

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
        ("p01_s1_vna.png",       28.0),
        ("p02_s2_xsec.png",      82.0),
        ("p03_s3_cone.png",     128.0),
        ("p04_s3_ap.png",       152.0),
        ("p05_s3_overdrill.png",172.0),
        ("p06_s4_eco1.png",     224.0),
        ("p07_s4_revb.png",     262.0),
        ("p08_s5_caliper.png",  281.0),
        ("p09_s6_rules.png",    358.0),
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
        "-c:v", "libx264", "-preset", "fast", "-crf", "21.0",
        "-maxrate", "2050k", "-bufsize", "4100k",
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
