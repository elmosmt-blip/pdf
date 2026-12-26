#!/usr/bin/env python3
"""
SMTinsider PCB Thermal Management — 90.00s Broadcast Audio Mastering Pipeline
Combines:
  1. 5 AI voiceover clips (vo_01..05.wav) @ pitch-preserved 1.16x with broadcast EQ & compression
  2. Procedural 108 BPM corporate-tech synth-ambient score (Dm9 -> Bbmaj7 -> Fmaj7 -> Csus4)
  3. Synchronized UI clicks, data-sweep whooshes, waterfall chimes, airflow breeze & PASS chimes
  4. Real RMS voice-activity sidechain ducking for crystal-clear vocal intelligibility
"""
import math
import os
import subprocess
import wave
import numpy as np

SR = 44100
DUR = 90.0
N = int(SR * DUR)
FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/thermal_vid"

VO_SCHEDULE = [
    ("vo_01.wav", 0.35),
    ("vo_02.wav", 16.30),
    ("vo_03.wav", 34.30),
    ("vo_04.wav", 53.80),
    ("vo_05.wav", 72.10),
]


def load_wav_mono(path):
    with wave.open(path, "rb") as w:
        sr, ch, sw, nf = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(nf)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch).mean(axis=1)
    return arr, sr


def prepare_vo_track():
    vo = np.zeros(N, dtype=np.float32)
    for fn, t_start in VO_SCHEDULE:
        src = os.path.join(WORKDIR, fn)
        proc = os.path.join(WORKDIR, "proc_" + fn)
        cmd = [
            FFMPEG, "-v", "error", "-y", "-i", src,
            "-af",
            "atempo=1.16,highpass=f=85,equalizer=f=3100:width_type=q:width=1.2:g=2.4,"
            "acompressor=threshold=-18dB:ratio=2.4:attack=10:release=110:makeup=2.2,"
            "aresample=44100",
            "-ac", "1", "-ar", str(SR), "-sample_fmt", "s16", proc,
        ]
        subprocess.run(cmd, check=True)
        clip, _ = load_wav_mono(proc)
        # Gentle 15ms edge fade
        fade = min(int(0.015 * SR), len(clip) // 4)
        clip[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        clip[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        i0 = int(t_start * SR)
        i1 = min(N, i0 + len(clip))
        vo[i0:i1] += clip[: i1 - i0]
        print(f"  [VO] {fn} placed [{t_start:.2f}s .. {t_start + (i1 - i0)/SR:.2f}s] ({(i1-i0)/SR:.2f}s)")
    # Normalize VO cleanly to -3.0 dBFS peak
    pk = np.max(np.abs(vo)) + 1e-6
    vo *= 0.72 / pk
    return vo


def lowpass_1pole(x, cutoff_hz):
    # Fast vectorized exponential smoother via chunked IIR approximation or scipy-free recursion
    # Use FFT brickwall + smooth rolloff (exact, zero-phase, instant in NumPy!)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (freqs / cutoff_hz) ** 4)
    return np.fft.irfft(X * H, n=len(x)).astype(np.float32)


def bandpass_fft(x, f_lo, f_hi):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    H = (1.0 / np.sqrt(1.0 + (f_lo / np.maximum(freqs, 1.0)) ** 4)) * (
        1.0 / np.sqrt(1.0 + (freqs / f_hi) ** 4)
    )
    return np.fft.irfft(X * H, n=len(x)).astype(np.float32)


def synth_music():
    t = np.arange(N, dtype=np.float32) / SR
    bpm = 108.0
    beat_s = 60.0 / bpm  # 0.5556s
    bar_s = 4.0 * beat_s  # 2.2222s

    # Modern corporate-tech 4-bar chord loop: Dm9 -> Bbmaj7 -> Fmaj7 -> Csus4/C
    chords_hz = [
        ([73.42, 146.83, 220.00, 261.63, 329.63, 349.23], 73.42),  # Dm9 (D2 bass)
        ([58.27, 116.54, 174.61, 220.00, 293.66, 349.23], 58.27),  # Bbmaj7 (Bb1 bass)
        ([87.31, 174.61, 220.00, 261.63, 329.63, 392.00], 87.31),  # Fmaj7 (F2 bass)
        ([65.41, 130.81, 196.00, 261.63, 293.66, 329.63], 65.41),  # Cadd9 (C2 bass)
    ]

    pad_L = np.zeros(N, dtype=np.float32)
    pad_R = np.zeros(N, dtype=np.float32)
    bass = np.zeros(N, dtype=np.float32)
    arp_L = np.zeros(N, dtype=np.float32)
    arp_R = np.zeros(N, dtype=np.float32)
    perc = np.zeros(N, dtype=np.float32)

    num_bars = int(math.ceil(DUR / bar_s))
    for b in range(num_bars):
        t0 = b * bar_s
        i0 = int(t0 * SR)
        i1 = min(N, int((t0 + bar_s) * SR))
        if i0 >= N:
            break
        lt = np.arange(i1 - i0, dtype=np.float32) / SR
        dur_bar = (i1 - i0) / SR

        # Final 2 bars resolve warmly onto rich Fmaj9!
        if t0 >= 85.0:
            notes, root = [87.31, 174.61, 220.00, 261.63, 329.63, 392.00], 87.31
        else:
            notes, root = chords_hz[b % 4]

        # 1. Warm lush stereo pad chords (smooth crossfaded bar envelope)
        env = np.minimum(1.0, lt / 0.35) * np.minimum(1.0, (dur_bar - lt) / 0.35)
        env = np.clip(env, 0.0, 1.0)
        pL = np.zeros_like(lt)
        pR = np.zeros_like(lt)
        for k, f in enumerate(notes[1:]):
            det = 1.0 + 0.0028 * (1 if k % 2 == 0 else -1)
            wL = np.sin(2 * np.pi * f * lt) + 0.25 * np.sin(4 * np.pi * f * lt)
            wR = np.sin(2 * np.pi * f * det * lt + 0.7) + 0.22 * np.sin(4 * np.pi * f * det * lt)
            pL += wL * (0.13 / (1.0 + 0.15 * k))
            pR += wR * (0.13 / (1.0 + 0.15 * k))
        pad_L[i0:i1] += pL * env
        pad_R[i0:i1] += pR * env

        # 2. Driving subtle Moog-like 1/8th-note sub-bass pulse (stops cleanly on final hold)
        if t0 < 86.5:
            step = beat_s * 0.5
            for s_idx in range(8):
                si0 = i0 + int(s_idx * step * SR)
                si1 = min(N, si0 + int(step * 0.92 * SR))
                if si0 >= N:
                    break
                st = np.arange(si1 - si0, dtype=np.float32) / SR
                accent = 1.0 if (s_idx % 2 == 0) else 0.68
                b_env = np.minimum(1.0, st / 0.012) * np.exp(-st * 6.5) * accent
                wave_b = np.sin(2 * np.pi * root * st) + 0.45 * np.sin(4 * np.pi * root * st)
                bass[si0:si1] += wave_b * b_env * 0.30

        # 3. Subtle glassy FM arpeggio plucks (gives energetic tech momentum!)
        if 3.0 <= t0 < 86.0:
            step = beat_s * 0.5
            arp_seq = [notes[2], notes[3], notes[4], notes[5], notes[3], notes[4], notes[5], notes[2]]
            for s_idx in range(8):
                if (s_idx % 2 == 1) and (t0 < 16.0):
                    continue  # sparser during opening hook
                si0 = i0 + int(s_idx * step * SR)
                si1 = min(N, si0 + int(0.45 * SR))
                if si0 >= N:
                    break
                st = np.arange(si1 - si0, dtype=np.float32) / SR
                f_n = arp_seq[s_idx] * (2.0 if (53.5 <= t0 <= 72.0 and s_idx in (3, 7)) else 1.0)
                a_env = np.minimum(1.0, st / 0.006) * np.exp(-st * 7.5)
                fm = np.sin(2 * np.pi * f_n * st + 0.55 * np.exp(-st * 18.0) * np.sin(4 * np.pi * f_n * st))
                pan = 0.35 if (s_idx % 2 == 0) else 0.65
                arp_L[si0:si1] += fm * a_env * 0.085 * (1.0 - pan)
                arp_R[si0:si1] += fm * a_env * 0.085 * pan

        # 4. Restrained modern soft tech-kick (beats 1 & 3) + subtle hi-tick on off-8ths
        if 6.0 <= t0 < 86.0:
            for k_beat in (0, 2):
                ki0 = i0 + int(k_beat * beat_s * SR)
                ki1 = min(N, ki0 + int(0.18 * SR))
                if ki0 >= N:
                    break
                kt = np.arange(ki1 - ki0, dtype=np.float32) / SR
                f_sweep = 115.0 * np.exp(-kt * 26.0) + 46.0
                ph = 2 * np.pi * np.cumsum(f_sweep) / SR
                k_env = np.minimum(1.0, kt / 0.004) * np.exp(-kt * 16.0)
                perc[ki0:ki1] += np.sin(ph) * k_env * 0.24

    # Smooth filter warmth on pads and bass
    pad_L = lowpass_1pole(pad_L, 1450.0)
    pad_R = lowpass_1pole(pad_R, 1450.0)
    bass = lowpass_1pole(bass, 380.0)

    # Dynamic energy arc across the 90s storyboard (lifts subtly in Scene 4 3D reveal & Scene 5 finale)
    arc = np.ones(N, dtype=np.float32) * 0.85
    arc += 0.22 * np.clip((t - 53.0) / 3.0, 0, 1) * (1.0 - np.clip((t - 72.0) / 2.0, 0, 1))
    arc += 0.18 * np.clip((t - 84.5) / 2.0, 0, 1)
    # Clean fade-in (1.2s) & fade-out (2.0s)
    arc *= np.clip(t / 1.2, 0.0, 1.0) * np.clip((DUR - t) / 1.8, 0.0, 1.0)

    mus_L = (pad_L + bass + arp_L + perc) * arc
    mus_R = (pad_R + bass + arp_R + perc) * arc
    return mus_L, mus_R


def add_sfx(sfx_L, sfx_R):
    rng = np.random.default_rng(42)

    def place(t0, sigL, sigR=None):
        if sigR is None:
            sigR = sigL
        i0 = int(t0 * SR)
        i1 = min(N, i0 + len(sigL))
        if i0 < N and i1 > i0:
            sfx_L[i0:i1] += sigL[: i1 - i0]
            sfx_R[i0:i1] += sigR[: i1 - i0]

    def ui_click(freq=1480.0, amp=0.22):
        nt = int(0.09 * SR)
        tt = np.arange(nt, dtype=np.float32) / SR
        click = (np.sin(2 * np.pi * freq * tt) + 0.5 * np.sin(2 * np.pi * freq * 1.5 * tt)) * np.exp(-tt * 65.0)
        tick = rng.standard_normal(nt).astype(np.float32) * np.exp(-tt * 190.0) * 0.35
        return (click + tick) * amp

    def whoosh(dur=0.65, f_start=260.0, f_end=1900.0, amp=0.14):
        nt = int(dur * SR)
        tt = np.arange(nt, dtype=np.float32) / SR
        noise = rng.standard_normal(nt).astype(np.float32)
        env = np.sin(np.pi * tt / dur) ** 1.6
        # Bandpass modulated texture + subtle tonal glide
        w = bandpass_fft(noise, f_start, f_end) * env * amp
        glide = np.sin(2 * np.pi * np.cumsum(np.linspace(f_start * 0.6, f_end * 0.45, nt)) / SR) * env * (amp * 0.25)
        return w + glide

    def chime(f1, f2, dur=0.55, amp=0.16):
        nt = int(dur * SR)
        tt = np.arange(nt, dtype=np.float32) / SR
        env = np.minimum(1.0, tt / 0.008) * np.exp(-tt * 6.5)
        s = (np.sin(2 * np.pi * f1 * tt) + 0.55 * np.sin(2 * np.pi * f2 * tt)) * env * amp
        return s

    # 1. Scene 1 warning thermal ping ("TJ > 115°C?")
    place(1.8, chime(523.25, 622.25, 0.55, 0.14))
    place(8.3, whoosh(0.70, 220, 1800, 0.15))

    # 2. Scene 2 zoom + UI cursor clicks (Forced Air, Heatsink, Telemetry)
    place(15.9, whoosh(0.60, 240, 1600, 0.13))
    place(22.6, ui_click(1520.0, 0.24))
    place(25.3, ui_click(1760.0, 0.24))
    place(28.5, chime(587.33, 880.00, 0.45, 0.11))

    # 3. Scene 3 Thermal Waterfall cascade chimes (Tj -> Tc -> Tb -> Ta + bottleneck)
    place(33.9, whoosh(0.65, 250, 1900, 0.14))
    place(37.2, chime(523.25, 783.99, 0.35, 0.10))
    place(38.9, chime(587.33, 880.00, 0.35, 0.10))
    place(40.6, chime(659.25, 987.77, 0.35, 0.10))
    place(42.3, chime(783.99, 1174.66, 0.45, 0.11))
    place(45.5, chime(440.00, 587.33, 0.60, 0.13))

    # 4. Scene 4 3D Thermal Studio reveal + Cutaway toggle + 2 m/s Airflow Breeze!
    place(53.4, whoosh(0.75, 180, 2200, 0.16))
    place(57.2, ui_click(1650.0, 0.25))
    place(57.3, whoosh(0.90, 300, 1400, 0.11))
    # Subtle laminar forced-air breeze during streamlines (62.8s .. 71.5s)
    air_dur = 8.7
    nt_air = int(air_dur * SR)
    tt_air = np.arange(nt_air, dtype=np.float32) / SR
    air_raw = rng.standard_normal(nt_air).astype(np.float32)
    air_L = bandpass_fft(air_raw, 280.0, 1150.0)
    air_R = bandpass_fft(np.roll(air_raw, 640), 320.0, 1250.0)
    air_env = np.minimum(1.0, tt_air / 1.4) * np.minimum(1.0, (air_dur - tt_air) / 1.4)
    place(62.8, air_L * air_env * 0.048, air_R * air_env * 0.048)

    # 5. Scene 5 Verification PASS chimes + closing brand swell
    place(71.7, whoosh(0.65, 240, 1750, 0.14))
    place(73.4, chime(523.25, 659.25, 0.65, 0.15))  # Warm C-E PASS chime #1
    place(76.8, chime(587.33, 880.00, 0.70, 0.15))  # Warm D-A PASS chime #2
    place(82.0, whoosh(0.70, 200, 1600, 0.12))
    place(85.6, chime(349.23, 523.25, 1.40, 0.16))  # Uplifting F-C closing chord chime


def main():
    os.makedirs(WORKDIR, exist_ok=True)
    print("[mix_audio] Processing voiceover clips...")
    vo = prepare_vo_track()

    print("[mix_audio] Synthesizing 90s corporate-tech synth-ambient music...")
    mus_L, mus_R = synth_music()

    print("[mix_audio] Generating synchronized UI & physics SFX...")
    sfx_L = np.zeros(N, dtype=np.float32)
    sfx_R = np.zeros(N, dtype=np.float32)
    add_sfx(sfx_L, sfx_R)

    # Voice-activity smooth RMS ducking envelope (duck music cleanly -11 dB under VO!)
    win = int(0.08 * SR)
    vo_sq = vo * vo
    kernel = np.ones(win, dtype=np.float32) / win
    rms = np.sqrt(np.convolve(vo_sq, kernel, mode="same") + 1e-10)
    # Smooth speech gate in [0..1]
    speech_gate = np.clip((rms - 0.012) / 0.045, 0.0, 1.0)
    # Smooth attack/release via FFT lowpass at 2.8 Hz
    speech_gate = np.clip(lowpass_1pole(speech_gate, 2.8), 0.0, 1.0)
    music_gain = 0.25 * (1.0 - 0.62 * speech_gate)  # 0.25 solo -> 0.095 under VO!

    mix_L = vo * 0.94 + mus_L * music_gain + sfx_L * 0.80
    mix_R = vo * 0.94 + mus_R * music_gain + sfx_R * 0.80

    # Gentle soft-clip limiter so zero digital clipping ever occurs
    mix_L = np.tanh(mix_L * 1.05) * 0.92
    mix_R = np.tanh(mix_R * 1.05) * 0.92

    stereo = np.stack([mix_L, mix_R], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)

    out_wav = os.path.join(WORKDIR, "master_audio.wav")
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    peak_db = 20 * math.log10(float(np.max(np.abs(stereo))) + 1e-9)
    rms_db = 20 * math.log10(float(np.sqrt(np.mean(stereo ** 2))) + 1e-9)
    print(f"[mix_audio] Wrote {out_wav} ({DUR:.2f}s stereo 44.1kHz) | Peak={peak_db:.1f} dBFS | RMS={rms_db:.1f} dBFS")


if __name__ == "__main__":
    main()
