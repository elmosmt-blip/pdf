#!/usr/bin/env python3
"""
Broadcast stereo audio mixer for SMTInsider 2D EM Field Solver Explainer (#10).
Total duration: 152.00 s @ 44.1 kHz stereo -> /tmp/fs2d_vid/master_audio.wav
"""
import math, os, subprocess, wave
import numpy as np

SR = 44100
TOTAL_S = 152.00
N_SAMP = int(round(TOTAL_S * SR))
FFMPEG = "/tmp/c2v-bin/ffmpeg"
OUT_WAV = "/tmp/fs2d_vid/master_audio.wav"

VO_SPEC = [
    ("/tmp/fs2d_vid/vo_01.wav",   0.45, 1.08),
    ("/tmp/fs2d_vid/vo_02.wav",  13.35, 1.18),
    ("/tmp/fs2d_vid/vo_03.wav",  52.35, 1.20),
    ("/tmp/fs2d_vid/vo_04.wav",  94.85, 1.19),
    ("/tmp/fs2d_vid/vo_05.wav", 138.90, 1.05),
]

SCENE_CUTS = [7.20, 13.00, 52.00, 94.50, 109.17, 123.83, 138.50, 147.20]


def load_vo_stretched(path, tempo):
    tmp = path.replace(".wav", "_44k.wav")
    af = f"atempo={tempo:.4f},highpass=f=85,lowpass=f=10500,acompressor=threshold=-18dB:ratio=2.4:attack=6:release=85:makeup=1.5"
    subprocess.run(
        [FFMPEG, "-y", "-i", path, "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    with wave.open(tmp, "rb") as w:
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    # Gentle edge fade
    nf = min(600, len(raw) // 6)
    raw[:nf] *= np.linspace(0.0, 1.0, nf, dtype=np.float32)
    raw[-nf:] *= np.linspace(1.0, 0.0, nf, dtype=np.float32)
    return raw


def synth_music_bed():
    """Warm scientific electronic bed in D minor / F major (clean sub, glassy pads, soft 16th pulse)."""
    t = np.arange(N_SAMP, dtype=np.float64) / SR
    L = np.zeros(N_SAMP, dtype=np.float64)
    R = np.zeros(N_SAMP, dtype=np.float64)

    # 4-chord progression (each chord 4.0 s = 16 s loop): Dm9 -> Bbmaj7 -> Fmaj9 -> Csus4
    chords = [
        [146.83, 220.00, 261.63, 329.63, 440.00],  # Dm9
        [116.54, 174.61, 220.00, 293.66, 349.23],  # Bbmaj7
        [174.61, 261.63, 329.63, 392.00, 523.25],  # Fmaj9
        [130.81, 196.00, 261.63, 349.23, 392.00],  # Csus4
    ]
    bar_s = 4.0
    n_bars = int(math.ceil(TOTAL_S / bar_s))
    for b in range(n_bars):
        t0 = b * bar_s
        i0 = int(t0 * SR)
        i1 = min(N_SAMP, int((t0 + bar_s) * SR))
        if i0 >= N_SAMP:
            break
        lt = np.arange(i1 - i0, dtype=np.float64) / SR
        env = np.minimum(1.0, lt / 0.45) * np.minimum(1.0, (bar_s - lt) / 0.55)
        env = np.clip(env, 0.0, 1.0)
        notes = chords[b % len(chords)]
        # Warm stereo detuned pad
        pL = np.zeros_like(lt)
        pR = np.zeros_like(lt)
        for k, f0 in enumerate(notes):
            amp = 0.060 if k == 0 else (0.042 / math.sqrt(k + 1))
            det = 0.0022 * (1 if k % 2 == 0 else -1)
            phL = 2.0 * math.pi * f0 * (1.0 + det) * lt
            phR = 2.0 * math.pi * f0 * (1.0 - det) * lt + 0.7 * k
            pL += amp * (0.78 * np.sin(phL) + 0.22 * np.sin(2.0 * phL))
            pR += amp * (0.78 * np.sin(phR) + 0.22 * np.sin(2.0 * phR))
        # Subtle clean sub bass pulse
        sub = 0.058 * np.sin(2.0 * math.pi * (notes[0] * 0.5) * lt) * (0.70 + 0.30 * np.cos(2.0 * math.pi * 0.5 * lt))
        L[i0:i1] += (pL + sub) * env
        R[i0:i1] += (pR + sub) * env

        # Crisp soft EM-pulse arpeggio (8th notes = 0.5 s)
        for step in range(8):
            st0 = i0 + int(step * 0.5 * SR)
            st1 = min(N_SAMP, st0 + int(0.46 * SR))
            if st0 >= N_SAMP:
                break
            at = np.arange(st1 - st0, dtype=np.float64) / SR
            nf = notes[(step * 2 + (b % 2)) % len(notes)] * (2.0 if step % 3 == 0 else 1.0)
            aenv = np.exp(-at * 8.5) * (1.0 - np.exp(-at * 180.0))
            tone = 0.017 * (0.85 * np.sin(2.0 * math.pi * nf * at) + 0.15 * np.sin(4.0 * math.pi * nf * at)) * aenv
            pan = 0.35 + 0.30 * ((step % 4) / 3.0)
            L[st0:st1] += tone * (1.0 - pan * 0.5)
            R[st0:st1] += tone * (0.5 + pan * 0.5)

    # Gentle intro/outro fade
    L *= np.minimum(1.0, t / 1.2) * np.minimum(1.0, np.maximum(0.0, (TOTAL_S - t) / 2.6))
    R *= np.minimum(1.0, t / 1.2) * np.minimum(1.0, np.maximum(0.0, (TOTAL_S - t) / 2.6))
    return L, R


def add_whoosh(L, R, t_hit, dur=0.55, amp=0.055):
    i0 = max(0, int((t_hit - dur * 0.45) * SR))
    i1 = min(N_SAMP, int((t_hit + dur * 0.55) * SR))
    n = i1 - i0
    if n <= 32:
        return
    u = np.linspace(0.0, 1.0, n)
    env = np.sin(math.pi * u) ** 2.2
    rng = np.random.default_rng(int(t_hit * 1000))
    noise = rng.standard_normal(n)
    # Smooth lowpass + subtle harmonic sweep
    kern = np.ones(18) / 18.0
    noise = np.convolve(noise, kern, mode="same")
    sweep = np.sin(2.0 * math.pi * (180.0 + 340.0 * u * u) * (u * dur))
    sig = amp * env * (0.55 * noise + 0.45 * sweep)
    L[i0:i1] += sig * 0.92
    R[i0:i1] += sig * 1.08


def main():
    vo_bus = np.zeros(N_SAMP, dtype=np.float64)
    vo_mask = np.zeros(N_SAMP, dtype=np.float64)

    for path, t_start, tempo in VO_SPEC:
        clip = load_vo_stretched(path, tempo)
        i0 = int(round(t_start * SR))
        i1 = min(N_SAMP, i0 + len(clip))
        seg = clip[: i1 - i0]
        # Normalize each VO clip consistently around -19.5 dBFS RMS
        rms = float(np.sqrt(np.mean(seg * seg)) + 1e-9)
        gain = min(1.85, 0.112 / rms)
        seg = seg * gain
        vo_bus[i0:i1] += seg
        vo_mask[i0:i1] = np.maximum(vo_mask[i0:i1], np.abs(seg))
        print(f"  VO {os.path.basename(path)}: start={t_start:6.2f}s  dur={len(seg)/SR:5.2f}s  end={(i1)/SR:6.2f}s  tempo={tempo:.2f}")

    # Smooth sidechain envelope for music ducking
    win = int(0.28 * SR)
    duck_env = np.convolve(vo_mask, np.ones(win) / win, mode="same")
    duck = 1.0 - 0.62 * np.clip(duck_env * 16.0, 0.0, 1.0)

    mL, mR = synth_music_bed()
    mL *= duck
    mR *= duck

    for tc in SCENE_CUTS:
        add_whoosh(mL, mR, tc, dur=0.52, amp=0.042)

    outL = mL + vo_bus * 0.98
    outR = mR + vo_bus * 0.98

    # Soft limiter for crisp broadcast peak (~ -5.0 dBFS)
    peak = max(float(np.max(np.abs(outL))), float(np.max(np.abs(outR))), 1e-6)
    target_peak = 0.56  # -5.0 dBFS
    scale = target_peak / peak
    outL = np.tanh(outL * scale * 1.05) / 1.05
    outR = np.tanh(outR * scale * 1.05) / 1.05

    rms_db = 20.0 * math.log10(float(np.sqrt(0.5 * (np.mean(outL**2) + np.mean(outR**2)))) + 1e-12)
    pk_db = 20.0 * math.log10(max(float(np.max(np.abs(outL))), float(np.max(np.abs(outR)))) + 1e-12)
    print(f"[mix_audio] {TOTAL_S:.2f}s stereo -> {OUT_WAV}  Peak={pk_db:.1f} dBFS  RMS={rms_db:.1f} dBFS")

    inter = np.empty(N_SAMP * 2, dtype=np.int16)
    inter[0::2] = np.clip(outL * 32767.0, -32767, 32767).astype(np.int16)
    inter[1::2] = np.clip(outR * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(OUT_WAV, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(inter.tobytes())


if __name__ == "__main__":
    main()
