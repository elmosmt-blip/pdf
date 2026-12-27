#!/usr/bin/env python3
"""
Broadcast Stereo Audio Mastering for SMTInsider — IEC HV Creepage, Clearance & Air Slots
110.00s @ 44.1 kHz Stereo:
  - 5 English voice-00 narration clips (atempo=1.26, zero overlap, generous breathing gaps)
  - 118 BPM modern power-electronics / clean-tech stereo synth bed (A-minor: Am7 -> Fmaj7 -> Cmaj7 -> G6)
  - Precision UI clicks, high-voltage electric arc hum, CNC slot-milling whoosh & verification chimes
  - Broadcast RMS sidechain ducking + soft-clip limiter -> /tmp/crp_vid/master_audio.wav
"""
import os
import subprocess
import wave
import numpy as np

SR = 44100
DUR = 110.00
N = int(DUR * SR)
FFMPEG = "/tmp/c2v-bin/ffmpeg"
WORKDIR = "/tmp/crp_vid"
OUT_WAV = os.path.join(WORKDIR, "master_audio.wav")

# Exact verified zero-overlap timeline at atempo=1.26:
#   vo_01: 14.35s -> 0.35 .. 14.70s  (Scene 1:  0.0 ..  15.5s)
#   vo_02: 21.65s -> 15.85 .. 37.50s (Scene 2: 15.5 ..  38.0s)
#   vo_03: 24.71s -> 38.35 .. 63.06s (Scene 3: 38.0 ..  63.5s)
#   vo_04: 27.90s -> 63.85 .. 91.75s (Scene 4: 63.5 ..  92.0s)
#   vo_05: 15.71s -> 92.35 ..108.06s (Scene 5: 92.0 .. 110.0s)
VO_PLACEMENTS = [
    ("vo_01.wav", 0.35, 1.26),
    ("vo_02.wav", 15.85, 1.26),
    ("vo_03.wav", 38.35, 1.26),
    ("vo_04.wav", 63.85, 1.26),
    ("vo_05.wav", 92.35, 1.26),
]


def load_vo_sped(path, tempo):
    cmd = [
        FFMPEG, "-v", "error", "-i", path,
        "-filter:a", f"atempo={tempo:.4f},highpass=f=85,acompressor=threshold=-18dB:ratio=3:attack=5:release=60",
        "-ac", "1", "-ar", str(SR), "-f", "s16le", "-",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def build_synth_bed():
    t = np.arange(N, dtype=np.float64) / SR
    bpm = 118.0
    beat = 60.0 / bpm
    bar = 4.0 * beat

    # Clean dark-tech A-minor harmonic progression: Am7 -> Fmaj7 -> Cmaj7 -> G6
    chords = [
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
    ]
    bass_notes = [110.00, 87.31, 130.81, 98.00]
    arp_seq = [0, 2, 1, 3, 2, 1, 3, 2]

    L = np.zeros(N, dtype=np.float64)
    R = np.zeros(N, dtype=np.float64)

    n_bars = int(np.ceil(DUR / bar))
    for bi in range(n_bars):
        ci = bi % 4
        t0 = bi * bar
        s0 = int(t0 * SR)
        s1 = min(N, int((t0 + bar) * SR))
        if s0 >= N:
            break
        lt = t[s0:s1] - t0
        env_bar = np.minimum(1.0, lt / 0.14) * np.minimum(1.0, (bar - lt) / 0.18)

        # Warm stereo detuned pad
        pad_l = np.zeros_like(lt)
        pad_r = np.zeros_like(lt)
        for fi, freq in enumerate(chords[ci]):
            det = 1.0 + (0.0022 if fi % 2 == 0 else -0.0022)
            pad_l += np.sin(2.0 * np.pi * freq * lt) * 0.19
            pad_r += np.sin(2.0 * np.pi * freq * det * lt) * 0.19
        L[s0:s1] += pad_l * env_bar * 0.14
        R[s0:s1] += pad_r * env_bar * 0.14

        # Tight sub-bass pulse (2 pulses per bar)
        bf = bass_notes[ci]
        for half in range(2):
            ht = lt - half * 2.0 * beat
            m = (ht >= 0.0) & (ht < 2.0 * beat)
            benv = np.where(m, np.exp(-ht * 2.4) * np.minimum(1.0, ht / 0.015), 0.0)
            bsig = (np.sin(2.0 * np.pi * bf * lt) + 0.28 * np.sin(4.0 * np.pi * bf * lt)) * benv * 0.19
            L[s0:s1] += bsig
            R[s0:s1] += bsig

        # Crisp 1/8-note stereo arpeggio plucks
        step = beat * 0.5
        for si in range(8):
            at = lt - si * step
            m = (at >= 0.0) & (at < step * 1.4)
            af = chords[ci][arp_seq[si]] * 2.0
            aenv = np.where(m, np.exp(-at * 11.5) * np.minimum(1.0, at / 0.006), 0.0)
            asig = (np.sin(2.0 * np.pi * af * lt) + 0.22 * np.sin(4.0 * np.pi * af * lt)) * aenv * 0.09
            pan = 0.35 if si % 2 == 0 else 0.65
            L[s0:s1] += asig * (1.0 - pan)
            R[s0:s1] += asig * pan

        # Soft electronic kick & hi-hat groove
        for q in range(4):
            kt = lt - q * beat
            km = (kt >= 0.0) & (kt < 0.14)
            kfreq = 54.0 + 75.0 * np.exp(-kt * 42.0)
            ksig = np.where(km, np.sin(2.0 * np.pi * kfreq * kt) * np.exp(-kt * 24.0), 0.0) * 0.14
            L[s0:s1] += ksig
            R[s0:s1] += ksig

    # Gentle intro & outro fade
    fade_in = np.minimum(1.0, t / 1.4)
    fade_out = np.minimum(1.0, np.maximum(0.0, (DUR - t) / 2.2))
    return L * fade_in * fade_out, R * fade_in * fade_out


def add_sfx(L, R):
    rng = np.random.default_rng(2026)

    def whoosh(t_at, dur=0.34, amp=0.14, hi=True):
        s0 = max(0, int(t_at * SR))
        s1 = min(N, int((t_at + dur) * SR))
        lt = np.arange(s1 - s0) / SR
        env = np.maximum(0.0, np.sin(np.pi * lt / dur)) ** 1.5
        f = np.linspace(260.0, 1400.0, s1 - s0) if hi else np.linspace(1100.0, 220.0, s1 - s0)
        ph = 2.0 * np.pi * np.cumsum(f) / SR
        sig = (np.sin(ph) * 0.65 + rng.normal(0.0, 0.18, s1 - s0) * 0.35) * env * amp
        L[s0:s1] += sig * 0.92
        R[s0:s1] += sig * 1.08

    def click(t_at, freq=1480.0, amp=0.15):
        s0 = max(0, int(t_at * SR))
        s1 = min(N, s0 + int(0.045 * SR))
        lt = np.arange(s1 - s0) / SR
        sig = np.sin(2.0 * np.pi * freq * lt) * np.exp(-lt * 85.0) * amp
        L[s0:s1] += sig
        R[s0:s1] += sig

    def chime(t_at, freqs=(523.25, 659.25, 783.99), amp=0.12):
        for fi, fr in enumerate(freqs):
            s0 = max(0, int((t_at + fi * 0.075) * SR))
            s1 = min(N, s0 + int(0.45 * SR))
            lt = np.arange(s1 - s0) / SR
            sig = np.sin(2.0 * np.pi * fr * lt) * np.exp(-lt * 7.2) * amp
            L[s0:s1] += sig
            R[s0:s1] += sig

    def hv_spark(t_at, dur=0.55, amp=0.11):
        s0 = max(0, int(t_at * SR))
        s1 = min(N, int((t_at + dur) * SR))
        lt = np.arange(s1 - s0) / SR
        env = np.sin(np.pi * lt / dur)
        buzz = (np.sin(2.0 * np.pi * 120.0 * lt) * 0.4 + np.sin(2.0 * np.pi * 360.0 * lt) * 0.35 +
                rng.normal(0.0, 0.25, s1 - s0) * np.sin(2.0 * np.pi * 2400.0 * lt))
        sig = buzz * env * amp
        L[s0:s1] += sig * 1.05
        R[s0:s1] += sig * 0.95

    # Synced exactly to visual cuts & animations
    hv_spark(1.1, 0.65, 0.09)     # Scene 1 HV arc hook
    whoosh(8.46, 0.32, 0.14, True)   # Laser wipe -> 4K UI
    click(17.5, 1380.0, 0.14)        # Preset click
    click(25.0, 1520.0, 0.14)        # Parameter lock
    click(49.8, 1620.0, 0.13)        # Live sweep start
    whoosh(63.48, 0.36, 0.15, True)  # Viewport expand -> 3D HV Lab
    hv_spark(65.5, 0.70, 0.11)       # Act 1 Bare PCB tracking warning
    whoosh(72.46, 0.34, 0.16, True)  # Act 2 CNC Milled Slot cut!
    chime(74.8, (587.33, 739.99, 880.0), 0.11)  # Slot PASS!
    whoosh(82.46, 0.34, 0.15, True)  # Act 3 Barrier Rib rise!
    whoosh(91.96, 0.32, 0.14, False) # Reverse wipe -> Verification
    chime(93.2, (523.25, 659.25, 783.99, 1046.5), 0.11)  # CERTIFIED PASS!
    whoosh(104.95, 0.36, 0.14, True) # End Card split shutter


def main():
    vo = np.zeros(N, dtype=np.float64)
    for fn, t_start, tempo in VO_PLACEMENTS:
        p = os.path.join(WORKDIR, fn)
        clip = load_vo_sped(p, tempo)
        s0 = int(t_start * SR)
        s1 = min(N, s0 + len(clip))
        vo[s0:s1] += clip[: s1 - s0]
        print(f"  [VO] {fn}: {t_start:6.2f}s .. {t_start + (s1 - s0) / SR:6.2f}s ({(s1 - s0) / SR:.2f}s @ {tempo:.2f}x)")

    # Normalize VO cleanly
    vo_rms = np.sqrt(np.mean(vo ** 2) + 1e-12)
    vo *= (0.145 / max(vo_rms, 1e-6)) * 0.90
    vo = np.clip(vo, -0.82, 0.82)

    # Smooth RMS sidechain envelope for ducking music bed under narration
    win = int(0.18 * SR)
    vo_sq = np.convolve(vo ** 2, np.ones(win) / win, mode="same")
    vo_env = np.sqrt(np.maximum(0.0, vo_sq))
    duck = 1.0 - 0.68 * np.clip(vo_env / 0.045, 0.0, 1.0)

    bed_l, bed_r = build_synth_bed()
    mix_l = vo + bed_l * duck * 0.54
    mix_r = vo + bed_r * duck * 0.54
    add_sfx(mix_l, mix_r)

    # Broadcast soft-clip limiter
    mix_l = np.tanh(mix_l * 1.05) * 0.62
    mix_r = np.tanh(mix_r * 1.05) * 0.62

    peak_db = 20.0 * np.log10(max(np.max(np.abs(mix_l)), np.max(np.abs(mix_r)), 1e-9))
    rms_db = 20.0 * np.log10(np.sqrt(0.5 * (np.mean(mix_l ** 2) + np.mean(mix_r ** 2)) + 1e-12))

    stereo = np.stack([mix_l, mix_r], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    print(f"[mix_audio] Wrote {OUT_WAV} ({DUR:.2f}s stereo 44.1kHz, Peak={peak_db:.1f} dBFS, RMS={rms_db:.1f} dBFS)")


if __name__ == "__main__":
    main()
