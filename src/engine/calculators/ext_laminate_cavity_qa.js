// ============================================================================
// EXT-15: IPC-4101/4103/4202 Laminates, IPC-6012F §3.3.10 Cavities & IPC-TM-650 QA
// Three synchronized engineering studios:
//   1. Laminate Selector (IPC-4101 Rigid, IPC-4103 RF/High-Speed, IPC-4202 Flex)
//      + Z-axis CTE thermal expansion (α1/α2 across Tg) during Lead-Free Reflow
//   2. Embedded Cavity DFM (IPC-6012F §3.3.10 Types 1/2/3, ±5 mil depth tol,
//      ≥20 mil trace keepout, ≥30 mil PTH keepout, corner milling radius)
//   3. Official IPC-TM-650 QA Test Methods & IPC-2221 Appendix A Coupon Matrix:
//      - 2.6.26A IST (Interconnect Stress Test: 150/190°C, 250 cyc, ΔR ≤ 10%)
//      - 2.6.27B Convection Reflow Thermal Stress (6 cyc 230/245/260°C, ΔR < 5%)
//      - 2.5.5.7A TDR Characteristic Impedance (±10% std / ±5% Class 3)
//      - 2.5.5.14 VNA Frequency-Domain Insertion Loss (Delta-L / SET2DIL)
//      - 2.4.22C Bow & Twist (0.75% SMT / 1.50% Non-SMT)
//      - 2.6.25 CAF Resistance (85°C / 85% RH)
//   - Exportable JSON Schema for LLM / MCP function calling
// ============================================================================
import { MIL_TO_MM, clampPos } from '../units.js';

export const IPC_LAMINATE_CATALOG = [
  {
    id: 'ipc4101-21',
    standard: 'IPC-4101/21',
    family: 'Rigid FR-4',
    commercial: 'Standard FR-4 (Dicy-cured)',
    tgC: 130,
    tdC: 300,
    dk: 4.60,
    df: 0.0200,
    cteZ1Ppm: 70,
    cteZ2Ppm: 300,
    t260Min: 15,
    t288Min: 2,
    leadFree: false,
    halogenFree: false,
    cafResistant: false,
    maxFreqGHz: 2.0,
    notes: 'Cost-effective SnPb/general FR-4; NOT recommended for multi-pass 260°C lead-free thick multilayer.',
  },
  {
    id: 'ipc4101-24',
    standard: 'IPC-4101/24',
    family: 'Rigid FR-4',
    commercial: 'Mid-Tg FR-4 (Shengyi S1141 / NP-155F)',
    tgC: 150,
    tdC: 315,
    dk: 4.40,
    df: 0.0180,
    cteZ1Ppm: 60,
    cteZ2Ppm: 270,
    t260Min: 30,
    t288Min: 5,
    leadFree: true,
    halogenFree: false,
    cafResistant: false,
    maxFreqGHz: 5.0,
    notes: 'Standard 4L–8L commercial lead-free FR-4 used in JLCPCB / PCBWay / Eurocircuits pools.',
  },
  {
    id: 'ipc4101-101',
    standard: 'IPC-4101/101',
    family: 'Halogen-Free FR-4',
    commercial: 'Halogen-Free Mid-Tg (Shengyi S1155 / IT-150G)',
    tgC: 150,
    tdC: 350,
    dk: 4.30,
    df: 0.0150,
    cteZ1Ppm: 50,
    cteZ2Ppm: 240,
    t260Min: 60,
    t288Min: 15,
    leadFree: true,
    halogenFree: true,
    cafResistant: true,
    maxFreqGHz: 6.0,
    notes: 'Eco-compliant Br/Cl-free epoxy (<900 ppm) with high Td and low Z-CTE.',
  },
  {
    id: 'ipc4101-126',
    standard: 'IPC-4101/126',
    family: 'High-Tg Rigid FR-4',
    commercial: 'Isola 370HR / High-Tg Phenolic (Tg 180°C)',
    tgC: 180,
    tdC: 340,
    dk: 3.92,
    df: 0.0160,
    cteZ1Ppm: 45,
    cteZ2Ppm: 230,
    t260Min: 60,
    t288Min: 15,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 10.0,
    notes: 'Workhorse IPC-6012F Class 3 aerospace/automotive/medical laminate; superior CAF & 6× reflow survival.',
  },
  {
    id: 'ipc4101-129',
    standard: 'IPC-4101/129',
    family: 'Low-Loss High-Tg',
    commercial: 'Isola FR408HR (Low-Loss, Tg 190°C)',
    tgC: 190,
    tdC: 360,
    dk: 3.68,
    df: 0.0092,
    cteZ1Ppm: 45,
    cteZ2Ppm: 220,
    t260Min: 60,
    t288Min: 15,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 20.0,
    notes: 'Mid-loss high-speed laminate bridging FR-4 cost and RF/SerDes performance (10–25 Gbps).',
  },
  {
    id: 'ipc4103-10',
    standard: 'IPC-4103/10',
    family: 'RF / High-Frequency',
    commercial: 'Rogers RO4003C (Hydrocarbon/Ceramic)',
    tgC: 280,
    tdC: 425,
    dk: 3.38,
    df: 0.0027,
    cteZ1Ppm: 46,
    cteZ2Ppm: 46,
    t260Min: 60,
    t288Min: 60,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 40.0,
    notes: 'Official IPC-4103/10: Dk 3.38 ± 0.05 @ 10 GHz, FR-4 compatible drilling/plating, low Z-CTE (46 ppm/°C).',
  },
  {
    id: 'ipc4103-11',
    standard: 'IPC-4103/11 & /240',
    family: 'RF / High-Frequency',
    commercial: 'Rogers RO4350B (UL94 V-0 RF Ceramic)',
    tgC: 280,
    tdC: 390,
    dk: 3.48,
    df: 0.0037,
    cteZ1Ppm: 32,
    cteZ2Ppm: 32,
    t260Min: 60,
    t288Min: 60,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 40.0,
    notes: 'Official IPC-4103/11 & /240: Dk 3.48 ± 0.05 @ 10 GHz (3.33 for 4 mil), Z-CTE 32 ppm/°C matches copper!',
  },
  {
    id: 'ipc4103-26',
    standard: 'IPC-4103/26',
    family: 'Ultra-Low-Loss SerDes',
    commercial: 'Panasonic Megtron 6 (PPE / Low-Dk Glass)',
    tgC: 185,
    tdC: 410,
    dk: 3.40,
    df: 0.0020,
    cteZ1Ppm: 40,
    cteZ2Ppm: 190,
    t260Min: 60,
    t288Min: 30,
    leadFree: true,
    halogenFree: true,
    cafResistant: true,
    maxFreqGHz: 56.0,
    notes: '56G/112G PAM4 SerDes & AI server backbone laminate; ultra-low Df 0.002 @ 10 GHz.',
  },
  {
    id: 'megtron7',
    standard: 'IPC-4103/26 (R-5785)',
    family: 'Ultra-Low-Loss SerDes',
    commercial: 'Panasonic Megtron 7 (112G PAM4 / Low-Dk2)',
    tgC: 195,
    tdC: 415,
    dk: 3.20,
    df: 0.0012,
    cteZ1Ppm: 38,
    cteZ2Ppm: 175,
    t260Min: 60,
    t288Min: 40,
    leadFree: true,
    halogenFree: true,
    cafResistant: true,
    maxFreqGHz: 80.0,
    notes: '112G PAM4 / PCIe Gen6 AI switch & server baseboard laminate; Df 0.0012 @ 10 GHz.',
  },
  {
    id: 'megtron8',
    standard: 'IPC-4103/26 (R-5795)',
    family: 'Extreme-Low-Loss 224G',
    commercial: 'Panasonic Megtron 8 (224G PAM4 / Q-Glass)',
    tgC: 205,
    tdC: 420,
    dk: 3.05,
    df: 0.0009,
    cteZ1Ppm: 35,
    cteZ2Ppm: 160,
    t260Min: 60,
    t288Min: 45,
    leadFree: true,
    halogenFree: true,
    cafResistant: true,
    maxFreqGHz: 112.0,
    notes: '224G PAM4 & 1.6T optical interconnect flagship; ultra-flat Dk 3.05 & Df 0.0009.',
  },
  {
    id: 'isola-tachyon100g',
    standard: 'IPC-4103/240 (Tachyon)',
    family: 'Ultra-Low-Loss SerDes',
    commercial: 'Isola Tachyon 100G (Very Low-Loss Spread)',
    tgC: 210,
    tdC: 360,
    dk: 3.02,
    df: 0.0021,
    cteZ1Ppm: 42,
    cteZ2Ppm: 185,
    t260Min: 60,
    t288Min: 30,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 56.0,
    notes: '100G/400G optical & backplane laminate with spread glass for ultra-low FWE skew.',
  },
  {
    id: 'isola-itera-mt40',
    standard: 'IPC-4101/129 (MT40)',
    family: 'Low-Loss High-Tg',
    commercial: 'Isola I-Tera MT40 (RF / Digital Hybrid)',
    tgC: 200,
    tdC: 360,
    dk: 3.45,
    df: 0.0031,
    cteZ1Ppm: 44,
    cteZ2Ppm: 195,
    t260Min: 60,
    t288Min: 30,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 40.0,
    notes: 'FR-4 processable hybrid RF/high-speed laminate with flat Dk/Df over temperature.',
  },
  {
    id: 'rogers-ro3003',
    standard: 'IPC-4103/21',
    family: 'mmWave PTFE',
    commercial: 'Rogers RO3003 (77 GHz Automotive Radar)',
    tgC: 280,
    tdC: 500,
    dk: 3.00,
    df: 0.0010,
    cteZ1Ppm: 25,
    cteZ2Ppm: 25,
    t260Min: 60,
    t288Min: 60,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 85.0,
    notes: 'Ceramic-filled PTFE with unmatched Z-CTE 25 ppm/°C and Df 0.0010 for 77 GHz ADAS radar.',
  },
  {
    id: 'abf-gx92',
    standard: 'UHDI / SAP Build-Up',
    family: 'UHDI Build-Up Film',
    commercial: 'Ajinomoto ABF GX-92 (Glassless mSAP/SAP)',
    tgC: 158,
    tdC: 390,
    dk: 3.20,
    df: 0.0040,
    cteZ1Ppm: 39,
    cteZ2Ppm: 115,
    t260Min: 60,
    t288Min: 30,
    leadFree: true,
    halogenFree: true,
    cafResistant: true,
    maxFreqGHz: 60.0,
    notes: 'Glassless silica-filled build-up resin film enabling 8–15 µm SAP/mSAP traces & 25 µm UV microvias.',
  },
  {
    id: 'ipc4103-01',
    standard: 'IPC-4103/01',
    family: 'mmWave PTFE',
    commercial: 'Rogers RT/duroid 5880 (Glass-PTFE)',
    tgC: 260,
    tdC: 500,
    dk: 2.20,
    df: 0.0009,
    cteZ1Ppm: 237,
    cteZ2Ppm: 237,
    t260Min: 60,
    t288Min: 60,
    leadFree: true,
    halogenFree: false,
    cafResistant: true,
    maxFreqGHz: 110.0,
    notes: '77 GHz radar & satellite antennas (Df 0.0009); requires plasma desmear & careful Z-CTE management.',
  },
  {
    id: 'ipc4202-1',
    standard: 'IPC-4202/1',
    family: 'Flex Dielectric',
    commercial: 'Polyimide (Kapton / Apical Flex Film)',
    tgC: 250,
    tdC: 500,
    dk: 3.40,
    df: 0.0040,
    cteZ1Ppm: 20,
    cteZ2Ppm: 35,
    t260Min: 60,
    t288Min: 60,
    leadFree: true,
    halogenFree: true,
    cafResistant: true,
    maxFreqGHz: 15.0,
    notes: 'Standard IPC-4202/1 flexible circuit substrate; excellent bend endurance and thermal stability.',
  },
  {
    id: 'ipc4202-11',
    standard: 'IPC-4202/11',
    family: 'mmWave Flex',
    commercial: 'LCP (Liquid Crystal Polymer Flex Film)',
    tgC: 280,
    tdC: 450,
    dk: 2.90,
    df: 0.0020,
    cteZ1Ppm: 17,
    cteZ2Ppm: 30,
    t260Min: 60,
    t288Min: 60,
    leadFree: true,
    halogenFree: true,
    cafResistant: true,
    maxFreqGHz: 77.0,
    notes: 'Ultra-low moisture absorption (0.04%) mmWave 5G/radar flex interconnect.',
  },
];

// Verified official IPC-TM-650 QA Test Methods (corrected from Sierra handbook typos!)
export const IPC_TM650_METHODS = [
  {
    code: 'IPC-TM-650 2.6.26A',
    name: 'IST — Interconnect Stress Test (DC Current Thermal Cycling)',
    conditions: '150°C or 190°C peak via DC heating, 250+ cycles (Class 3), 3 min heat / 2 min cool',
    passCriteria: 'ΔR ≤ 10% across daisy-chain PTH/via net (zero open barrels)',
    coupon: 'IST / Coupon S',
  },
  {
    code: 'IPC-TM-650 2.6.27B',
    name: 'Thermal Stress — Convection Reflow Assembly Simulation',
    conditions: '6× convection reflow cycles at 230°C (SnPb) / 245°C / 260°C (Lead-Free)',
    passCriteria: 'ΔR < 5%, zero delamination, blistering, or foil separation',
    coupon: 'Coupon A/B / Board',
  },
  {
    code: 'IPC-TM-650 2.5.5.7A',
    name: 'Characteristic Impedance & Time Delay by TDR',
    conditions: 'Controlled rise-time TDR step across matched single-ended / differential coupon',
    passCriteria: '±10% standard (IPC Class 2) or ±5% tight (IPC Class 3 / RF)',
    coupon: 'Coupon Z / AB',
  },
  {
    code: 'IPC-TM-650 2.5.5.14',
    name: 'VNA Frequency-Domain Insertion Loss & S-Parameters',
    conditions: '2-port / 4-port VNA sweep (10 MHz – 40/67 GHz) via Delta-L or SET2DIL',
    passCriteria: 'dB/inch ≤ channel budget specification at Nyquist frequency',
    coupon: 'Delta-L / SET2DIL',
  },
  {
    code: 'IPC-TM-650 2.4.22C',
    name: 'Bow and Twist (Flatness Go/No-Go Feeler Gauge)',
    conditions: 'Surface plate inspection: R_L=L·B/100, R_W=W·B/100, R_twist=2·D·T/100',
    passCriteria: '≤ 0.75% SMT (≤ 0.50% Fine-Pitch BGA) / ≤ 1.50% Non-SMT',
    coupon: 'Full Board / Panel',
  },
  {
    code: 'IPC-TM-650 2.6.25',
    name: 'Conductive Anodic Filament (CAF) Resistance',
    conditions: '85°C / 85% RH, 50–1000 V DC bias for 500–1000 hours',
    passCriteria: 'Insulation resistance ≥ 10⁸ Ω (no >1 decade drop)',
    coupon: 'CAF Daisy-Chain',
  },
];

export const CAVITY_TYPES = [
  { id: 'Type 1', label: 'Type 1 — Unplated / Non-Conductive Cavity (Mechanical Pocket)' },
  { id: 'Type 2', label: 'Type 2 — Plated Floor / Conductive Pads (Recessed Die / RF)' },
  { id: 'Type 3', label: 'Type 3 — Plated Sidewalls & Floor (Shielded RF Waveguide Pocket)' },
];

export const EXT_LAMINATE_CAVITY_QA_SCHEMA = {
  name: 'calc_ext_laminate_cavity_qa',
  version: '1.0.0',
  description:
    'Integrated IPC-4101/4103/4202 laminate selector with Z-axis reflow expansion, IPC-6012F §3.3.10 embedded cavity DFM (Types 1/2/3), and official IPC-TM-650 QA acceptance & IPC-2221 Appendix A coupon matrix.',
  inputSchema: {
    type: 'object',
    properties: {
      activeSubtab: { type: 'string', enum: ['Laminates', 'Cavities', 'QA & Coupons'], default: 'Laminates' },
      selectedLaminateId: { type: 'string', default: 'ipc4101-126' },
      targetFreqGHz: { type: 'number', minimum: 0.1, maximum: 110, default: 10 },
      reflowTempC: { type: 'number', minimum: 200, maximum: 280, default: 260 },
      minTgC: { type: 'number', minimum: 120, maximum: 280, default: 170 },
      maxDf: { type: 'number', minimum: 0.0005, maximum: 0.03, default: 0.018 },
      leadFreeRequired: { type: 'boolean', default: true },
      halogenFreeRequired: { type: 'boolean', default: false },
      cafResistantRequired: { type: 'boolean', default: true },
      boardThicknessMils: { type: 'number', minimum: 15, maximum: 250, default: 62 },
      // Cavity DFM (IPC-6012F §3.3.10)
      cavityType: { type: 'string', enum: ['Type 1', 'Type 2', 'Type 3'], default: 'Type 2' },
      cavityMethod: { type: 'string', enum: ['Controlled-Depth Milling', 'Pre-Routed + Lamination'], default: 'Controlled-Depth Milling' },
      cavityDepthMils: { type: 'number', minimum: 5, maximum: 150, default: 24 },
      cavityLengthMils: { type: 'number', minimum: 40, maximum: 4000, default: 400 },
      cavityWidthMils: { type: 'number', minimum: 40, maximum: 4000, default: 300 },
      cornerRadiusMils: { type: 'number', minimum: 5, maximum: 200, default: 32 },
      traceKeepoutMils: { type: 'number', minimum: 0, maximum: 200, default: 25 },
      pthKeepoutMils: { type: 'number', minimum: 0, maximum: 200, default: 35 },
      // IPC-TM-650 QA Acceptance & Coupons
      ipcClass: { type: 'string', enum: ['Class 2', 'Class 3'], default: 'Class 3' },
      hasImpedanceControl: { type: 'boolean', default: true },
      hasHighSpeedLoss: { type: 'boolean', default: true },
      hasHdiMicrovia: { type: 'boolean', default: false },
      istR0Ohms: { type: 'number', minimum: 0.01, maximum: 1000, default: 1.00 },
      istRFinalOhms: { type: 'number', minimum: 0.01, maximum: 1000, default: 1.04 },
      reflowR0Ohms: { type: 'number', minimum: 0.01, maximum: 1000, default: 1.00 },
      reflowRFinalOhms: { type: 'number', minimum: 0.01, maximum: 1000, default: 1.02 },
      tdrTargetOhm: { type: 'number', minimum: 20, maximum: 150, default: 50 },
      tdrMeasuredOhm: { type: 'number', minimum: 20, maximum: 150, default: 51.8 },
    },
  },
};

export function calcExtLaminateCavityQa(inputs = {}) {
  const activeSubtab = ['Laminates', 'Cavities', 'QA & Coupons'].includes(inputs.activeSubtab)
    ? inputs.activeSubtab
    : 'Laminates';

  const boardThicknessMils = clampPos(inputs.boardThicknessMils ?? 62, 15);
  const boardThicknessMm = boardThicknessMils * MIL_TO_MM;

  // --- 1. IPC-4101 / 4103 / 4202 Laminate Selector & Z-Axis Expansion ---
  const targetFreqGHz = clampPos(inputs.targetFreqGHz ?? 10, 0.1);
  const reflowTempC = clampPos(inputs.reflowTempC ?? 260, 200);
  const minTgC = clampPos(inputs.minTgC ?? 170, 110);
  const maxDf = clampPos(inputs.maxDf ?? 0.018, 0.0005);
  const leadFreeRequired = inputs.leadFreeRequired !== false;
  const halogenFreeRequired = Boolean(inputs.halogenFreeRequired);
  const cafResistantRequired = Boolean(inputs.cafResistantRequired ?? true);

  const evaluatedLaminates = IPC_LAMINATE_CATALOG.map((mat) => {
    const passesTg = mat.tgC >= minTgC;
    const passesDf = mat.df <= maxDf;
    const passesFreq = mat.maxFreqGHz >= targetFreqGHz;
    const passesLeadFree = !leadFreeRequired || mat.leadFree;
    const passesHalogenFree = !halogenFreeRequired || mat.halogenFree;
    const passesCaf = !cafResistantRequired || mat.cafResistant;
    const matchAll =
      passesTg && passesDf && passesFreq && passesLeadFree && passesHalogenFree && passesCaf;

    // Z-axis expansion from 25°C to reflowTempC using α1 (below Tg) and α2 (above Tg)
    const dT1 = Math.max(0, Math.min(reflowTempC, mat.tgC) - 25.0);
    const dT2 = Math.max(0, reflowTempC - mat.tgC);
    const zExpansionPct = (dT1 * mat.cteZ1Ppm + dT2 * mat.cteZ2Ppm) * 1e-4; // ppm * °C -> %
    const zExpansionUm = (boardThicknessMm * 1000.0 * zExpansionPct) / 100.0;

    return {
      ...mat,
      passesTg,
      passesDf,
      passesFreq,
      passesLeadFree,
      passesHalogenFree,
      passesCaf,
      matchAll,
      zExpansionPct,
      zExpansionUm,
    };
  });

  const selectedLaminate =
    evaluatedLaminates.find((m) => m.id === inputs.selectedLaminateId) ||
    evaluatedLaminates.find((m) => m.matchAll) ||
    evaluatedLaminates[3]; // IPC-4101/126 default
  const matchingCount = evaluatedLaminates.filter((m) => m.matchAll).length;
  const zExpansionRisk =
    selectedLaminate.zExpansionPct > 4.5
      ? 'HIGH'
      : selectedLaminate.zExpansionPct > 3.2
      ? 'MODERATE'
      : 'LOW';

  // --- 2. Embedded Cavity DFM (IPC-6012F §3.3.10) ---
  const cavityType = ['Type 1', 'Type 2', 'Type 3'].includes(inputs.cavityType)
    ? inputs.cavityType
    : 'Type 2';
  const cavityMethod =
    inputs.cavityMethod === 'Pre-Routed + Lamination'
      ? 'Pre-Routed + Lamination'
      : 'Controlled-Depth Milling';
  const cavityDepthMils = Math.min(boardThicknessMils - 2, clampPos(inputs.cavityDepthMils ?? 24, 4));
  const cavityLengthMils = clampPos(inputs.cavityLengthMils ?? 400, 30);
  const cavityWidthMils = clampPos(inputs.cavityWidthMils ?? 300, 30);
  const cornerRadiusMils = clampPos(inputs.cornerRadiusMils ?? 32, 5);
  const traceKeepoutMils = Math.max(0, Number(inputs.traceKeepoutMils ?? 25) || 0);
  const pthKeepoutMils = Math.max(0, Number(inputs.pthKeepoutMils ?? 35) || 0);

  const depthTolMils = cavityMethod === 'Controlled-Depth Milling' ? 5.0 : 2.5; // IPC-6012F ±0.005" (±5 mil)
  const remainingFloorMils = boardThicknessMils - cavityDepthMils;
  const minFloorMils = 15.0;
  const minTraceKeepoutMils = 20.0;
  const minPthKeepoutMils = 30.0; // Official IPC-6012F §3.3.10: 0.030" PTH keepout
  const minCornerRadiusMils = 20.0; // Ø1.0 mm (40 mil) router bit minimum
  const cavityAspectRatio = cavityDepthMils / Math.max(1, Math.min(cavityLengthMils, cavityWidthMils));

  const cavityChecks = [
    {
      id: 'cavity-floor',
      name: 'Remaining Floor Thickness',
      actualMils: remainingFloorMils,
      limitMils: minFloorMils,
      status: remainingFloorMils < minFloorMils ? 'FAIL' : remainingFloorMils < 20 ? 'WARN' : 'OK',
      note: `Floor ${remainingFloorMils.toFixed(1)} mil (depth ±${depthTolMils} mil tol → worst-case ${(remainingFloorMils - depthTolMils).toFixed(1)} mil).`,
    },
    {
      id: 'cavity-pth-keepout',
      name: 'PTH-to-Cavity Keepout (IPC-6012F §3.3.10)',
      actualMils: pthKeepoutMils,
      limitMils: minPthKeepoutMils,
      status: pthKeepoutMils < minPthKeepoutMils ? 'FAIL' : pthKeepoutMils < 35 ? 'WARN' : 'OK',
      note: `IPC-6012F mandates ≥ 30 mil (0.76 mm) from cavity edge to nearest PTH.`,
    },
    {
      id: 'cavity-trace-keepout',
      name: 'Copper Trace-to-Cavity Keepout',
      actualMils: traceKeepoutMils,
      limitMils: minTraceKeepoutMils,
      status: traceKeepoutMils < minTraceKeepoutMils ? 'FAIL' : traceKeepoutMils < 25 ? 'WARN' : 'OK',
      note: `Keep outer/inner traces ≥ 20 mil (0.51 mm) back from milled cavity wall.`,
    },
    {
      id: 'cavity-corner-radius',
      name: 'Internal Milling Corner Radius',
      actualMils: cornerRadiusMils,
      limitMils: minCornerRadiusMils,
      status: cornerRadiusMils < minCornerRadiusMils ? 'FAIL' : cornerRadiusMils < 31 ? 'WARN' : 'OK',
      note: `Min corner radius 20 mil (Ø1.0 mm bit); ≥ 31.5 mil (Ø1.6 mm bit) preferred for clean finish.`,
    },
  ];

  // --- 3. IPC-TM-650 QA Acceptance & IPC-2221 Appendix A Coupon Matrix ---
  const ipcClass = inputs.ipcClass === 'Class 3' ? 'Class 3' : 'Class 2';
  const hasImpedanceControl = inputs.hasImpedanceControl !== false;
  const hasHighSpeedLoss = Boolean(inputs.hasHighSpeedLoss ?? true);
  const hasHdiMicrovia = Boolean(inputs.hasHdiMicrovia);

  const istR0Ohms = clampPos(inputs.istR0Ohms ?? 1.0, 0.001);
  const istRFinalOhms = clampPos(inputs.istRFinalOhms ?? 1.04, 0.001);
  const istDeltaRPct = ((istRFinalOhms - istR0Ohms) / istR0Ohms) * 100.0;
  const istLimitPct = 10.0; // IPC-TM-650 2.6.26A ≤ 10%
  const istPass = Math.abs(istDeltaRPct) <= istLimitPct;

  const reflowR0Ohms = clampPos(inputs.reflowR0Ohms ?? 1.0, 0.001);
  const reflowRFinalOhms = clampPos(inputs.reflowRFinalOhms ?? 1.02, 0.001);
  const reflowDeltaRPct = ((reflowRFinalOhms - reflowR0Ohms) / reflowR0Ohms) * 100.0;
  const reflowLimitPct = 5.0; // IPC-TM-650 2.6.27B < 5%
  const reflowPass = Math.abs(reflowDeltaRPct) < reflowLimitPct;

  const tdrTargetOhm = clampPos(inputs.tdrTargetOhm ?? 50, 10);
  const tdrMeasuredOhm = clampPos(inputs.tdrMeasuredOhm ?? 51.8, 10);
  const tdrErrorPct = ((tdrMeasuredOhm - tdrTargetOhm) / tdrTargetOhm) * 100.0;
  const tdrLimitPct = ipcClass === 'Class 3' ? 5.0 : 10.0; // IPC-TM-650 2.5.5.7A
  const tdrPass = Math.abs(tdrErrorPct) <= tdrLimitPct;

  // Auto-generated IPC-2221 Appendix A Test Coupon Matrix
  const requiredCoupons = [
    {
      coupon: 'Coupon A / B',
      purpose: 'PTH Microsection, Annular Ring, Plating Thickness & Solderability',
      standard: 'IPC-2221 App. A / IPC-6012F',
      mandatory: true,
    },
    {
      coupon: 'Coupon D',
      purpose: 'Multilayer Registration, Internal Annular Ring & Continuity',
      standard: 'IPC-2221 App. A',
      mandatory: true,
    },
    {
      coupon: 'Coupon E',
      purpose: 'Surface Insulation Resistance (SIR) & Moisture / CAF Qualification',
      standard: 'IPC-TM-650 2.6.3 / 2.6.25',
      mandatory: ipcClass === 'Class 3' || cafResistantRequired,
    },
    {
      coupon: 'Coupon Z / AB',
      purpose: 'TDR Characteristic Impedance Verification (Single-Ended & Diff)',
      standard: 'IPC-TM-650 2.5.5.7A',
      mandatory: hasImpedanceControl,
    },
    {
      coupon: 'Coupon S / IST',
      purpose: 'IST Thermal Reliability (250+ cycles @ 150/190°C, ΔR ≤ 10%)',
      standard: 'IPC-TM-650 2.6.26A',
      mandatory: ipcClass === 'Class 3' || hasHdiMicrovia,
    },
    {
      coupon: 'Delta-L / SET2DIL',
      purpose: 'VNA Frequency-Domain Insertion Loss & Roughness Verification',
      standard: 'IPC-TM-650 2.5.5.14',
      mandatory: hasHighSpeedLoss,
    },
  ];

  // Aggregate Warnings across active context
  const warnings = [];
  if (!selectedLaminate.matchAll) {
    warnings.push({
      code: 'LAMINATE_SPEC_MISMATCH',
      severity: 'WARN',
      message: `${selectedLaminate.standard} (${selectedLaminate.commercial}) misses one or more target criteria (Tg ${selectedLaminate.tgC}°C, Df ${selectedLaminate.df}, f_max ${selectedLaminate.maxFreqGHz} GHz).`,
    });
  }
  if (zExpansionRisk === 'HIGH') {
    warnings.push({
      code: 'HIGH_Z_CTE_EXPANSION',
      severity: 'FAIL',
      message: `Total Z-axis reflow expansion ${selectedLaminate.zExpansionPct.toFixed(2)}% (${selectedLaminate.zExpansionUm.toFixed(0)} µm) > 4.5% — severe PTH barrel cracking risk! Select higher-Tg / lower-CTE laminate.`,
    });
  }
  for (const cc of cavityChecks) {
    if (cc.status !== 'OK') {
      warnings.push({
        code: cc.id.toUpperCase().replace(/-/g, '_'),
        severity: cc.status,
        message: `${cc.name}: ${cc.note}`,
      });
    }
  }
  if (!istPass) {
    warnings.push({
      code: 'IST_DELTA_R_FAIL',
      severity: 'FAIL',
      message: `IPC-TM-650 2.6.26A IST ΔR = ${istDeltaRPct.toFixed(2)}% exceeds 10% limit.`,
    });
  }
  if (!reflowPass) {
    warnings.push({
      code: 'REFLOW_DELTA_R_FAIL',
      severity: 'FAIL',
      message: `IPC-TM-650 2.6.27B Reflow Stress ΔR = ${reflowDeltaRPct.toFixed(2)}% exceeds 5% limit.`,
    });
  }
  if (!tdrPass) {
    warnings.push({
      code: 'TDR_IMPEDANCE_FAIL',
      severity: 'FAIL',
      message: `IPC-TM-650 2.5.5.7A TDR error ${tdrErrorPct.toFixed(2)}% exceeds ±${tdrLimitPct}% (${ipcClass}) tolerance.`,
    });
  }

  const hasFail = warnings.some((w) => w.severity === 'FAIL');
  const hasWarn = warnings.some((w) => w.severity === 'WARN');
  const status = hasFail ? 'critical' : hasWarn ? 'warn' : 'ok';
  const statusText =
    activeSubtab === 'Cavities'
      ? `${cavityType} Cavity ${cavityDepthMils.toFixed(0)}±${depthTolMils} mil · Floor ${remainingFloorMils.toFixed(1)} mil`
      : activeSubtab === 'QA & Coupons'
      ? `IST ΔR ${istDeltaRPct.toFixed(1)}% · Reflow ${reflowDeltaRPct.toFixed(1)}% · TDR ${tdrErrorPct >= 0 ? '+' : ''}${tdrErrorPct.toFixed(1)}%`
      : `${selectedLaminate.standard} · Dk ${selectedLaminate.dk} · Df ${selectedLaminate.df} · Z-Exp ${selectedLaminate.zExpansionPct.toFixed(2)}%`;

  return {
    activeSubtab,
    boardThicknessMils,
    boardThicknessMm,
    // Laminates
    targetFreqGHz,
    reflowTempC,
    minTgC,
    maxDf,
    leadFreeRequired,
    halogenFreeRequired,
    cafResistantRequired,
    selectedLaminate,
    evaluatedLaminates,
    matchingCount,
    zExpansionRisk,
    // Cavities
    cavityType,
    cavityMethod,
    cavityDepthMils,
    cavityLengthMils,
    cavityWidthMils,
    cornerRadiusMils,
    traceKeepoutMils,
    pthKeepoutMils,
    depthTolMils,
    remainingFloorMils,
    cavityAspectRatio,
    cavityChecks,
    // QA & Coupons
    ipcClass,
    hasImpedanceControl,
    hasHighSpeedLoss,
    hasHdiMicrovia,
    istR0Ohms,
    istRFinalOhms,
    istDeltaRPct,
    istLimitPct,
    istPass,
    reflowR0Ohms,
    reflowRFinalOhms,
    reflowDeltaRPct,
    reflowLimitPct,
    reflowPass,
    tdrTargetOhm,
    tdrMeasuredOhm,
    tdrErrorPct,
    tdrLimitPct,
    tdrPass,
    methods: IPC_TM650_METHODS,
    requiredCoupons,
    warnings,
    status,
    statusText,
  };
}
