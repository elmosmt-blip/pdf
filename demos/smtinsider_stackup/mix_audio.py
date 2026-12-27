#!/usr/bin/env python3
"""
SMTInsider — PCB Stackup & Impedance Planner
101.00s Stereo Broadcast Audio Mastering Pipeline (44.1 kHz, 16-bit PCM).

Timeline (atempo=1.22, zero VO overlap):
  S1 ( 0.0 - 16.0s): vo_01 @  0.35s (~14.80s)  [3D Stackup Hook -> 9.0s Laser Wipe -> 4K App]
  S2 (16.0 - 39.0s): vo_02 @ 16.35s (~22.01s)  [Fab Presets, Stackup Editor & Inverse Bisection Solver]
  S3 (39.0 - 62.0s): vo_03 @ 39.35s (~22.20s)  [Etch Factor, 3-Sigma Tolerance & Live Sweep Chart]
  S4 (62.0 - 83.0s): vo_04 @ 62.35s (~19.72s)  [Full-Screen 3D Stackup, Warpage & 6L Stripline Lab]
  S5 (83.0 - 101.0s): vo_05 @ 83.35s (~16.43s) [Design Verification, EDA Export & Closing CTA]
"""
import math
import os
import subprocess
import wave
import numpy as np

SR = 44100
DUR = 101.0
N = int(SR * DUR)
FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/stk_vid"


def load_vo_sped(wav_path, tempo=1.22):
    cmd = [
        FFMPEG, "-v", "error", "-i", wav_path,
        "-filter:a", f"atempo={tempo:.3f},highpass=f=85,equalizer=f=3200:t=q:w=1.2:g=2.4,alimiter=limit=0.92",
        "-ar", str(SR), "-ac", "1", "-f", "f32le", "-",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype=np.float32).copy()


def synth_music_bed():
    """Precision 114 BPM high-speed SI/RF engineering synth pulse (A minor -> F -> C -> G -> E)."""
    t = np.arange(N, dtype=np.float64) / SR
    bpm = 114.0
    beat = 60.0 / bpm
    step = beat / 4.0

    # Deep clean A-minor tech progression (2-bar phrases)
    prog = [
        (55.00, [220.00, 261.63, 329.63, 440.00]),  # Am
        (43.65, [174.61, 220.00, 261.63, 349.23]),  # Fmaj7
        (65.41, [196.00, 261.63, 329.63, 392.00]),  # C
        (49.00, [196.00, 246.94, 293.66, 392.00]),  # G
    ]
    bar_dur = beat * 4.0
    chord_dur = bar_dur * 2.0

    pad_l = np.zeros(N, dtype=np.float64)
    pad_r = np.zeros(N, dtype=np.float64)
    bass = np.zeros(N, dtype=np.float64)
    arp_l = np.zeros(N, dtype=np.float64)
    arp_r = np.zeros(N, dtype=np.float64)

    n_chords = int(math.ceil(DUR / chord_dur))
    for ci in range(n_chords):
        t0 = ci * chord_dur
        t1 = min(DUR, (ci + 1) * chord_dur)
        i0, i1 = int(t0 * SR), int(t1 * SR)
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - t0
        env = np.minimum(1.0, seg_t / 0.30) * np.minimum(1.0, np.maximum(0.0, (t1 - t0) - seg_t) / 0.40)
        root_hz, notes = prog[ci % len(prog)]
        for ni, hz in enumerate(notes):
            pan = 0.28 + 0.44 * (ni / max(1, len(notes) - 1))
            sig = 0.044 * (np.sin(2.0 * math.pi * hz * seg_t) + 0.22 * np.sin(2.0 * math.pi * hz * 2.0 * seg_t)) * env
            pad_l[i0:i1] += sig * (1.0 - pan)
            pad_r[i0:i1] += sig * pan

        b_phase = (seg_t % (beat * 0.5)) / (beat * 0.5)
        b_env = np.exp(-b_phase * 4.8)
        bass[i0:i1] += 0.088 * (np.sin(2.0 * math.pi * root_hz * seg_t) + 0.28 * np.sin(2.0 * math.pi * root_hz * 2.0 * seg_t)) * b_env * env

    # Crisp 16th-note precision studio clock pulse
    n_steps = int(DUR / step)
    arp_pat = [0, 2, 1, 3, 2, 0, 3, 1]
    for si in range(n_steps):
        st = si * step
        ci = int(st / chord_dur)
        _, notes = prog[ci % len(prog)]
        hz = notes[arp_pat[si % len(arp_pat)]] * (2.0 if (si % 8 == 6) else 1.0)
        i0 = int(st * SR)
        ln = min(int(0.115 * SR), N - i0)
        if ln <= 0:
            continue
        dt = np.arange(ln, dtype=np.float64) / SR
        a_env = np.exp(-dt * 28.0) * np.minimum(1.0, dt / 0.003)
        gain = 0.044 if (si % 4 == 0) else (0.025 if (si % 2 == 0) else 0.015)
        plk = gain * (np.sin(2.0 * math.pi * hz * dt) + 0.20 * np.sin(2.0 * math.pi * hz * 2.0 * dt)) * a_env
        pan = 0.32 if (si % 2 == 0) else 0.68
        arp_l[i0:i0 + ln] += plk * (1.0 - pan)
        arp_r[i0:i0 + ln] += plk * pan

    # Subtle rhythmic low kick + crisp ticks
    perc = np.zeros(N, dtype=np.float64)
    n_beats = int(DUR / beat)
    for bi in range(n_beats):
        bt = bi * beat
        i0 = int(bt * SR)
        ln = min(int(0.14 * SR), N - i0)
        if ln > 0:
            dt = np.arange(ln, dtype=np.float64) / SR
            f_inst = 46.0 + 78.0 * np.exp(-dt * 36.0)
            ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
            perc[i0:i0 + ln] += 0.085 * np.sin(ph) * np.exp(-dt * 24.0)
        i1 = int((bt + beat * 0.5) * SR)
        ln2 = min(int(0.032 * SR), N - i1)
        if ln2 > 0:
            dt2 = np.arange(ln2, dtype=np.float64) / SR
            rng = np.random.default_rng(1000 + bi)
            perc[i1:i1 + ln2] += 0.011 * rng.standard_normal(ln2) * np.exp(-dt2 * 130.0)

    L = pad_l + arp_l + 0.65 * bass + 0.65 * perc
    R = pad_r + arp_r + 0.65 * bass + 0.65 * perc
    env_all = np.minimum(1.0, t / 1.1) * np.minimum(1.0, np.maximum(0.0, DUR - t) / 2.2)
    return np.stack([L * env_all, R * env_all], axis=1)


def add_sfx(sfx, t_sec, kind="whoosh"):
    i0 = int(t_sec * SR)
    if i0 < 0 or i0 >= N:
        return
    if kind == "whoosh":
        ln = min(int(0.32 * SR), N - i0)
        dt = np.arange(ln) / SR
        rng = np.random.default_rng(int(t_sec * 100) + 17)
        noise = rng.standard_normal(ln)
        f = 420.0 + 2100.0 * (dt / max(1e-6, dt[-1]))
        sw = (0.045 * np.sin(2.0 * math.pi * np.cumsum(f) / SR) + 0.032 * noise) * np.sin(math.pi * dt / max(1e-6, dt[-1]))
        sfx[i0:i0 + ln, 0] += sw * 0.90
        sfx[i0:i0 + ln, 1] += sw * 1.10
    elif kind == "click":
        ln = min(int(0.042 * SR), N - i0)
        dt = np.arange(ln) / SR
        ck = 0.14 * np.sin(2.0 * math.pi * 1750.0 * dt) * np.exp(-dt * 125.0)
        sfx[i0:i0 + ln, 0] += ck
        sfx[i0:i0 + ln, 1] += ck
    elif kind == "chime":
        ln = min(int(0.75 * SR), N - i0)
        dt = np.arange(ln) / SR
        ch = (0.082 * np.sin(2.0 * math.pi * 587.33 * dt) +
              0.068 * np.sin(2.0 * math.pi * 880.00 * dt) +
              0.056 * np.sin(2.0 * math.pi * 1174.66 * dt)) * np.exp(-dt * 4.5) * np.minimum(1.0, dt / 0.008)
        sfx[i0:i0 + ln, 0] += ch * 0.95
        sfx[i0:i0 + ln, 1] += ch * 1.05
    elif kind == "alert":
        ln = min(int(0.30 * SR), N - i0)
        dt = np.arange(ln) / SR
        al = 0.065 * (np.sin(2.0 * math.pi * 392.0 * dt) + 0.5 * np.sin(2.0 * math.pi * 523.25 * dt)) * np.exp(-dt * 9.5)
        sfx[i0:i0 + ln, 0] += al
        sfx[i0:i0 + ln, 1] += al


def main():
    vo_track = np.zeros(N, dtype=np.float64)
    placements = [
        ("vo_01.wav", 0.35),
        ("vo_02.wav", 16.35),
        ("vo_03.wav", 39.35),
        ("vo_04.wav", 62.35),
        ("vo_05.wav", 83.35),
    ]
    for fn, start_s in placements:
        p = os.path.join(WORKDIR, fn)
        clip = load_vo_sped(p, tempo=1.22)
        i0 = int(start_s * SR)
        ln = min(len(clip), N - i0)
        if ln > 0:
            vo_track[i0:i0 + ln] += clip[:ln].astype(np.float64) * 1.15
            print(f"  VO {fn}: {start_s:.2f}s .. {start_s + ln / SR:.2f}s ({ln / SR:.2f}s)")

    music = synth_music_bed()

    # Smooth RMS sidechain ducking so English narration cuts crystal-clear over music
    win = int(0.18 * SR)
    vo_sq = vo_track * vo_track
    kernel = np.ones(win) / win
    rms = np.sqrt(np.convolve(vo_sq, kernel, mode="same") + 1e-12)
    duck = 1.0 - 0.72 * np.clip(rms / 0.055, 0.0, 1.0)
    music[:, 0] *= duck
    music[:, 1] *= duck

    sfx = np.zeros((N, 2), dtype=np.float64)
    add_sfx(sfx, 9.00, "whoosh")     # S1 3D Hook -> Real 4K UI cyan laser wipe
    add_sfx(sfx, 18.20, "click")     # S2 Fab Preset select click
    add_sfx(sfx, 25.80, "click")     # S2 Click Solve -> 100.00 Ohm locked!
    add_sfx(sfx, 46.80, "alert")     # S3 Etch +4.92 Ohm / 3-sigma band
    add_sfx(sfx, 55.20, "click")     # S3 Prepreg Sweep H=4.8 mil lock
    add_sfx(sfx, 62.00, "whoosh")    # S4 3D Viewport hard-edge expand
    add_sfx(sfx, 68.50, "whoosh")    # S4 Internal laser wipe: 4L Exploded -> Reflow Warpage
    add_sfx(sfx, 71.50, "chime")     # S4 Warped -> Balanced Flat emerald lock!
    add_sfx(sfx, 75.50, "whoosh")    # S4 Internal laser wipe: Warpage -> 6L Stripline
    add_sfx(sfx, 83.00, "whoosh")    # S5 Emerald laser wipe -> Design Verification
    add_sfx(sfx, 84.40, "chime")     # S5 PRE-CHECK OK / WARP LOW
    add_sfx(sfx, 96.00, "whoosh")    # S5 Center-split CAD shutter -> Closing CTA End Card

    mix = music * 0.85 + sfx * 0.85 + np.stack([vo_track, vo_track], axis=1)
    # Clean broadcast master limiter targeting ~ -19.5 dBFS RMS / -5.5 dBFS Peak
    mix = np.tanh(mix * 1.48) * 0.62

    out_wav = os.path.join(WORKDIR, "master_audio.wav")
    pcm = np.clip(mix * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    pk = 20.0 * math.log10(float(np.max(np.abs(mix))) + 1e-12)
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    print(f"[mix_audio] Wrote {out_wav} ({DUR:.2f}s stereo 44.1kHz) | Peak={pk:.1f} dBFS | RMS={rms_db:.1f} dBFS")


if __name__ == "__main__":
    main()
