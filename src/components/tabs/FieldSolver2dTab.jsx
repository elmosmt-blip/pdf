// ============================================================================
// EXT-12 Tab: 2D Quasi-Static Finite-Difference Laplace EM Field Solver (v9.0)
// Includes interactive 2D |E(x,y)| & V(x,y) Field Cross-Section Visualizer
// ============================================================================
import React from 'react';
import { FIELD_SOLVER_TOPOLOGIES } from '../../engine/calculators/ext_field_solver_2d.js';

function Field({ label, hint, children }) {
  return (
    <div className="field-row">
      <div className="field-label">
        <span>{label}</span>
        {hint && <span className="field-hint">{hint}</span>}
      </div>
      <div className="field-control">{children}</div>
    </div>
  );
}

function heatCssColor(norm) {
  const t = Math.max(0, Math.min(1, norm));
  let r, g, b;
  if (t < 0.33) {
    const u = t / 0.33;
    r = Math.round((0.06 + 0.08 * u) * 255);
    g = Math.round((0.12 + 0.56 * u) * 255);
    b = Math.round((0.30 + 0.56 * u) * 255);
  } else if (t < 0.66) {
    const u = (t - 0.33) / 0.33;
    r = Math.round((0.14 + 0.82 * u) * 255);
    g = Math.round((0.68 + 0.08 * u) * 255);
    b = Math.round((0.86 - 0.66 * u) * 255);
  } else {
    const u = (t - 0.66) / 0.34;
    r = Math.round((0.96 + 0.04 * u) * 255);
    g = Math.round((0.76 - 0.56 * u) * 255);
    b = Math.round((0.20 - 0.08 * u) * 255);
  }
  return `rgb(${r},${g},${b})`;
}

export default function FieldSolver2dTab({ inputs, onChange, result }) {
  const set = (k) => (e) => {
    const val = e.target.type === 'number' ? Number(e.target.value) : e.target.value;
    onChange({ ...inputs, [k]: val });
  };

  const rows = result.fieldMap || [];
  const mapH = rows.length;
  const mapW = mapH > 0 ? rows[0].length : 0;
  const peakE = Math.max(1e-4, result.peakEFieldVPerMil || 0.2);

  return (
    <div className="tab-grid-two">
      <div className="panel-card">
        <div className="panel-title">2D Cross-Section Geometry (Finite-Volume PDE)</div>
        <Field label="Cross-Section Topology">
          <select value={inputs.topology} onChange={set('topology')}>
            {FIELD_SOLVER_TOPOLOGIES.map((top) => (
              <option key={top} value={top}>
                {top}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Transmission Mode">
          <select value={inputs.pairMode} onChange={set('pairMode')}>
            <option value="Single-Ended">Single-Ended (Z0)</option>
            <option value="Differential Pair">Differential Pair (Even / Odd / Z_diff)</option>
          </select>
        </Field>
        <Field label="Trace Bottom Width / Copper T" hint="mils">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
            <input
              type="number"
              min="1.5"
              max="80"
              step="0.5"
              value={inputs.widthMils}
              onChange={set('widthMils')}
            />
            <input
              type="number"
              min="0.35"
              max="6"
              step="0.1"
              value={inputs.copperThickMils}
              onChange={set('copperThickMils')}
            />
          </div>
        </Field>
        {inputs.pairMode === 'Differential Pair' && (
          <Field label="Diff Pair Edge Spacing (S)" hint="mils">
            <input
              type="number"
              min="1.5"
              max="60"
              step="0.5"
              value={inputs.spacingMils}
              onChange={set('spacingMils')}
            />
          </Field>
        )}
        <Field label="Trapezoidal Etch Angle" hint="deg (90° = rect)">
          <input
            type="number"
            min="55"
            max="90"
            step="1"
            value={inputs.etchAngleDeg}
            onChange={set('etchAngleDeg')}
          />
        </Field>
        <Field label="Dielectric 1 (Core/Sub): H1 / Dk1" hint="mils / εr">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
            <input
              type="number"
              min="2"
              max="60"
              step="0.5"
              value={inputs.h1Mils}
              onChange={set('h1Mils')}
            />
            <input
              type="number"
              min="1.5"
              max="12"
              step="0.05"
              value={inputs.er1}
              onChange={set('er1')}
            />
          </div>
        </Field>
        {inputs.topology === 'Inhomogeneous Stripline' && (
          <Field label="Dielectric 2 (Prepreg): H2 / Dk2" hint="mils / εr">
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
              <input
                type="number"
                min="2"
                max="60"
                step="0.5"
                value={inputs.h2Mils}
                onChange={set('h2Mils')}
              />
              <input
                type="number"
                min="1.5"
                max="12"
                step="0.05"
                value={inputs.er2}
                onChange={set('er2')}
              />
            </div>
          </Field>
        )}
        {(inputs.topology === 'Coated Microstrip' ||
          inputs.topology === 'Coplanar Waveguide (CBCPW)') && (
          <Field label="Solder Mask Overcoat: t_sm / Dk_sm" hint="mils / εr">
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
              <input
                type="number"
                min="0"
                max="4"
                step="0.1"
                value={inputs.solderMaskMils}
                onChange={set('solderMaskMils')}
              />
              <input
                type="number"
                min="2.0"
                max="6.0"
                step="0.1"
                value={inputs.erSolderMask}
                onChange={set('erSolderMask')}
              />
            </div>
          </Field>
        )}
        {inputs.topology === 'Coplanar Waveguide (CBCPW)' && (
          <Field label="Coplanar GND Gap (G)" hint="mils">
            <input
              type="number"
              min="2"
              max="50"
              step="0.5"
              value={inputs.cpwGapMils}
              onChange={set('cpwGapMils')}
            />
          </Field>
        )}
        <Field label="FDM Mesh Resolution">
          <select value={inputs.gridQuality} onChange={set('gridQuality')}>
            <option value="Fast (72×44)">Fast (72×44 · 3.1k cells)</option>
            <option value="Standard (96×56)">Standard (96×56 · 5.4k cells)</option>
            <option value="High (120×68)">High (120×68 · 8.1k cells)</option>
          </select>
        </Field>
      </div>

      <div className="panel-card">
        <div className={`status-banner ${result.status === 'warn' ? 'pill-warn' : 'pill-ok'}`}>
          {result.statusText}
        </div>

        <div className="kpi-grid-3" style={{ marginTop: '10px' }}>
          <div className="kpi-box">
            <span className="kpi-lbl">{result.isDiff ? 'Solved Z_diff' : 'Solved Z0'}</span>
            <strong className="kpi-val">
              {(result.isDiff ? result.zDiffOhm : result.z0Ohm).toFixed(2)} Ω
            </strong>
            <span className="kpi-sub">
              {result.isDiff
                ? `Z_odd ${result.zOddOhm.toFixed(1)} · Z_even ${result.zEvenOhm.toFixed(1)}`
                : `Δ vs Analyt: ${result.deltaVsAnalyticalOhm >= 0 ? '+' : ''}${result.deltaVsAnalyticalOhm.toFixed(2)} Ω`}
            </span>
          </div>
          <div className="kpi-box">
            <span className="kpi-lbl">Effective Dk (ε_eff)</span>
            <strong className="kpi-val">{result.erEff.toFixed(3)}</strong>
            <span className="kpi-sub">{result.tpdPsPerIn.toFixed(1)} ps/in</span>
          </div>
          <div className="kpi-box">
            <span className="kpi-lbl">RLGC: C / L</span>
            <strong className="kpi-val">{result.cPfPerM.toFixed(1)} pF/m</strong>
            <span className="kpi-sub">{result.lNhPerM.toFixed(0)} nH/m</span>
          </div>
        </div>

        <div className="metric-table" style={{ marginTop: '10px' }}>
          <div className="metric-row">
            <span>Trapezoid W_bot / W_top</span>
            <strong>
              {result.widthMils.toFixed(2)} / {result.wTopMils.toFixed(2)} mil ({result.etchAngleDeg}°)
            </strong>
          </div>
          <div className="metric-row">
            <span>Peak |E(x,y)| / Mesh Convergence</span>
            <strong>
              {result.peakEFieldVPerMil.toFixed(3)} V/mil · {result.totalIterations} SOR iters
            </strong>
          </div>
          {result.isDiff && (
            <div className="metric-row">
              <span>Coupling k_C / k_L &amp; Modal Skew (FEXT)</span>
              <strong>
                {(result.kC * 100).toFixed(1)}% / {(result.kL * 100).toFixed(1)}% ·{' '}
                {result.modalSkewPsPerIn.toFixed(2)} ps/in
              </strong>
            </div>
          )}
        </div>

        <div className="panel-title" style={{ marginTop: '14px' }}>
          2D Cross-Section Electric Field Heatmap |E(x,y)| (Solved ∇·(ε∇V) = 0)
        </div>
        <div
          style={{
            background: '#080e18',
            borderRadius: '10px',
            border: '1px solid rgba(148,163,184,0.22)',
            padding: '8px',
          }}
        >
          <svg
            viewBox={`0 0 ${mapW} ${mapH}`}
            style={{ width: '100%', height: '195px', display: 'block', borderRadius: '6px' }}
            preserveAspectRatio="none"
          >
            {rows.map((rowArr, j) => {
              const svgY = mapH - 1 - j;
              return rowArr.map((cell, i) => {
                let fill;
                if (cell.t === 2) fill = '#f59e0b';
                else if (cell.t === 3) fill = '#38bdf8';
                else if (cell.t === 1) fill = '#b87333';
                else fill = heatCssColor(Math.pow(Math.min(1, cell.e / (peakE * 0.85)), 0.55));
                return <rect key={`${j}-${i}`} x={i} y={svgY} width="1.05" height="1.05" fill={fill} />;
              });
            })}
          </svg>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              fontSize: '10px',
              fontFamily: 'monospace',
              color: '#94a3b8',
              marginTop: '5px',
            }}
          >
            <span>0 V/mil (Low E)</span>
            <span>■ Gold/Blue = Copper Trace · Brown = GND</span>
            <span>{peakE.toFixed(3)} V/mil (Peak E)</span>
          </div>
        </div>

        {result.notes?.length > 0 && (
          <ul className="rec-list" style={{ marginTop: '10px' }}>
            {result.notes.map((n, i) => (
              <li key={i}>{n}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
