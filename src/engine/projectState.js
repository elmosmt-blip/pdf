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
