# SMTInsider — Approved Production Standard (Cinema-Interactive v5)

**Locked Reference Master:** `demos/reel_thermal_pad/SMTInsider_Thermal_Pad_9x16.mp4`
- **Google Drive ID:** `1ApjoArskGHoTzHvRbsmUHEphGRemkaLK`
- **Reference Pipeline:** `demos/reel_thermal_pad/build_reel_cinema_v5.py` (commit `602c98e`)

---

## 1. Narrator Voice & Broadcast Audio Standard
- **Voice ID:** `voice-00` (calm, authoritative deep baritone, median F0 `~105–116 Hz`, natural `1.00×` pacing — never pitch-shift or substitute a higher-pitched voice).
- **Audio Chain:** `48 kHz` stereo `AAC-LC 192 kb/s`, `highpass=f=65`, EBU R128 loudness **`I = -14.0 ± 0.5 LUFS`**, **`True Peak ≤ -1.0 dBFS`**.
- **Sound Design:** Restrained dark-studio harmonic bed ducked cleanly under voice-00 + precision tactile micro-SFX locked to every in-frame physical action (laser sweep, target lock tick, ascending mechanical ticks per via drilled, scanner whoosh, squeegee pass, cooling lock chime).

## 2. Visual Continuity & Photorealism Standard
- **Format:** Full-bleed vertical **`1080×1920` (9:16, zero letterbox bars)**, `30 fps`, `H.264 High Profile (CRF 16, yuv420p, +faststart)`.
- **Strict Object Continuity:** **One single PCB color (deep midnight-blue glossy solder mask), one metallurgy finish (brushed ENIG copper/gold + mirror SAC305 solder + woven fiberglass FR-4), and one consistent package family across every single shot** — never mix green/blue boards or mismatched lead styles mid-reel.
- **Zero Cartoon / Zero Flat 2D Walls:** All 3D scenes are `1530×2720` (2.7K) photorealistic macro studio renders with real macro DOF, metallic micro-grain, and zero AI-baked text.

## 3. Mandatory In-Frame Interactive Physics & Motion Graphics
Every shot must contain genuine physical action inside the 3D frame built from **pixel-aligned phase assets** (`generate_image(images=[base])`):
- **Multi-layer 3D Levitation:** Difference-keyed floating component sprite moving physically over a clean PCB plate with a live scaling contact shadow.
- **Live Physical State Transitions:** Radial thermal heat waves (`cold → hot`), sequential per-feature masking (e.g., drilling vias `1/9 → 9/9` with spark rings), directional top-down capillary/gravity waves, and angled stencil squeegee wipes.
- **Interactive Split-Scanners:** Glowing emerald vertical `BEFORE ◀▶ AFTER` sliders sweeping pixel-perfectly across aligned 3D cutaways, positioned clear of the metallurgy focal zone.
- **Volumetric 3D Flow Graphics:** Bold glowing 3D arrows/ribbons for heat/current/flux paths (e.g., bouncing off thermal barriers, pouring down copper barrels into `L2–L4` planes, flux outgassing along channels).
- **Draw-On CAD Typography:** All callouts animate sequentially (radar pulse on target → traced leader line → sliding dark-glass backplate with left accent bar); live telemetry cards display verified calculator physics (`src/engine/calculators/`) with running numeric counters.
- **Captions & Branding:** Persistent minimalist top-left `◎ SMTINSIDER` watermark, RMS-locked soft-shadow pill captions with warm-gold keyword emphasis, progressive Act 5 IPC Design Rule card, and centered `◎ SMTINSIDER` outro.

## 4. Mandatory Pre-Delivery QA Gate
1. Visual inspection of mid-action preview frames (`read_file`): verify zero missing font glyphs (never use unsupported Unicode arrows in `JetBrainsMono`), zero callout/slider overlaps, and 100% board-color continuity.
2. Full MP4 decode check (`0` errors), EBU R128 loudness check (`-14 LUFS`), voice F0 verification (`~105–116 Hz`), and 12-frame decoded contact-sheet review before Google Drive delivery.
