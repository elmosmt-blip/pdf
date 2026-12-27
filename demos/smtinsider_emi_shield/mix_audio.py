#!/usr/bin/env python3
"""
Master 134.00s stereo audio track for SMTInsider EMI Slot Antenna & Shielding (CISPR 32 / Ott).
- Speeds voice-00 clips by 1.25x via ffmpeg atempo (preserve natural timbre)
- Synthesizes clean dark-tech RF/EMC synth pulse bed (120 BPM, D minor pentatonic)
- Adds crisp CAD click/whoosh/alert/chime SFX aligned to scene transitions & 3D acts
- Applies smooth sidechain ducking + soft-knee mastering limiter
"""
import math
import os
import subprocess
import wave
import numpy as np

FFMPEG = "/tmp/c2v-bin/ffmpeg"
SR = 44100
DUR = 134.00
N = int(round(DUR * SR))
OUT = "/tmp/emi_vid/master_audio.wav"

VO_CLIPS = [
    ("/tmp/emi_vid/vo_01.wav", 0.35),
    ("/tmp/emi_vid/vo_02.wav", 13.85),
    ("/tmp/emi_vid/vo_03.wav", 47.15),
    ("/tmp/emi_vid/vo_04.wav", 81.65),
    ("/tmp/emi_vid/vo_05.wav", 120.95),
]
ATEMPO = 1.25


def load_wav_mono(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        sw = w.getsampwidth()
        sr = w.getframerate()
        raw = w.readframes(w.getnframes())
    dtype = np.int16 if sw == 2 else np.int32
    data = np.frombuffer(raw, dtype=dtype).astype(np.float32) / (32768.0 if sw == 2 else 2147483648.0)
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        # resample linearly if needed
        x_old = np.linspace(0, 1, len(data), endpoint=False)
        n_new = int(round(len(data) * SR / sr))
        x_new = np.linspace(0, 1, n_new, endpoint=False)
        data = np.interp(x_new, x_old, data).astype(np.float32)
    return data


def speed_vo(src, dst):
    cmd = [
        FFMPEG, "-v", "error", "-y", "-i", src,
        "-filter:a", f"atempo={ATEMPO},highpass=f=85,lowpass=f=13500,aresample={SR}",
        "-ac", "1", "-c:a", "pcm_s16le", dst,
    ]
    subprocess.run(cmd, check=True)
    return load_wav_mono(dst)


def synth_music_bed():
    t = np.arange(N, dtype=np.float32) / SR
    bpm = 120.0
    beat = 60.0 / bpm  # 0.5s
    bar = beat * 4.0   # 2.0s

    # D minor / Dorian progression: Dm - Bb - C - Am (roots Hz)
    roots = [73.42, 58.27, 65.41, 55.00]
    arp_offsets = [1.0, 1.5, 2.0, 1.1892, 2.0, 1.5, 1.3348, 1.5]

    bed_l = np.zeros(N, dtype=np.float32)
    bed_r = np.zeros(N, dtype=np.float32)

    # Warm sub-bass + soft poly pad + crisp 16th RF telemetry arpeggio
    n_bars = int(math.ceil(DUR / bar))
    for b in range(n_bars):
        t0 = b * bar
        i0 = int(t0 * SR)
        i1 = min(N, int((t0 + bar) * SR))
        if i0 >= N:
            break
        lt = np.arange(i1 - i0, dtype=np.float32) / SR
        f0 = roots[b % len(roots)]

        # Smooth pad (fundamental + fifth + ninth)
        env_bar = np.minimum(1.0, lt / 0.12) * np.minimum(1.0, (bar - lt) / 0.18)
        pad_l = (
            0.35 * np.sin(2 * np.pi * f0 * lt)
            + 0.22 * np.sin(2 * np.pi * (f0 * 2.0) * lt + 0.3)
            + 0.14 * np.sin(2 * np.pi * (f0 * 3.0) * lt + 0.7)
            + 0.08 * np.sin(2 * np.pi * (f0 * 4.5) * lt)
        ) * env_bar
        pad_r = (
            0.35 * np.sin(2 * np.pi * f0 * lt + 0.15)
            + 0.22 * np.sin(2 * np.pi * (f0 * 2.004) * lt + 1.1)
            + 0.14 * np.sin(2 * np.pi * (f0 * 2.996) * lt + 1.5)
            + 0.08 * np.sin(2 * np.pi * (f0 * 4.506) * lt)
        ) * env_bar
        bed_l[i0:i1] += 0.16 * pad_l
        bed_r[i0:i1] += 0.16 * pad_r

        # Crisp 8th-note RF plucks
        step = beat * 0.5
        for s in range(8):
            ts = t0 + s * step
            si0 = int(ts * SR)
            si1 = min(N, si0 + int(0.22 * SR))
            if si0 >= N:
                break
            st = np.arange(si1 - si0, dtype=np.float32) / SR
            fn = f0 * 4.0 * arp_offsets[s % len(arp_offsets)]
            penv = np.exp(-st * 16.0) * np.minimum(1.0, st / 0.004)
            pluck = (0.65 * np.sin(2 * np.pi * fn * st) + 0.25 * np.sin(4 * np.pi * fn * st)) * penv
            pan = 0.35 if (s % 2 == 0) else 0.65
            bed_l[si0:si1] += 0.065 * (1.0 - pan) * pluck
            bed_r[si0:si1] += 0.065 * pan * pluck

        # Subtle kick pulse on beat 0 & 2
        for kb in (0, 2):
            tk = t0 + kb * beat
            ki0 = int(tk * SR)
            ki1 = min(N, ki0 + int(0.14 * SR))
            if ki0 >= N:
                break
            kt = np.arange(ki1 - ki0, dtype=np.float32) / SR
            kf = 110.0 * np.exp(-kt * 28.0) + 46.0
            kphase = 2.0 * np.pi * np.cumsum(kf) / SR
            kick = np.sin(kphase) * np.exp(-kt * 19.0) * 0.14
            bed_l[ki0:ki1] += kick
            bed_r[ki0:ki1] += kick

    # Global intro & outro envelope
    fade_in = np.clip(t / 1.5, 0.0, 1.0)
    fade_out = np.clip((DUR - t) / 3.2, 0.0, 1.0)
    env = fade_in * fade_out
    return bed_l * env, bed_r * env


def add_sfx(L, R):
    def add_ping(t0, f1, f2, dur=0.22, amp=0.14, pan=0.5):
        i0 = int(t0 * SR)
        n = int(dur * SR)
        i1 = min(N, i0 + n)
        if i0 >= N or i1 <= i0:
            return
        lt = np.arange(i1 - i0, dtype=np.float32) / SR
        freq = np.linspace(f1, f2, i1 - i0, dtype=np.float32)
        ph = 2 * np.pi * np.cumsum(freq) / SR
        sig = np.sin(ph) * np.exp(-lt / (dur * 0.35)) * np.minimum(1.0, lt / 0.005) * amp
        L[i0:i1] += sig * (1.0 - pan * 0.4)
        R[i0:i1] += sig * (0.6 + pan * 0.4)

    def add_whoosh(t0, dur=0.38, amp=0.13):
        i0 = int(t0 * SR)
        n = int(dur * SR)
        i1 = min(N, i0 + n)
        if i0 >= N or i1 <= i0:
            return
        rng = np.random.default_rng(int(t0 * 1000) + 17)
        noise = rng.standard_normal(i1 - i0).astype(np.float32)
        # simple bandpass via moving diff + smooth
        lt = np.linspace(0, 1, i1 - i0, dtype=np.float32)
        env = np.maximum(0.0, np.sin(np.pi * lt)) ** 1.6
        k = np.hanning(19).astype(np.float32)
        k /= k.sum()
        filt = np.convolve(noise, k, mode="same")
        sig = filt * env * amp
        L[i0:i1] += sig
        R[i0:i1] += sig

    # Crisp CAD UI & 3D Lab SFX cues aligned to scenes
    add_whoosh(7.45, 0.36, 0.14)      # 3D Hook -> Title Card
    add_ping(10.50, 920, 1240, 0.18, 0.11)   # Tab click
    add_ping(13.50, 740, 1110, 0.22, 0.12)   # Enter S2 Parameters
    add_ping(34.50, 520, 380, 0.30, 0.13)    # Split Fail alert tone
    add_ping(46.80, 680, 1020, 0.22, 0.12)   # Enter S3 CM & SE(f) Sweep
    add_whoosh(81.20, 0.42, 0.16)     # Viewport expand -> 3D EMC Lab
    add_ping(81.65, 420, 310, 0.32, 0.14)    # Act 1 Critical Split Antenna
    add_ping(93.30, 660, 1320, 0.34, 0.14)   # Act 2 Stitch Cap Snap-In PASS
    add_whoosh(105.50, 0.36, 0.14)    # Act 2 -> Act 3 Cutaway Shield Can
    add_ping(113.00, 780, 1560, 0.34, 0.13)  # Circular Vents 21.6 dB PASS
    add_whoosh(120.55, 0.35, 0.13)    # Collapse back to PRE-CHECK OK
    add_ping(121.00, 880, 1760, 0.40, 0.13)  # PRE-CHECK OK chime
    add_whoosh(129.40, 0.40, 0.12)    # End Card


def main():
    os.makedirs("/tmp/emi_vid", exist_ok=True)
    vo_bus = np.zeros(N, dtype=np.float32)

    for idx, (src, t0) in enumerate(VO_CLIPS, 1):
        dst = f"/tmp/emi_vid/vo_{idx:02d}_x125.wav"
        seg = speed_vo(src, dst)
        # normalize each clip gently to -14 dB RMS
        rms = float(np.sqrt(np.mean(seg ** 2)) + 1e-8)
        seg = seg * (0.19 / rms)
        seg = np.clip(seg, -0.88, 0.88)
        i0 = int(round(t0 * SR))
        i1 = min(N, i0 + len(seg))
        vo_bus[i0:i1] += seg[: i1 - i0]
        print(f"VO {idx}: {t0:.2f}s -> {t0 + len(seg)/SR:.2f}s ({len(seg)/SR:.2f}s)")

    # Build smooth sidechain ducking envelope from VO activity
    win = int(0.08 * SR)
    abs_vo = np.abs(vo_bus)
    cs = np.cumsum(np.insert(abs_vo, 0, 0.0))
    env = (cs[win:] - cs[:-win]) / win
    env = np.pad(env, (win // 2, len(abs_vo) - len(env) - win // 2), mode="edge")
    duck = 1.0 - 0.68 * np.clip(env / 0.045, 0.0, 1.0)
    # smooth duck curve
    k = np.ones(int(0.14 * SR), dtype=np.float32)
    k /= k.sum()
    duck = np.convolve(duck, k, mode="same")

    bed_l, bed_r = synth_music_bed()
    L = vo_bus * 0.92 + bed_l * duck * 0.62
    R = vo_bus * 0.92 + bed_r * duck * 0.62
    add_sfx(L, R)

    # Soft-knee limiter (-1.5 dBFS ceiling)
    mix = np.stack([L, R], axis=1)
    peak = float(np.max(np.abs(mix)) + 1e-9)
    if peak > 0.84:
        mix = np.tanh(mix * (1.15 / peak)) * 0.84
    peak_db = 20.0 * math.log10(float(np.max(np.abs(mix))) + 1e-9)
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-9)

    pcm = np.clip(mix * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"[mix_audio] Wrote {OUT} ({DUR:.2f}s stereo 44.1kHz, Peak {peak_db:.1f} dBFS, RMS {rms_db:.1f} dBFS)")


if __name__ == "__main__":
    main()
