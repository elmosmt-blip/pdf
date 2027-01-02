#!/usr/bin/env python3
"""
SMTInsider Cinema-Interactive v6.0 Real-Lab Master Builder
Reel #16 v2 — High-Speed Signal Via Return Vias & Backdrilling (CASE-16)
Outputs:
  demos/reel_return_vias/SMTInsider_Return_Vias_Backdrill_v2_9x16.mp4
  (1080x1920 @ 30 fps, H.264 High, 48 kHz AAC, -14 LUFS, TP <= -2.0 dBFS)

Usage:
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_return_vias/build_reel_return_vias_v2.py --preview
  PYTHONPATH=/tmp/c2v-tools python3 demos/reel_return_vias/build_reel_return_vias_v2.py --render
"""
import argparse
import math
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
import rv_v2_vfx_sim as vfx

W, H, FPS, SR = 1080, 1920, 30, 48000
FFMPEG = "/tmp/c2v-bin/ffmpeg"

SCENES_DIR = os.path.join(ROOT, "scenes")
AUDIO_DIR  = os.path.join(ROOT, "audio_v2")
BUILD_DIR  = os.path.join(ROOT, "build_v2")
OUT_MP4    = os.path.join(ROOT, "SMTInsider_Return_Vias_Backdrill_v2_9x16.mp4")

# Exact shot timeline aligned 1:1 to vo_01..vo_05 natural breath pauses (Total = 281.0 s)
SHOTS = [
    ("S1_Hook",     0.0,   34.0),  # vo_01_hook.wav @ 0.5s (32.50s -> 33.0s)
    ("S2_Xsec",    34.0,   89.5),  # vo_02_physics.wav @ 34.5s (0..54.82s pause -> 89.32s)
    ("S3_Lambda",  89.5,  105.5),  # vo_02_physics.wav tail (54.82..69.38s -> 103.88s)
    ("S4_Traps",  105.5,  149.5),  # vo_03_traps.wav @ 106.1s (42.10s -> 148.2s)
    ("S5_ECO",    149.5,  214.0),  # vo_04_fix.wav @ 150.1s (0..63.58s pause -> 213.68s)
    ("S6_Caliper",214.0,  230.0),  # vo_04_fix.wav tail (63.58..77.36s -> 227.46s)
    ("S7_Rules",  230.0,  275.5),  # vo_05_rule.wav @ 230.6s (43.36s -> 273.96s)
    ("S8_Outro",  275.5,  281.0),  # Branded golden sonar outro (5.5s)
]
TOTAL_DUR = 281.0

VO_SCHEDULE = [
    (0.5,   "vo_01_hook.wav"),
    (34.5,  "vo_02_physics.wav"),
    (106.1, "vo_03_traps.wav"),
    (150.1, "vo_04_fix.wav"),
    (230.6, "vo_05_rule.wav"),
]

# Broadcast captions synced across all 281.0 s (ASCII-safe)
CAPTIONS = [
    # S1 Hook (0..34s)
    (0.5,   8.8,  "Your 50-ohm SerDes trace looks spotless until it drops through a lone signal via."),
    (9.1,  15.6,  "Switch on a 14 GHz near-field scanner: the board erupts like a dipole antenna!"),
    (15.8, 25.0,  "Displacement current launches a cavity mode: +77.6 OHM inductive wall."),
    (25.2, 33.2,  "Let's slice the 12-layer backplane at 200x and engineer the 3-step coaxial fix."),
    # S2 Cross-Section Physics (34..89.5s)
    (34.5, 44.5,  "Slice this 93 mil 12-layer backplane at 200x: two 14 GHz killers jump off the scope."),
    (44.8, 56.2,  "Killer #1: signal drops L1 -> L4, forcing return current from GND plane L2 to L5."),
    (56.5, 68.5,  "Zero nearby stitching vias -> L_ret = 1.76 nH (+77.6 OHM inductive impedance spike)."),
    (68.8, 79.5,  "Killer #2: 55 mils of unused copper barrel stub hangs all the way down to Layer 12."),
    (79.8, 89.2,  "Quarter-wave stub notch hits 26.2 GHz — carving a -24 dB hole in your S21 response!"),
    # S3 Top-View Lambda/20 (89.5..105.5s)
    (89.6, 97.5,  "At 14 GHz in Er=4.2 FR-4, guided wavelength shrinks to just 411 mils."),
    (97.8, 104.8, "Any return via farther than 20.6 mils violates the strict LAMBDA/20 coaxial limit!"),
    # S4 Traps (105.5..149.5s)
    (106.1, 114.2, "Three real-world via traps routinely sink high-speed backplanes."),
    (114.4, 122.4, "Trap 1: lone GND via @ 120 mil (2.9x L/10) -> 0.73 nH & +32.3 OHM."),
    (122.6, 136.0, "Trap 2: 4 coax vias, NO backdrill -> 55 mil stub notches @ 26.2 GHz."),
    (136.2, 148.5, "Trap 3: tight antipad (<38 mil) -> 18 mil bit shorts GND planes!"),
    # S5 Live 3-Step ECO Workstation (149.5..214s)
    (150.1, 158.3, "Step through the verified 3-stage ECO inside PCB Engineering Toolkit 3D, CASE-16."),
    (158.5, 178.8, "ECO #1: 2 GND vias @ 30 mil -> L_ret drops 5.9x to 0.30 nH, still WARN (>20.6 mil)."),
    (179.0, 198.4, "ECO #2: 4 coax GND vias @ 20 mil (<=L/20) -> 9.8x drop to 0.18 nH; stub still WARN."),
    (198.6, 213.6, "Rev B: add 8 mil backdrill (AP 38 mil) -> f_stub rockets 6.9x to 180 GHz! 0 WARNINGS!"),
    # S6 200x Split-Caliper Proof (214..230s)
    (214.1, 228.5, "200x IPC-TM-650 Caliper: 55 mil hanging stub (FAIL) vs 8 mil backdrilled coax (PASS)."),
    # S7 7 Rules (230..275.5s)
    (230.6, 235.4, "Bookmark these 7 high-speed signal via rules before your next backplane release."),
    (235.6, 246.3, "Rule 1-2: Always pair signal vias with GND vias inside LAMBDA/20 (20 mil @ 14 GHz)."),
    (246.5, 257.5, "Rule 3-4: Use 2-4 coaxial GND vias; backdrill any stub with f_q < 2.5x f_op."),
    (257.7, 266.8, "Rule 5-6: Hold residual stub <= 8-10 mil; size antipad >= backdrill bit + 20 mil."),
    (267.0, 274.5, "Rule 7: Verify loop inductance & backdrill depth live in Toolkit 3D v10.0, CASE-16."),
]


def get_caption(t_global):
    for t0, t1, txt in CAPTIONS:
        if t0 <= t_global <= t1:
            return txt
    return ""


def load_all_plates():
    return {
        "emi_pcb":   vfx.load_plate(os.path.join(SCENES_DIR, "rv_s1_emi_pcb.png")),
        "emi_glow":  vfx.load_plate(os.path.join(SCENES_DIR, "rv_s1_emi_nearfield_glow.png")),
        "bare_top":  vfx.load_plate(os.path.join(SCENES_DIR, "rv_s2_bare_via_top.png")),
        "two_top":   vfx.load_plate(os.path.join(SCENES_DIR, "rv_s4_stitched_via_top.png")),
        "quad_top":  vfx.load_plate(os.path.join(SCENES_DIR, "rv_s4_quad_coax_top.png")),
        "xsec_stub": vfx.load_plate(os.path.join(SCENES_DIR, "rv_s2_xsec_stub_55mil.png")),
        "xsec_bd":   vfx.load_plate(os.path.join(SCENES_DIR, "rv_s4_xsec_backdrill_8mil.png")),
        "hero":      vfx.load_plate(os.path.join(SCENES_DIR, "rv_s5_hero_backplane.png")),
    }


def render_frame_at(plates, t_global):
    cap = get_caption(t_global)
    if t_global < 34.0:
        return vfx.render_s1_hook(plates["emi_pcb"], plates["emi_glow"], t_global, 34.0, cap)
    elif t_global < 89.5:
        return vfx.render_s2_xsec_physics(plates["xsec_stub"], t_global - 34.0, 55.5, cap)
    elif t_global < 105.5:
        return vfx.render_s3_top_lambda(plates["bare_top"], t_global - 89.5, 16.0, cap)
    elif t_global < 149.5:
        return vfx.render_s4_traps(
            (plates["bare_top"], plates["xsec_stub"], plates["xsec_bd"]),
            t_global - 105.5, 44.0, cap)
    elif t_global < 214.0:
        return vfx.render_s5_eco_workstation(
            (plates["bare_top"], plates["two_top"], plates["quad_top"], plates["xsec_bd"]),
            t_global - 149.5, 64.5, cap)
    elif t_global < 230.0:
        return vfx.render_s6_split_caliper(plates["xsec_stub"], plates["xsec_bd"], t_global - 214.0, 16.0, cap)
    elif t_global < 275.5:
        return vfx.render_s7_rules(plates["hero"], t_global - 230.0, 45.5, cap)
    else:
        return render_outro_sonar(
            t_global - 275.5, dur=5.5,
            lab_subtitle="CASE-16 · SIGNAL VIA RETURN VIAS & BACKDRILL")


def read_wav_mono_48k(path):
    """Read any WAV and resample cleanly to 48 kHz mono float32 via ffmpeg."""
    cmd = [FFMPEG, "-y", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    return np.frombuffer(res.stdout, dtype=np.float32).copy()


def synth_sfx_whoosh(dur=0.45, f0=180.0, f1=920.0, gain=0.14):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.6
    # Subtle sine sweep + filtered noise
    freq = np.linspace(f0, f1, n, dtype=np.float32)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    rng = np.random.default_rng(16)
    noise = rng.standard_normal(n).astype(np.float32) * 0.25
    # Lowpass smooth noise
    k = np.ones(18, dtype=np.float32) / 18.0
    noise = np.convolve(noise, k, mode="same")
    return (0.65 * np.sin(phase) + noise) * env * gain


def synth_sfx_chime(freq=880.0, dur=0.55, gain=0.12):
    n = int(SR * dur)
    t = np.linspace(0, dur, n, dtype=np.float32)
    env = np.exp(-t * 6.5) * np.minimum(1.0, t / 0.015)
    sig = 0.7 * np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 1.5 * t)
    return sig * env * gain


def build_audio_track():
    """Mix voice-00 VO + subtle warm lab drone + surgical transition SFX -> mastered 48kHz WAV."""
    os.makedirs(BUILD_DIR, exist_ok=True)
    total_n = int(SR * TOTAL_DUR)
    mix_l = np.zeros(total_n, dtype=np.float32)
    mix_r = np.zeros(total_n, dtype=np.float32)

    # 1. Subtle low-level RF lab ambient harmonic pad (-30 dB bed, ducked under VO)
    t_all = np.linspace(0, TOTAL_DUR, total_n, dtype=np.float32)
    pad = (
        0.016 * np.sin(2 * np.pi * 65.41 * t_all) +
        0.010 * np.sin(2 * np.pi * 98.00 * t_all + 0.5) +
        0.006 * np.sin(2 * np.pi * 130.81 * t_all + 1.1)
    )
    # Gentle breathing LFO
    pad *= (0.75 + 0.25 * np.sin(2 * np.pi * 0.09 * t_all))
    # Fade in & out
    fi = int(SR * 1.5); fo = int(SR * 2.5)
    pad[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    pad[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    mix_l += pad
    mix_r += pad

    # 2. Place all 5 voice-00 narration stems cleanly
    for t0, fn in VO_SCHEDULE:
        vo = read_wav_mono_48k(os.path.join(AUDIO_DIR, fn))
        # Normalize each stem cleanly to peak ~0.78 before broadcast loudnorm
        pk = np.max(np.abs(vo)) + 1e-6
        vo = vo * (0.78 / pk)
        i0 = int(t0 * SR)
        i1 = min(total_n, i0 + len(vo))
        mix_l[i0:i1] += vo[:i1 - i0]
        mix_r[i0:i1] += vo[:i1 - i0]

    # 3. Subtle transition SFX (never overpowering voice or causing true-peak spikes)
    def add_mono(sig, t0):
        i0 = int(t0 * SR)
        i1 = min(total_n, i0 + len(sig))
        if i0 < total_n:
            mix_l[i0:i1] += sig[:i1 - i0]
            mix_r[i0:i1] += sig[:i1 - i0]

    add_mono(synth_sfx_whoosh(0.50, 220, 1100, 0.085), 9.35)   # RF Near-field scanner turn-on
    add_mono(synth_sfx_whoosh(0.40, 190, 740, 0.075), 34.0)    # Enter 200x XSEC
    add_mono(synth_sfx_whoosh(0.35, 240, 780, 0.065), 89.5)    # Top lambda radar
    add_mono(synth_sfx_whoosh(0.38, 180, 680, 0.070), 105.5)   # Traps turret
    add_mono(synth_sfx_chime(660.0, 0.45, 0.065), 158.4)       # ECO #1 click
    add_mono(synth_sfx_chime(784.0, 0.45, 0.068), 179.0)       # ECO #2 click
    add_mono(synth_sfx_chime(1046.5, 0.70, 0.085), 198.5)      # Rev B PASS!
    add_mono(synth_sfx_whoosh(0.45, 220, 860, 0.070), 214.0)   # Split caliper sweep
    add_mono(synth_sfx_chime(523.25, 1.40, 0.090), 275.6)      # Sonar outro ping

    # Soft peak safety ceiling before loudnorm
    assert np.isfinite(mix_l).all() and np.isfinite(mix_r).all(), "Non-finite samples in audio mix!"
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

    # Broadcast EBU R128 mastering (-14 LUFS, TP=-3.2 to safely hold post-AAC True Peak <= -2.0 dBFS!)
    master_wav = os.path.join(BUILD_DIR, "mix_master.wav")
    subprocess.run([
        FFMPEG, "-y", "-i", raw_wav,
        "-af", "highpass=f=65,loudnorm=I=-14.0:TP=-3.2:LRA=7.0:linear=false",
        "-ar", str(SR), "-ac", "2", master_wav,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return master_wav


def run_preview(plates):
    pdir = os.path.join(BUILD_DIR, "preview")
    os.makedirs(pdir, exist_ok=True)
    picks = [
        ("p01_s1_pcb.png",     4.0),
        ("p02_s1_glow.png",   15.5),
        ("p03_s2_xsec.png",   74.0),
        ("p04_s3_lambda.png", 96.0),
        ("p05_s4_trap2.png", 128.0),
        ("p06_s4_trap3.png", 142.0),
        ("p07_s5_eco1.png",  166.0),
        ("p08_s5_eco2.png",  188.0),
        ("p09_s5_revb.png",  206.0),
        ("p10_s6_caliper.png", 220.0),
        ("p11_s7_rules.png", 268.0),
    ]
    for fn, ts in picks:
        im = render_frame_at(plates, ts)
        out = os.path.join(pdir, fn)
        im.save(out, "PNG")
        print(f"[PREVIEW] {fn:20s} @ t={ts:6.1f}s -> {out}")


_W_PLATES = None

def _worker_init():
    global _W_PLATES
    _W_PLATES = load_all_plates()

def _worker_render(fi):
    return render_frame_at(_W_PLATES, fi / FPS).tobytes()


def run_render(plates):
    import multiprocessing as mp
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
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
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
    plates = load_all_plates()
    if args.preview:
        run_preview(plates)
    if args.render:
        run_render(plates)
    if not args.preview and not args.render:
        ap.print_help()


if __name__ == "__main__":
    main()
