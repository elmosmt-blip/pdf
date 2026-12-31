# SMTInsider — Approved Production Standard (Cinema-Interactive v5.7 ULTRA-SMOOTH PRO VFX)

**Locked Reference Masters:**
- **v5.7 ULTRA-SMOOTH (Zero Hard Cuts Anywhere) Interactive Real-Time Maxwell-Garnett Swiss-Cheese PDN / FLIR / Via Crowding / Split-Caliper Reference (Reel #24 — "Swiss-Cheese" Power Plane DC IR Drop, BGA Anti-Pad Necking & Via Current Crowding):** `demos/reel_ir_drop/SMTInsider_Power_Plane_IR_Drop_Swiss_Cheese_9x16.mp4`
  - **Google Drive ID:** `1MPLiPbGhhtOkxdBCfRbBNLbV0QbXVk-n` (`SMTInsider_Power_Plane_IR_Drop_Swiss_Cheese_9x16.mp4`, `55.58 MiB`, `328.00 s`, `-14.0 LUFS`, `-1.9 dBFS TP`, `0` decode errors; includes signature `1.20 s` optical dissolve into Golden Anamorphic Sonar Outro + major-9th crystalline sonar chord)
  - **Reference Pipeline:** `demos/reel_ir_drop/ir_vfx_sim.py` + `demos/reel_ir_drop/build_reel_ir_drop.py` (physics verified 1:1 against `src/engine/calculators/ext_ir_planar_mag.js` — Maxwell-Garnett perforated sheet resistance, BGA anti-pad constriction, `25 µm` PTH via array current crowding, Kelvin remote sense)
  - **Highlights:** Interactive `[VISIBLE MACRO (PAPER CALC)]` vs `[X-RAY + FLIR SWISS-CHEESE!]` BGA cutaway compositing real 500× Swiss-Cheese copper + Ironbow `142 °C` entry crescent + `2.2×` throat loupe; live dual-slider PBR Maxwell-Garnett Swiss-Cheese Current-Flow & Joule-Heat Simulator (`D_ap: 0.35 -> 0.68 -> 0.77 mm`, `7.04× -> 25.0×` merged crash, `226.9 mV`, `718 A/mm²`); live 3D cross-section BGA Power Via Crowding Simulator (`[8 VIAS 11.0 A!]` | `[16 VIAS]` | `[32 VIAS 2.68 A PASS!]`); 3-tab real lab Failure-Analysis Inspector (FLIR thermogram + calibrated colorbar, 500× tarnished Swiss-Cheese metallograph + `2.2×` loupe, 400× charred FR-4 & cracked barrel knee + `2.0×` loupe); 3-step live PDN Fix Workstation (`0.48 mm` anti-pads -> staggered oval anti-pads + `2×2 oz` parallel planes -> 32 stitched vias + differential Kelvin `V_SENSE`); pixel-locked hardware Split-Caliper (`ir_s1_bga_hotspot_macro.png` <-> `ir_s4_fixed_bga_macro.png`) + `2.2×` 32-via loupe.
- **v5.7 ULTRA-SMOOTH (Zero Hard Cuts Anywhere) Interactive Real-Time CNC Drill-Wander / 365 nm UV LPI / Hardware Split-Caliper Reference (Reel #23 — PCB Annular Ring Breakout, Drill Wander & Solder Mask Dam / Bridging Failure):** `demos/reel_dfm_mask_ring/SMTInsider_DFM_Annular_Ring_Mask_Dam_9x16.mp4`
  - **Google Drive ID:** `1oxMym9dWdFULj8vzCxS9xVxnQtSRitB8` (`SMTInsider_DFM_Annular_Ring_Mask_Dam_9x16.mp4`, `36.45 MiB`, `290.50 s`, `-14.1 LUFS`, `-1.8 dBFS TP`, `0` decode errors; includes signature `1.20 s` optical dissolve into Golden Anamorphic Sonar Outro + major-9th crystalline sonar chord)
  - **Reference Pipeline:** `demos/reel_dfm_mask_ring/dfm_vfx_sim.py` + `demos/reel_dfm_mask_ring/build_reel_dfm_mask_ring.py` (physics verified against `src/engine/calculators/ext_dfm_mask_ring.js` — IPC-6012F Class 2/3, IPC-2222 Levels A/B/C, IPC-7351B, LDI vs Film, LPI Color UV Physics)
  - **Highlights:** Pixel-locked `[CAD GERBER (0 DRC!)]` vs `[RUN REAL FAB + REFLOW!]` toggle with 4x glowing SAC305 QFN solder bridges, off-center via breakout callouts, and `2.2×` optical loupe; live dual-slider PBR CNC Drill-Wander & Annular Ring Breakout Simulator (`10/16 mil` @ `4.5 mil` wander -> exact `131°` breakout exposing woven FR-4 -> `10/22 mil` + hyperbolic golden teardrop -> `0°` Class 3 PASS); 4-color `365 nm` UV Photolithography Simulator (`GREEN 4.0` vs `BLUE 5.0` vs `BLACK 5.5` vs `WHITE TiO2 7.0 mil` lateral photon scatter); 3-tab real lab micrograph inspector (500× tangential breakout, 300× peeling blue mask sliver, 200× gang-opened SAC305 bridge); 3-step live DFM Upgrade Workstation + pixel-locked QFN Hardware Split-Caliper (`dfm_s1_qfn_bridge_macro.png` <-> `dfm_s4_fixed_qfn_macro.png`) + live IPC-6012F Fab DFM Audit Scorecard across all stages.
- **v5.7 ULTRA-SMOOTH (Zero Hard Cuts Anywhere) Interactive Real-Time EM / Waveguide / Split-Caliper Reference (Reel #22 — EMI Shielding Cans, Aperture Slot Antennas & Via Fence Stitching):** `demos/reel_emi_shield/SMTInsider_EMI_Shield_Can_Slots_9x16.mp4`
  - **Google Drive ID:** `1KsrwJqHKkzGTSt_vU3LDxp7Cc8dSktNn` (`SMTInsider_EMI_Shield_Can_Slots_9x16.mp4`, `98.27 MiB`, `281.50 s`, `-14.1 LUFS`, `-1.9 dBFS TP`, `0` decode errors; includes signature `1.20 s` optical dissolve into Golden Anamorphic Sonar Outro + major-9th crystalline sonar chord)
  - **Reference Pipeline:** `demos/reel_emi_shield/emi_vfx_sim.py` + `demos/reel_emi_shield/build_reel_emi_shield.py` (physics verified against `src/engine/calculators/ext_emi_slot_shield.js` — CISPR 32 / FCC Part 15 Class B 3 m / Ott 2009 Ch. 6 / Schelkunoff)
  - **Highlights:** Seamless solid-lid vs `[CUT 30 mm SLOT!]` toggle with radiating EM wavefront blast; dual-slider live PBR brushed nickel-silver Slot-Antenna & Surface Eddy-Current Simulator (`L: 3 -> 30 mm`, `f: 1 -> 5 GHz`, `SE -> 0.0 dB` half-wave collapse); real EMC chamber Near-Field H-probe heatmap + `2.4×` optical loupe; 3-tab real lab trap inspector (slot antenna, 500× FR-4 via-fence leakage, floating clip monopole); 3-step live EMC Fix Simulator (aperture morph `10× 3 mm`, dual-lane `1.5 mm` honeycomb waveguide-below-cutoff `+16 dB`, top-down 2D cavity via-fence `15 -> 5 -> 1.5 mm`); pixel-locked macro split-caliper (`emi_s1_shield_can_macro.png` <-> `emi_s4_fixed_shield_can.png`) + `2.0×` optical loupe; live CISPR 32 Spectrum Analyzer across all stages.
- **v5.7 ULTRA-SMOOTH (Zero Hard Cuts Anywhere) Interactive Real-Time PBR + Live EM/Laser VFX Reference (Reel #21 v2 — Ultra-HDI mSAP vs Subtractive Etching):** `demos/reel_uhdi_msap/SMTInsider_UHDI_mSAP_vs_Subtractive_9x16.mp4`
  - **Google Drive ID:** `1UrPDHyQ0GERCnkeRV3CjPYlFLUKgfoyF` (`SMTInsider_UHDI_mSAP_vs_Subtractive_v2_9x16.mp4`, supersedes v1)
  - **Reference Pipeline:** `demos/reel_uhdi_msap/uhdi_vfx_sim.py` + `demos/reel_uhdi_msap/build_reel_uhdi_msap.py`
  - **v5.7 Transition & Interactivity Upgrade:** Smooth optical fade-in (`0.70 s`), `0.96 s` counter-dolly dual-scene optical focus-rack on all act & sub-act boundaries, `0.84 s` optical focus-rack across multi-specimen & multi-step interactive simulators, smooth dip-fade header/caption switches (zero overlapping double-exposed text), live PBR acid-etching chamber, live `16 GHz` eye/skin-wave/reflection VFX, `355 nm` UV-laser fiber deflection, 4-stage `mSAP` `Cu²⁺` electroplating sim, live `0.40 mm` BGA escape router, `2.0×/2.4×` optical magnifying loupes, and smooth `1.20 s` optical focus-rack cross-dissolve into the Golden Anamorphic Sonar Outro.
- **v5.6 100% Photorealistic Cleanroom Macro, 500x/800x SEM, 2D X-Ray & Pixel-Locked 200x 3D SPI Reference (Reel #20 — SMT Stencil Area Ratio & 3D SPI):** `demos/reel_stencil_spi/SMTInsider_SMT_Stencil_Area_Ratio_3D_SPI_9x16.mp4`
  - **Google Drive ID:** `1dOesZtSGSww41YvAJbgI6FZVu6Hvay-E` (`SMTInsider_SMT_Stencil_Area_Ratio_3D_SPI_9x16.mp4`)
  - **Reference Pipeline:** `demos/reel_stencil_spi/build_reel_stencil_spi.py`
- **v5.6 100% Photorealistic 1000x IPC-TM-650 Metallography & TMA Studio Reference (Reel #19 — PCB Z-Axis CTE, Tg & Via Barrel Cracking):** `demos/reel_z_cte_tg/SMTInsider_PCB_Z_CTE_Tg_Via_Cracking_9x16.mp4`
  - **Google Drive ID:** `1UJUC6Y23N9RvxGxHC7QKi2wFoTEEDEif` (`SMTInsider_PCB_Z_CTE_Tg_Via_Cracking_9x16.mp4`)
  - **Reference Pipeline:** `demos/reel_z_cte_tg/build_reel_z_cte_tg.py`
- **v5.6 100% Photorealistic Macro & 2000x Metallography Reference (Reel #18 v2 — Flex & Rigid-Flex Fatigue):** `demos/reel_flex_rigidflex/SMTInsider_Flex_RigidFlex_Fatigue_9x16.mp4`
  - **Google Drive ID:** `1Byh3i9sXX4-sAbN9wObXNutEtULxPTEx` (`SMTInsider_Flex_RigidFlex_Fatigue_9x16.mp4`, supersedes v1)
  - **Reference Pipeline:** `demos/reel_flex_rigidflex/build_reel_flex_rigidflex.py`
- **v5.6 Interactive 3D Woven E-Glass PBR & 64G PAM4 Eye Reference (Reel #17 — Fiber Weave Effect):** `demos/reel_fiber_weave/SMTInsider_Fiber_Weave_Skew_PAM4_9x16.mp4`
  - **Google Drive ID:** `1eBXWRzpAgDB5uJ00VeXU7bjV8uQfilzD` (`SMTInsider_Fiber_Weave_Skew_PAM4_9x16.mp4`)
  - **Reference Pipeline:** `demos/reel_fiber_weave/pbr_weave_sim.py` + `demos/reel_fiber_weave/build_reel_fiber_weave.py`
- **v5.6 Interactive 4-Layer PBR EM Cavity & Return-Via Studio Reference (Reel #16 — Signal Via Return Vias):** `demos/reel_return_vias/SMTInsider_Signal_Via_Return_Vias_9x16.mp4`
  - **Google Drive ID:** `1Rmyf5oRJsj-X0P3QqvBQokSZwtfNML9K` (`SMTInsider_Signal_Via_Return_Vias_9x16.mp4`)
  - **Reference Pipeline:** `demos/reel_return_vias/pbr_via_em_sim.py` + `demos/reel_return_vias/build_reel_return_vias.py`
- **v5.6 Interactive True-Physics PBR & Zero-Overshoot AAC Reference (Reel #15 v2 — BGA Head-in-Pillow):** `demos/reel_bga_hip/SMTInsider_BGA_Head_in_Pillow_9x16.mp4`
  - **Google Drive ID:** `15o9yDwWMvZqHgrtN8yDuVlrwUu_IcA6u` (`SMTInsider_BGA_Head_in_Pillow_v2_9x16.mp4`, supersedes v1)
  - **Reference Pipeline:** `demos/reel_bga_hip/pbr_bga_sim.py` + `demos/reel_bga_hip/build_reel_bga_hip.py`
- **v5.6 Real-Contour SEM Physics & Eye-Diagram Reference (Reel #14 — Copper Roughness & Skin Effect @ 28 GHz):** `demos/reel_copper_roughness/SMTInsider_Copper_Roughness_HVLP4_9x16.mp4`
  - **Google Drive ID:** `1H9WjVYeLicZlBAdkgv-qwaJsj_-wPjJu`
  - **Reference Pipeline:** `demos/reel_copper_roughness/build_reel_copper_roughness.py`
- **v5.6 Surgical 0.00px Cross-Section & EM Coupling Reference (Reel #13 — Crosstalk 3W vs 3H):** `demos/reel_crosstalk_3w_3h/SMTInsider_Crosstalk_3W_vs_3H_9x16.mp4`
  - **Google Drive ID:** `1b2FR6o7lSY9EmrN5lW0c4vxMqP5OC121`
  - **Reference Pipeline:** `demos/reel_crosstalk_3w_3h/build_reel_crosstalk_3w_3h.py` (commit `c39d861`)
- **v5.6 Smooth Optical Transitions Reference (Reel #12 — MLCC DC Bias Derating):** `demos/reel_mlcc_dcbias/SMTInsider_MLCC_DC_Bias_Derating_9x16.mp4`
  - **Google Drive ID:** `1V1DEMQqaw6rmlNQoobrox2g1NsogIyBo`
  - **Reference Pipeline:** `demos/reel_mlcc_dcbias/build_reel_mlcc_dcbias.py`
- **v5.6 True-3D PBR + Live PDE Physics Reference (Reel #11 v2 — Tombstoning & Thermal Relief):** `demos/reel_tombstoning/SMTInsider_Tombstoning_Thermal_Relief_9x16.mp4`
  - **Google Drive ID:** `1lZP9qN9xqPTLv9iypVxp_ip3Pt8UV3JI`
  - **Reference Pipeline:** `demos/reel_tombstoning/build_reel_tombstoning.py` (commit `6a8076a`)
- **v5.5 PRO VFX Reference (Reel #9 — BGA VIPPO):** `demos/reel_bga_vippo/SMTInsider_BGA_VIPPO_9x16.mp4`
  - **Google Drive ID:** `1a-IUELZyVPgKDnS2XxMS4iRiMSp5aSdz`
  - **Reference Pipeline:** `demos/reel_bga_vippo/build_reel_bga_vippo.py` (commit `17dd1f2`)

---

## 1. Narrator Voice & Cinema Sound Design Standard
- **Voice ID:** `voice-00` (calm, authoritative deep baritone, median F0 `~101–116 Hz`, natural `1.00×` pacing — never pitch-shift or substitute a higher-pitched voice).
- **Audio Chain:** `48 kHz` stereo `AAC-LC 192 kb/s` (`-c:a aac -aac_coder twoloop -aac_pns 0 -aac_is 0 -aac_tns 0` to eliminate native ffmpeg AAC MDCT PNS/IS true-peak blowups), 2-pass `loudnorm` + final `alimiter=limit=0.79:attack=0.5:release=50:level=disabled` -> EBU R128 loudness **`I = -14.0 ± 0.5 LUFS`**, **`True Peak ≤ -1.5 dBFS`** (verified zero post-AAC true-peak overshoot).
- **Cinema Sound Design:** Sidechain-ducked dark-studio harmonic bed (`-5 dB` under speech) + layered cinema SFX locked to every physical and optical beat:
  - Smooth filtered noise **optical whooshes** synchronized to every `0.84 s` dual-scene transition
  - Deep **sub-bass impacts (`36–120 Hz`)** on physical failure/lock-in beats
  - Domain-authentic micro-SFX (electric ESD arcs, AXI radar lock-on pings, thermal sizzle/outgassing pops, laser-plasma sweep shimmer, crystalline major-9th lock-in chord, tactile UI bullet ticks)

## 2. Visual Continuity & Authentic Masked PCB Standard
- **Format:** Full-bleed vertical **`1080×1920` (9:16, zero letterbox bars)**, `30 fps`, `H.264 High Profile (CRF 16, yuv420p, +faststart)`.
- **Authentic Glossy Solder Mask Only:** Real PCBs MUST use glossy deep midnight-blue solder mask over buried copper pours/traces with exposed ENIG pads and shiny SAC305 solder fillets — **never** generate fake unmasked bare gold PCB sheets.
- **Strict Object Continuity:** **One single PCB color (deep midnight-blue glossy solder mask), one metallurgy finish (brushed ENIG copper/gold + mirror SAC305 solder + woven fiberglass FR-4), and one consistent package family across every single shot** — never mix green/blue boards or mismatched lead styles mid-reel.
- **Zero Cartoon / Zero AI-Baked Text:** All 3D scenes are photorealistic studio macro renders with real optical DOF, metallic micro-grain, dark studio framing for HUD/captions, and zero baked-in letters/text.

## 3. Mandatory Real Smooth Optical Transitions Standard (v5.6 — Zero Hard Cuts)
Every act/scene transition MUST be a **genuine multi-frame dual-scene optical transition (`0.84 s`, `TRANS_HALF = 0.42 s`, `25` overlapping frames per cut)** — abrupt hard cuts and fake single-frame flash lines are forbidden:
- **Chrome Separation Architecture:** Render each act's world + act-specific HUD via `render_shot_world(shot_idx, t, ...)` *without* global chrome (top brand mark, progress bar, captions). Composite global chrome ONCE *after* blending so brand, progress bar, and captions remain 100% rock-steady with zero ghosting or flicker.
- **Dual-Scene Optical Blend (`blend_transition_optical`):** Across `[cut - 0.42 s, cut + 0.42 s]`, render BOTH outgoing shot `A` and incoming shot `B` concurrently, apply quintic `smootherstep` cross-dissolve + counter-moving optical camera choreography (`dolly_dive`, `pull_glide`, `focus_zoom`, `tilt_bloom`) + bell-curve optical focus-rack DOF blur (`sigma_max ~ 7.5 px`) + warm luminance bridge (`~12%` peak optical bloom).
- **Intra-Act Continuity:** Physical phenomena (thermal PDE diffusion, 3D rigid-body rotation, `BaTiO3` dipole lattice locking, live `C(V)` sweeps, buck switching ripple, laser package swap) MUST simulate continuously frame-by-frame in exact sync with HUD telemetry — never swap static photos with a quick alpha ghost.

## 4. Mandatory Cinema-Interactive PRO VFX Layer
Every reel MUST include the full **PRO VFX** optical & kinetic polish while preserving 100% engineering readability (zero overblown clipping, zero callout/HUD collisions):
- **Quarter-Res Multi-Scale Additive Optical Bloom:** Dedicated `270×480` glow buffer blurred at two radii (`7.5` soft halo + `2.2` hot core) and composited additively onto the frame for authentic lens bloom and **horizontal anamorphic lens flares**.
- **Dynamic Camera Choreography:** Subtle Ken Burns motion + **impact micro-shake**, **punch-zoom**, and **optical chromatic aberration (RGB split ±2–6 px)** at failure climaxes.
- **Cleanroom Ambient Bokeh & Top Progress Bar:** Subtle floating depth particles in deep studio shadows + sleek `3 px` top cinema progress bar with 5 act ticks and color-coded glowing playhead.
- **Volumetric Physics & Genuine Workstation Interactivity (Mandatory since Reel #15 v2):**
  - **Animated Precision Engineer Cursor & Live Step-by-Step Controls:** Every technical act MUST feature authentic workstation interactivity — an animated precision pointer smoothly gliding to click individual toggles, compress mechanical test fixtures (e.g. spring-loaded ICT pogo pins), drag live inspection/process sliders (`0° -> 55°` 3D AXI tilt, reflow timeline scrubbers, calibrated `500×` optical comparison calipers), and trigger immediate, physically coupled visual responses. NEVER present static slides or flip all recipe rows simultaneously without step-by-step physical causality.
  - **True Curved Multi-Body 3D PBR Simulation (Zero Cardboard Cutouts):** Thermal warpage, liquid-to-solid metallurgy, surface-tension coalescence, oxidation crusts, and fluid/gas flows MUST be simulated with continuous 3D PBR shading and curved elastic geometry (e.g. `PBRBgaChamber` vectorized ray-shaded multi-ball reflow) — NEVER shift a rigid etched cross-section vertically like a flat cutout or stamp muddy neon glow circles over real lab metallographs.
  - **Pixel-aligned phase assets (`< 1.5 px` outer MAD):** edited via `generate_image(images=[base])` and/or surgical Python feathered compositing when exact metallographic/board continuity is required, compared via clean calibrated optical caliper handles + `100 µm` microscope scale bars.
  - **Live Engineering Telemetry HUD:** Real-time Kelvin oscilloscopes, `I(z)` radiographic intensity line-scans, `C(V)` curves, and reflow/warpage/flux meters driven by verified physics (`src/engine/calculators/`) with crisp `FAIL -> PASS` status rims.
  - **Physics-Driven Particle & Field Systems:** 2D finite-difference PDE heatmaps, ferroelectric dipole lattices, laminar nitrogen chamber streamlines strictly behind solid bodies, rising outgassing bubbles, branching ESD lightning arcs, and tactical lock-on reticles.
- **Kinetic UI & Captions:** Spring-eased (`ease_out_back`) callouts and RMS-locked pill captions with subtle neon accent glow on highlighted metrics, **glass-sheen diagonal sweep** across the Act 5 Design Rule card, and **golden anamorphic sonar outro** (`SMTINSIDER`).

## 5. Mandatory Pre-Delivery QA Gate
1. Visual inspection of 12–16 `--preview` frames (`read_file`) **including mid-transition dissolve frames and every interactive control state**: verify zero missing font glyphs (supported in static `Inter`/`JetBrainsMono`: `° µ × · ± — ² ³`; never use `Ω ε δ ρ π Δ ◀ ▶ → ← ≤ ≥ ◎` — use `mOhm`/`MOhm` in ASCII), zero bloom overexposure/clipping, zero callout/HUD/subtitle overlaps, 100% board-color continuity, and smooth optical mid-transitions.
2. Full MP4 decode check (`ffmpeg -i`, `0` errors), EBU R128 loudness check (`-14.0 ± 0.5 LUFS`, `TP ≤ -1.5 dBFS`, always wrap `float32` fractional powers with `np.maximum(0.0, np.sin(...))` to prevent `NaN` audio clicks), voice F0 verification (`~101–116 Hz`), and 12-frame decoded MP4 contact-sheet review (including all 4 mid-transition dissolves) via `read_file` before Google Drive upload & `present_file` delivery.
