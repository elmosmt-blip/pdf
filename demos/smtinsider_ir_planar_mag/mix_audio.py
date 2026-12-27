#!/usr/bin/env python3
"""
Master broadcast audio mixer for SMTInsider — IR Drop & Planar Magnetics (ext-ir-planar-mag).
Duration: 149.00 s @ 44.1 kHz stereo.
Combines 5 English voiceover clips (natural pitch via ffmpeg atempo),
warm deep-tech ambient synth bed with smooth VO ducking, and subtle UI/transition SFX.
"""
import os
import subprocess
import wave
import numpy as np

SR = 44100
TOTAL_SEC = 149.00
N_SAMPLES = int(round(TOTAL_SEC * SR))
FFMPEG = "/tmp/c2v-bin/ffmpeg"
TMP = "/tmp/irpm_vid"


def load_vo_stretched(path, tempo):
    out_wav = path.replace(".wav", f"_t{int(round(tempo*100))}.wav")
    subprocess.run([
        FFMPEG, "-y", "-i", path,
        "-filter:a", f"atempo={tempo:.4f},highpass=f=75,acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120",
        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", out_wav
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with wave.open(out_wav, "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    # Trim tiny trailing silence & normalize peak to -3.5 dBFS
    peak = float(np.max(np.abs(arr))) + 1e-9
    arr = arr * (0.67 / peak)
    return arr


def synth_ambient_bed(n):
    t = np.arange(n, dtype=np.float32) / SR
    # Warm power-electronics deep chord progression (D2 -> Bb1 -> C2 -> A1, 8-bar cycle)
    chords = [
        (73.42, 110.00, 146.83, 220.00, 293.66),  # Dsus2/Dm
        (58.27, 116.54, 146.83, 220.00, 261.63),  # Bbmaj7
        (65.41, 130.81, 164.81, 196.00, 261.63),  # C6
        (55.00, 110.00, 164.81, 220.00, 277.18),  # Aadd9
    ]
    bar_sec = 9.3125
    bed_l = np.zeros(n, dtype=np.float32)
    bed_r = np.zeros(n, dtype=np.float32)
    for idx in range(int(TOTAL_SEC / bar_sec) + 2):
        t0 = idx * bar_sec
        t1 = min(TOTAL_SEC, (idx + 1) * bar_sec)
        i0, i1 = int(t0 * SR), int(t1 * SR)
        if i0 >= n or i1 <= i0:
            continue
        lt = (t[i0:i1] - t0) / max(1e-5, (t1 - t0))
        env = np.sin(np.pi * np.clip(lt, 0.0, 1.0))
        env = np.power(np.maximum(0.0, env), 0.55)
        freqs = chords[idx % len(chords)]
        seg_l = np.zeros(i1 - i0, dtype=np.float32)
        seg_r = np.zeros(i1 - i0, dtype=np.float32)
        for k, f in enumerate(freqs):
            w = 0.24 / (1.0 + 0.45 * k)
            det = 1.0 + (0.0018 if k % 2 == 0 else -0.0018)
            ph = 2.0 * np.pi * f * t[i0:i1]
            seg_l += w * np.sin(ph)
            seg_r += w * np.sin(ph * det + 0.35 * k)
        bed_l[i0:i1] += seg_l * env
        bed_r[i0:i1] += seg_r * env

    # Subtle rhythmic 120 BPM warm pulse (8th notes)
    pulse = 0.5 + 0.5 * np.sin(2.0 * np.pi * 2.0 * t - np.pi * 0.5)
    pulse = np.power(np.maximum(0.0, pulse), 3.0)
    sub = 0.14 * np.sin(2.0 * np.pi * 55.0 * t) * (0.65 + 0.35 * pulse)
    bed_l = (bed_l + sub) * 0.16
    bed_r = (bed_r + sub) * 0.16

    # Gentle intro & outro fade
    fade_in = np.clip(t / 1.5, 0.0, 1.0)
    fade_out = np.clip((TOTAL_SEC - t) / 2.6, 0.0, 1.0)
    bed_l *= fade_in * fade_out
    bed_r *= fade_in * fade_out
    return bed_l, bed_r


def add_whoosh(buf_l, buf_r, t_sec, dur=0.55, amp=0.14, pitch_lo=160.0, pitch_hi=520.0):
    i0 = int(t_sec * SR)
    m = int(dur * SR)
    if i0 < 0 or i0 + m > len(buf_l):
        return
    lt = np.linspace(0.0, 1.0, m, dtype=np.float32)
    env = np.power(np.maximum(0.0, np.sin(np.pi * lt)), 1.6)
    freq = pitch_lo + (pitch_hi - pitch_lo) * lt
    ph = 2.0 * np.pi * np.cumsum(freq) / SR
    sig = amp * env * (0.65 * np.sin(ph) + 0.35 * np.sin(2.0 * ph))
    buf_l[i0:i0 + m] += sig * 0.95
    buf_r[i0:i0 + m] += sig * 1.05


def add_chime(buf_l, buf_r, t_sec, f1=587.33, f2=880.0, amp=0.11):
    i0 = int(t_sec * SR)
    m = int(0.85 * SR)
    if i0 < 0 or i0 + m > len(buf_l):
        return
    lt = np.arange(m, dtype=np.float32) / SR
    env = np.exp(-lt * 4.5) * np.clip(lt / 0.015, 0.0, 1.0)
    sig = amp * env * (0.6 * np.sin(2 * np.pi * f1 * lt) + 0.4 * np.sin(2 * np.pi * f2 * lt))
    buf_l[i0:i0 + m] += sig
    buf_r[i0:i0 + m] += sig


def add_power_hum(buf_l, buf_r, t0, t1, amp=0.055, freq=120.0):
    i0, i1 = int(t0 * SR), int(t1 * SR)
    if i1 <= i0 or i1 > len(buf_l):
        return
    m = i1 - i0
    lt = np.linspace(0.0, 1.0, m, dtype=np.float32)
    env = np.clip(lt / 0.12, 0.0, 1.0) * np.clip((1.0 - lt) / 0.15, 0.0, 1.0)
    tt = np.arange(m, dtype=np.float32) / SR
    sig = amp * env * (0.65 * np.sin(2 * np.pi * freq * tt) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * tt))
    buf_l[i0:i1] += sig
    buf_r[i0:i1] += sig


def main():
    os.makedirs(TMP, exist_ok=True)
    vo_specs = [
        ("vo_01.wav", 0.45, 1.25),   # S1: 0.45 .. ~11.30 (ends before S2 13.00)
        ("vo_02.wav", 13.35, 1.26),  # S2: 13.35 .. ~49.02 (ends before S3 49.80)
        ("vo_03.wav", 50.15, 1.26),  # S3: 50.15 .. ~89.75 (ends before S4 90.60)
        ("vo_04.wav", 90.95, 1.28),  # S4: 90.95 .. ~134.08 (ends before S5 134.60)
        ("vo_05.wav", 135.00, 1.24), # S5: 135.00 .. ~147.09 (ends cleanly before 149.00)
    ]

    vo_track = np.zeros(N_SAMPLES, dtype=np.float32)
    vo_mask = np.zeros(N_SAMPLES, dtype=np.float32)

    for fname, start_s, tempo in vo_specs:
        arr = load_vo_stretched(os.path.join(TMP, fname), tempo)
        i0 = int(round(start_s * SR))
        i1 = min(N_SAMPLES, i0 + len(arr))
        ln = i1 - i0
        vo_track[i0:i1] += arr[:ln]
        vo_mask[i0:i1] = 1.0
        print(f"  Placed {fname} @ {start_s:6.2f}s -> {start_s + ln/SR:6.2f}s (dur {ln/SR:5.2f}s, tempo {tempo}x)")

    # Smooth ducking envelope (120 ms boxcar)
    k_win = int(0.18 * SR)
    kernel = np.ones(k_win, dtype=np.float32) / k_win
    smooth_mask = np.convolve(vo_mask, kernel, mode="same")
    duck = 1.0 - 0.52 * np.clip(smooth_mask, 0.0, 1.0)

    bed_l, bed_r = synth_ambient_bed(N_SAMPLES)
    mix_l = bed_l * duck + vo_track
    mix_r = bed_r * duck + vo_track

    # Scene & UI transitions
    for ts in [7.20, 13.00, 49.80, 90.60, 134.60, 144.20]:
        add_whoosh(mix_l, mix_r, ts, dur=0.50, amp=0.12)
    # Positive pass chimes (Fixed PDN, Full Interleave, Act 1 Upgrade, Act 2 Interleave, Pre-Check OK)
    for ts in [41.50, 77.50, 98.50, 113.00, 135.20, 144.40]:
        add_chime(mix_l, mix_r, ts, amp=0.095)
    # Subtle electromagnetic hum during E-core Acts 2 & 3
    add_power_hum(mix_l, mix_r, 105.3, 134.2, amp=0.045, freq=146.83)

    # Soft peak limiter to -3.2 dBFS (0.69)
    peak = max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r)))) + 1e-9
    gain = min(1.0, 0.692 / peak)
    mix_l = np.tanh(mix_l * gain * 1.05) * (0.692 / np.tanh(1.05))
    mix_r = np.tanh(mix_r * gain * 1.05) * (0.692 / np.tanh(1.05))

    inter = np.empty(N_SAMPLES * 2, dtype=np.int16)
    inter[0::2] = np.clip(mix_l * 32767.0, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(mix_r * 32767.0, -32768, 32767).astype(np.int16)

    out_path = os.path.join(TMP, "master_audio.wav")
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(inter.tobytes())

    pk_db = 20.0 * np.log10(max(float(np.max(np.abs(mix_l))), float(np.max(np.abs(mix_r)))) + 1e-9)
    rms_db = 20.0 * np.log10(np.sqrt(0.5 * (float(np.mean(mix_l**2)) + float(np.mean(mix_r**2)))) + 1e-9)
    print(f"[mix_audio] Done -> {out_path} ({TOTAL_SEC:.2f}s, Peak {pk_db:.1f} dBFS, RMS {rms_db:.1f} dBFS)")


if __name__ == "__main__":
    main()
