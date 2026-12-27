#!/usr/bin/env python3
"""
SMTInsider SerDes Channel & Touchstone (.s2p/.s4p) Master Audio Pipeline (136.00s Stereo 44.1 kHz)
- 1.25x tempo-matched voice-00 narration + EQ + soft compression
- High-tech F-minor / C-minor pulsing analog-digital SerDes synth bed with sidechain ducking
- Crisp CAD UI clicks, S-parameter sweep pings, CNC backdrill hum/chime, and pass resolves
"""
import math
import os
import subprocess
import wave
import numpy as np

FFMPEG = "/tmp/c2v-bin/ffmpeg"
SR = 44100
DUR = 136.00
N = int(round(DUR * SR))

VO_CLIPS = [
    ("/tmp/serdes_vid/vo_01.wav", 0.35),
    ("/tmp/serdes_vid/vo_02.wav", 14.55),
    ("/tmp/serdes_vid/vo_03.wav", 49.55),
    ("/tmp/serdes_vid/vo_04.wav", 83.55),
    ("/tmp/serdes_vid/vo_05.wav", 122.55),
]

OUT_WAV = "/tmp/serdes_vid/master_audio.wav"


def load_vo_sped(path, tempo=1.25):
    tmp = path.replace(".wav", "_125.wav")
    subprocess.run(
        [
            FFMPEG, "-v", "error", "-y", "-i", path,
            "-af", f"atempo={tempo},highpass=f=85,equalizer=f=3200:t=q:w=1.2:g=2.5,acompressor=threshold=-16dB:ratio=2.8:attack=6:release=80,alimiter=limit=0.92",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp,
        ],
        check=True,
    )
    with wave.open(tmp, "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def add_sfx_ping(L, R, t0, freq=880.0, dur=0.22, amp=0.14, pan=0.0):
    i0 = int(t0 * SR)
    n = min(int(dur * SR), N - i0)
    if i0 < 0 or n <= 0:
        return
    tt = np.arange(n, dtype=np.float32) / SR
    env = np.exp(-tt * 14.0) * np.minimum(1.0, tt / 0.008)
    sig = (np.sin(2 * np.pi * freq * tt) * 0.72 + np.sin(2 * np.pi * freq * 2.0 * tt) * 0.28) * env * amp
    L[i0:i0 + n] += sig * (0.5 - 0.35 * pan)
    R[i0:i0 + n] += sig * (0.5 + 0.35 * pan)


def add_whoosh(L, R, t0, dur=0.45, amp=0.12, f0=220.0, f1=1650.0):
    i0 = int(t0 * SR)
    n = min(int(dur * SR), N - i0)
    if i0 < 0 or n <= 0:
        return
    rng = np.random.default_rng(int(t0 * 1000) + 42)
    lt = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * lt)) ** 1.6
    freq = f0 * ((f1 / f0) ** lt)
    ph = np.cumsum(2.0 * np.pi * freq / SR)
    noise = rng.normal(0.0, 0.35, n).astype(np.float32)
    # 3-tap simple smoothing on noise
    noise = np.convolve(noise, np.array([0.25, 0.5, 0.25], dtype=np.float32), mode="same")
    sig = (np.sin(ph) * 0.55 + noise * 0.45) * env * amp
    L[i0:i0 + n] += sig * 0.52
    R[i0:i0 + n] += sig * 0.48


def add_drill_whir(L, R, t0, dur=1.8, amp=0.07):
    i0 = int(t0 * SR)
    n = min(int(dur * SR), N - i0)
    if i0 < 0 or n <= 0:
        return
    lt = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * lt)) ** 0.85
    freq = 640.0 + 480.0 * np.sin(np.pi * lt)
    ph = np.cumsum(2.0 * np.pi * freq / SR)
    sig = (0.55 * np.sin(ph) + 0.30 * np.sin(2.0 * ph) + 0.15 * np.sin(3.0 * ph)) * env * amp
    L[i0:i0 + n] += sig * 0.5
    R[i0:i0 + n] += sig * 0.5


def build_music_bed():
    t = np.arange(N, dtype=np.float32) / SR
    # Atmospheric C-minor / F-minor high-speed telemetry synth progression (8s chords)
    chords = [
        (130.81, 196.00, 233.08, 311.13),  # Cm7
        (116.54, 174.61, 233.08, 293.66),  # Bb6
        (103.83, 155.56, 207.65, 261.63),  # Abmaj7
        (98.00,  146.83, 196.00, 233.08),  # Gm7
    ]
    bedL = np.zeros(N, dtype=np.float32)
    bedR = np.zeros(N, dtype=np.float32)
    chord_dur = 8.0
    for c_idx in range(int(math.ceil(DUR / chord_dur))):
        t0 = c_idx * chord_dur
        i0 = int(t0 * SR)
        i1 = min(N, int((t0 + chord_dur) * SR))
        n = i1 - i0
        if n <= 0:
            break
        lt = np.arange(n, dtype=np.float32) / SR
        env = np.minimum(1.0, lt / 0.35) * np.minimum(1.0, (chord_dur - lt) / 0.35)
        freqs = chords[c_idx % len(chords)]
        padL = np.zeros(n, dtype=np.float32)
        padR = np.zeros(n, dtype=np.float32)
        for k, f0 in enumerate(freqs):
            det = 0.0022 * (k + 1)
            sL = np.sin(2 * np.pi * f0 * (1.0 - det) * (lt + t0))
            sR = np.sin(2 * np.pi * f0 * (1.0 + det) * (lt + t0))
            w = 0.32 if k == 0 else 0.18
            padL += sL * w
            padR += sR * w
        # Subtle 120 BPM telemetry eighth-note pulse
        pulse = (0.78 + 0.22 * np.maximum(0.0, np.sin(2 * np.pi * 2.0 * (lt + t0))))
        bedL[i0:i1] += padL * env * pulse * 0.135
        bedR[i0:i1] += padR * env * pulse * 0.135

    # Gentle intro/outro fades
    fade_in = np.minimum(1.0, t / 1.2)
    fade_out = np.minimum(1.0, np.maximum(0.0, (DUR - t) / 2.2))
    bedL *= fade_in * fade_out
    bedR *= fade_in * fade_out
    return bedL, bedR


def main():
    os.makedirs(os.path.dirname(OUT_WAV), exist_ok=True)
    vo = np.zeros(N, dtype=np.float32)
    for path, t0 in VO_CLIPS:
        clip = load_vo_sped(path, tempo=1.25)
        i0 = int(t0 * SR)
        n = min(len(clip), N - i0)
        vo[i0:i0 + n] += clip[:n] * 1.45
        print(f"  [vo] {os.path.basename(path)}: {t0:.2f}s -> {t0 + n / SR:.2f}s ({n / SR:.2f}s)")

    # Sidechain envelope follower for clean broadcast ducking
    vo_abs = np.abs(vo)
    win = int(0.18 * SR)
    kernel = np.ones(win, dtype=np.float32) / win
    env_vo = np.convolve(vo_abs, kernel, mode="same")
    duck = np.clip(1.0 - env_vo * 4.5, 0.32, 1.0)

    bedL, bedR = build_music_bed()
    L = bedL * duck + vo
    R = bedR * duck + vo

    # Precision UI / 3D Transition SFX
    add_whoosh(L, R, 7.65, dur=0.45, amp=0.11, f0=220, f1=1400)
    add_sfx_ping(L, R, 11.20, freq=1046.5, dur=0.22, amp=0.11, pan=-0.3)
    add_sfx_ping(L, R, 11.95, freq=1318.5, dur=0.25, amp=0.12, pan=0.3)
    add_sfx_ping(L, R, 24.40, freq=987.8, dur=0.24, amp=0.11)
    add_sfx_ping(L, R, 49.40, freq=523.3, dur=0.30, amp=0.11)
    add_whoosh(L, R, 59.30, dur=0.50, amp=0.09, f0=300, f1=1900)
    add_sfx_ping(L, R, 68.50, freq=440.0, dur=0.32, amp=0.12)   # 19.4 GHz stub notch warn
    add_whoosh(L, R, 83.10, dur=0.50, amp=0.13, f0=180, f1=1600) # Expand into 3D SerDes Lab
    add_drill_whir(L, R, 95.80, dur=2.20, amp=0.085)            # CNC backdrill mill
    add_sfx_ping(L, R, 98.40, freq=1046.5, dur=0.35, amp=0.13)  # Backdrill PASS lock-in!
    add_sfx_ping(L, R, 98.58, freq=1567.98, dur=0.40, amp=0.11)
    add_whoosh(L, R, 107.10, dur=0.45, amp=0.11, f0=240, f1=1500) # 100G PAM4 shoot-out
    add_whoosh(L, R, 122.15, dur=0.42, amp=0.10, f0=1400, f1=260) # Collapse to PRE-CHECK OK
    add_sfx_ping(L, R, 123.00, freq=1046.5, dur=0.32, amp=0.11)
    add_sfx_ping(L, R, 131.30, freq=1318.5, dur=0.45, amp=0.11)

    # Master soft-clip / peak normalization
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-6)
    target = 0.69  # ~ -3.2 dBFS
    if peak > target:
        scale = target / peak
        L *= scale
        R *= scale

    rms = math.sqrt(float(np.mean(0.5 * (L * L + R * R))) + 1e-12)
    pk_db = 20 * math.log10(max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-9))
    rms_db = 20 * math.log10(rms)

    inter = np.empty(N * 2, dtype=np.int16)
    inter[0::2] = np.clip(L * 32767.0, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(R * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(OUT_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(inter.tobytes())
    print(f"[mix_audio] Wrote {OUT_WAV} ({DUR:.2f}s stereo 44.1kHz, Peak={pk_db:.1f} dBFS, RMS={rms_db:.1f} dBFS)")


if __name__ == "__main__":
    main()
