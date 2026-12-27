#!/usr/bin/env python3
"""
Broadcast Audio Mastering — SMTInsider HDI Microvia & BGA Fanout (106.00s Stereo 44.1kHz).
Voiceover (voice-00 @ 1.22x) + crisp 118 BPM tech synth bed + hard-edge CAD SFX + sidechain ducking.
"""
import os
import subprocess
import wave
import numpy as np

SR = 44100
DUR = 106.0
N = int(DUR * SR)
FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/hdi_vid"
TEMPO = 1.22


def speed_and_load_vo(src_wav, tempo=TEMPO):
    tmp = src_wav.replace(".wav", f"_x{int(round(tempo*100))}.wav")
    subprocess.run([
        FFMPEG, "-v", "error", "-y", "-i", src_wav,
        "-filter:a", f"atempo={tempo:.3f},highpass=f=85,acompressor=threshold=-16dB:ratio=2.4:attack=8:release=120",
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp,
    ], check=True)
    with wave.open(tmp, "rb") as w:
        raw = w.readframes(w.getnframes())
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    pk = np.max(np.abs(x)) + 1e-9
    return x * (0.86 / pk)


def add_stereo(buf_l, buf_r, mono, t_sec, gain=1.0, pan=0.0):
    i0 = int(round(t_sec * SR))
    if i0 >= N:
        return
    i1 = min(N, i0 + len(mono))
    if i1 <= i0:
        return
    seg = mono[: i1 - i0] * gain
    gl = np.cos((pan + 1.0) * 0.25 * np.pi)
    gr = np.sin((pan + 1.0) * 0.25 * np.pi)
    buf_l[i0:i1] += seg * gl
    buf_r[i0:i1] += seg * gr


def synth_tech_bed():
    """Subtle clean 118 BPM modern engineering synth pulse & warm harmonic pad."""
    t = np.arange(N, dtype=np.float32) / SR
    bl = np.zeros(N, dtype=np.float32)
    br = np.zeros(N, dtype=np.float32)

    bpm = 118.0
    beat = 60.0 / bpm
    step = beat * 0.5  # 8th notes

    # Warm minor-9th engineering chord progression (D minor -> Bb maj7 -> F maj7 -> C add9)
    chords = [
        [146.83, 220.00, 261.63, 329.63],  # Dm9
        [116.54, 174.61, 220.00, 293.66],  # Bbmaj7
        [174.61, 261.63, 329.63, 392.00],  # Fmaj9
        [130.81, 196.00, 246.94, 293.66],  # Cadd9
    ]
    bar = beat * 4.0
    num_bars = int(DUR / bar) + 1
    for b in range(num_bars):
        ch = chords[b % len(chords)]
        t0 = b * bar
        n_seg = int(min(bar * 1.06, DUR - t0) * SR)
        if n_seg <= 0:
            continue
        ts = np.arange(n_seg, dtype=np.float32) / SR
        env = np.minimum(1.0, ts / 0.35) * np.minimum(1.0, np.maximum(0.0, (bar * 1.05 - ts) / 0.45))
        pad_l = np.zeros(n_seg, dtype=np.float32)
        pad_r = np.zeros(n_seg, dtype=np.float32)
        for j, freq in enumerate(ch):
            ph1 = 2.0 * np.pi * freq * ts
            ph2 = 2.0 * np.pi * (freq * 1.003) * ts
            s1 = np.sin(ph1) + 0.14 * np.sin(2.0 * ph1)
            s2 = np.sin(ph2) + 0.12 * np.sin(2.0 * ph2)
            pad_l += (s1 if j % 2 == 0 else s2) * 0.045
            pad_r += (s2 if j % 2 == 0 else s1) * 0.045
        i0 = int(t0 * SR)
        i1 = min(N, i0 + n_seg)
        bl[i0:i1] += pad_l[: i1 - i0] * env[: i1 - i0]
        br[i0:i1] += pad_r[: i1 - i0] * env[: i1 - i0]

        # Clean muted sub-bass root pulse on beats 1 and 3
        for bt in (0, 2):
            tb = t0 + bt * beat
            ns = int(0.34 * SR)
            tb_s = np.arange(ns, dtype=np.float32) / SR
            sub = np.sin(2.0 * np.pi * (ch[0] * 0.5) * tb_s) * np.exp(-tb_s * 6.5) * 0.12
            add_stereo(bl, br, sub, tb, gain=1.0, pan=0.0)

        # Delicate arpeggio plucks on 8th steps
        for st in range(8):
            ta = t0 + st * step
            note = ch[(st * 2 + (b % 2)) % len(ch)] * 2.0
            ns = int(0.18 * SR)
            ts_a = np.arange(ns, dtype=np.float32) / SR
            pl = (np.sin(2.0 * np.pi * note * ts_a) + 0.20 * np.sin(4.0 * np.pi * note * ts_a)) * np.exp(-ts_a * 16.0)
            pan = -0.35 if st % 2 == 0 else 0.35
            add_stereo(bl, br, pl, ta, gain=0.035, pan=pan)

    # Gentle fade-in and fade-out
    fin = np.minimum(1.0, t / 1.2)
    fout = np.minimum(1.0, np.maximum(0.0, (DUR - t) / 2.2))
    bl *= fin * fout
    br *= fin * fout
    return bl, br


def sfx_whoosh(dur=0.28, f0=260.0, f1=1100.0):
    ns = int(dur * SR)
    ts = np.arange(ns, dtype=np.float32) / SR
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(ns).astype(np.float32)
    # Bandpass sweep via moving average + sine carrier
    env = np.maximum(0.0, np.sin(np.pi * ts / dur)) ** 1.5
    freq = f0 + (f1 - f0) * (ts / dur)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    sig = (0.35 * np.sin(phase) + 0.18 * np.convolve(noise, np.ones(9, dtype=np.float32) / 9.0, mode="same")) * env
    return sig.astype(np.float32)


def sfx_click():
    ns = int(0.06 * SR)
    ts = np.arange(ns, dtype=np.float32) / SR
    return (np.sin(2.0 * np.pi * 1680.0 * ts) * np.exp(-ts * 95.0) * 0.45).astype(np.float32)


def sfx_chime(freqs=(587.33, 880.0, 1174.66), dur=0.55):
    ns = int(dur * SR)
    ts = np.arange(ns, dtype=np.float32) / SR
    sig = np.zeros(ns, dtype=np.float32)
    for k, fr in enumerate(freqs):
        t_sh = np.maximum(0.0, ts - k * 0.045)
        mask = (ts >= k * 0.045).astype(np.float32)
        sig += mask * np.sin(2.0 * np.pi * fr * t_sh) * np.exp(-t_sh * 7.5) * 0.24
    return sig


def sfx_warn():
    ns = int(0.32 * SR)
    ts = np.arange(ns, dtype=np.float32) / SR
    env = np.exp(-ts * 9.0) * (0.5 + 0.5 * np.sin(2.0 * np.pi * 22.0 * ts))
    return (np.sin(2.0 * np.pi * 290.0 * ts) * env * 0.35).astype(np.float32)


def main():
    vo_starts = [
        ("vo_01.wav", 0.35),
        ("vo_02.wav", 15.55),
        ("vo_03.wav", 37.85),
        ("vo_04.wav", 62.35),
        ("vo_05.wav", 90.35),
    ]

    vo_l = np.zeros(N, dtype=np.float32)
    vo_r = np.zeros(N, dtype=np.float32)
    vo_env = np.zeros(N, dtype=np.float32)

    for fn, t0 in vo_starts:
        p = os.path.join(WORKDIR, fn)
        clip = speed_and_load_vo(p, TEMPO)
        d = len(clip) / SR
        print(f"  [VO] {fn}: start={t0:.2f}s -> end={t0+d:.2f}s (dur={d:.2f}s)")
        add_stereo(vo_l, vo_r, clip, t0, gain=0.92, pan=0.0)
        i0 = int(t0 * SR)
        i1 = min(N, i0 + len(clip))
        vo_env[i0:i1] = np.maximum(vo_env[i0:i1], np.abs(clip[: i1 - i0]))

    # Smooth sidechain ducking envelope (music drops to -11 dB under voice)
    win = int(0.22 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(vo_env, kern, mode="same")
    duck = 1.0 - 0.68 * np.minimum(1.0, smooth_env * 8.5)

    bed_l, bed_r = synth_tech_bed()
    bed_l *= duck * 0.68
    bed_r *= duck * 0.68

    sfx_l = np.zeros(N, dtype=np.float32)
    sfx_r = np.zeros(N, dtype=np.float32)

    # Scene transitions & interactive hits locked to 106.00s timeline
    add_stereo(sfx_l, sfx_r, sfx_whoosh(0.26, 280, 1200), 8.50, gain=0.42)       # S1 3D -> 4K UI laser wipe
    add_stereo(sfx_l, sfx_r, sfx_click(), 17.15, gain=0.48)                       # S2 BGA preset click (0.50mm)
    add_stereo(sfx_l, sfx_r, sfx_whoosh(0.24, 340, 960), 37.50, gain=0.32)        # S2 -> S3 glide
    add_stereo(sfx_l, sfx_r, sfx_whoosh(0.28, 220, 1300), 62.00, gain=0.46)       # S3 -> S4 3D viewport expand
    add_stereo(sfx_l, sfx_r, sfx_warn(), 63.00, gain=0.38)                        # S4 Act 1: 3-tier Stacked WP-023 alert
    add_stereo(sfx_l, sfx_r, sfx_whoosh(0.24, 300, 1150), 71.00, gain=0.40)       # S4 Act 1 -> Act 2 laser wipe
    add_stereo(sfx_l, sfx_r, sfx_chime((587.33, 880.0, 1174.66), 0.55), 73.20, gain=0.34)  # Act 2 Staggered PASS chime!
    add_stereo(sfx_l, sfx_r, sfx_whoosh(0.24, 360, 1050), 81.00, gain=0.40)       # S4 Act 2 -> Act 3 AR comparison wipe
    add_stereo(sfx_l, sfx_r, sfx_whoosh(0.26, 980, 280), 90.00, gain=0.40)        # S4 -> S5 emerald reverse wipe
    add_stereo(sfx_l, sfx_r, sfx_chime((523.25, 659.25, 783.99, 1046.5), 0.72), 91.20, gain=0.34)  # PRE-CHECK OK chime!
    add_stereo(sfx_l, sfx_r, sfx_whoosh(0.30, 320, 1100), 101.00, gain=0.38)      # End Card CAD shutter

    mix_l = vo_l + bed_l + sfx_l
    mix_r = vo_r + bed_r + sfx_r

    # Clean broadcast soft limiter (target peak around -6.5 to -7.0 dBFS, zero clipping, zero NaN)
    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-6)
    target_pk = 0.46  # ~ -6.7 dBFS
    scale = min(1.0, target_pk / peak)
    mix_l = np.tanh(mix_l * scale * 1.12) / 1.12
    mix_r = np.tanh(mix_r * scale * 1.12) / 1.12

    out = np.empty(N * 2, dtype=np.int16)
    out[0::2] = np.clip(mix_l * 32767.0, -32768, 32767).astype(np.int16)
    out[1::2] = np.clip(mix_r * 32767.0, -32768, 32767).astype(np.int16)

    out_wav = os.path.join(WORKDIR, "master_audio.wav")
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(out.tobytes())

    pk_db = 20.0 * np.log10(max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r))), 1e-9))
    rms_db = 20.0 * np.log10(float(np.sqrt(0.5 * (np.mean(mix_l ** 2) + np.mean(mix_r ** 2)))) + 1e-9)
    print(f"[mix_audio] Saved {out_wav} ({DUR:.2f}s stereo 44.1kHz) | Peak={pk_db:.1f} dBFS, RMS={rms_db:.1f} dBFS")


if __name__ == "__main__":
    main()
