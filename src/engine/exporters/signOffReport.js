// ============================================================================
// Single-Page Engineering Design Sign-Off Report Generator (HTML / Print PDF)
// Embeds KPI release signal, live 3D WebGL viewport PNG snapshot, parameters,
// solved outputs, stackup build table, and verification audit trail.
// ============================================================================
import { normalizeStackupForExport } from './edaExporters.js';

function escHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function fmtCell(v) {
  if (v === null || v === undefined) return '—';
  if (typeof v === 'number') {
    if (!Number.isFinite(v)) return '∞';
    return String(Number(v.toPrecision(6)));
  }
  if (typeof v === 'boolean') return v ? 'Yes' : 'No';
  if (Array.isArray(v)) return `${v.length} items`;
  if (typeof v === 'object') return JSON.stringify(v);
  return String(v);
}

/**
 * Build a self-contained, print-ready standalone HTML Design Sign-Off Sheet
 * that opens cleanly in any browser or exports directly to 1–2 page PDF.
 */
export function buildSignOffReportHtml({
  activeModule,
  activeInputs = {},
  activeResult = {},
  globalOpts = {},
  kpiSummary = null,
  fabPreset = null,
  stackupLayers = [],
  stackupResult = null,
  snapshotDataUrl = null,
  documentTitle = '',
  generatedAt = new Date().toISOString(),
}) {
  const title =
    documentTitle ||
    `PCB Design Sign-Off Report — ${activeModule?.tabLabel || 'Module'}`;
  const signal = kpiSummary?.release?.signal || 'REVIEW';
  const tone = kpiSummary?.release?.tone || 'emerald';
  const signalBg =
    tone === 'red' ? '#dc2626' : tone === 'amber' ? '#d97706' : '#059669';

  const inputRows = Object.entries(activeInputs)
    .filter(([, v]) => typeof v !== 'object' || v === null)
    .map(
      ([k, v]) =>
        `<tr><td class="k">${escHtml(k)}</td><td class="v">${escHtml(fmtCell(v))}</td></tr>`
    )
    .join('\n');

  const outputRows = Object.entries(activeResult)
    .filter(
      ([k, v]) =>
        k !== 'statusText' &&
        (typeof v === 'number' || typeof v === 'string' || typeof v === 'boolean')
    )
    .slice(0, 28)
    .map(
      ([k, v]) =>
        `<tr><td class="k">${escHtml(k)}</td><td class="v">${escHtml(fmtCell(v))}</td></tr>`
    )
    .join('\n');

  const normStack =
    Array.isArray(stackupLayers) && stackupLayers.length > 0
      ? normalizeStackupForExport({
          layers: stackupLayers,
          globalOpts,
          fabPreset,
          stackupResult,
        })
      : null;

  const stackRows = normStack
    ? normStack.allLayers
        .map(
          (l) => `<tr>
            <td>${l.seq}</td>
            <td><strong>${escHtml(l.name)}</strong></td>
            <td>${escHtml(l.type)}</td>
            <td>${escHtml(l.construction)}</td>
            <td class="num">${l.thicknessMm.toFixed(4)} mm (${l.thicknessMils.toFixed(2)} mil)</td>
            <td class="num">${l.isCopper ? `${l.cuOz} oz` : `${l.er.toFixed(2)} / ${l.tanD.toFixed(3)}`}</td>
          </tr>`
        )
        .join('\n')
    : '';

  const checksHtml = (kpiSummary?.actions || [])
    .map((a) => {
      const cls =
        a.level === 'PASS' ? 'pass' : a.level === 'WARN' ? 'warn' : 'info';
      return `<div class="check ${cls}">
        <span class="pill">${escHtml(a.level)}</span>
        <div><strong>${escHtml(a.title)}</strong><div class="detail">${escHtml(a.detail)}</div></div>
      </div>`;
    })
    .join('\n');

  const snapshotBlock = snapshotDataUrl
    ? `<div class="card">
        <h3>3D CAD / EM Viewport Snapshot</h3>
        <img class="snap" src="${snapshotDataUrl}" alt="3D CAD Viewport Snapshot" />
      </div>`
    : '';

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>${escHtml(title)}</title>
<style>
  @page { size: A4; margin: 12mm; }
  * { box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 18px; font-size: 12px; line-height: 1.4; }
  .sheet { max-width: 960px; margin: 0 auto; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 20px 24px; }
  .hdr { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #0f172a; padding-bottom: 12px; margin-bottom: 14px; gap: 16px; }
  .hdr h1 { margin: 0; font-size: 18px; letter-spacing: -0.01em; }
  .sub { color: #475569; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 11px; margin-top: 4px; }
  .badge { background: ${signalBg}; color: #fff; font-weight: 700; font-family: ui-monospace, monospace; padding: 6px 12px; border-radius: 6px; font-size: 12px; white-space: nowrap; }
  .kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 14px; }
  .kpi { border: 1px solid #cbd5e1; border-radius: 8px; padding: 9px 12px; background: #f8fafc; }
  .kpi .lbl { font-size: 10px; text-transform: uppercase; letter-spacing: 0.06em; color: #64748b; font-weight: 700; }
  .kpi .val { font-size: 15px; font-weight: 700; font-family: ui-monospace, monospace; color: #0f172a; margin-top: 2px; }
  .kpi .note { font-size: 10.5px; color: #475569; margin-top: 2px; }
  .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 12px; }
  .card { border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 12px; margin-bottom: 12px; break-inside: avoid; }
  .card h3 { margin: 0 0 8px 0; font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.05em; color: #0f172a; border-bottom: 1px solid #e2e8f0; padding-bottom: 5px; }
  table { width: 100%; border-collapse: collapse; font-family: ui-monospace, monospace; font-size: 10.5px; }
  td, th { padding: 3px 6px; border-bottom: 1px solid #f1f5f9; text-align: left; }
  th { background: #f8fafc; color: #475569; font-weight: 600; }
  td.k { color: #475569; }
  td.v, td.num { text-align: right; font-weight: 600; color: #0f172a; }
  .snap { width: 100%; max-height: 270px; object-fit: contain; background: #0b1119; border-radius: 6px; border: 1px solid #cbd5e1; }
  .check { display: flex; gap: 8px; align-items: flex-start; padding: 6px 8px; border-radius: 6px; margin-bottom: 6px; border: 1px solid #e2e8f0; }
  .check.pass { background: #ecfdf5; border-color: #a7f3d0; }
  .check.warn { background: #fffbeb; border-color: #fde68a; }
  .check.info { background: #f0f9ff; border-color: #bae6fd; }
  .pill { font-family: ui-monospace, monospace; font-size: 9.5px; font-weight: 700; padding: 2px 6px; border-radius: 4px; background: #0f172a; color: #fff; }
  .detail { color: #334155; font-size: 11px; margin-top: 2px; }
  .signoff { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 14px; padding-top: 10px; border-top: 1px solid #cbd5e1; font-size: 10.5px; color: #475569; }
  .sigline { border-bottom: 1px solid #94a3b8; height: 22px; margin-top: 4px; }
  @media print { body { background: #fff; padding: 0; } .sheet { border: none; padding: 0; max-width: none; } }
</style>
</head>
<body>
  <div class="sheet">
    <div class="hdr">
      <div>
        <h1>${escHtml(title)}</h1>
        <div class="sub">
          Standard: ${escHtml(activeModule?.standard || '')} ·
          Substrate: ${escHtml(globalOpts?.substrateId || '')} (Dk=${escHtml(globalOpts?.er)}, Df=${escHtml(globalOpts?.df)}, Tg=${escHtml(globalOpts?.tg)}°C) ·
          ${fabPreset ? `Fab Profile: ${escHtml(fabPreset.vendor)} ${escHtml(fabPreset.code)}` : 'Custom Stackup'} ·
          Generated: ${escHtml(generatedAt)}
        </div>
      </div>
      <div class="badge">${escHtml(signal)}</div>
    </div>

    <div class="kpis">
      <div class="kpi">
        <div class="lbl">${escHtml(kpiSummary?.primary?.label || 'PRIMARY KPI')}</div>
        <div class="val">${escHtml(kpiSummary?.primary?.value || '—')}</div>
        <div class="note">${escHtml(kpiSummary?.primary?.note || '')}</div>
      </div>
      <div class="kpi">
        <div class="lbl">${escHtml(kpiSummary?.secondary?.label || 'SECONDARY KPI')}</div>
        <div class="val">${escHtml(kpiSummary?.secondary?.value || '—')}</div>
        <div class="note">${escHtml(kpiSummary?.secondary?.note || '')}</div>
      </div>
      <div class="kpi">
        <div class="lbl">MEASUREMENT / FAB TIER</div>
        <div class="val">${escHtml(globalOpts?.units || 'Imperial')} · ${escHtml(fabPreset?.shortLabel || 'Custom')}</div>
        <div class="note">${escHtml(fabPreset?.tier || 'Engineering Workbench v6.5')}</div>
      </div>
    </div>

    ${snapshotBlock}

    <div class="grid2">
      <div class="card">
        <h3>Design Input Parameters</h3>
        <table><tbody>${inputRows}</tbody></table>
      </div>
      <div class="card">
        <h3>Solved Engineering Results</h3>
        <table><tbody>${outputRows}</tbody></table>
      </div>
    </div>

    ${
      normStack
        ? `<div class="card">
            <h3>PCB Stackup Build Table (${normStack.copperCount}L · Overall ${normStack.totalOverallMm.toFixed(3)} mm ±${normStack.tolMm.toFixed(2)} mm · ${escHtml(normStack.finish)})</h3>
            <table>
              <thead><tr><th>#</th><th>Layer</th><th>Type</th><th>Construction</th><th style="text-align:right">Thickness</th><th style="text-align:right">Cu / Dk·Df</th></tr></thead>
              <tbody>${stackRows}</tbody>
            </table>
          </div>`
        : ''
    }

    <div class="card">
      <h3>Automated Design Verification &amp; Standards Audit</h3>
      ${checksHtml || '<div class="detail">No warnings emitted.</div>'}
    </div>

    <div class="signoff">
      <div>Prepared By (Hardware Eng.)<div class="sigline"></div></div>
      <div>Reviewed By (SI / DFM Lead)<div class="sigline"></div></div>
      <div>PCB Revision / Fab ECO<div class="sigline"></div></div>
      <div>Release Approval Date<div class="sigline"></div></div>
    </div>
  </div>
</body>
</html>`;
}
