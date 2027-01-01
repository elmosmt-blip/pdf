// ============================================================================
// Project State Persistence, Shareable #cfg= URL Hash & A/B Design Comparison
// Pure deterministic helpers — works identically in Browser & Node.js tests.
// ============================================================================

function toBase64Url(str) {
  let b64;
  if (typeof Buffer !== 'undefined') {
    b64 = Buffer.from(str, 'utf8').toString('base64');
  } else {
    const bytes = new TextEncoder().encode(str);
    let bin = '';
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    b64 = btoa(bin);
  }
  return b64.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

function fromBase64Url(b64url) {
  const padded = b64url.replace(/-/g, '+').replace(/_/g, '/');
  const padLen = (4 - (padded.length % 4)) % 4;
  const full = padded + '='.repeat(padLen);
  if (typeof Buffer !== 'undefined') {
    return Buffer.from(full, 'base64').toString('utf8');
  }
  const bin = atob(full);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder().decode(bytes);
}

/**
 * Encode active module + inputs + global options into a compact shareable `#cfg=` URL hash.
 */
export function encodeProjectHash({ activeModuleId, activeInputs, globalOpts }) {
  const payload = {
    v: '5.1',
    m: activeModuleId,
    g: globalOpts || {},
    i: activeInputs || {},
  };
  return `#cfg=${toBase64Url(JSON.stringify(payload))}`;
}

/**
 * Safely decode a `#cfg=...` URL hash. Returns `null` if missing or invalid.
 */
export function decodeProjectHash(hashString, validModuleIds = null) {
  if (!hashString || typeof hashString !== 'string') return null;
  const idx = hashString.indexOf('cfg=');
  if (idx === -1) return null;
  const token = hashString.slice(idx + 4).split('&')[0].trim();
  if (!token) return null;

  try {
    const json = fromBase64Url(token);
    const parsed = JSON.parse(json);
    if (!parsed || typeof parsed !== 'object' || typeof parsed.m !== 'string') return null;
    if (validModuleIds && !validModuleIds.has(parsed.m)) return null;
    return {
      version: parsed.v || '5.1',
      activeModuleId: parsed.m,
      globalOpts: parsed.g && typeof parsed.g === 'object' ? parsed.g : null,
      activeInputs: parsed.i && typeof parsed.i === 'object' ? parsed.i : null,
    };
  } catch {
    return null;
  }
}

/**
 * Extract readable scalar numbers/strings from a result or input object for A/B diffing.
 */
function extractScalars(obj) {
  const out = {};
  if (!obj || typeof obj !== 'object') return out;
  for (const [k, v] of Object.entries(obj)) {
    if (typeof v === 'number' && Number.isFinite(v)) {
      out[k] = v;
    } else if (typeof v === 'string' && v.length <= 48) {
      out[k] = v;
    } else if (typeof v === 'boolean') {
      out[k] = v;
    }
  }
  return out;
}

/**
 * Capture an immutable Design Snapshot (Design A or Design B) for A/B Comparison.
 */
export function captureDesignSnapshot({
  label = 'Design A',
  moduleMeta,
  inputs,
  globalOpts,
  result,
  kpiSummary,
}) {
  return {
    label,
    capturedAt: new Date().toISOString(),
    moduleId: moduleMeta?.id || '',
    moduleLabel: moduleMeta?.tabLabel || '',
    standard: moduleMeta?.standard || '',
    substrate: `${globalOpts?.substrateId || ''} (Er=${globalOpts?.er ?? ''})`,
    inputs: JSON.parse(JSON.stringify(inputs || {})),
    globalOpts: JSON.parse(JSON.stringify(globalOpts || {})),
    inputScalars: extractScalars(inputs),
    resultScalars: extractScalars(result),
    kpiPrimary: kpiSummary?.primary || null,
    kpiSecondary: kpiSummary?.secondary || null,
    releaseSignal: kpiSummary?.release?.signal || '',
  };
}

/**
 * Compute side-by-side A vs B comparison rows for inputs and outputs.
 */
export function buildAbComparisonRows(snapA, snapB) {
  if (!snapA || !snapB) return { inputDiffs: [], resultDiffs: [] };

  const diffMaps = (mapA, mapB) => {
    const keys = Array.from(new Set([...Object.keys(mapA || {}), ...Object.keys(mapB || {})]));
    const rows = [];
    for (const key of keys) {
      const a = mapA?.[key];
      const b = mapB?.[key];
      if (a === undefined && b === undefined) continue;
      let delta = null;
      let deltaPct = null;
      let changed = a !== b;
      if (typeof a === 'number' && typeof b === 'number') {
        delta = b - a;
        deltaPct = Math.abs(a) > 1e-9 ? ((b - a) / Math.abs(a)) * 100 : null;
        changed = Math.abs(delta) > 1e-6;
      }
      rows.push({
        key,
        a,
        b,
        delta,
        deltaPct,
        changed,
      });
    }
    return rows;
  };

  return {
    inputDiffs: diffMaps(snapA.inputScalars, snapB.inputScalars),
    resultDiffs: diffMaps(snapA.resultScalars, snapB.resultScalars),
  };
}

const KNOWN_ENGINEERING_LABELS = {
  planeWidthMm: 'Plane Width (mm)',
  planeLengthMm: 'Plane Length (mm)',
  planeCopperOz: 'Copper Weight (oz)',
  parallelPlanes: 'Parallel Planes (N)',
  bgaPitchMm: 'BGA Ball Pitch (mm)',
  antipadDiamMm: 'Anti-Pad Ø (mm)',
  perforatedFracPct: 'Perforated Span (%)',
  powerViaCount: 'Power Vias (N)',
  viaDrillMm: 'Via Drill Ø (mm)',
  viaPlatingUm: 'Barrel Plating (µm)',
  viaLengthMm: 'Barrel Length (mm)',
  railVoltageV: 'Rail Voltage (V)',
  loadCurrentAmps: 'Load Current (A)',
  maxIrDropPct: 'Max IR Budget (%)',
  irDropMv: 'Total DC IR Drop (mV)',
  irDropPct: 'DC IR Drop (%)',
  rTotalPdnMohm: 'Total PDN Resistance (mΩ)',
  rPlaneEffMohm: 'Effective Plane R (mΩ)',
  rViaArrayMohm: 'Via Array R (mΩ)',
  rSheetMohmSq: 'Sheet Resistance (mΩ/□)',
  swissCheesePenalty: 'Swiss-Cheese Factor (×)',
  ligamentWebMm: 'Copper Web Width (mm)',
  webMerged: 'Anti-Pads Merged',
  peakViaCurrentA: 'Peak Via Current (A)',
  avgViaCurrentA: 'Avg Via Current (A)',
  crowdingRatio: 'Via Crowding Ratio (×)',
  webCurrentDensityAMm2: 'Web Current Density (A/mm²)',
  jouleHeatW: 'Joule Heat Loss (W)',
  planeDistanceMils: 'Plane Pair Gap (mil)',
  planeAreaSqIn: 'Plane Area (in²)',
  mlccCapCount: 'MLCC Count (N)',
  bulkCapCount: 'Bulk Cap Count (N)',
  zTargetOhm: 'Target Impedance Z_t (Ω)',
  drillMils: 'Finished Drill (mil)',
  padMils: 'Pad Diameter (mil)',
  maskColor: 'Solder Mask Color',
  maskImaging: 'Mask Imaging',
  maskExpansionMils: 'Mask Expansion (mil)',
  padToPadGapMils: 'Pad-to-Pad Gap (mil)',
  padImbalancePct: 'Pad Imbalance (%)',
  estFinishedArMils: 'Est. Finished AR (mil)',
  slotLengthMm: 'Slot Length (mm)',
  apertureShape: 'Aperture Shape',
  apertureMaxDimMm: 'Max Aperture Dim (mm)',
  apertureCount: 'Aperture Count (N)',
  hasStitchCap: 'Stitching Cap',
  stencilThicknessMm: 'Stencil Thickness (mm)',
  apertureWidthMm: 'Aperture Width (mm)',
  apertureLengthMm: 'Aperture Length (mm)',
  stencilTech: 'Stencil Process',
  powderType: 'Solder Powder',
  qfnTargetCoveragePct: 'QFN Coverage (%)',
  backdrilled: 'Via Backdrill',
  viaStubMils: 'Via Stub (mil)',
  tanDRef: 'Laminate tanD',
  erRef: 'Laminate Dk (Er)',
  hurayRoughnessUm: 'Copper Rq (µm)',
  zDiffActualOhm: 'Diff Impedance (Ω)',
  traceLengthIn: 'Trace Length (in)',
  bendRadiusMm: 'Bend Radius (mm)',
  copperFoilType: 'Copper Foil',
  adhesiveMode: 'Bondline System',
  glassStyle: 'Glass Weave Style',
  routeAngleDeg: 'Routing Angle (°)',
  selectedLaminateId: 'Laminate Spec',
  istRFinalOhms: 'IST Final R (Ω)',
  istRInitOhms: 'IST Initial R (Ω)',
  reflowRFinalOhms: 'Reflow Final R (Ω)',
  reflowRInitOhms: 'Reflow Initial R (Ω)',
  halogenFreeRequired: 'Halogen-Free',
  cavityType: 'Cavity Class',
  cavityMethod: 'Cavity Process',
  cavityDepthMils: 'Cavity Depth (mil)',
  cavityLengthMils: 'Cavity Length (mil)',
  cavityWidthMils: 'Cavity Width (mil)',
  cornerRadiusMils: 'Corner Radius (mil)',
  traceKeepoutMils: 'Trace Keepout (mil)',
  pthKeepoutMils: 'PTH Keepout (mil)',
  hasImpedanceControl: 'Impedance Control',
  hasHighSpeedLoss: 'High-Speed Loss',
  hasHdiMicrovia: 'HDI Microvia',
  tdrTargetOhm: 'TDR Target (Ω)',
  tdrMeasuredOhm: 'TDR Measured (Ω)',
  boardThicknessMils: 'Board Thickness (mil)',
  ipcClass: 'IPC Class',
  holeFeature: 'Hole Type',
  laminateCteZppm: 'Laminate Z-CTE (ppm/°C)',
  viaArrangement: 'Microvia Architecture',
  fillType: 'Microvia Fill',
  processNode: 'Fab Process Node',
  traceWidthUm: 'Trace Width (µm)',
  traceSpaceUm: 'Trace Space (µm)',
  copperThicknessUm: 'Copper Thickness (µm)',
  rqUm: 'Copper Roughness Rq (µm)',
  tanD: 'Dielectric tanD',
  workingVoltageVrms: 'Working Voltage (Vrms)',
  conductorGapMm: 'Conductor Gap (mm)',
  materialGroup: 'CTI Material Group',
  barrierType: 'Isolation Barrier',
  thermalViaCount: 'Thermal Vias (N)',
  viaDrillMils: 'Via Drill Ø (mil)',
  powerWatts: 'Power Dissipation (W)',
  stitchCount: 'GND Return Vias (N)',
  stitchRadiusMils: 'Return Via Distance (mil)',
  backdrillEnabled: 'Via Backdrill',
  stubLengthMils: 'Via Stub Length (mil)',
  backdrillResidualMils: 'Backdrill Residual (mil)',
  prepregHeightMils: 'Prepreg Height (mil)',
  targetImpedance: 'Target Impedance (Ω)',
  densityLevel: 'IPC-7351 Density',
  fabTolMm: 'Fab Tolerance (mm)',
};

const ACRONYM_FIXES = [
  [/\bIst\b/g, 'IST'],
  [/\bPth\b/g, 'PTH'],
  [/\bHdi\b/g, 'HDI'],
  [/\bTdr\b/g, 'TDR'],
  [/\bPcb\b/g, 'PCB'],
  [/\bLpi\b/g, 'LPI'],
  [/\bQfn\b/g, 'QFN'],
  [/\bBga\b/g, 'BGA'],
  [/\bEmi\b/g, 'EMI'],
  [/\bEmc\b/g, 'EMC'],
  [/\bPdn\b/g, 'PDN'],
  [/\bMlcc\b/g, 'MLCC'],
  [/\bIpc\b/g, 'IPC'],
  [/\bEsd\b/g, 'ESD'],
  [/\bTvs\b/g, 'TVS'],
  [/\bCti\b/g, 'CTI'],
  [/\bRf\b/g, 'RF'],
  [/\bHv\b/g, 'HV'],
  [/\bDc\b/g, 'DC'],
  [/\bAc\b/g, 'AC'],
  [/\bCte\b/g, 'CTE'],
  [/\bSpi\b/g, 'SPI'],
  [/\bLdi\b/g, 'LDI'],
  [/\bUhdi\b/g, 'UHDI'],
  [/\bMsap\b/g, 'mSAP'],
  [/\bPam4\b/g, 'PAM4'],
  [/\bSmd\b/g, 'SMD'],
  [/\bGnd\b/g, 'GND'],
  [/\bEsl\b/g, 'ESL'],
  [/\bEsr\b/g, 'ESR'],
];

/**
 * Formats internal camelCase calculator keys into readable engineering labels with units.
 */
export function formatEngineeringKey(key = '') {
  if (!key) return '';
  if (KNOWN_ENGINEERING_LABELS[key]) return KNOWN_ENGINEERING_LABELS[key];
  const unitSuffixes = [
    [/MohmSq$/, ' (mΩ/□)'],
    [/Mohm$/, ' (mΩ)'],
    [/Ohms?$/, ' (Ω)'],
    [/Mhz$|MHz$/, ' (MHz)'],
    [/Ghz$|GHz$/, ' (GHz)'],
    [/Khz$|kHz$/, ' (kHz)'],
    [/Mils$/, ' (mil)'],
    [/Mm2$/, ' (mm²)'],
    [/Mm$/, ' (mm)'],
    [/Um$/, ' (µm)'],
    [/Mv$/, ' (mV)'],
    [/Pct$/, ' (%)'],
    [/Db$/, ' (dB)'],
    [/Nh$/, ' (nH)'],
    [/Uh$/, ' (µH)'],
    [/Pf$/, ' (pF)'],
    [/Nf$/, ' (nF)'],
    [/Oz$/, ' (oz)'],
    [/Deg$/, ' (°)'],
    [/Ps$/, ' (ps)'],
    [/Ns$/, ' (ns)'],
    [/In$/, ' (in)'],
    [/Amps$|A$/, ' (A)'],
    [/Watts$|W$/, ' (W)'],
    [/Vrms$/, ' (Vrms)'],
    [/V$/, ' (V)'],
    [/C$/, ' (°C)'],
  ];
  let base = key.replace(/^has(?=[A-Z])/, '').replace(/Id$/, '');
  let unit = '';
  for (const [re, u] of unitSuffixes) {
    if (re.test(base) && base.length > 2) {
      base = base.replace(re, '');
      unit = u;
      break;
    }
  }
  const words = base
    .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
    .replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
    .replace(/_/g, ' ')
    .trim();
  let titled = words
    .split(/\s+/)
    .map((w) => (w ? w.charAt(0).toUpperCase() + w.slice(1) : ''))
    .join(' ');
  for (const [re, rep] of ACRONYM_FIXES) {
    titled = titled.replace(re, rep);
  }
  return `${titled}${unit}`;
}

/**
 * Formats scalar engineering parameter values for crisp UI display (never emits 'undefined').
 */
export function formatEngineeringValue(val) {
  if (val === undefined || val === null || val === '') return '—';
  if (typeof val === 'boolean') return val ? 'Enabled' : 'Disabled';
  if (typeof val === 'number') {
    if (!Number.isFinite(val)) return '—';
    return Number(val.toPrecision(4)).toString();
  }
  const s = String(val);
  const ipcMatch = s.match(/^ipc(\d+)-(\w+)$/i);
  if (ipcMatch) return `IPC-${ipcMatch[1]}/${ipcMatch[2].toUpperCase()}`;
  const rogersMatch = s.match(/^rogers-([a-z0-9]+)$/i);
  if (rogersMatch) return `Rogers ${rogersMatch[1].toUpperCase()}`;
  return s;
}
