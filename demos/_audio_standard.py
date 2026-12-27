#!/usr/bin/env python3
"""
SMTInsider Canonical Broadcast Audio Standard (locked to Explainer #10 — 2D EM Field Solver).
- Speaker: voice-00 (natural, calm pacing — target atempo 1.00x..1.16x, never rushed!)
- Vocal Chain: highpass=85 Hz, lowpass=10.5 kHz (warm, zero harsh 3.2 kHz peak),
  gentle 2.4:1 broadcast compression (threshold -18 dB, attack 6 ms, release 85 ms, makeup 1.5 dB).
- Music Bed: Warm Dm9 -> Bbmaj7 -> Fmaj9 -> Csus4 stereo detuned pads, clean sub pulse,
  soft 8th-note EM arpeggio, smooth 280 ms RMS sidechain ducking (-62%), subtle lowpassed whooshes.
- Mastering: Soft tanh peak limiter -> ~ -5.0 dBFS Peak, ~ -22.5 dBFS RMS stereo 44.1 kHz PCM.
"""
import math
import os
import subprocess
import wave
import numpy as np

SR = 44100
FFMPEG = "/tmp/c2v-bin/ffmpeg"


def probe_wav_dur(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def load_vo_stretched(path, tempo):
    tmp = path.replace(".wav", "_std44k.wav")
    af = (
        f"atempo={tempo:.4f},"
        "highpass=f=85,lowpass=f=10500,"
        "acompressor=threshold=-18dB:ratio=2.4:attack=6:release=85:makeup=1.5"
    )
    subprocess.run(
        [FFMPEG, "-y", "-i", path, "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", tmp],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    with wave.open(tmp, "rb") as w:
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    nf = min(600, max(1, len(raw) // 6))
    raw[:nf] *= np.linspace(0.0, 1.0, nf, dtype=np.float32)
    raw[-nf:] *= np.linspace(1.0, 0.0, nf, dtype=np.float32)
    return raw


def synth_music_bed(total_s):
    """Exact #10 warm scientific electronic bed: Dm9 -> Bbmaj7 -> Fmaj9 -> Csus4."""
    n_samp = int(round(total_s * SR))
    t = np.arange(n_samp, dtype=np.float64) / SR
    L = np.zeros(n_samp, dtype=np.float64)
    R = np.zeros(n_samp, dtype=np.float64)

    chords = [
        [146.83, 220.00, 261.63, 329.63, 440.00],  # Dm9
        [116.54, 174.61, 220.00, 293.66, 349.23],  # Bbmaj7
        [174.61, 261.63, 329.63, 392.00, 523.25],  # Fmaj9
        [130.81, 196.00, 261.63, 349.23, 392.00],  # Csus4
    ]
    bar_s = 4.0
    n_bars = int(math.ceil(total_s / bar_s))
    for b in range(n_bars):
        t0 = b * bar_s
        i0 = int(t0 * SR)
        i1 = min(n_samp, int((t0 + bar_s) * SR))
        if i0 >= n_samp:
            break
        lt = np.arange(i1 - i0, dtype=np.float64) / SR
        env = np.minimum(1.0, lt / 0.45) * np.minimum(1.0, (bar_s - lt) / 0.55)
        env = np.clip(env, 0.0, 1.0)
        notes = chords[b % len(chords)]

        pL = np.zeros_like(lt)
        pR = np.zeros_like(lt)
        for k, f0 in enumerate(notes):
            amp = 0.060 if k == 0 else (0.042 / math.sqrt(k + 1))
            det = 0.0022 * (1 if k % 2 == 0 else -1)
            phL = 2.0 * math.pi * f0 * (1.0 + det) * lt
            phR = 2.0 * math.pi * f0 * (1.0 - det) * lt + 0.7 * k
            pL += amp * (0.78 * np.sin(phL) + 0.22 * np.sin(2.0 * phL))
            pR += amp * (0.78 * np.sin(phR) + 0.22 * np.sin(2.0 * phR))

        sub = 0.058 * np.sin(2.0 * math.pi * (notes[0] * 0.5) * lt) * (
            0.70 + 0.30 * np.cos(2.0 * math.pi * 0.5 * lt)
        )
        L[i0:i1] += (pL + sub) * env
        R[i0:i1] += (pR + sub) * env

        for step in range(8):
            st0 = i0 + int(step * 0.5 * SR)
            st1 = min(n_samp, st0 + int(0.46 * SR))
            if st0 >= n_samp:
                break
            at = np.arange(st1 - st0, dtype=np.float64) / SR
            nf = notes[(step * 2 + (b % 2)) % len(notes)] * (2.0 if step % 3 == 0 else 1.0)
            aenv = np.exp(-at * 8.5) * (1.0 - np.exp(-at * 180.0))
            tone = 0.017 * (0.85 * np.sin(2.0 * math.pi * nf * at) + 0.15 * np.sin(4.0 * math.pi * nf * at)) * aenv
            pan = 0.35 + 0.30 * ((step % 4) / 3.0)
            L[st0:st1] += tone * (1.0 - pan * 0.5)
            R[st0:st1] += tone * (0.5 + pan * 0.5)

    fade = np.minimum(1.0, t / 1.2) * np.minimum(1.0, np.maximum(0.0, (total_s - t) / 2.6))
    return L * fade, R * fade


def add_whoosh(L, R, t_hit, dur=0.52, amp=0.042):
    n_samp = len(L)
    i0 = max(0, int((t_hit - dur * 0.45) * SR))
    i1 = min(n_samp, int((t_hit + dur * 0.55) * SR))
    n = i1 - i0
    if n <= 32:
        return
    u = np.linspace(0.0, 1.0, n)
    env = np.sin(math.pi * u) ** 2.2
    rng = np.random.default_rng(int(t_hit * 1000))
    noise = np.convolve(rng.standard_normal(n), np.ones(18) / 18.0, mode="same")
    sweep = np.sin(2.0 * math.pi * (180.0 + 340.0 * u * u) * (u * dur))
    sig = amp * env * (0.55 * noise + 0.45 * sweep)
    L[i0:i1] += sig * 0.92
    R[i0:i1] += sig * 1.08


def mix_standard_master(total_s, vo_windows, scene_cuts, out_wav, min_tempo=1.02, max_tempo=1.18):
    """
    vo_windows: list of (wav_path, t_start, t_max_end)
      Automatically chooses the gentlest natural tempo inside [min_tempo, max_tempo] so every
      clip fits cleanly inside its scene window with zero overlap and zero rushed cadence!
    """
    n_samp = int(round(total_s * SR))
    vo_bus = np.zeros(n_samp, dtype=np.float64)
    vo_mask = np.zeros(n_samp, dtype=np.float64)

    placed = []
    for path, t_start, t_max_end in vo_windows:
        raw_dur = probe_wav_dur(path)
        avail = max(1.0, t_max_end - t_start)
        needed = raw_dur / avail
        tempo = max(min_tempo, min(max_tempo, needed if needed > min_tempo else min_tempo))
        if needed > max_tempo:
            # Allow slight bump above max_tempo ONLY if needed to guarantee zero overlap
            tempo = min(1.22, needed * 1.01)
        clip = load_vo_stretched(path, tempo)
        i0 = int(round(t_start * SR))
        i1 = min(n_samp, i0 + len(clip))
        seg = clip[: i1 - i0]
        rms = float(np.sqrt(np.mean(seg * seg)) + 1e-9)
        gain = min(1.85, 0.112 / rms)
        seg = seg * gain
        vo_bus[i0:i1] += seg
        vo_mask[i0:i1] = np.maximum(vo_mask[i0:i1], np.abs(seg))
        end_s = i1 / SR
        placed.append((os.path.basename(path), t_start, end_s))
        print(
            f"  VO {os.path.basename(path)}: raw={raw_dur:5.2f}s  start={t_start:6.2f}s  "
            f"dur={len(seg)/SR:5.2f}s  end={end_s:6.2f}s (max {t_max_end:6.2f}s)  tempo={tempo:.3f}"
        )

    for (n1, _, e1), (n2, s2, _) in zip(placed, placed[1:]):
        if e1 > s2 + 0.02:
            raise RuntimeError(
                f"VO overlap detected: {n1} ends at {e1:.2f}s > {n2} starts at {s2:.2f}s — shorten script!"
            )

    win = int(0.28 * SR)
    half_w = win // 2
    cs = np.empty(n_samp + win + 1, dtype=np.float64)
    cs[0] = 0.0
    padded = np.pad(vo_mask, (half_w, win - half_w), mode="constant")
    np.cumsum(padded, out=cs[1:])
    duck_env = (cs[win + 1:] - cs[1: n_samp + 1]) / float(win)
    duck = 1.0 - 0.62 * np.clip(duck_env * 16.0, 0.0, 1.0)

    mL, mR = synth_music_bed(total_s)
    mL *= duck
    mR *= duck

    for tc in scene_cuts:
        add_whoosh(mL, mR, tc, dur=0.52, amp=0.042)

    outL = mL + vo_bus * 0.98
    outR = mR + vo_bus * 0.98

    peak = max(float(np.max(np.abs(outL))), float(np.max(np.abs(outR))), 1e-6)
    target_peak = 0.56  # -5.0 dBFS broadcast headroom
    scale = target_peak / peak
    outL = np.tanh(outL * scale * 1.05) / 1.05
    outR = np.tanh(outR * scale * 1.05) / 1.05

    rms_db = 20.0 * math.log10(float(np.sqrt(0.5 * (np.mean(outL ** 2) + np.mean(outR ** 2)))) + 1e-12)
    pk_db = 20.0 * math.log10(max(float(np.max(np.abs(outL))), float(np.max(np.abs(outR)))) + 1e-12)
    print(f"[audio_standard] {total_s:.2f}s stereo -> {out_wav} | Peak={pk_db:.1f} dBFS | RMS={rms_db:.1f} dBFS")

    os.makedirs(os.path.dirname(out_wav), exist_ok=True)
    inter = np.empty(n_samp * 2, dtype=np.int16)
    inter[0::2] = np.clip(outL * 32767.0, -32767, 32767).astype(np.int16)
    inter[1::2] = np.clip(outR * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(inter.tobytes())


def remux_video_with_audio(mp4_path, wav_path):
    """Stream-copy H.264 video bit-for-bit (-c:v copy) and mux new 192k AAC broadcast audio."""
    tmp_mp4 = mp4_path.replace(".mp4", ".remux_tmp.mp4")
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-i", mp4_path, "-i", wav_path,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
            "-movflags", "+faststart", "-shortest",
            tmp_mp4,
        ],
        check=True,
    )
    os.replace(tmp_mp4, mp4_path)
    print(f"[remux] Updated {mp4_path} ({os.path.getsize(mp4_path)/1e6:.2f} MB)")
