/**
 * SMTInsider Engineering Case Lab — Failure Analysis, Step-by-Step ECO & Video Sync Engine
 *
 * Transforms the 25 verified engineering presets into a full Failure Analysis & DFM/SI/EMC
 * Case Library tailored for Hardware Engineers, SI/PI/EMC Designers, PCB Fab DFM & SMT Process Engineers:
 *   - Role-based taxonomy (Layout / SI-PI, PCB Fab / DFM, SMT / NPI Process, EMC & HV Safety, Reliability / FA)
 *   - Structured Failure Ticket (Symptom, Root Cause, Governing Standard, Critical Board Fields)
 *   - Multi-step Engineering Change Orders (ECO): Rev A (As-Built) -> ECO #1 -> ECO #2 -> Rev B (Verified Pass)
 *   - Synchronized video chapter timestamps (local /media/cases/*.mp4 HD stream + Google Drive /preview fallback)
 *   - Automated parameter delta computation & Jira / Fab-Query / Altium ECO Note generator
 */

import {
  DRIVE_LIBRARY_URL,
  REEL_PRESETS,
  findReelPreset,
} from './reelPresets.js';
import { MODULE_MAP } from '../registry/modules.js';

export { DRIVE_LIBRARY_URL };

/** UI navigation keys excluded from engineering parameter delta computation. */
export const UI_ONLY_INPUT_KEYS = new Set(['activeSubtab', 'subtab', 'viewMode']);

export const CASE_ROLES = [
  'All',
  'Layout / SI-PI',
  'PCB Fab / DFM',
  'SMT / NPI Process',
  'EMC & HV Safety',
  'Reliability / FA',
];

/**
 * Strict Real-Lab Video Gate:
 * Only 100% photorealistic Real-Lab masters (zero 2D cartoon diagrams in Act 2/4) are playable
 * inside the Toolkit Video Lab. Legacy v1 & 2D-canvas reels stay excluded until their v2 Real-Lab
 * remake while their full interactive 3D + ECO + A/B Diff workflows remain active.
 */
export const APPROVED_REALLAB_VIDEO_REELS = new Set([1, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]);

export const VIDEO_STATUS_META = {
  reallab: {
    id: 'reallab',
    label: 'Real-Lab v2 Video',
    shortLabel: 'Real-Lab v2',
    description: '100% photorealistic Real-Lab v2 master synced to ECO chapter timestamps',
  },
  queued: {
    id: 'queued',
    label: 'v2 Remake Queued',
    shortLabel: 'v2 Queued',
    description: 'Full 3D + ECO + A/B Diff active now — legacy v1 excluded until v2 Real-Lab remake',
  },
  spec: {
    id: 'spec',
    label: 'Spec Case (Video Next)',
    shortLabel: 'Spec Only',
    description: 'Verified physics & ECO model ready for board checks (v2 Real-Lab video planned)',
  },
};

function extractDriveId(url = '') {
  const m = String(url).match(/\/file\/d\/([^/]+)/);
  return m ? m[1] : null;
}

export function formatTimecode(sec = 0) {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
}

/**
 * Detailed engineering metadata, real video chapter timestamps, multi-step ECO patches,
 * local MP4 master filenames (served via Vite /media/cases/), and Check-My-Board hints.
 */
const CASE_ENRICHMENT = {
  24: {
    title: '40A BGA Power Plane Constriction ("Swiss-Cheese" IR Drop)',
    role: 'Layout / SI-PI',
    standard: 'IPC-2152 · PDN DC IR',
    videoStatus: 'interactive',
    localVideoFile: '24_SMTInsider_Power_Plane_IR_Drop_Swiss_Cheese_v2_9x16.mp4',
    ticket: {
      symptom: '1.0V core rail drops 226.9 mV (22.7%) under 40A load; entry BGA vias hit 142 °C on FLIR.',
      rootCause: '0.77 mm anti-pads on 0.80 mm BGA pitch leave 0.03 mm merged copper webs (25x sheet R spike) fed by only 8 vias.',
      criticalFields: [
        { key: 'loadCurrentAmps', label: 'Rail Load Current (A)', hint: 'Max DC/thermal rail current entering the BGA' },
        { key: 'bgaPitchMm', label: 'BGA Ball Pitch (mm)', hint: 'e.g. 0.80 mm or 0.50 mm package pitch' },
        { key: 'antipadDiamMm', label: 'Via Anti-Pad Dia (mm)', hint: 'Check Gerber negative plane clearance around vias' },
        { key: 'planeCopperOz', label: 'Plane Copper (oz)', hint: 'Internal power plane foil weight (1 oz vs 2 oz)' },
        { key: 'powerViaCount', label: 'Power Via Count', hint: 'Parallel stitched vias tying VRM to BGA balls' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (Defect)',
        tSec: 0,
        chapterTitle: 'Act 1 · 227 mV Rail Collapse & 142 °C FLIR',
        rationale: 'Baseline 1x 1 oz plane, 0.77 mm merged anti-pads (0.03 mm copper web), 8 power vias.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Shrink Anti-Pad -> 0.48 mm',
        tSec: 195,
        chapterTitle: 'Act 4 · Fix #1: Reclaim 0.32 mm Copper Webs',
        rationale: 'Tighten via anti-pad from 0.77 mm to 0.48 mm (still >=0.12 mm drill clearance) so copper ligaments no longer merge.',
        patch: { antipadDiamMm: 0.48, perforatedFracPct: 48 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '2x Parallel 2 oz Planes',
        tSec: 222,
        chapterTitle: 'Act 4 · Fix #2: Double Plane Copper + Parallel Layer',
        rationale: 'Promote power pour to 2 oz copper across 2 parallel planes & widen entry neck to 28 mm.',
        patch: { antipadDiamMm: 0.45, perforatedFracPct: 42, planeCopperOz: 2, parallelPlanes: 2, planeWidthMm: 28 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '40 Stitched Vias (PASS)',
        tSec: 243,
        chapterTitle: 'Act 4 · Fix #3: 40 Power Vias & Split-Caliper Proof',
        rationale: 'Scale entry stitching from 8 to 40 vias -> voltage drop plunges to 11.3 mV (1.13% PASS) and via current stays <2.0 A.',
        useAfter: true,
      },
    ],
  },

  7: {
    title: '24V Synchronous Buck 48V Hot-Loop Overshoot & CISPR 32 Fail',
    role: 'Layout / SI-PI',
    standard: 'CISPR 32 Class B · PDN Z(f)',
    videoStatus: 'interactive',
    localVideoFile: '07_SMTInsider_Buck_HotLoop_v2_9x16.mp4',
    ticket: {
      symptom: '0 DRC errors in CAD, yet 40V MOSFET hits 48V SW spikes, 128 °C FLIR avalanche bake, and +18.4 dB EMI fail.',
      rootCause: '16 nH C_IN->Q1->Q2 hot loop with distant L4 ground return (47 mil spacing) & single high-ESL input MLCC.',
      criticalFields: [
        { key: 'planeDistanceMils', label: 'Power-to-GND Plane Gap (mil)', hint: 'Distance from top switching layer to nearest solid L2 PGND' },
        { key: 'mlccCapCount', label: 'Low-ESL MLCC Count', hint: 'Parallel 0603/0402 X7R bypass caps placed <=2 mm from Q1/Q2' },
        { key: 'bulkCapCount', label: 'Bulk Cap Count', hint: 'Low-ESR polymer/electrolytic bulk decoupling' },
        { key: 'maxCurrentAmps', label: 'Load Current (A)', hint: 'Peak switching output current' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (16 nH Loop)',
        tSec: 0,
        chapterTitle: 'Act 1 · 48V SW Overshoot & 128 °C FLIR',
        rationale: 'Baseline L4 return (47 mil below top) + single MLCC -> massive loop inductance & anti-resonance.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Close L2 PGND (4 mil)',
        tSec: 135,
        chapterTitle: 'Act 4 · Fix #1: Place C_IN <=1.5 mm + Tight L2 Shield',
        rationale: 'Move solid PGND return immediately onto L2 (4 mil prepreg) for magnetic image-current cancellation.',
        patch: { planeDistanceMils: 4, planeAreaSqIn: 8, mlccCapCount: 12, bulkCapCount: 4 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '2 mil Dielectric + 24 MLCCs',
        tSec: 149,
        chapterTitle: 'Act 4 · Fix #2: Multi-Decade Low-ESL Decoupling Array',
        rationale: 'Tighten plane pair to 2 mil & populate low-ESL MLCC array to crush mid-band impedance peak.',
        patch: { planeDistanceMils: 2, planeAreaSqIn: 12, mlccCapCount: 24, bulkCapCount: 6, maxRipplePct: 5, transientPct: 50 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'Verified PDN & -29 dB EMI',
        tSec: 171,
        chapterTitle: 'Act 4 · Split-Caliper Proof: 25.2V SW & 56 °C PASS',
        rationale: 'Full decoupled plane + R_BOOT slew control keeps Z_PDN < Z_target across 10–200 MHz.',
        useAfter: true,
      },
    ],
  },

  23: {
    title: '10/16 mil PTH Drill Breakout & White Solder Mask Dam Loss',
    role: 'PCB Fab / DFM',
    standard: 'IPC-6012F Class 3 · IPC-2222',
    videoStatus: 'reallab',
    localVideoFile: '23_SMTInsider_DFM_Annular_Ring_Mask_Dam_v2_9x16.mp4',
    ticket: {
      symptom: 'Fab EQ hold / 28% assembly solder bridging: 131° via breakout & peeling solder mask slivers between fine-pitch pads.',
      rootCause: '10/16 mil PTH cannot survive ±4.5 mil CNC drill wander + White TiO2 LPI on Film (±2.5 mil) collapses the 4 mil dam.',
      criticalFields: [
        { key: 'ipcClass', label: 'IPC Qualification Class', hint: 'Class 2 (commercial) vs Class 3 (high-reliability, zero breakout)' },
        { key: 'drillMils', label: 'Finished Drill (mil)', hint: 'Finished hole size after plating' },
        { key: 'padMils', label: 'Via / PTH Pad Dia (mil)', hint: 'Must absorb drill oversize + wander + min annular ring' },
        { key: 'maskColor', label: 'Solder Mask Color', hint: 'White/Black need wider dams than Green LPI' },
        { key: 'maskImaging', label: 'Imaging Process', hint: 'Photo-Film (±2.5 mil) vs LDI Laser (±1.0 mil)' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (10/16 White Film)',
        tSec: 0,
        chapterTitle: 'Act 1 · 0 DRC in CAD vs 28% Shorts in Fab',
        rationale: '10/16 mil Class 3 PTH + White TiO2 solder mask imaged via Photo-Tool Film (±2.5 mil, 3 mil exp).',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Grow Pad -> 26 mil (Class 3)',
        tSec: 120,
        chapterTitle: 'Act 4 · ECO #1: 500x Pad 16 -> 26 mil + Copper Teardrops',
        rationale: 'Enlarge 10 mil PTH pad to 26 mil + teardrops so worst-case CNC drill wander retains full Class 3 annular ring margin (8.0 mil AR, 0 deg breakout).',
        patch: { padMils: 26 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Switch Film -> LDI (1.5 mil)',
        tSec: 138,
        chapterTitle: 'Act 4 · ECO #2: 365 nm LDI Laser (±1.0 mil) + 1.5 mil Exp',
        rationale: 'Specify LDI (±1.0 mil registration) and reduce mask expansion from 3.0 to 1.5 mil — recovers web to 5.0 mil (still below White TiO2 7.0 mil floor).',
        patch: { padMils: 26, maskImaging: 'LDI', maskExpansionMils: 1.5 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'Green LPI + Balanced Pads',
        tSec: 150,
        chapterTitle: 'Act 4 · Rev B: Green LPI 7.0 mil Dams & Split-Caliper Proof',
        rationale: 'Switch fine-pitch mask to Green LPI + 10 mil pad gap + 4% 0402 balance -> 7.0 mil dams, bridging 47%->10%, tombstone 20%->3% (PASS).',
        useAfter: true,
      },
    ],
  },

  22: {
    title: '30 mm EMI Shield Can Vent Slot Resonance @ 5 GHz',
    role: 'EMC & HV Safety',
    standard: 'CISPR 32 Class B · Ott / Schelkunoff',
    videoStatus: 'reallab',
    localVideoFile: '22_SMTInsider_EMI_Shield_Can_Slots_v2_9x16.mp4',
    ticket: {
      symptom: 'Board fails CISPR 32 Class B radiated emissions at 5 GHz (99.9 dBµV/m, +45.9 dB over limit) even with a soldered nickel-silver RF shield can.',
      rootCause: 'Single 30 mm rectangular cooling slot equals λ/2 at 5 GHz — acting as a resonant slot antenna (0.0 dB SE) while sparse perimeter vias leak beneath the wall.',
      criticalFields: [
        { key: 'evalFreqMhz', label: 'Emission Freq (MHz)', hint: 'Target harmonic or Wi-Fi/5G clock frequency' },
        { key: 'apertureShape', label: 'Aperture Geometry', hint: 'Long Rectangular Slot vs Circular Vent Array' },
        { key: 'apertureMaxDimMm', label: 'Max Aperture Dim (mm)', hint: 'Keep max opening < λ/20 to preserve >20 dB SE' },
        { key: 'slotLengthMm', label: 'Plane Split / Slot (mm)', hint: 'Unbridged return-plane gap length beneath signal' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (30 mm Slot)',
        tSec: 0,
        chapterTitle: 'Act 1 · 5 GHz Slot Antenna Failure (0 dB SE · 99.9 dBµV/m)',
        rationale: 'One 30 mm rectangular vent slot + unbridged 30 mm split plane radiates +45.9 dB over CISPR 32 Class B.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: '10x 3 mm Circular Array',
        tSec: 136,
        chapterTitle: 'Act 4 · ECO #1: 10× 3 mm Circular Vents (SE 12.6 dB · FAIL)',
        rationale: 'Replace the 30 mm slot with 10x 3 mm circular vents and trim split to 6 mm — cutoff jumps to 58.6 GHz, yet 92.0 dBµV/m still fails.',
        patch: { apertureShape: 'Circular Vent Hole', apertureMaxDimMm: 3, apertureCount: 10, slotLengthMm: 6 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '1.5 mm Waveguide + Stitch Cap',
        tSec: 160,
        chapterTitle: 'Act 4 · ECO #2: 1.5 mm Waveguide Grid + 10 nF Cap (SE 21.3 dB)',
        rationale: 'Shrink vent diameter to 1.5 mm (fc 117.2 GHz) and bridge 2 mm plane seam with low-ESL 10 nF stitching cap (split surge +0.5 dB).',
        patch: {
          apertureShape: 'Circular Vent Hole',
          apertureMaxDimMm: 1.5,
          apertureCount: 10,
          slotLengthMm: 2,
          hasStitchCap: true,
          stitchCapNf: 10,
          stitchCapEslNh: 0.4,
          stitchCapEsrOhm: 0.02,
        },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '360° Fence + CM Filter (PASS)',
        tSec: 185,
        chapterTitle: 'Act 4 · Rev B: 360° Frame + 1.4 mm λ/20 Vias (+11.3 dB PASS)',
        rationale: 'Continuous 360° frame + 1.4 mm λ/20 via fence + shielded return & CM choke drops emissions to 42.7 dBµV/m (+11.3 dB CISPR 32 PASS).',
        useAfter: true,
      },
    ],
  },

  20: {
    title: '0.4 mm Fine-Pitch QFN Stencil Area Ratio & 3D SPI Insufficient Paste',
    role: 'SMT / NPI Process',
    standard: 'IPC-7525C · IPC-7093 · 3D SPI',
    videoStatus: 'interactive',
    localVideoFile: '20_SMTInsider_SMT_Stencil_Area_Ratio_3D_SPI_9x16.mp4',
    ticket: {
      symptom: '3D SPI rejects 34% of QFN/0201 pads (<65% paste volume); X-ray shows >35% thermal-pad voids & head-on opens.',
      rootCause: '0.15 mm laser-cut stainless stencil on 0.20 mm pads drops Area Ratio to 0.50 (<0.66), trapping Type 3 solder paste in walls.',
      criticalFields: [
        { key: 'stencilThicknessMm', label: 'Stencil Foil Thickness (mm)', hint: 'Typical: 0.15 mm (coarse) vs 0.10–0.12 mm (fine-pitch)' },
        { key: 'apertureWidthMm', label: 'Aperture Width (mm)', hint: 'Smallest fine-pitch pad aperture width' },
        { key: 'stencilTech', label: 'Stencil Manufacturing', hint: 'Laser SS vs Electroformed Nickel (higher transfer eff.)' },
        { key: 'powderType', label: 'Solder Paste Powder', hint: '5-Ball Rule: Type 3 vs Type 4 / Type 5' },
        { key: 'qfnTargetCoveragePct', label: 'QFN Thermal Coverage (%)', hint: 'Target 50–70% window-pane to prevent floating/voids' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (0.15 mm T3 Fail)',
        tSec: 0,
        chapterTitle: 'Act 1 · 3D SPI Insufficient Paste & QFN Voids',
        rationale: '0.15 mm Laser SS stencil + rectangular 0.20 mm aperture + Type 3 paste + 82% flooded QFN thermal pad.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: '0.10 mm Foil + Rounded Rect',
        tSec: 142,
        chapterTitle: 'Act 4 · Step 1: 100 µm Foil + Nano-Coating (AR >= 0.66)',
        rationale: 'Step foil down to 0.10 mm and add 0.05 mm corner radius to eliminate paste clogging in corners.',
        patch: { stencilThicknessMm: 0.1, apertureShape: 'Rounded Rectangle', cornerRadiusMm: 0.05, apertureWidthMm: 0.21, apertureLengthMm: 0.62 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Electroformed Ni + Auto T4/T5',
        tSec: 163,
        chapterTitle: 'Act 4 · Step 2: 5-Ball Powder Rule & Smooth Walls',
        rationale: 'Upgrade stencil to Electroformed Nickel & match fine solder powder (Type 4/5) for >=85% transfer efficiency.',
        patch: {
          stencilThicknessMm: 0.1,
          apertureShape: 'Rounded Rectangle',
          cornerRadiusMm: 0.05,
          apertureWidthMm: 0.21,
          apertureLengthMm: 0.62,
          stencilTech: 'Electroformed Nickel',
          powderType: 'Auto',
        },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '3x3 Window-Pane 62% (PASS)',
        tSec: 183,
        chapterTitle: 'Act 4 · Step 3: QFN Outgassing Channels & 200x SPI Caliper',
        rationale: 'Segment QFN thermal pad into 3x3 window-pane at 62% coverage -> eliminates component float & cuts voids <10%.',
        useAfter: true,
      },
    ],
  },

  21: {
    title: '25/25 µm Ultra-HDI Subtractive Etch Undercut vs mSAP',
    role: 'PCB Fab / DFM',
    standard: 'IPC-6012F · UHDI mSAP',
    videoStatus: 'reallab',
    localVideoFile: '21_SMTInsider_UHDI_mSAP_vs_Subtractive_v2_9x16.mp4',
    ticket: {
      symptom: 'AOI open circuits, +9.6 Ω Z0 drift & 10.63 dB loss on 0.40 mm AI BGA escape traces routed at 25/25 µm.',
      rootCause: 'Acid etching 35 µm (1 oz) subtractive copper creates severe 72° trapezoidal undercut (2.3 µm top), rough foil teeth (Kr 1.89x), and UV-laser microvia deflection in coarse 2116 E-glass.',
      criticalFields: [
        { key: 'processNode', label: 'Fab Process Node', hint: 'Subtractive Etch vs mSAP (Modified Semi-Additive)' },
        { key: 'copperThickUm', label: 'Copper Thickness (µm)', hint: '35 µm (1 oz) vs 15 µm mSAP vertical plated wall' },
        { key: 'dielectricId', label: 'Build-Up Dielectric', hint: 'Coarse 2116 glass vs Glassless ABF GX92 / 1037 spread' },
        { key: 'bgaPitchMm', label: 'BGA Pitch (mm)', hint: '0.40 mm / 0.35 mm ultra-fine pitch escape' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (Sub 35 µm + 2116)',
        tSec: 0,
        chapterTitle: 'Act 1 · 500× Acid Open Circuit & 72° Undercut (+9.6 Ω)',
        rationale: '1 oz (35 µm) subtractive etch violates the 50 µm factory floor, collapsing top width to 2.3 µm and deflecting UV microvias in 2116 glass.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: '20 µm mSAP Seed Plating',
        tSec: 137,
        chapterTitle: 'Act 4 · ECO #1: 88° Vertical mSAP Walls (Glass WARN)',
        rationale: 'Switching to 20 µm mSAP snaps walls to 88°, cuts Z0 drift to +3.8 Ω & triples escape to 3 tracks/ch — yet coarse 2116 glass still flags laser-via warning.',
        patch: { processNode: 'msap', copperThickUm: 20 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '15 µm Smooth Seed + 1037',
        tSec: 173,
        chapterTitle: 'Act 4 · ECO #2: 15 µm mSAP Smooth Seed (Kr 1.23x)',
        rationale: 'Refining copper to 15 µm mSAP on spread 1037 glass shrinks Z0 drift to +1.9 Ω and saves ~4 dB vs subtractive 15 µm.',
        patch: { processNode: 'msap', copperThickUm: 15, dielectricId: 'glass_1037' },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '15 µm mSAP + ABF GX92 (PASS)',
        tSec: 189,
        chapterTitle: 'Act 4 · Rev B: Glassless ABF GX92 & 50 µm UV Via PASS',
        rationale: 'Glassless ABF GX92 + 15 µm mSAP delivers laser-straight 50 µm UV microvias, 8.10 dB loss, 3 tracks/ch (3L) & 0 warnings PASS.',
        useAfter: true,
      },
    ],
  },

  25: {
    title: '112G PAM4 SerDes Channel Budget, Laminate Loss & Via Stub Notch',
    role: 'Layout / SI-PI',
    standard: 'IEEE 802.3ck · OIF CEI-112G',
    videoStatus: 'reallab',
    localVideoFile: '25_SMTInsider_SerDes_112G_PAM4_Channel_v2_9x16.mp4',
    ticket: {
      symptom: '112G PAM4 4-level receiver eye completely closed @ 26.56 GHz Nyquist; 40 GHz VNA shows 54.5 dB IL (-26.0 dB over limit).',
      rootCause: 'Standard FR-4 (tanD 0.015), rough STD foil (Rq 1.4 µm, Huray K=2.25x), 28 mil un-backdrilled via stubs & 10 in reach.',
      criticalFields: [
        { key: 'protocolId', label: 'SerDes Standard', hint: '100G-CK (112G PAM4), PCIe Gen6, PCIe Gen5' },
        { key: 'tanDRef', label: 'Laminate Df (tanD)', hint: 'FR-4 ~0.015 vs Megtron 7/8 ~0.002' },
        { key: 'backdrilled', label: 'Via Backdrill', hint: 'Remove unused PTH stub to push 1/4-wave notch >50 GHz' },
        { key: 'viaStubMils', label: 'Via Stub Length (mil)', hint: 'Target <=6–8 mil residual stub for 112G PAM4' },
        { key: 'hurayRoughnessUm', label: 'Copper Roughness Rq (µm)', hint: 'STD 1.4 µm vs HVLP4 0.30 µm' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (FR-4 + 28 mil Stub)',
        tSec: 0,
        chapterTitle: 'Act 1 · 100 Ω in CAD — 54.5 dB VNA Eye Slammed Shut',
        rationale: 'Standard FR-4 (tanD 0.015), 10 in route, STD foil (1.4 µm, K=2.25x), un-backdrilled 28 mil stubs -> 54.5 dB (-26.0 dB FAIL).',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Backdrill Vias -> 6 mil Stub',
        tSec: 132,
        chapterTitle: 'Act 4 · ECO #1: 400x Backdrill 28 -> 6 mil (53.3 dB FAIL)',
        rationale: 'Controlled-depth backdrilling removes the unused copper stub -> via loss drops 66% (1.72->0.59 dB), yet FR-4 still fails at 53.3 dB.',
        patch: { backdrilled: true, viaStubMils: 6 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Megtron-Class + HVLP4 Foil',
        tSec: 151,
        chapterTitle: 'Act 4 · ECO #2: 1000x Megtron 7 + HVLP4 (28.9 dB, -0.4 dB!)',
        rationale: 'Upgrade to Dk 3.35 / tanD 0.002 + smooth HVLP4 foil (0.30 µm, K=1.35x) -> slashes -24.4 dB to 28.9 dB (-0.4 dB short at 10 in!).',
        patch: { backdrilled: true, viaStubMils: 6, erRef: 3.35, tanDRef: 0.002, hurayRoughnessUm: 0.3 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '5 mil · 8 in · 100 Ω (PASS)',
        tSec: 175,
        chapterTitle: 'Act 4 · Rev B: 23.4 dB (+5.1 dB PASS) & Split-Caliper',
        rationale: 'Widen trace to 5.0 mil (100 Ω Zdiff) and tighten reach 10->8 in -> 23.4 dB (+5.1 dB margin, RL 24.3 dB, 12.2 in max reach PASS!).',
        useAfter: true,
      },
    ],
  },

  26: {
    title: '2D EM Field Solver — LPI Solder Mask Drop & Trapezoidal Etch TDR Failure',
    role: 'Layout / SI-PI',
    standard: 'IPC-6012F +/-10% · 2D Laplace PDE',
    videoStatus: 'reallab',
    localVideoFile: '26_SMTInsider_2D_EM_Field_Solver_Impedance_v2_9x16.mp4',
    ticket: {
      symptom: '1D handbook formula promises 51.6 Ω (~100 Ω diff, 0 DRC), yet fab TDR coupon crashes to 74.23 Ω (-25.8% FAIL, -14.8% reflection, RL 16.6 dB).',
      rootCause: 'Thick 2.2 mil LPI solder mask (Er 4.2) floods the narrow 4.5 mil differential valley (+46% capacitance, -15.3 Ω drop) combined with tall 2.1 mil heavy outer copper sidewalls.',
      criticalFields: [
        { key: 'solderMaskMils', label: 'LPI Mask Thickness (mil)', hint: 'Thick >=2 mil mask floods tight gaps; target 0.6–0.9 mil uniform' },
        { key: 'erSolderMask', label: 'LPI Mask Dk (Er)', hint: 'Standard epoxy ~4.0–4.2 vs Low-Dk LPI ~3.1–3.4' },
        { key: 'etchAngleDeg', label: 'Trapezoidal Etch Angle (°)', hint: 'Acid etch produces 68–75° sidewalls (not ideal 90° rectangles)' },
        { key: 'copperThickMils', label: 'Outer Copper Plating (mil)', hint: '2 oz (2.1 mil) boosts odd-mode coupling vs 1 oz (1.4 mil)' },
        { key: 'widthMils', label: 'Base Trace Width W (mil)', hint: 'Retune W & S directly in the 2D Laplace PDE solver' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (2.2 mil LPI · 2 oz)',
        tSec: 0,
        chapterTitle: 'Act 1 · 100 Ω in CAD — 74.2 Ω TDR Coupon Crash!',
        rationale: '8.6/4.5 mil pair, 2.1 mil outer Cu, 2.2 mil LPI mask (Er 4.2) floods the center valley -> 74.23 Ω (-25.8% FAIL, RL 16.6 dB).',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Thin 0.8 mil Low-Dk (3.3) LPI',
        tSec: 145,
        chapterTitle: 'Act 4 · ECO #1: 400x Thin 0.8 mil Low-Dk LPI (82.2 Ω FAIL)',
        rationale: 'Tighten LPI mask spec to 0.8 mil Low-Dk 3.3 -> Er_eff drops 3.58->2.92 and Zdiff climbs +8.0 Ω to 82.24 Ω (still -17.8% FAIL!).',
        patch: { solderMaskMils: 0.8, erSolderMask: 3.3 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '72° Trapezoid + 6.5 mil Gap',
        tSec: 169,
        chapterTitle: 'Act 4 · ECO #2: 500x 72° Etch + 6.5 mil Gap (85.5 Ω)',
        rationale: 'Model real 72° trapezoidal etch and widen gap 4.5->6.5 mil -> odd-mode coupling kC drops in half (0.197->0.098), Zdiff hits 85.48 Ω.',
        patch: { solderMaskMils: 0.8, erSolderMask: 3.3, etchAngleDeg: 72, spacingMils: 6.5 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '1 oz · W=7.0 · S=6.5 (100 Ω PASS)',
        tSec: 186,
        chapterTitle: 'Act 4 · Rev B: 100.0 Ω Bullseye (RL 60 dB) & Split-Caliper',
        rationale: 'Switch outer layer to 1 oz (1.4 mil) Cu, slim width to 7.0 mil, hold 6.5 mil gap @ 75° -> 99.96 Ω (-0.04% PASS, RL 60.0 dB, 0.02% reflection!).',
        useAfter: true,
      },
    ],
  },

  19: {
    title: 'Low-Tg FR-4 Z-Axis CTE Via Barrel Cracking During 260 °C Reflow',
    role: 'Reliability / FA',
    standard: 'IPC-4101/126 · IPC-TM-650 IST',
    videoStatus: 'reallab',
    localVideoFile: '19_SMTInsider_PCB_Z_CTE_Tg_Via_Cracking_9x16.mp4',
    ticket: {
      symptom: 'Intermittent open nets after 260 °C lead-free reflow; IST resistance jumps +14% (barrel fracture).',
      rootCause: 'Standard Tg 130 °C FR-4 (/21) expands rapidly above Tg across 93 mil thickness, shearing copper via barrels.',
      criticalFields: [
        { key: 'selectedLaminateId', label: 'IPC-4101 Laminate', hint: 'IPC-4101/21 (130 °C) vs /126 (180 °C high-Tg)' },
        { key: 'boardThicknessMils', label: 'Board Thickness (mil)', hint: 'Thicker boards accumulate higher Z-axis strain' },
        { key: 'reflowTempC', label: 'Peak Reflow Temp (°C)', hint: 'SAC305 lead-free peak is typically 250–260 °C' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (Std FR-4 /21)',
        tSec: 0,
        chapterTitle: 'Act 1 · 1000x Via Barrel Open @ 260 °C Reflow',
        rationale: 'Standard Tg 130 °C FR-4 (/21) hits 4.63% Z-expansion across 93 mil thickness -> +14% IST barrel crack.',
        patch: {},
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'High-Tg /126 (180 °C PASS)',
        tSec: 141,
        chapterTitle: 'Act 4 · 1000x IPC-TM-650 High-Tg /126 & Class 3 Caliper',
        rationale: 'Upgrade to IPC-4101/126 High-Tg 180 °C -> Z-expansion drops to 2.54% & IST drift stays <=2.0% PASS.',
        useAfter: true,
      },
    ],
  },
  18: {
    title: 'Dynamic Flex Circuit Copper Fatigue (ED vs RA Foil & Bend Radius)',
    role: 'Reliability / FA',
    standard: 'IPC-2223F · IPC-6013E',
    videoStatus: 'reallab',
    localVideoFile: '18_SMTInsider_Flex_RigidFlex_Fatigue_v2_9x16.mp4',
    ticket: {
      symptom: 'Dynamic hinge flex cracks open after ~400 fold cycles in product life test.',
      rootCause: '2L Acrylic stackup using brittle ED copper bent to R=1.5 mm exceeds IPC-2223 dynamic bend & strain limits.',
      criticalFields: [
        { key: 'copperFoilType', label: 'Copper Foil Grain', hint: 'RA (Rolled Annealed) is mandatory for Dynamic flex' },
        { key: 'bendRadiusMm', label: 'Bend Radius (mm)', hint: 'IPC-2223 Dynamic 1L requires >=100x thickness' },
        { key: 'adhesiveMode', label: 'Bondline System', hint: 'Adhesiveless polyimide minimizes thickness & strain' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (2L ED Acrylic)',
        tSec: 0,
        chapterTitle: 'Act 1 · 2L ED Copper Snaps Open in Dynamic Bend Rig',
        rationale: 'Brittle vertical columnar ED copper grains + 2L acrylic adhesive at R=1.5 mm crack under cyclic tension.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Switch ED -> RA Copper Foil',
        tSec: 112,
        chapterTitle: 'Act 4 · Step 1: 2000x Rolled-Annealed Horizontal Grain Foil',
        rationale: 'Replace ED copper with Rolled-Annealed (RA) horizontal-grain foil (3.5x higher ductility).',
        patch: { copperFoilType: 'RA' },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '1L Adhesiveless + R=5 mm PASS',
        tSec: 136,
        chapterTitle: 'Act 4 · Neutral Axis 1L Stackup + 2000x ED vs RA Caliper',
        rationale: 'Move copper onto the neutral axis (1L adhesiveless polyimide) and relax bend radius to R >= 5 mm -> >1M cycles PASS.',
        useAfter: true,
      },
    ],
  },
  17: {
    title: '1080 E-Glass Fiber Weave Intra-Pair Skew on PCIe Gen5 / PAM4',
    role: 'Layout / SI-PI',
    standard: 'IPC-4101 · PCIe Gen5 / 112G',
    videoStatus: 'reallab',
    localVideoFile: '17_SMTInsider_Fiber_Weave_Skew_PAM4_v2_9x16.mp4',
    ticket: {
      symptom: 'Random link training drops on 0.000 mil CAD length-matched PCIe Gen5 channels: 123.5 ps intra-pair skew (395% UI) slams the 32 GT/s eye shut.',
      rootCause: '0° parallel routing over 1-ply open-window 1080 E-glass hits half-pitch resonance (10.0 vs 21.3 mil), putting P over glass yarn (Dk 6.1) and N over resin (Dk 3.1).',
      criticalFields: [
        { key: 'glassStyle', label: 'Prepreg Glass Weave', hint: 'Open 1080 vs mechanically spread 1067 / 1078 / NE-1078' },
        { key: 'routeAngleDeg', label: 'Zig-Zag / Rotation (°)', hint: '8–12° routing averages glass & resin equally' },
        { key: 'plyCount', label: 'Prepreg Ply Count', hint: '2-ply cancels open resin window alignment' },
        { key: 'traceLengthIn', label: 'Channel Length (in)', hint: 'Skew accumulates linearly with parallel length' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (1x1080 @ 0°)',
        tSec: 0,
        chapterTitle: 'Act 1 · Backlit X-Ray & 500× 1080 Lump (123.5 ps FAIL)',
        rationale: '1-ply open 1080 E-glass @ 0° locks 10.0 mil pair pitch onto half yarn pitch (21.3 mil), injecting 123.53 ps skew (395% UI, 96% DSE risk).',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: '2-Ply 1080 @ 10° Zig-Zag',
        tSec: 169,
        chapterTitle: 'Act 4 · ECO #1: 2x1080 @ 10° Zig-Zag (6.72 ps WARN)',
        rationale: 'Adding 10° zig-zag (3.1 mm legs) + 2-ply drops skew 18x to 6.72 ps, yet still flashes amber WARN above the 4.0 ps PCIe Gen5 target.',
        patch: { routeAngleDeg: 10, plyCount: 2 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Spread 1067 @ 10° (1-Ply)',
        tSec: 196,
        chapterTitle: 'Act 4 · ECO #2: Mechanically Spread 1067 (1.43 ps PASS)',
        rationale: 'Mechanically spread 1067 glass flattens bundles to close resin voids (dDk 0.107), dropping skew to 1.43 ps inside green PASS margin.',
        patch: { glassStyle: '1067', routeAngleDeg: 10, plyCount: 1 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '2-Ply Spread 1067 @ 10° (PASS)',
        tSec: 214,
        chapterTitle: 'Act 4 · Rev B: 2x1067 Spread + 10° -> 0.97 ps (127x Drop)',
        rationale: '2-ply spread 1067 prepreg + 10° zig-zag achieves 0.97 ps worst-case skew (3.1% UI, dDk 0.073, 0% DSE risk) — a 127x reduction.',
        useAfter: true,
      },
    ],
  },
  16: {
    title: 'High-Speed Signal Via Layer Transition Without GND Return Vias',
    role: 'Layout / SI-PI',
    standard: 'IPC-TM-650 · 14 GHz Via Coax & Backdrill',
    videoStatus: 'reallab',
    localVideoFile: '16_SMTInsider_Return_Vias_Backdrill_v2_9x16.mp4',
    ticket: {
      symptom: '14 GHz SerDes transition erupts on near-field RF scan (+77.6 Ω inductive wall, 1.76 nH loop) and carves a -24 dB S21 notch at 26.2 GHz.',
      rootCause: 'Zero local GND stitching vias force return current across parallel planes while a 55 mil unused copper barrel stub below Layer 4 acts as a quarter-wave resonator.',
      criticalFields: [
        { key: 'stitchCount', label: 'GND Return Via Count', hint: 'Place 2–4 symmetrical return vias to form a coaxial cage' },
        { key: 'stitchRadiusMils', label: 'Return Via Distance (mil)', hint: 'Hold <= λ/20 (20.6 mil @ 14 GHz in Er=4.2 FR-4)' },
        { key: 'backdrillEnabled', label: 'Controlled-Depth Backdrill', hint: 'Drill away unused barrel stub down to <=8 mil residual' },
        { key: 'antiPadMils', label: 'Plane Anti-Pad Dia (mil)', hint: 'Size >= backdrill bit + 20 mil (38 mil min for 18 mil bit)' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (0 GND · 55 mil Stub)',
        tSec: 0,
        chapterTitle: 'Act 1 · 14 GHz H-Field Scan & 200× Stub X-Sec (1.76 nH FAIL)',
        rationale: 'Lone 8 mil signal via with 0 GND vias and a 55 mil stub yields 1.76 nH return inductance (+77.6 Ω bump) and a 26.2 GHz quarter-wave notch.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: '2 GND Vias @ 30 mil (No BD)',
        tSec: 158,
        chapterTitle: 'Act 4 · ECO #1: 2 Symmetric Return Vias @ 30 mil (0.30 nH WARN)',
        rationale: 'Adding 2 symmetric GND vias at 30 mil slashes loop inductance 5.9x (1.76 -> 0.30 nH), yet still warns above λ/20 (20.6 mil) with stub intact.',
        patch: { stitchCount: 2, stitchRadiusMils: 30, backdrillEnabled: false },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '4 Coax GND @ 20 mil (<=λ/20)',
        tSec: 179,
        chapterTitle: 'Act 4 · ECO #2: 4-Via Coaxial Cage @ 20 mil (0.18 nH, Stub WARN)',
        rationale: 'Tightening 4 coaxial GND vias to 20 mil satisfies strict λ/20 and cuts L_ret 9.8x to 0.18 nH (+8.1 Ω); only the 55 mil stub remains amber WARN.',
        patch: { stitchCount: 4, stitchRadiusMils: 20, backdrillEnabled: false },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '4 Coax @ 20 mil + 8 mil Backdrill (PASS)',
        tSec: 199,
        chapterTitle: 'Act 4 · Rev B: Controlled-Depth Backdrill + 200× Caliper (180 GHz PASS)',
        rationale: 'Backdrilling the 55 mil stub to 8 mil with a 38 mil antipad rockets stub resonance 6.9x from 26.2 to 180.0 GHz — 0 warnings, green PRE-CHECK OK.',
        useAfter: true,
      },
    ],
  },
  15: {
    title: '0.5 mm BGA Head-in-Pillow (HiP) & Stacked Microvia Thermal Stress',
    role: 'SMT / NPI Process',
    standard: 'IPC-7095 · IPC-WP-023 · IPC-2226A',
    videoStatus: 'interactive',
    localVideoFile: '15_SMTInsider_BGA_Head_in_Pillow_v3_9x16.mp4',
    ticket: {
      symptom: '0.5 mm BGA server boards pass 100% of 25 °C ICT & 2D X-ray yet fail thermally in the field; 55° 3D AXI & dye-and-pry confirm corner Head-in-Pillow + cracked 3-tier stacked microvias (Risk 100/100).',
      rootCause: 'High Z-CTE laminate (75 ppm/°C, 0.76% Z-strain) + 3-tier conformal stacked microvias + 6x lead-free reflows curl corner BGA balls off oxidized paste while snapping the stacked target-pad interface.',
      criticalFields: [
        { key: 'viaArrangement', label: 'Microvia Architecture', hint: 'Unstack 3-tier vertical columns into 2-tier Staggered microvias' },
        { key: 'stackedTiers', label: 'Microvia Tiers', hint: 'Cap vertical build-up at <=2 tiers per IPC-WP-023' },
        { key: 'fillType', label: 'Microvia Fill', hint: 'Solid Copper-Filled (Cu) VIPPO Type VII prevents resin/void fatigue' },
        { key: 'laminateCteZppm', label: 'Laminate Z-CTE (ppm/°C)', hint: 'Low Z-CTE filled resin (<=45 ppm/°C) cuts Z-strain 3.5x (0.76% -> 0.22%)' },
        { key: 'reflowCycles', label: 'Reflow Cycles (260 °C)', hint: 'Cap assembly + rework excursions at <=3 cycles with N2 inerting' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'As-Built (HiP + 3-Tier Stacked)',
        tSec: 0,
        chapterTitle: 'Act 1–2 · 260 °C Corner Warp & 500x Dual-Failure X-Sec',
        rationale: '0.5 mm BGA on CTE 75 ppm/°C laminate with 3-tier conformal stacked microvias & 6x reflows hits IPC-WP-023 Risk 100.0/100 and 0.76% Z-strain (CRITICAL).',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Drop to 2-Tier Epoxy Stacked',
        tSec: 169,
        chapterTitle: 'Act 4 · ECO #1: 2-Tier Epoxy VIPPO (Still AMBER WARN)',
        rationale: 'Eliminating the 3rd tier and plugging with epoxy drops IPC-WP-023 Risk from 100.0 to 55.4/100 — still AMBER WARN because stacked epoxy interfaces require IST qualification.',
        patch: { stackedTiers: 2, viaArrangement: 'Stacked', fillType: 'Epoxy-Filled (VIPPO)' },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '2-Tier Staggered Copper-Filled',
        tSec: 184,
        chapterTitle: 'Act 4 · ECO #2: Staggered Cu-Filled VIPPO (Risk 23.6)',
        rationale: 'Unstacking into 2-tier Staggered solid Copper-Filled (Cu) microvias (AR 0.75:1) slashes IPC-WP-023 Risk 4.2x from 100.0 to 23.6/100 (PASS), though CTE 75 still induces 0.76% warpage strain.',
        patch: { stackedTiers: 2, viaArrangement: 'Staggered', fillType: 'Copper-Filled (Cu)' },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'Low-CTE 40 + 3x N2 Reflow (PASS)',
        tSec: 208,
        chapterTitle: 'Act 4 · Rev B + 500x Split-Caliper Proof (Risk 6.0)',
        rationale: 'Low Z-CTE 40 ppm/°C filled laminate + <=3 reflows with N2 inerting cuts Z-strain 3.5x (0.76% -> 0.22%) and drops IPC-WP-023 Risk 16.7x to 6.0/100 — fully coalesced SAC305 + VIPPO Type VII PASS.',
        useAfter: true,
      },
    ],
  },
  14: {
    title: '28 GHz Skin-Effect & Copper Surface Roughness Loss (STD vs HVLP4)',
    role: 'Layout / SI-PI',
    standard: 'Huray Snowball Model · IEEE',
    videoStatus: 'reallab',
    localVideoFile: '14_SMTInsider_Copper_Roughness_HVLP4_v2_9x16.mp4',
    ticket: {
      symptom: 'Measured 40 GHz VNA insertion loss on an 8-inch 28 GHz microstrip plunges to -35.02 dB — 11.9 dB worse than Hammerstad-Bekkedahl predicted and nearly triple a 12 dB link budget.',
      rootCause: 'At 28 GHz & 42 °C skin depth collapses to 0.412 µm (leaving 98.8% of 1 oz copper idle), forcing RF current through jagged 2.2 µm STD anchor teeth & clustered Huray copper snowballs (a = 0.95 µm, SR = 3.4 -> K_SR = 4.34x, α_c = 2.74 dB/in).',
      criticalFields: [
        { key: 'rqUm', label: 'Copper Roughness Rq (µm)', hint: 'STD 2.2 µm vs RTF 1.1 µm vs HVLP4 0.28 µm' },
        { key: 'huraySurfaceRatio', label: 'Huray Surface Ratio SR', hint: 'STD 3.4 (K_SR 4.34x) -> RTF 2.2 -> HVLP4 1.35 (K_SR 1.39x)' },
        { key: 'tanD', label: 'Dielectric tanD (Df)', hint: 'Pair smooth HVLP4 foil with low-Df <= 0.004 resin together' },
        { key: 'roughnessModel', label: 'Roughness Model', hint: 'Always use Huray >10 GHz (Hammerstad saturates at 2x ceiling)' },
      ],
    },
    ecoSteps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'STD 2.2 µm + FR-4 Df 0.016 (-35.02 dB)',
        tSec: 0,
        chapterTitle: 'Act 1 · 40 GHz VNA Launch & 5000x STD Snowballs (-35.02 dB)',
        rationale: 'STD ED foil (Rq 2.2 µm, a 0.95 µm, SR 3.4) drives Huray K_SR = 4.34x at δ = 0.412 µm (α_c = 2.74, α_d = 1.64, α_tot = 4.38 dB/in -> -35.02 dB across 8 inches). Hammerstad saturates at 1.98x and misses by 11.9 dB.',
        overrides: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Switch to RTF Foil (Rq 1.1 µm)',
        tSec: 243,
        chapterTitle: 'Act 4 · ECO #1: RTF Foil (-26.37 dB, Still FAIL)',
        rationale: 'Reverse-Treated Foil (Rq 1.1 µm, a 0.55 µm, SR 2.2) drops Huray K_SR from 4.34x -> 2.63x and recovers +8.65 dB (-26.37 dB across 8 in), but still exceeds the 12 dB link budget by 14.4 dB.',
        overrides: { rqUm: 1.1, hurayRadiusUm: 0.55, huraySurfaceRatio: 2.2 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Upgrade to HVLP4 (Rq 0.28 µm)',
        tSec: 264,
        chapterTitle: 'Act 4 · ECO #2: HVLP4 Foil (-20.12 dB · Df = 65% Bottleneck)',
        rationale: 'Hyper Very Low Profile HVLP4 (Rq 0.28 µm, a 0.20 µm, SR 1.35) cuts Huray K_SR 3.1x to 1.39x and drops α_c from 2.74 -> 0.88 dB/in (+14.90 dB gain), exposing standard FR-4 Df 0.016 as 65% of remaining loss.',
        overrides: { rqUm: 0.28, hurayRadiusUm: 0.2, huraySurfaceRatio: 1.35 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'HVLP4 + Low-Df 0.004 (-10.30 dB PASS)',
        tSec: 293,
        chapterTitle: 'Act 4 · Rev B + 5000x Split-Caliper Proof (+24.72 dB Gain)',
        rationale: 'Pairing HVLP4 (Rq 0.28 µm, K_SR 1.39x) with Low-Df 0.004 laminate cuts α_d 4x (1.64 -> 0.41 dB/in) and total loss 3.4x (4.38 -> 1.29 dB/in), recovering +24.72 dB to -10.30 dB across 8 inches (<= 12 dB budget PASS).',
        useAfter: true,
      },
    ],
  },
  13: {
    title: 'Differential & Parallel Bus Crosstalk: Why 3W Fails Without 3H',
    role: 'Layout / SI-PI',
    standard: 'IPC-2141A · Coupled Lines',
    videoStatus: 'interactive',
    localVideoFile: '13_v2_SMTInsider_Crosstalk_3W_vs_3H_v2_9x16.mp4',
    ticket: {
      symptom: '3.3V high-speed 4" bus passes 3W spacing DRC with 0 errors yet blasts 355.9 mV NEXT (-19.3 dB) & 368.9 mV FEXT (-19.0 dB) onto victim lines.',
      rootCause: 'Tall 12 mil dielectric height H spreads fringe E-fields laterally (S/H = 0.83H — neighbor is closer than GND!); inhomogeneous microstrip air+FR4 makes kL > kC so FEXT grows linearly with length.',
      criticalFields: [
        { key: 'heightMils', label: 'Dielectric Height H (mil)', hint: 'Shrink prepreg H FIRST (12 -> 4.5 mil cuts XTALK ~4x before adding 1 mil of gap)' },
        { key: 'spacingMils', label: 'Trace Spacing S (mil)', hint: 'Enforce S >= 3H–4H edge-to-edge (18 mil = 4.0H on 4.5 mil prepreg)' },
        { key: 'widthMils', label: 'Trace Width W (mil)', hint: 'Re-tune W (5 -> 7.5 mil) to hit bullseye 99.8 Ω Zdiff (-0.2%)' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: '3W on H=12m (0.83H FAIL)',
        tSec: 0,
        chapterTitle: 'Act 1 · 356 mV NEXT & 369 mV FEXT + Near-Field Scan',
        rationale: 'W=5 mil, S=10 mil (3W rule) on tall H=12 mil gives S/H = 0.83H -> NEXT 355.9 mV (10.8%), FEXT 368.9 mV (11.2%), Zdiff 151.2 Ω (+51.2%) FAIL.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Widen Gap S=18m on H=12m',
        tSec: 241,
        chapterTitle: 'Act 4 · ECO #1: Widen Gap Alone (+80% Width, Still FAIL!)',
        rationale: 'Widening gap S=10->18 mil on the same tall 12 mil stackup wastes 80% routing width yet only reaches 1.5H -> NEXT 187.6 mV, FEXT 194.5 mV, Zdiff worsens to 167.9 Ω FAIL.',
        patch: { spacingMils: 18 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Shrink H=4.5m (Same S=10m)',
        tSec: 261,
        chapterTitle: 'Act 4 · ECO #2: Crush H=12->4.5 mil First (3.8x Drop!)',
        rationale: 'Shrinking dielectric height H=12->4.5 mil (W=7.5 mil) WITHOUT widening the tight 10 mil gap jumps to 2.22H -> NEXT plunges 3.8x to 93.8 mV, FEXT 101.9 mV, Zdiff snaps to 95.2 Ω PASS.',
        patch: { heightMils: 4.5, widthMils: 7.5, spacingMils: 10 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'H=4.5m + S=18m (4.0H PASS)',
        tSec: 282,
        chapterTitle: 'Act 4 · Rev B: 4.0H Gap (21x Quieter, 99.8 Ω) & 200x Caliper',
        rationale: 'Combining 4.5 mil prepreg with 18 mil (4.0H) spacing collapses NEXT 21x to 17.0 mV (-45.7 dB), FEXT 20x to 18.5 mV, and nails 99.77 Ω Zdiff (-0.23% bullseye)!',
        useAfter: true,
      },
    ],
  },
  12: {
    title: 'MLCC Class-II X5R/X7R DC Bias Capacitance Derating (-80% Loss)',
    role: 'Layout / SI-PI',
    standard: 'EIA Class II Dielectric Physics',
    videoStatus: 'reallab',
    localVideoFile: '12_SMTInsider_MLCC_DC_Bias_Derating_v2_9x16.mp4',
    videoDurationSec: 384,
    ticket: {
      symptom: '5.0V buck output ripple explodes to 149.1 mVpp (6.8x higher than SPICE predicted 22 mVpp) despite populating a nominal 10 µF 0402 X5R capacitor.',
      rootCause: '5.0V DC across ultra-thin 1.0 µm 0402 BaTiO₃ ceramic creates a 5.0 MV/m electric field that locks 80% of ferroelectric dipoles rigid, collapsing C_eff from 10.0 to 2.0 µF and spiking |Z(1 MHz)| 6.8x to 74.55 mΩ.',
      criticalFields: [
        { key: 'capVal', label: 'Effective Capacitance (µF)', hint: 'Read manufacturer C(V_DC) bias curve at actual rail voltage — upsize case volume (0402 -> 0805) first!' },
        { key: 'indVal', label: 'Mounting ESL (nH)', hint: 'Use twin adjacent GND vias directly beside pads to cut ESL (0.8 -> 0.5 nH)' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: '0402 10µF 6.3V X5R (2.0 µF FAIL)',
        tSec: 0,
        chapterTitle: 'Act 1–3 · 149 mVpp Scope + 500x BaTiO3 Dipole Lock + 3 Traps',
        rationale: 'Under 5V bias, 0402 10 µF 6.3V X5R retains only 2.0 µF (-80%) with 0.8 nH ESL -> Xc = 79.58 mΩ, |Z(1 MHz)| = 74.55 mΩ (6.8x over SPICE), f0 = 3.98 MHz, 149.1 mVpp FAIL.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Trap: 0402 10µF 16V X5R (2.8 µF)',
        tSec: 228,
        chapterTitle: 'Act 4 · ECO #1 Trap: Higher V-Rating in Same 0402 Case Still Fails!',
        rationale: 'Bumping rated voltage 6.3V -> 16V inside the SAME tiny 0402 case barely nudges C_eff to 2.8 µF (-72%) -> Xc = 56.84 mΩ, |Z| = 51.81 mΩ, 103.6 mVpp STILL FAIL (volume sets E-field, not label!).',
        patch: { capVal: 2.8, indVal: 0.8 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Upsize: 0805 10µF 16V X7R (7.8 µF)',
        tSec: 244,
        chapterTitle: 'Act 4 · ECO #2: 6x Case Volume Cuts E-Field 3x (-79% |Z|!)',
        rationale: 'Upsizing physical case to 0805 10 µF 16V X7R (6x dielectric volume, ~3x thicker layers) jumps real C_eff nearly 4x to 7.8 µF (0.7 nH ESL) -> |Z| plunges 79% to 16.01 mΩ (32.0 mVpp).',
        patch: { capVal: 7.8, indVal: 0.7 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '0805 22µF 16V X7R + 2x Via (PASS)',
        tSec: 265,
        chapterTitle: 'Act 4 · Rev B PASS (-11.5x |Z|) & 500x Split-Caliper Proof',
        rationale: '0805 22 µF 16V X7R soft-termination + twin low-ESL ground vias delivers 16.5 µF effective @ 5V & 0.5 nH ESL -> Xc = 9.65 mΩ, |Z| = 6.50 mΩ (11.5x drop!), 13.0 mVpp PASS.',
        useAfter: true,
      },
    ],
  },
  11: {
    title: '0402 / 0201 Chip Tombstoning & IPC-7351B Land Pattern Balance',
    role: 'SMT / NPI Process',
    standard: 'IPC-7351B · SAC305 Reflow',
    videoStatus: 'reallab',
    localVideoFile: '11_SMTInsider_Tombstoning_Thermal_Relief_v2_9x16.mp4',
    videoDurationSec: 356,
    ticket: {
      symptom: '3.8% of 0402 passives snap 90° upright (tombstone) during SAC305 convection reflow despite 0 Gerber DRC errors.',
      rootCause: 'Direct solid GND copper flood holds Pad 2 18 °C colder (208 °C vs 226 °C) at 217 °C liquidus while oversized IPC-7351B Level M pads (0.65×0.76 mm, 0.494 mm²) add +74% excess solder wetting torque.',
      criticalFields: [
        { key: 'densityLevel', label: 'IPC-7351B Density Level', hint: 'Level N (Nominal) or L trims Z_max & heel torque vs oversized Level M' },
        { key: 'fabTolMm', label: 'PCB Fab Tolerance (mm)', hint: 'Tighter 0.08 mm LDI etching shrinks RSS pad allowance' },
        { key: 'placeTolMm', label: 'SMT Placement Tol (mm)', hint: '0.05 mm modern mounter cuts 0402 pad area -42.5% (0.494 -> 0.284 mm²)' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'Level M + Solid GND Flood (3.8% FAIL)',
        tSec: 0,
        chapterTitle: 'Act 1–3 · AOI/217 °C FLIR + 300× IPC-TM-650 Lift + 3 Traps',
        rationale: 'IPC-7351B Level M (CAPC1008X55M) with loose 0.15/0.10 mm tolerances produces Z_max 1.76 mm and 0.494 mm² pads (+74% paste), while a solid GND flood creates an 18 °C / 1.8 s melt lag across 217 °C liquidus.',
        useBefore: true,
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Level N Nominal + 4-Spoke Relief (-27% Area)',
        tSec: 224,
        chapterTitle: 'Act 4 · ECO #1: IPC-7351B Level N + 5 mil 4-Spoke Relief',
        rationale: 'Switching to IPC-7351B Level N (CAPC1008X55N) trims Z_max 1.76 -> 1.56 mm and pad area 0.494 -> 0.363 mm² (-26.5%), while adding symmetrical 4-spoke thermal relief collapses delta-T from 18 °C to 2.5 °C.',
        overrides: { densityLevel: 'N' },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'Level N + 0.08/0.05 Tol + Soak (<50 PPM PASS)',
        tSec: 244,
        chapterTitle: 'Act 4 · Rev B + 200× AOI Split-Caliper Proof (-42.5% Area)',
        rationale: 'Tightening RSS tolerances to 0.08 mm fab / 0.05 mm placement locks Z_max 1.48 mm (-16%), G_min 0.50 mm (+9%), and compact 0.49×0.58 mm pads (0.284 mm², -42.5% area) with 4-spoke relief + 60 s soak -> dT < 1.0 °C, <50 PPM.',
        useAfter: true,
      },
    ],
  },
  10: {
    title: 'IEC 61000-4-2 ESD TVS Diode 10 mm T-Stub Inductance Overshoot',
    role: 'EMC & HV Safety',
    standard: 'IEC 61000-4-2 · L*dI/dt',
    videoStatus: 'reallab',
    localVideoFile: '10_SMTInsider_ESD_TVS_Stub_v2_9x16.mp4',
    videoDurationSec: 217,
    ticket: {
      symptom: 'USB-C PHY IC dies instantly during 8 kV IEC 61000-4-2 contact ESD testing (292.3 V peak = 11.7× over 25 V silicon max) even though a 5V TVS diode sits on the schematic.',
      rootCause: '30 A / 0.8 ns strike (37.5 A/ns) across a 10 mm T-stub (W=6 mil, H=18 mil -> 0.582 nH/mm, 5.82 nH) + 1 lonely GND via (1.20 nH) + SOT-23 package (0.45 nH) = 7.47 nH -> +280.3 V L*dI/dt blast before the 12 V TVS clamps.',
      criticalFields: [
        { key: 'heightMils', label: 'Return Plane Height H (mil)', hint: 'Drop L1-to-L2 GND height from 18 mil to 5 mil to slash trace L/mm by 50% (0.582 -> 0.290 nH/mm)' },
        { key: 'widthMils', label: 'Trace Width W (mil)', hint: 'Match 50 Ω impedance (W=9 mil, H=5 mil -> 48.50 Ω, -3.0%) with zero T-stub branching' },
        { key: 'freqMHz', label: 'Transient Bandwidth (MHz)', hint: '0.8 ns IEC 61000-4-2 edge carries >1000 MHz harmonic energy' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'W=6m, H=18m, 10mm T-Stub (292.3 V FAIL)',
        tSec: 0,
        chapterTitle: 'Act 1–3 · 8 kV Arc Macro + 100× T-Stub + 5000× SEM Crater & 3 Traps',
        rationale: 'Rev A (W=6 mil, H=18 mil, 10 mm T-stub + 1 long GND via + SOT-23) gives Z0 = 102.58 Ω (+105.2% FAIL), 0.582 nH/mm (14.79 nH/in), L_tot = 7.47 nH -> +280.3 V L*dI/dt -> 292.3 V peak blasts straight through 25 V PHY silicon.',
        useBefore: true,
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'W=9m on H=18m (268.2 V — STILL FAIL!)',
        tSec: 136,
        chapterTitle: 'Act 4 · ECO #1 Trap: Widening Trace on Tall H=18 mil Still Fails',
        rationale: 'Widening trace to W=9 mil while keeping tall H=18 mil dielectric only trims L/mm from 0.582 to 0.518 nH/mm (Z0 = 89.94 Ω, +79.9%); L_tot = 6.83 nH still fires 268.2 V into the PHY.',
        patch: { widthMils: 9, heightMils: 18 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'H=5m L2 GND + 3mm Stub (48.5 Ω, 70.9 V WARN)',
        tSec: 149,
        chapterTitle: 'Act 4 · ECO #2: Thin 5 mil L2 GND Halves L/mm (3 mm Stub Still >25 V)',
        rationale: 'Bringing solid L2 GND up to H=5 mil cuts trace inductance 50% to 0.290 nH/mm (7.37 nH/in) and nails 50 Ω impedance (48.50 Ω, -3.0%), yet even a short 3 mm stub + 2 vias (1.57 nH) still spikes to 70.9 V (>25 V max).',
        patch: { widthMils: 9, heightMils: 5 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '0mm Flow-Thru DFN + 4 GND Vias (22.1 V PASS)',
        tSec: 163,
        chapterTitle: 'Act 4 · Rev B + 100× Split-Caliper (292.3 V -> 22.1 V, -13.2×)',
        rationale: 'Zero-stub inline flow-through DFN TVS right on the W=9 mil / H=5 mil 48.50 Ω line + 4 adjacent stitched GND vias slashes total inductance 27.7× (7.47 -> 0.27 nH) and drops clamping peak 13.2× to 22.1 V (< 25 V PASS).',
        useAfter: true,
      },
    ],
  },
  9: {
    title: '0.5 mm BGA Open Via-in-Pad Solder Wicking vs Type VII VIPPO',
    role: 'SMT / NPI Process',
    standard: 'IPC-4761 Type VII · IPC-2226A · IPC-WP-023',
    videoStatus: 'reallab',
    localVideoFile: '09_SMTInsider_BGA_VIPPO_v2_9x16.mp4',
    videoDurationSec: 224,
    ticket: {
      symptom: '100% optical AOI pass, yet 160 kV X-ray reveals 38% hollow BGA solder balls (>25% IPC-A-610 max) and intermittent hot opens after 6× 260 °C reflow.',
      rootCause: 'Open unfilled microvias inside 0.26 mm BGA pads wick liquid SAC305 down the hollow barrel, while tall AR 1.10:1 stacked microvias crack at the target pad interface (IPC-WP-023 Risk 100/100).',
      criticalFields: [
        { key: 'fillType', label: 'Via Fill Process', hint: 'Mandate IPC-4761 Type VII Electrolytic Cu-Fill & <= 5 um Planarized Cap' },
        { key: 'viaArrangement', label: 'Stacking Strategy', hint: 'Staggered 1-tier microvias slash IPC-WP-023 thermal fatigue risk 14.1x' },
        { key: 'buildupDielMm', label: 'Build-Up Dielectric (mm)', hint: 'Hold <= 0.075 mm so laser Aspect Ratio stays <= 0.80:1 (AR 0.75:1)' },
        { key: 'laminateCteZppm', label: 'Laminate Z-CTE (ppm/°C)', hint: 'Low-CTE 45 ppm laminate cuts Z-axis strain in half (0.61% -> 0.30%)' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: 'Open Stacked AR 1.10 (38% Void · Risk 100)',
        tSec: 0,
        chapterTitle: 'Act 1 · 100% AOI Pass — 38% Hollow BGA X-Ray Shock',
        rationale: 'Unfilled 0.10 mm via-in-pad on 0.11 mm dielectric (AR 1.10:1, 3-tier stacked, CTE 65 ppm) wicks 38% solder down the barrel and hits IPC-WP-023 Risk 100.0/100 FAIL.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Cheap Epoxy Plug Stacked (Risk 72.2 FAIL)',
        tSec: 137,
        chapterTitle: 'Act 4 · ECO #1 Trap: Epoxy Plug -32 um Dimple + Stacked Risk 72.2',
        rationale: 'Non-planarized epoxy plug shrinks into a -32 um concave dimple (trapping 19% flux voids) and stacked AR 0.96:1 still carries IPC-WP-023 Risk 72.2/100 HIGH ALERT.',
        patch: { microviaDiamMm: 0.12, microviaPadMm: 0.24, buildupDielMm: 0.115, fillType: 'Epoxy-Filled', viaArrangement: 'Stacked', stackedTiers: 2, laminateCteZppm: 65, reflowCycles: 6 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: 'Cu-Filled AR 0.75 Stacked (Risk 17.5 WARN)',
        tSec: 151,
        chapterTitle: 'Act 4 · ECO #2: Solid Cu-Fill + 0.075 mm Diel (Still 2-Tier Stacked)',
        rationale: 'Electrolytic Cu-fill with thin 0.075 mm dielectric (AR 0.75:1) stops wicking (<4% voids) and drops risk to 17.5/100, yet 2-tier stacked pads still concentrate thermal stress.',
        patch: { microviaDiamMm: 0.10, microviaPadMm: 0.22, buildupDielMm: 0.075, fillType: 'Copper-Filled (Cu)', viaArrangement: 'Stacked', stackedTiers: 2, laminateCteZppm: 55, reflowCycles: 3 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: 'Staggered Type VII Cu-VIPPO (3% Void · Risk 7.1)',
        tSec: 164,
        chapterTitle: 'Act 4 · Rev B + 400x Split-Caliper (38% -> 3% Void · -14.1x Risk)',
        rationale: 'Staggered IPC-4761 Type VII Cu-filled & planarized (<3 um cap) VIPPO with 0.075 mm dielectric (AR 0.75:1) and 45 ppm low-CTE laminate cuts voiding to 3% and WP-023 Risk 14.1x to 7.1/100 PASS.',
        useAfter: true,
      },
    ],
  },
  8: {
    title: '400 Vrms High-Voltage Creepage Breakdown & Milled Air Slots',
    role: 'EMC & HV Safety',
    standard: 'IEC 60664-1 · IEC 62368-1',
    videoStatus: 'reallab',
    localVideoFile: '08_SMTInsider_HV_Creepage_v2_9x16.mp4',
    videoDurationSec: 393,
    ticket: {
      symptom: '400 Vrms Reinforced barrier passes 4.0 mm Air Clearance (>3.0 mm) yet flashes over with carbonized surface tracking during the 4.0 kV UL/TÜV Hi-Pot test.',
      rootCause: 'Standard Group IIIa FR-4 (CTI 175–399 V) requires 8.00 mm Reinforced Creepage (2× Basic) under IEC 60664-1 PD2, and standard LPI solder mask earns 0 mm credit.',
      criticalFields: [
        { key: 'workingVoltageVrms', label: 'Working Voltage (Vrms)', hint: 'Continuous RMS working voltage across barrier' },
        { key: 'conductorGapMm', label: 'Copper-to-Copper Gap (mm)', hint: 'Widening to 6.5 mm also clears 5000 m altitude (4.44 mm req)' },
        { key: 'materialGroup', label: 'CTI Material Group', hint: 'Group I (CTI >= 600) halves required creepage (8.0 -> 4.0 mm)' },
        { key: 'barrierType', label: 'Physical Barrier', hint: 'Air Slot >= 1.5–2.0 mm (> IEC X) detours creepage to 12.97 mm' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: '4.0 mm Bare FR-4 Group IIIa (-50% FAIL)',
        tSec: 0,
        chapterTitle: 'Act 1–3 · 4 kV Hi-Pot Arc + 300× CTI Tracking + 3 HV Traps',
        rationale: '4.00 mm bare gap on Group IIIa FR-4 passes Air Clearance (4.00 / 3.00 mm) at 2000 m, but fails Reinforced Surface Creepage by -50% (4.00 / 8.00 mm) because LPI solder mask adds 0 mm IEC credit.',
        useBefore: true,
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: '+ 2.0×16 mm CNC Air Slot (Crp 12.20 mm)',
        tSec: 228,
        chapterTitle: 'Act 4 · ECO #1: 2.0×16 mm CNC Air Slot (+8.20 mm Creepage)',
        rationale: 'Milling a 2.0 mm wide air slot (> IEC PD2 dimension X = 1.0 mm) extending 5 mm past pad ends forces surface tracking to detour around the slot, raising creepage 4.00 -> 12.20 mm (PASS @ 2000 m, but 4.00 mm Clearance still fails 4.44 mm @ 5000 m).',
        overrides: { barrierType: 'Air Slot (Through-Cutout)', slotWidthMm: 2.0, slotLengthMm: 16 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '6.5 mm Gap + Group I CTI >= 600 (5000 m OK)',
        tSec: 260,
        chapterTitle: 'Act 4 · ECO #2: 6.5 mm Gap + Group I Laminate (Req 8 -> 4 mm)',
        rationale: 'Widening physical gap to 6.5 mm clears even 5000 m altitude (6.50 / 4.44 mm, k_alt=1.48x), while upgrading to Group I (CTI >= 600) cuts required creepage in half (8.00 -> 4.00 mm) with 12.97 mm actual creepage.',
        overrides: { materialGroup: 'I', conductorGapMm: 6.5, barrierType: 'Air Slot (Through-Cutout)', slotWidthMm: 2.0, slotLengthMm: 16 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '+ IEC 60664-3 Conformal Coat PD1 (+332% PASS)',
        tSec: 282,
        chapterTitle: 'Act 4 · Rev B + 100× Split-Caliper Proof (12.97 / 3.00 mm PASS)',
        rationale: 'Adding qualified IEC 60664-3 conformal coating drops microenvironment to PD1 (clamped at 3.00 mm clearance floor), delivering 6.50 mm Clearance (+117%) and 12.97 mm Creepage (+332% CERTIFIED PASS, 0 warnings).',
        useAfter: true,
      },
    ],
  },
  6: {
    title: '4.5W QFN32 Over-Temperature & Thermal Via Array Sizing',
    role: 'Layout / SI-PI',
    standard: 'JEDEC JESD51 · Thermal Vias',
    videoStatus: 'companion',
    localVideoFile: '06_SMTInsider_Thermal_Pad_9x16.mp4',
    ticket: {
      symptom: 'QFN power IC enters thermal shutdown (Tj > 135 °C) in 25 °C ambient with zero airflow.',
      rootCause: 'Only 2 thermal vias under the exposed pad bottleneck heat transfer to bottom/internal copper planes.',
      criticalFields: [
        { key: 'thermalViaCount', label: 'Thermal Via Count', hint: 'Target 4x4 (16 vias) stitched to inner/bottom planes' },
        { key: 'viaDrillMils', label: 'Via Drill Dia (mil)', hint: '10–12 mil drill maximizes copper barrel cross-section' },
        { key: 'powerWatts', label: 'Package Dissipation (W)', hint: 'Worst-case continuous power loss' },
      ],
    },
  },
  5: {
    title: 'High-Current PDN Target Impedance & MLCC Anti-Resonance Peaks',
    role: 'Layout / SI-PI',
    standard: 'PDN Impedance Z_target(f)',
    videoStatus: 'companion',
    localVideoFile: '05_SMTInsider_PDN_Decoupling_9x16.mp4',
    ticket: {
      symptom: 'Processor experiences intermittent brownout resets during simultaneous core switching transients.',
      rootCause: 'Wide 30 mil power/GND plane separation + only 2 MLCCs create a sharp mid-frequency impedance peak above Z_target.',
      criticalFields: [
        { key: 'planeDistanceMils', label: 'Plane Pair Gap (mil)', hint: 'Thin 2 mil core creates distributed high-freq capacitance' },
        { key: 'mlccCapCount', label: 'Parallel MLCC Count', hint: 'Scale parallel MLCCs to lower ESL below Z_target' },
        { key: 'maxCurrentAmps', label: 'Rail Current (A)', hint: 'Sets Z_target = (V * Ripple%) / I_transient' },
      ],
    },
  },
  4: {
    title: '100 Ω Differential Pair Coupling & Mode-Conversion EMI',
    role: 'Layout / SI-PI',
    standard: 'IPC-2141A · Differential SI',
    videoStatus: 'companion',
    localVideoFile: '04_SMTInsider_DiffPair_Skew_9x16.mp4',
    ticket: {
      symptom: 'TDR shows 115 Ω impedance bump and elevated common-mode EMI radiation from differential bus.',
      rootCause: 'Loosely coupled 20 mil spacing with uncompensated width mismatches Zdiff target and reduces noise rejection.',
      criticalFields: [
        { key: 'widthMils', label: 'Trace Width (mil)', hint: 'Tune width alongside spacing for exact 100 Ω Zdiff' },
        { key: 'spacingMils', label: 'Intra-Pair Gap (mil)', hint: 'Tight coupling preserves symmetry & CMRR' },
      ],
    },
  },
  3: {
    title: '62 mil Un-Backdrilled PTH Via Stub λ/4 Resonance Notch',
    role: 'Layout / SI-PI',
    standard: 'High-Speed SI · IPC-6012F Backdrill',
    videoStatus: 'interactive',
    localVideoFile: '03_v2_SMTInsider_Via_Stubs_Backdrilling_v2_9x16.mp4',
    ticket: {
      symptom: '0 CAD DRC errors on 93 mil 16-layer backplane, yet 28 Gbps SerDes eye collapses with a sharp -15 dB S21 suckout notch at 22.19 GHz.',
      rootCause: '62 mil unused copper via barrel below L4 acts as a λ/4 stub resonator; naive backdrilling with 32 mil anti-pads fails 18 mil bit clearance (<38 mil) and distant return vias leave 0.273 nH inductance.',
      criticalFields: [
        { key: 'stubLengthMils', label: 'Unused Stub Length (mil)', hint: 'Distance from active L4 exit layer to L16 opposite board surface' },
        { key: 'backdrillEnabled', label: 'Enable Backdrill', hint: 'Controlled-depth CNC drill mills away unused copper barrel' },
        { key: 'backdrillResidualMils', label: 'Residual Stub (mil)', hint: 'Must-not-cut margin: 6–10 mil residual prevents L4 over-drill' },
        { key: 'antiPadMils', label: 'Anti-Pad Dia (mil)', hint: 'Must clear oversized backdrill bit + 20 mil (>= 38 mil for 8 mil via)' },
        { key: 'stitchRadiusMils', label: 'GND Return Via Radius (mil)', hint: 'Keep <= λ/20 (19.65 mil @ 14 GHz) with 4 symmetrical return vias' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: '62 mil Full Stub (FAIL)',
        tSec: 0,
        chapterTitle: 'Act 1 · 22.19 GHz (-15 dB) S21 Notch & 40 GHz VNA Scan',
        rationale: 'Un-backdrilled 62 mil stub (8 mil hole, 32 mil anti-pad, 2 vias @ 42 mil) resonates right at 22.19 GHz, fails DFM clearance, and hits 0.273 nH return inductance (ΔZ = 11.99 Ω).',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: 'Rough 20 mil Backdrill',
        tSec: 216,
        chapterTitle: 'Act 4 · ECO #1: 20 mil Backdrill (f_stub -> 68.8 GHz, AP FAIL!)',
        rationale: 'Rough 20 mil backdrill moves stub resonance out to 68.79 GHz, but 32 mil anti-pads still fail the 38 mil minimum needed to clear an 18 mil backdrill bit.',
        patch: { backdrillEnabled: true, backdrillResidualMils: 20 },
      },
      {
        id: 'eco-2',
        tag: 'ECO #2',
        label: '8 mil Backdrill + 38 mil AP',
        tSec: 236,
        chapterTitle: 'Act 4 · ECO #2: 8 mil Residual & 38 mil Anti-Pad (DFM PASS)',
        rationale: 'Controlled-depth 8 mil residual pushes f_stub to 171.97 GHz (7.75× higher) and widening anti-pads to 38 mil clears the 18 mil bit cleanly (IPC-6012F DFM PASS), while 2 distant vias still exceed λ/10.',
        patch: { backdrillEnabled: true, backdrillResidualMils: 8, antiPadMils: 38 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '4 GND Vias <= λ/20 (PASS)',
        tSec: 252,
        chapterTitle: 'Act 4 · Rev B: 4 Tight GND Vias @ 19.6 mil & 200× Split-Caliper',
        rationale: 'Adding 4 symmetrical GND return vias at 19.6 mil (<= λ/20 = 19.65 mil) cuts L_ret by -45% to 0.163 nH (ΔZ = 7.18 Ω) -> full green SI + DFM PASS!',
        useAfter: true,
      },
    ],
  },
  2: {
    title: 'High-Speed Clock Crossing a 25 mm Ground Plane Split (EMI)',
    role: 'EMC & HV Safety',
    standard: 'CISPR 32 Class B · Return Path',
    videoStatus: 'companion',
    localVideoFile: '02_SMTInsider_Return_Path_EMI_9x16.mp4',
    ticket: {
      symptom: '500 MHz clock harmonics fail CISPR 32 Class B 3m chamber test by +18 dB.',
      rootCause: 'Trace crosses a 25 mm GND plane split, forcing return current around the slot and turning it into a slot radiator.',
      criticalFields: [
        { key: 'slotLengthMm', label: 'Plane Split Length (mm)', hint: 'Eliminate split under signal or bridge tightly' },
        { key: 'hasStitchCap', label: 'Stitching Bridge Cap', hint: 'Low-ESL cap provides high-frequency return bridge if split is unavoidable' },
      ],
    },
  },
  1: {
    title: '4-Layer Stackup SIG-GND-GND-SIG Prepreg Coupling & Impedance',
    role: 'Layout / SI-PI',
    standard: 'IPC-2141A · 4L 62 mil Stackup',
    videoStatus: 'interactive',
    localVideoFile: '01_v2_SMTInsider_PCB_Stackup_SIPI_v2_9x16.mp4',
    ticket: {
      symptom: '0 CAD DRC errors on 1.6 mm 4-layer board, yet 7.6 mil 100 Ω pairs measure 135.2 Ω (+35%, RL 16.5 dB) on TDR and fail CISPR 32 EMI.',
      rootCause: 'Generic 16.0 mil equidistant prepreg (SIG-GND-PWR-SIG) demands 20.17 mil traces (> 0.5 mm BGA pitch), widens 3H crosstalk 11x, and chops L3 PWR return path.',
      criticalFields: [
        { key: 'prepregHeightMils', label: 'Outer Prepreg H (mil)', hint: 'Specify 3.5–5.0 mil thin symmetric outer prepreg to solid L2/L3 GND' },
        { key: 'spacingMils', label: 'Diff Pair Spacing S (mil)', hint: '7 mil edge-to-edge coupling with 7.64 mil width hits 100.0 Ω' },
        { key: 'targetImpedance', label: 'Target Zdiff (Ω)', hint: '100 Ω (PCIe / Ethernet / LVDS) or 90 Ω (USB)' },
      ],
    },
    steps: [
      {
        id: 'rev-a',
        tag: 'Rev A',
        label: '16.0 mil Equidistant (FAIL)',
        tSec: 0,
        chapterTitle: 'Act 1 · 135.2 Ω TDR Mismatch & 16 mil EMI Fringe',
        rationale: 'Generic 16.0 mil prepreg (SIG-GND-PWR-SIG, S=10 mil) demands W = 20.17 mil (> 0.5 mm BGA pitch!) or jumps 7.6 mil traces to 135.2 Ω (+35%) with 48 mil 3H crosstalk.',
        patch: {},
      },
      {
        id: 'eco-1',
        tag: 'ECO #1',
        label: '8.0 mil Symmetric Prepreg',
        tSec: 214,
        chapterTitle: 'Act 4 · ECO #1: 8.0 mil Symmetric Prepreg + 40.4 mil Core',
        rationale: 'Halving outer prepreg to symmetric 8.0 mil (S=7 mil) cuts 100 Ω diff width by -45% (20.17 -> 11.01 mil), lowers fixed-trace TDR to 116.6 Ω, and keeps 0% warp skew.',
        patch: { prepregHeightMils: 8.0, spacingMils: 7 },
      },
      {
        id: 'rev-b',
        tag: 'Rev B',
        label: '4.8 mil SIG-GND-GND-SIG (PASS)',
        tSec: 232,
        chapterTitle: 'Act 4 · Rev B: 4.8 mil Symmetric SIG-GND-GND-SIG & 200× Caliper',
        rationale: 'Symmetric 4.8 mil outer prepregs + rigid 48.2 mil core + solid L2/L3 GND slashes 100 Ω width by -62% to 7.64 mil (3σ ±7.2% PASS), cuts crosstalk 11×, and locks Warp LOW (0% skew).',
        useAfter: true,
      },
    ],
  },
};

function buildDefaultSteps(preset, enrich, modDefaults = {}) {
  return [
    {
      id: 'rev-a',
      tag: 'Rev A',
      label: 'As-Built (Defect)',
      tSec: 0,
      chapterTitle: `Baseline · ${enrich?.ticket?.symptom?.slice(0, 56) || preset.failMetric}`,
      rationale: preset.failMetric,
      inputs: { ...modDefaults, ...preset.before },
    },
    {
      id: 'rev-b',
      tag: 'Rev B',
      label: 'Verified ECO (Pass)',
      tSec: 75,
      chapterTitle: `Verified Fix · ${preset.fixedMetric}`,
      rationale: preset.fixedMetric,
      inputs: { ...modDefaults, ...preset.after },
    },
  ];
}

function resolveSteps(preset, enrich) {
  const modDefaults = MODULE_MAP[preset.moduleId]?.defaultInputs || {};
  if (!enrich?.steps?.length) return buildDefaultSteps(preset, enrich, modDefaults);
  return enrich.steps.map((st) => {
    if (st.useAfter) {
      return { ...st, inputs: { ...modDefaults, ...preset.after } };
    }
    return {
      ...st,
      inputs: { ...modDefaults, ...preset.before, ...(st.patch || {}) },
    };
  });
}

export const CASE_LAB_ITEMS = REEL_PRESETS.map((preset) => {
  const enrich = CASE_ENRICHMENT[preset.reelNumber] || {};
  const isApprovedRealLab = APPROVED_REALLAB_VIDEO_REELS.has(preset.reelNumber);
  const driveFileId = isApprovedRealLab ? extractDriveId(preset.videoUrl) : null;
  const approvedLocalFile = isApprovedRealLab ? (enrich.localVideoFile || null) : null;
  const videoStatus = isApprovedRealLab
    ? 'reallab'
    : enrich.videoStatus === 'spec'
    ? 'spec'
    : 'queued';
  const steps = resolveSteps(preset, enrich);
  const caseNumStr = String(preset.reelNumber).padStart(2, '0');

  return {
    ...preset,
    caseCode: `CASE-${caseNumStr}`,
    title: enrich.title || preset.presetCode,
    role: enrich.role || 'Layout / SI-PI',
    standard: enrich.standard || 'IPC / IEEE Engineering Standard',
    hasApprovedVideo: isApprovedRealLab,
    videoStatus,
    localVideoFile: approvedLocalFile,
    localVideoUrl: approvedLocalFile
      ? `/media/cases/${encodeURIComponent(approvedLocalFile)}`
      : null,
    driveFileId,
    drivePreviewUrl: driveFileId
      ? `https://drive.google.com/file/d/${driveFileId}/preview`
      : null,
    ticket: enrich.ticket || {
      symptom: preset.failMetric,
      rootCause: preset.summary,
      criticalFields: [],
    },
    steps,
  };
});

export const CASE_LAB_MAP = Object.fromEntries(
  CASE_LAB_ITEMS.map((c) => [c.id, c])
);

export function getCasesForModule(moduleId) {
  return CASE_LAB_ITEMS.filter((c) => c.moduleId === moduleId);
}

/**
 * Resolves ?case=24, ?case=CASE-07, ?reel=24, or ?preset=reel-24-swiss-cheese
 */
export function findCaseLabItem(query) {
  if (!query) return null;
  const q = String(query).trim().toLowerCase();
  if (CASE_LAB_MAP[q]) return CASE_LAB_MAP[q];
  const m = q.match(/^(?:case|reel)[-_#]?0*(\d+)$/) || q.match(/^0*(\d+)$/);
  if (m) {
    const n = Number(m[1]);
    return CASE_LAB_ITEMS.find((c) => c.reelNumber === n) || null;
  }
  const legacy = findReelPreset(q);
  if (legacy && CASE_LAB_MAP[legacy.id]) return CASE_LAB_MAP[legacy.id];
  return (
    CASE_LAB_ITEMS.find(
      (c) =>
        c.caseCode.toLowerCase() === q ||
        c.title.toLowerCase().includes(q) ||
        c.presetCode.toLowerCase().includes(q)
    ) || null
  );
}

/**
 * Computes transparent engineering parameter diff between Rev A baseline and active inputs.
 * Ignores UI-only subtab keys and never emits undefined/null diffs.
 */
export function computeParameterDeltas(baselineInputs = {}, currentInputs = {}, defaultInputs = {}) {
  const base = { ...defaultInputs, ...baselineInputs };
  const curr = { ...defaultInputs, ...currentInputs };
  const keys = new Set([
    ...Object.keys(base),
    ...Object.keys(curr),
  ]);
  const deltas = [];
  for (const key of keys) {
    if (UI_ONLY_INPUT_KEYS.has(key)) continue;
    const before = base[key];
    const after = curr[key];
    if (before === undefined || after === undefined || before === null || after === null) continue;
    if (typeof before === 'object' || typeof after === 'object') continue;
    if (typeof before === 'number' && typeof after === 'number') {
      if (Math.abs(before - after) <= 1e-6) continue;
    } else if (before === after) {
      continue;
    }
    deltas.push({ key, before, after });
  }
  return deltas;
}

/**
 * Formats a clean engineering ECO / DFM Review ticket ready to paste into Jira,
 * Altium comments, or a PCB Fab / SMT process engineering query.
 */
export function buildEcoNoteText({
  caseItem,
  moduleMeta,
  stepIndex = 0,
  activeInputs = {},
  kpiSummary = null,
  originUrl = '',
}) {
  if (!caseItem) return '';
  const revA = caseItem.steps[0]?.inputs || caseItem.before || {};
  const step = caseItem.steps[stepIndex] || caseItem.steps[0];
  const deltas = computeParameterDeltas(revA, activeInputs, moduleMeta?.defaultInputs || {});
  const caseNum = String(caseItem.reelNumber).padStart(2, '0');
  const link = originUrl
    ? `${originUrl}?case=${caseNum}&step=${stepIndex}`
    : `?case=${caseNum}&step=${stepIndex}`;

  const deltaLines = deltas.length
    ? deltas.map((d) => `  - ${d.key}: ${d.before} -> ${d.after}`).join('\n')
    : '  - (Baseline Rev A active — no ECO deltas applied yet)';

  const primaryLine = kpiSummary?.primary
    ? `${kpiSummary.primary.label}: ${kpiSummary.primary.value} (${kpiSummary.primary.note || ''})`
    : '';
  const secondaryLine = kpiSummary?.secondary
    ? `${kpiSummary.secondary.label}: ${kpiSummary.secondary.value} (${kpiSummary.secondary.note || ''})`
    : '';

  return [
    `[ECO / DFM ENGINEERING REVIEW — ${caseItem.caseCode}: ${caseItem.title}]`,
    `Role: ${caseItem.role}  |  Standard: ${caseItem.standard}  |  Module: ${moduleMeta?.tabLabel || caseItem.moduleId}`,
    `Stage: ${step?.tag || 'Custom'} — ${step?.label || 'Board Check'}`,
    `Status: ${kpiSummary?.release?.signal || 'REVIEW'} — ${kpiSummary?.release?.note || ''}`,
    primaryLine ? `Primary KPI: ${primaryLine}` : null,
    secondaryLine ? `Secondary KPI: ${secondaryLine}` : null,
    ``,
    `Symptom (Rev A): ${caseItem.ticket.symptom}`,
    `Root Cause: ${caseItem.ticket.rootCause}`,
    ``,
    `Parameter Changes vs Rev A:`,
    deltaLines,
    ``,
    `Interactive 3D / Calculator Verification Link: ${link}`,
  ]
    .filter((line) => line !== null)
    .join('\n');
}
