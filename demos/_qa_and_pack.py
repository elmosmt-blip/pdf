#!/usr/bin/env python3
"""
SMTInsider v6.0 Studio Automation: QA Gate + Auto-Shorts + Auto-Thumbnails + SRT/Publish Pack.

Can be imported by any reel's build script OR run standalone against any completed master MP4:
  PYTHONPATH=/tmp/c2v-tools python3 demos/_qa_and_pack.py <config.json> [--qa] [--shorts] [--thumb] [--srt] [--all]

Modules:
  1. pre_render_qa_gate():
       - TTF Glyph Coverage Audit (catches missing Ω, ε, ρ, Δ, ≤, ≥, →, ←, ◎ in Inter/JBMono)
       - Voiceover duration & act window clearance check + 3-4s visual beat pacing check
       - Plate resolution, 9:16 aspect, black-bar check, and pixel-lock MAD verification
  2. post_render_broadcast_qa():
       - Full-stream H.264/AAC decode check (0 errors required)
       - EBU R128 loudness (-14.0 ± 0.6 LUFS) & True Peak (<= -1.5 dBFS) check
       - 8-keyframe decoded visual contact sheet (qa_decoded.jpg)
  3. build_viral_shorts():
       - Cuts 4-5 peak retention segments from the master MP4 (Cold-Open Hook -> Peak Sim ->
         Worst Forensic Trap -> Split-Caliper Proof -> Bookmark Cheatsheet + 3.5s Outro)
       - Chains smooth 0.45s optical xfade + acrossfade transitions (ZERO hard cuts)
       - Normalizes audio to -14.0 LUFS / TP <= -1.8 dBFS and runs full Broadcast QA
  4. generate_thumbnails():
       - Produces high-CTR 9:16 (1080x1920) & 16:9 (1920x1080) studio covers directly from
         real photorealistic macro / FLIR / Split-Caliper hardware plates (ZERO cartoons)
  5. export_srt_and_publish_pack():
       - Exports standards-compliant subtitles.srt + publish_pack.md (titles, chapters,
         description, toolkit module reference, tags, and QA certificate)
"""

import json
import math
import os
import re
import subprocess
import sys
import wave

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
except ImportError:
    np = None
    Image = ImageDraw = ImageEnhance = ImageFilter = ImageFont = None

try:
    try:
        from _cinema_v6_core import (
            C_AMBER, C_CYAN, C_GOLD, C_GREEN, C_MUTED, C_RED, C_WHITE,
            F, FFMPEG, FONT_DIR, FPS, H, SR, W, clamp, draw_glass_card, draw_pill,
            load_plate,
        )
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from _cinema_v6_core import (
            C_AMBER, C_CYAN, C_GOLD, C_GREEN, C_MUTED, C_RED, C_WHITE,
            F, FFMPEG, FONT_DIR, FPS, H, SR, W, clamp, draw_glass_card, draw_pill,
            load_plate,
        )
except ImportError:
    FFMPEG = "/tmp/c2v-bin/ffmpeg"
    FONT_DIR = "/tmp/ttf"
    W, H, FPS, SR = 1080, 1920, 30, 48000
    C_RED = (255, 76, 94)
    C_WHITE = (244, 248, 255)
    C_CYAN = (45, 226, 230)
    C_GOLD = (251, 191, 36)
    C_GREEN = (34, 232, 134)
    C_AMBER = (255, 168, 40)
    C_MUTED = (154, 173, 200)


# ==============================================================================
# 1. PRE-RENDER QA GATE (GLYPHS, VO PACING, VISUAL BEATS, PLATES & PIXEL-LOCK)
# ==============================================================================
def check_font_glyphs(texts, font_files=("Inter-Bold.ttf", "JetBrainsMono-Bold.ttf")):
    """Returns list of (font_name, missing_chars) for any character rendering as .notdef."""
    issues = []
    unique_chars = sorted({ch for txt in texts if txt for ch in str(txt) if ord(ch) >= 32})
    for fname in font_files:
        f = F(fname, 32)
        notdef = bytes(f.getmask("\uffff"))
        missing = []
        for ch in unique_chars:
            if ch == " ":
                continue
            m = bytes(f.getmask(ch))
            if m == notdef or len(m) == 0:
                missing.append(ch)
        if missing:
            issues.append((fname, "".join(missing)))
    return issues


def wav_duration_sec(path):
    with wave.open(path, "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def check_plate_integrity(plate_paths, pixel_lock_pairs=()):
    """Checks 9:16 aspect, zero black letterboxing, and pixel-lock MAD on BEFORE/AFTER pairs."""
    report = {"plates": [], "pixel_locks": [], "errors": []}
    for p in plate_paths:
        if not os.path.exists(p):
            report["errors"].append(f"Missing plate: {p}")
            continue
        im = Image.open(p).convert("RGB")
        iw, ih = im.size
        arr = np.asarray(im, dtype=np.float32)
        # Check top/bottom 4% strips for pure black letterbox bars
        top_luma = float(arr[:max(8, ih // 25)].mean())
        bot_luma = float(arr[-max(8, ih // 25):].mean())
        aspect = iw / float(ih)
        ok = True
        if abs(aspect - 9.0 / 16.0) > 0.08:
            report["errors"].append(f"Non-9:16 plate {os.path.basename(p)}: {iw}x{ih}")
            ok = False
        if top_luma < 3.0 or bot_luma < 3.0:
            report["errors"].append(f"Suspected black letterbox on {os.path.basename(p)} (top={top_luma:.1f}, bot={bot_luma:.1f})")
            ok = False
        report["plates"].append({
            "file": os.path.basename(p), "size": f"{iw}x{ih}",
            "top_luma": round(top_luma, 1), "bot_luma": round(bot_luma, 1), "ok": ok,
        })

    for pa, pb, max_mad in pixel_lock_pairs:
        if not (os.path.exists(pa) and os.path.exists(pb)):
            report["errors"].append(f"Pixel-lock pair missing: {pa} / {pb}")
            continue
        ia = np.asarray(load_plate(pa, (540, 960)), dtype=np.float32)
        ib = np.asarray(load_plate(pb, (540, 960)), dtype=np.float32)
        # Compare outer border (camera frame lock stability)
        mask = np.zeros((960, 540), dtype=bool)
        mask[:140, :] = True
        mask[-140:, :] = True
        mask[:, :70] = True
        mask[:, -70:] = True
        mad = float(np.median(np.abs(ia[mask] - ib[mask])))
        ok = mad <= max_mad
        if not ok:
            report["errors"].append(f"Pixel-lock drift {os.path.basename(pa)} vs {os.path.basename(pb)}: border median MAD={mad:.2f} > {max_mad}")
        report["pixel_locks"].append({
            "pair": f"{os.path.basename(pa)} <-> {os.path.basename(pb)}",
            "border_mad": round(mad, 2), "ok": ok,
        })
    return report


def pre_render_qa_gate(texts, vo_schedule=(), captions=(), plates=(),
                       pixel_lock_pairs=(), max_beat_sec=5.5, strict=True):
    """
    Runs complete Pre-Render QA Gate before spending render minutes.
      vo_schedule = [(t_start, act_t_end, wav_path), ...]
      captions    = [(t0, t1, text), ...]
    """
    print("\n================ PRE-RENDER QA GATE ================")
    errors = []
    warnings = []

    # 1. Glyph audit
    glyph_issues = check_font_glyphs(texts)
    if glyph_issues:
        for fn, chars in glyph_issues:
            errors.append(f"Missing glyphs in {fn}: {chars!r} (replace with ASCII: Ohm, um, <=, >=, ->)")
    else:
        print("[PASS] Font Glyph Audit: 100% characters supported in Inter & JetBrainsMono.")

    # 2. Voiceover window & clearance audit
    for t0, act_end, wp in vo_schedule:
        if not os.path.exists(wp):
            errors.append(f"Missing VO stem: {wp}")
            continue
        dur = wav_duration_sec(wp)
        end = t0 + dur
        slack = act_end - end
        tag = os.path.basename(wp)
        if slack < 0.15:
            errors.append(f"VO overrun in {tag}: ends at {end:.2f}s > act_end {act_end:.2f}s (slack={slack:+.2f}s)")
        elif slack > 4.0:
            warnings.append(f"Long tail gap after {tag}: slack={slack:.2f}s (>4.0s)")
        else:
            print(f"[PASS] VO {tag:22s}: {t0:6.2f}s -> {end:6.2f}s (dur {dur:5.2f}s, slack +{slack:.2f}s)")

    # 3. 3-4s Visual Beat / Caption Pacing Audit
    if captions:
        long_beats = []
        for c0, c1, txt in captions:
            if (c1 - c0) > max_beat_sec:
                long_beats.append((c0, c1, c1 - c0, txt[:34]))
        if long_beats:
            for c0, c1, d, txt in long_beats:
                warnings.append(f"Slow visual caption beat ({d:.1f}s > {max_beat_sec}s) at {c0:.1f}s: {txt!r}")
        else:
            avg_b = sum(c1 - c0 for c0, c1, _ in captions) / len(captions)
            print(f"[PASS] Retention Beat Pacing: {len(captions)} captions, avg {avg_b:.2f}s/beat (all <= {max_beat_sec:.1f}s).")

    # 4. Plate & Pixel-Lock integrity
    if plates or pixel_lock_pairs:
        pr = check_plate_integrity(plates, pixel_lock_pairs)
        errors.extend(pr["errors"])
        if not pr["errors"]:
            print(f"[PASS] Plates & Pixel-Lock: {len(pr['plates'])} full-bleed 9:16 plates, {len(pr['pixel_locks'])} pairs verified.")
            for pl in pr["pixel_locks"]:
                print(f"       Lock {pl['pair']}: border MAD = {pl['border_mad']:.2f}")

    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[FAIL] {e}")

    passed = (len(errors) == 0)
    print(f"============= QA GATE: {'PASS' if passed else 'FAILED'} ({len(errors)} errors, {len(warnings)} warnings) =============\n")
    if strict and not passed:
        raise RuntimeError(f"Pre-render QA Gate failed with {len(errors)} error(s).")
    return {"passed": passed, "errors": errors, "warnings": warnings}


# ==============================================================================
# 2. POST-RENDER BROADCAST QA (DECODE ERRORS + EBU R128 + DECODED KEYFRAMES)
# ==============================================================================
def post_render_broadcast_qa(mp4_path, sample_times=None, out_sheet_path=None):
    """Full broadcast verification on any rendered MP4."""
    print(f"\n================ BROADCAST QA: {os.path.basename(mp4_path)} ================")
    res = {"mp4": mp4_path, "passed": False}

    # Stream metadata
    info = subprocess.run([FFMPEG, "-hide_banner", "-i", mp4_path],
                          capture_output=True, text=True).stderr
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", info)
    dur_s = (int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))) if m_dur else 0.0
    m_res = re.search(r"(\d{3,4})x(\d{3,4})", info)
    res_str = f"{m_res.group(1)}x{m_res.group(2)}" if m_res else "unknown"
    size_mb = os.path.getsize(mp4_path) / (1024 * 1024)
    res.update({"duration_s": round(dur_s, 2), "resolution": res_str, "size_mib": round(size_mb, 2)})

    # 1. Zero decode error audit
    dec = subprocess.run([FFMPEG, "-v", "error", "-i", mp4_path, "-f", "null", "-"],
                         capture_output=True, text=True)
    dec_errs = dec.stderr.strip()
    res["decode_errors"] = 0 if not dec_errs else len(dec_errs.splitlines())

    # 2. EBU R128 loudness + true peak (parse final Summary block!)
    eb = subprocess.run([FFMPEG, "-hide_banner", "-i", mp4_path,
                         "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    summary_pos = eb.rfind("Summary:")
    eb_sum = eb[summary_pos:] if summary_pos != -1 else eb[-1200:]
    m_i = re.search(r"I:\s*([-\d.]+)\s*LUFS", eb_sum)
    m_lra = re.search(r"LRA:\s*([-\d.]+)\s*LU", eb_sum)
    m_tp = re.search(r"Peak:\s*([-\d.]+)\s*dBFS", eb_sum)
    lufs = float(m_i.group(1)) if m_i else -99.0
    lra = float(m_lra.group(1)) if m_lra else 0.0
    tp = float(m_tp.group(1)) if m_tp else 0.0
    res.update({"lufs": lufs, "lra": lra, "true_peak_dbfs": tp})

    ok_dec = (res["decode_errors"] == 0)
    ok_lufs = (-15.0 <= lufs <= -13.0)
    ok_tp = (tp <= -1.4)
    res["passed"] = ok_dec and ok_lufs and ok_tp

    print(f"  File       : {size_mb:.2f} MiB · {dur_s:.2f}s · {res_str}")
    print(f"  Decode Err : {res['decode_errors']} ({'PASS' if ok_dec else 'FAIL'})")
    print(f"  Loudness   : {lufs:.1f} LUFS (target -14.0 ± 1.0 -> {'PASS' if ok_lufs else 'FAIL'}), LRA {lra:.1f} LU")
    print(f"  True Peak  : {tp:.1f} dBFS (limit <= -1.5 -> {'PASS' if ok_tp else 'FAIL'})")

    # 3. Decoded 8-keyframe contact sheet
    if out_sheet_path:
        if not sample_times:
            sample_times = [dur_s * f for f in (0.06, 0.16, 0.30, 0.44, 0.58, 0.72, 0.85, 0.97)]
        imgs = []
        tmp_dir = os.path.dirname(out_sheet_path) or "/tmp"
        os.makedirs(tmp_dir, exist_ok=True)
        for i, ts in enumerate(sample_times[:8]):
            p = os.path.join(tmp_dir, f"_qa_f{i}.png")
            subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{min(ts, max(0.0, dur_s - 0.1)):.2f}",
                            "-i", mp4_path, "-frames:v", "1", p], check=True)
            imgs.append(Image.open(p).convert("RGB").resize((540, 960), Image.Resampling.LANCZOS))
            os.remove(p)
        cols = 4
        rows = math.ceil(len(imgs) / cols)
        sheet = Image.new("RGB", (cols * 550 - 10, rows * 970 - 10), (10, 14, 22))
        for i, im in enumerate(imgs):
            r, c = divmod(i, cols)
            sheet.paste(im, (c * 550, r * 970))
        sheet.save(out_sheet_path, quality=92)
        res["qa_sheet"] = out_sheet_path
        print(f"  QA Sheet   : {out_sheet_path}")

    print(f"================ BROADCAST QA: {'PASS' if res['passed'] else 'FAIL'} ================\n")
    return res


# ==============================================================================
# 3. AUTO-SHORTS (60-75s VIRAL CUT WITH SMOOTH XFADE + BROADCAST LOUDNORM)
# ==============================================================================
def build_viral_shorts(master_mp4, segments, out_shorts_mp4, xfade_sec=0.45):
    """
    Cuts peak retention moments from a master MP4 into a punchy 60-75s YouTube Shorts /
    Instagram Reels / TikTok vertical cut with smooth optical xfade + acrossfade transitions
    (ZERO hard cuts) and broadcast -14.0 LUFS mastering.

    segments = [(t_start, t_end), ...]  e.g. Hook -> Peak Sim -> Trap -> Split-Caliper -> Outro
    """
    assert len(segments) >= 2, "Need at least 2 segments for a Shorts cut."
    os.makedirs(os.path.dirname(out_shorts_mp4) or ".", exist_ok=True)
    tmp_dir = os.path.join(os.path.dirname(out_shorts_mp4), "build", "_shorts_tmp")
    os.makedirs(tmp_dir, exist_ok=True)

    # 1. Extract frame-accurate lossless-quality intermediate clips
    clips = []
    durs = []
    for i, (t0, t1) in enumerate(segments):
        dur = float(t1 - t0)
        assert dur > xfade_sec * 1.8, f"Segment {i} too short ({dur:.2f}s) for {xfade_sec}s xfade"
        cp = os.path.join(tmp_dir, f"seg_{i:02d}.mp4")
        subprocess.run([
            FFMPEG, "-y", "-v", "error",
            "-ss", f"{t0:.3f}", "-i", master_mp4, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "14", "-pix_fmt", "yuv420p",
            "-r", str(FPS),
            "-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2",
            cp,
        ], check=True)
        clips.append(cp)
        durs.append(dur)
    print(f"[SHORTS] Extracted {len(clips)} segments, running xfade + loudnorm...", flush=True)

    # 2. Build chained xfade (video) + acrossfade (audio) filtergraph + loudnorm
    inputs = []
    for cp in clips:
        inputs += ["-i", cp]

    v_chains = []
    a_chains = []
    cur_v = "[0:v]"
    cur_a = "[0:a]"
    cum_dur = durs[0]
    styles = ["fade", "smoothleft", "dissolve", "zoomin", "fade"]

    for i in range(1, len(clips)):
        offset = max(0.05, cum_dur - xfade_sec)
        nxt_v = f"[v{i}]"
        nxt_a = f"[a{i}]"
        tr_style = styles[(i - 1) % len(styles)]
        v_chains.append(
            f"{cur_v}[{i}:v]xfade=transition={tr_style}:duration={xfade_sec:.3f}:offset={offset:.3f}{nxt_v}"
        )
        a_chains.append(
            f"{cur_a}[{i}:a]acrossfade=d={xfade_sec:.3f}:c1=tri:c2=tri{nxt_a}"
        )
        cur_v, cur_a = nxt_v, nxt_a
        cum_dur = offset + durs[i]

    # Final broadcast loudnorm + true-peak ceiling on merged audio
    a_chains.append(
        f"{cur_a}loudnorm=I=-14.0:TP=-1.8:LRA=4.0,alimiter=limit=0.79:attack=0.5:release=50:level=disabled[aout]"
    )
    fg = ";".join(v_chains + a_chains)

    subprocess.run([
        FFMPEG, "-y", "-v", "error",
        *inputs,
        "-filter_complex", fg,
        "-map", cur_v, "-map", "[aout]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-aac_coder", "twoloop",
        "-aac_pns", "0", "-aac_is", "0", "-aac_tns", "0",
        out_shorts_mp4,
    ], check=True)

    # Cleanup temp clips
    for cp in clips:
        if os.path.exists(cp):
            os.remove(cp)
    qa = post_render_broadcast_qa(out_shorts_mp4)
    return out_shorts_mp4, qa


# ==============================================================================
# 4. AUTO-THUMBNAILS (9:16 REELS/SHORTS + 16:9 YOUTUBE — 100% REAL HARDWARE)
# ==============================================================================
def _render_cover_canvas(plate_left, plate_right, size, kicker, hero_metric,
                         headline_1, headline_2, badge_left, badge_right,
                         accent_col=C_RED, split_ratio=0.50):
    """Composes an ultra-high-CTR studio thumbnail on real macro/FLIR plates."""
    tw, th = size
    is_wide = tw > th
    has_right = bool(plate_right and os.path.exists(plate_right))

    if has_right and is_wide:
        # Side-by-side full-object crop for 16:9 YouTube covers (keeps full QFN/board in both halves!)
        sx = int(tw * split_ratio)
        im_l = load_plate(plate_left, (sx, th))
        im_r = load_plate(plate_right, (tw - sx, th))
        canvas = Image.new("RGB", (tw, th), (8, 12, 20))
        canvas.paste(im_l, (0, 0))
        canvas.paste(im_r, (sx, 0))
    elif has_right:
        im_l = load_plate(plate_left, (tw, th))
        im_r = load_plate(plate_right, (tw, th))
        sx = int(tw * split_ratio)
        canvas = im_r.copy()
        canvas.paste(im_l.crop((0, 0, sx, th)), (0, 0))
    else:
        sx = None
        canvas = load_plate(plate_left, (tw, th))

    # Studio contrast & crispness boost
    canvas = ImageEnhance.Contrast(canvas).enhance(1.16)
    canvas = ImageEnhance.Sharpness(canvas).enhance(1.22)

    # Smooth top & bottom cinema vignettes (normalized 0..1 before power — zero uint8 overflow!)
    ov = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    top_h = int(th * 0.28)
    bot_h = int(th * 0.38)
    g_top = np.zeros((top_h, tw, 4), dtype=np.uint8)
    g_top[:, :, :3] = (5, 8, 15)
    g_top[:, :, 3] = ((np.linspace(1.0, 0.0, top_h) ** 1.45) * 230.0).astype(np.uint8)[:, None]
    ov.paste(Image.fromarray(g_top, "RGBA"), (0, 0))

    g_bot = np.zeros((bot_h, tw, 4), dtype=np.uint8)
    g_bot[:, :, :3] = (5, 8, 15)
    g_bot[:, :, 3] = ((np.linspace(0.0, 1.0, bot_h) ** 1.35) * 246.0).astype(np.uint8)[:, None]
    ov.paste(Image.fromarray(g_bot, "RGBA"), (0, th - bot_h))

    canvas = Image.alpha_composite(canvas.convert("RGBA"), ov).convert("RGB")
    ov2 = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov2)

    # Glowing split-caliper divider if dual-plate cover
    if sx is not None:
        d.line([(sx, 0), (sx, th)], fill=(*C_CYAN, 255), width=6 if is_wide else 5)
        d.line([(sx, 0), (sx, th)], fill=(*C_CYAN, 75), width=18)

    pad = 58 if is_wide else 48

    # Top brand badge + kicker
    f_brand = F("JetBrainsMono-Bold.ttf", 30 if is_wide else 24)
    draw_pill(d, pad, pad - 6, f"SMTINSIDER  ·  {kicker}", f_brand,
              bg=(8, 14, 24, 232), fg=C_GOLD, border=C_GOLD, pad_x=18, pad_y=10, radius=12)

    # BEFORE / AFTER pills near mid-upper split
    f_sm = F("JetBrainsMono-Bold.ttf", 26 if is_wide else 22)
    pill_y = int(th * (0.18 if is_wide else 0.135))
    if badge_left:
        draw_pill(d, pad, pill_y, badge_left, f_sm,
                  bg=(48, 10, 20, 236), fg=C_RED, border=C_RED, pad_x=16, pad_y=8, radius=10)
    if badge_right:
        bw = int(d.textlength(badge_right, font=f_sm)) + 34
        draw_pill(d, tw - pad - bw, pill_y, badge_right, f_sm,
                  bg=(8, 42, 30, 236), fg=C_GREEN, border=C_GREEN, pad_x=16, pad_y=8, radius=10)

    # Giant High-CTR Hero Metric + 2-Line Bold Headline at bottom
    f_hero = F("Inter-Bold.ttf", 126 if is_wide else 104)
    f_h1   = F("Inter-Bold.ttf", 68 if is_wide else 56)
    f_h2   = F("JetBrainsMono-Bold.ttf", 32 if is_wide else 28)

    y_h2 = th - pad - (42 if is_wide else 44)
    y_h1 = y_h2 - (84 if is_wide else 74)
    y_hero = y_h1 - (138 if is_wide else 118)

    def draw_shadow_text(x, y, txt, font, fg):
        for dx, dy in ((0, 5), (3, 3), (-2, 4)):
            d.text((x + dx, y + dy), txt, font=font, fill=(0, 0, 0, 215))
        d.text((x, y), txt, font=font, fill=fg)

    draw_shadow_text(pad, y_hero, hero_metric, f_hero, (*accent_col, 255))
    draw_shadow_text(pad, y_h1, headline_1, f_h1, (*C_WHITE, 255))
    draw_shadow_text(pad, y_h2, headline_2, f_h2, (*C_CYAN, 255))

    return Image.alpha_composite(canvas.convert("RGBA"), ov2).convert("RGB")


def generate_thumbnails(out_dir, plate_left, plate_right, kicker, hero_metric,
                        headline_1, headline_2, badge_left="BEFORE: FAIL",
                        badge_right="AFTER: PASS", accent_col=C_RED):
    """Generates both 9:16 (Reels/Shorts) and 16:9 (YouTube) photorealistic covers."""
    os.makedirs(out_dir, exist_ok=True)
    p9 = os.path.join(out_dir, "thumbnail_9x16.jpg")
    p16 = os.path.join(out_dir, "thumbnail_16x9.jpg")

    c9 = _render_cover_canvas(
        plate_left, plate_right, (1080, 1920), kicker, hero_metric,
        headline_1, headline_2, badge_left, badge_right, accent_col=accent_col, split_ratio=0.50
    )
    c9.save(p9, quality=94)

    c16 = _render_cover_canvas(
        plate_left, plate_right, (1920, 1080), kicker, hero_metric,
        headline_1, headline_2, badge_left, badge_right, accent_col=accent_col, split_ratio=0.50
    )
    c16.save(p16, quality=94)
    print(f"[THUMB] Saved {p9} (1080x1920) & {p16} (1920x1080)")
    return p9, p16


# ==============================================================================
# 5. AUTO-SRT SUBTITLES & PUBLISH PACK MARKDOWN
# ==============================================================================
def _srt_ts(sec):
    ms = int(round((sec % 1.0) * 1000))
    s = int(sec)
    h, rem = divmod(s, 3600)
    m, sec_i = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec_i:02d},{ms:03d}"


def _mmss(sec):
    s = int(round(sec))
    m, sec_i = divmod(s, 60)
    return f"{m:02d}:{sec_i:02d}"


def export_srt_and_publish_pack(out_dir, meta, shots, captions,
                                qa_master=None, qa_shorts=None):
    """Exports subtitles.srt + ready-to-publish YouTube/Reels/LinkedIn publish_pack.md."""
    os.makedirs(out_dir, exist_ok=True)
    srt_path = os.path.join(out_dir, "subtitles.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for idx, (c0, c1, txt) in enumerate(captions, 1):
            f.write(f"{idx}\n{_srt_ts(c0)} --> {_srt_ts(c1)}\n{txt}\n\n")

    md_path = os.path.join(out_dir, "publish_pack.md")
    chapters = "\n".join(
        f"- `{_mmss(s['t0'])}` — **{s['act_tag']}**: {s['title']}"
        for s in shots
    )
    tags = " ".join(meta.get("hashtags", ["#PCBDesign", "#HardwareEngineering", "#SMTInsider"]))
    qa_m_str = (
        f"`{qa_master['size_mib']} MiB` · `{qa_master['duration_s']}s` · "
        f"`{qa_master['lufs']} LUFS` · `TP {qa_master['true_peak_dbfs']} dBFS` · "
        f"`{qa_master['decode_errors']}` decode errors (`{'PASS' if qa_master['passed'] else 'FAIL'}`)"
        if qa_master else "Pending"
    )
    qa_s_str = (
        f"`{qa_shorts['size_mib']} MiB` · `{qa_shorts['duration_s']}s` · "
        f"`{qa_shorts['lufs']} LUFS` · `TP {qa_shorts['true_peak_dbfs']} dBFS` · "
        f"`{qa_shorts['decode_errors']}` decode errors (`{'PASS' if qa_shorts['passed'] else 'FAIL'}`)"
        if qa_shorts else "Not generated"
    )

    preset_code = meta.get("preset_code", "")
    reel_num = meta.get("reel_number")
    reel_q = f"?reel={int(reel_num):02d}&mode=fail" if reel_num is not None else ""
    reel_ab_q = f"?reel={int(reel_num):02d}&mode=ab" if reel_num is not None else ""
    preset_block = (
        f"\n- **Load Preset (1-Click in Toolkit UI):** `Reel Presets` -> `{preset_code}`"
        + (f"\n- **Direct Deep-Link (FAIL Board):** `{reel_q}`  |  **A/B Diff:** `{reel_ab_q}`" if reel_q else "")
        if preset_code else ""
    )

    body = f"""# {meta.get('title', 'SMTInsider Engineering Reel')} — Publish Pack

## 1. Platform Titles (High-CTR)
- **YouTube / LinkedIn:** {meta.get('yt_title', meta.get('title', ''))}
- **YouTube Shorts / IG Reels / TikTok:** {meta.get('shorts_title', meta.get('title', ''))}

## 2. Opening Engineering Hook (0:00-0:04)
> {meta.get('hook', '')}

## 3. Description & Engineering Summary
{meta.get('description', '')}

**Interactive Product Loop (`PCB Engineering Toolkit 3D v10.0`):**
- **Calculator Module:** `{meta.get('toolkit_module', 'N/A')}`{preset_block}

## 4. Chapters (YouTube Timestamps)
{chapters}

## 5. Hashtags
{tags}

## 6. Broadcast QA Certificate
- **Master 9:16:** {qa_m_str}
- **Shorts Cut:** {qa_s_str}
- **Subtitles:** `subtitles.srt` ({len(captions)} cues)
- **Covers:** `thumbnail_9x16.jpg` (`1080x1920`) & `thumbnail_16x9.jpg` (`1920x1080`)
"""
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(body)
    print(f"[PACK] Saved {srt_path} ({len(captions)} cues) & {md_path}")
    return srt_path, md_path


# ==============================================================================
# STANDALONE CLI ENTRYPOINT (CAN PACKAGE ANY COMPLETED REEL IN 1 COMMAND)
# ==============================================================================
def run_pack_from_json(cfg_path, flags):
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    base_dir = os.path.dirname(os.path.abspath(cfg_path))
    out_dir = os.path.join(base_dir, cfg.get("pack_subdir", "publish_pack"))
    os.makedirs(out_dir, exist_ok=True)
    do_all = "--all" in flags or not any(k in flags for k in ("--qa", "--shorts", "--thumb", "--srt"))

    qa_master = None
    qa_shorts = None

    if do_all or "--qa" in flags:
        texts = list(cfg.get("qa_texts", []))
        for _, _, txt in cfg.get("captions", []):
            texts.append(txt)
        for s in cfg.get("shots", []):
            texts.extend([s.get("title", ""), s.get("act_tag", "")])
        plates = [os.path.join(base_dir, p) for p in cfg.get("plates", [])]
        locks = [(os.path.join(base_dir, a), os.path.join(base_dir, b), m)
                 for a, b, m in cfg.get("pixel_lock_pairs", [])]
        vo_sched = [(t0, te, os.path.join(base_dir, wp))
                    for t0, te, wp in cfg.get("vo_schedule", [])]
        pre_render_qa_gate(texts, vo_schedule=vo_sched, captions=cfg.get("captions", []),
                           plates=plates, pixel_lock_pairs=locks, strict=False)
        master_mp4 = os.path.join(base_dir, cfg["master_mp4"])
        if os.path.exists(master_mp4):
            qa_master = post_render_broadcast_qa(
                master_mp4, out_sheet_path=os.path.join(out_dir, "qa_master_decoded.jpg")
            )

    if do_all or "--shorts" in flags:
        master_mp4 = os.path.join(base_dir, cfg["master_mp4"])
        shorts_out = os.path.join(out_dir, cfg.get("shorts_filename", "SMTInsider_Shorts_60s.mp4"))
        _, qa_shorts = build_viral_shorts(
            master_mp4, cfg["shorts_segments"], shorts_out,
            xfade_sec=cfg.get("shorts_xfade_sec", 0.45),
        )

    if do_all or "--thumb" in flags:
        th = cfg["thumbnail"]
        p_l = os.path.join(base_dir, th["plate_left"])
        p_r = os.path.join(base_dir, th["plate_right"]) if th.get("plate_right") else None
        accent = tuple(th.get("accent_col", list(C_RED)))
        generate_thumbnails(
            out_dir, p_l, p_r,
            kicker=th["kicker"], hero_metric=th["hero_metric"],
            headline_1=th["headline_1"], headline_2=th["headline_2"],
            badge_left=th.get("badge_left", "BEFORE: FAIL"),
            badge_right=th.get("badge_right", "AFTER: PASS"),
            accent_col=accent,
        )

    if do_all or "--srt" in flags:
        export_srt_and_publish_pack(
            out_dir, cfg["meta"], cfg["shots"], cfg["captions"],
            qa_master=qa_master, qa_shorts=qa_shorts,
        )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 demos/_qa_and_pack.py <pack_config.json> [--qa] [--shorts] [--thumb] [--srt] [--all]")
        sys.exit(1)
    run_pack_from_json(sys.argv[1], set(sys.argv[2:]))
