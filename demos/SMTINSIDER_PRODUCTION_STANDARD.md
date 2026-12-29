# SMTInsider — Approved Production Standard (Cinema-Interactive v5.5 PRO VFX)

**Locked Reference Masters:**
- **v5.5 PRO VFX Reference (Reel #9 — BGA VIPPO):** `demos/reel_bga_vippo/SMTInsider_BGA_VIPPO_9x16.mp4`
  - **Google Drive ID:** `1a-IUELZyVPgKDnS2XxMS4iRiMSp5aSdz`
  - **Reference Pipeline:** `demos/reel_bga_vippo/build_reel_bga_vippo.py` (commit `17dd1f2`)
- **v5 Baseline Reference (Reel #2 — QFN Thermal Pad):** `demos/reel_thermal_pad/SMTInsider_Thermal_Pad_9x16.mp4`
  - **Google Drive ID:** `1ApjoArskGHoTzHvRbsmUHEphGRemkaLK`

---

## 1. Narrator Voice & Cinema Sound Design Standard
- **Voice ID:** `voice-00` (calm, authoritative deep baritone, median F0 `~102–116 Hz`, natural `1.00×` pacing — never pitch-shift or substitute a higher-pitched voice).
- **Audio Chain:** `48 kHz` stereo `AAC-LC 192 kb/s`, 2-pass `loudnorm` + final `alimiter=limit=0.81:level=disabled` -> EBU R128 loudness **`I = -14.0 ± 0.5 LUFS`**, **`True Peak ≤ -1.1 dBFS`**.
- **Cinema Sound Design:** Sidechain-ducked dark-studio harmonic bed (`-5 dB` under speech) + layered cinema SFX locked to every physical and optical beat:
  - Filtered noise **optical whooshes** on act transitions
  - Deep **sub-bass impacts (`36–120 Hz`)** on physical failure/lock-in beats
  - Domain-authentic micro-SFX (electric ESD arcs, AXI radar lock-on pings, thermal sizzle/outgassing pops, laser-plasma sweep shimmer, crystalline major-9th lock-in chord, tactile UI bullet ticks)

## 2. Visual Continuity & Photorealism Standard
- **Format:** Full-bleed vertical **`1080×1920` (9:16, zero letterbox bars)**, `30 fps`, `H.264 High Profile (CRF 16, yuv420p, +faststart)`.
- **Strict Object Continuity:** **One single PCB color (deep midnight-blue glossy solder mask), one metallurgy finish (brushed ENIG copper/gold + mirror SAC305 solder + woven fiberglass FR-4), and one consistent package family across every single shot** — never mix green/blue boards or mismatched lead styles mid-reel.
- **Zero Cartoon / Zero AI-Baked Text:** All 3D scenes are photorealistic studio macro renders with real optical DOF, metallic micro-grain, dark studio framing for HUD/captions, and zero baked-in letters/text.

## 3. Mandatory Cinema-Interactive v5.5 PRO VFX Layer
Every reel MUST include the full **PRO VFX** optical & kinetic polish while preserving 100% engineering readability (zero overblown clipping, zero callout/HUD collisions):
- **Quarter-Res Multi-Scale Additive Optical Bloom:** Dedicated `270×480` glow buffer blurred at two radii (`7.5` soft halo + `2.2` hot core) and composited additively onto the frame for authentic lens bloom and **horizontal anamorphic lens flares**.
- **Dynamic Camera Choreography:** Subtle Ken Burns motion + **impact micro-shake**, **punch-zoom**, **optical chromatic aberration (RGB split ±2–6 px)**, and **anamorphic light-sweep transitions** at act cuts and failure climaxes.
- **Cleanroom Ambient Bokeh & Top Progress Bar:** Subtle floating depth particles in deep studio shadows + sleek `3 px` top cinema progress bar with 5 act ticks and color-coded glowing playhead.
- **Volumetric Physics & Interactive Scanners:**
  - **Pixel-aligned phase assets (`0.00 px` drift):** edited via `generate_image(images=[base])` and/or surgical Python feathered compositing when exact metallographic/board continuity is required.
  - **Holographic Laser-Plasma Split-Scanners:** Glowing emerald vertical `AFTER ◀▶ BEFORE` laser cut with anamorphic flare, flying plasma sparks, and post-sweep **healing lock-in pulse wave**.
  - **Live Engineering Telemetry HUD:** Real-time oscilloscopes, volume/void/inductance/temperature meters driven by verified physics (`src/engine/calculators/`) with pulsing `FAIL -> PASS` status rims.
  - **Physics-Driven Particle Systems:** Molten liquid flows, rising outgassing bubbles, branching ESD lightning arcs, electromagnetic crosstalk waves, tactical corner-bracket AI lock-on reticles, and metallic specular sheen sweeps.
- **Kinetic UI & Captions:** Spring-eased (`ease_out_back`) callouts and RMS-locked pill captions with subtle neon accent glow on highlighted metrics, **glass-sheen diagonal sweep** across the Act 5 IPC Design Rule card, and **golden anamorphic sonar outro** (`◎ SMTINSIDER`).

## 4. Mandatory Pre-Delivery QA Gate
1. Visual inspection of 10–12 mid-action `--preview` frames (`read_file`): verify zero missing font glyphs (never use unsupported Unicode arrows/Greek symbols in `JetBrainsMono`), zero bloom overexposure/clipping, zero callout/HUD/subtitle overlaps, and 100% board-color continuity.
2. Full MP4 decode check (`ffmpeg -i`, `0` errors), EBU R128 loudness check (`-14.0 ± 0.5 LUFS`, `TP ≤ -1.1 dBFS`), voice F0 verification (`~102–116 Hz`), and 6-frame decoded MP4 contact-sheet review via `read_file` before Google Drive upload & `present_file` delivery.
