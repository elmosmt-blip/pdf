// ============================================================================
// Group G Tabs: Sprint 4 (v8.0) Advanced EMC & Power / Magnetics
//   - EXT-10: EMI / EMC Slot Antenna, Return-Path Discontinuity & Shield Can
//   - EXT-11: Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer
// ============================================================================
import React from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  Legend,
} from 'recharts';
import {
  SHIELD_MATERIALS,
  EMI_LIMIT_STANDARDS,
} from '../../engine/calculators/ext_emi_slot_shield.js';
import { WINDING_INTERLEAVE_MODES } from '../../engine/calculators/ext_ir_planar_mag.js';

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

function StatusPill({ status, text }) {
  const cls =
    status === 'critical' ? 'pill-crit' : status === 'warn' ? 'pill-warn' : 'pill-ok';
  return <div className={`status-banner ${cls}`}>{text}</div>;
}

// ============================================================================
// EXT-10: EMI / EMC Slot Antenna, Return-Path Discontinuity & Shield Can
// ============================================================================
export function ExtEmiSlotShieldTab({ inputs, onChange, result }) {
  const set = (k) => (e) => {
    const val =
      e.target.type === 'checkbox'
        ? e.target.checked
        : e.target.type === 'number'
        ? Number(e.target.value)
        : e.target.value;
    onChange({ ...inputs, [k]: val });
  };

  return (
    <div className="tab-grid-two">
      <div className="panel-card">
        <div className="panel-title">Return-Path Split &amp; Slot Antenna</div>
        <Field label="EMC Limit Standard">
          <select value={inputs.emiStandard} onChange={set('emiStandard')}>
            {Object.values(EMI_LIMIT_STANDARDS).map((s) => (
              <option key={s.id} value={s.id}>
                {s.label}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Evaluation Frequency" hint="MHz">
          <input
            type="number"
            min="10"
            max="12000"
            step="10"
            value={inputs.evalFreqMhz}
            onChange={set('evalFreqMhz')}
          />
        </Field>
        <Field label="Plane Slot Length (L)" hint="mm">
          <input
            type="number"
            min="1"
            max="250"
            step="1"
            value={inputs.slotLengthMm}
            onChange={set('slotLengthMm')}
          />
        </Field>
        <Field label="Plane Slot Width (W)" hint="mm">
          <input
            type="number"
            min="0.1"
            max="25"
            step="0.1"
            value={inputs.slotWidthMm}
            onChange={set('slotWidthMm')}
          />
        </Field>
        <Field label="Trace Height Above GND (h)" hint="mils">
          <input
            type="number"
            min="1.5"
            max="60"
            step="0.5"
            value={inputs.traceHeightMils}
            onChange={set('traceHeightMils')}
          />
        </Field>
        <Field label="Trace Length / Signal I_dm" hint="mm / mA">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
            <input
              type="number"
              min="5"
              max="300"
              step="5"
              value={inputs.traceLengthMm}
              onChange={set('traceLengthMm')}
            />
            <input
              type="number"
              min="0.1"
              max="500"
              step="1"
              value={inputs.signalCurrentMa}
              onChange={set('signalCurrentMa')}
            />
          </div>
        </Field>
        <Field label="CM Cable Current / Length" hint="µA / m">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
            <input
              type="number"
              min="0.1"
              max="5000"
              step="1"
              value={inputs.commonModeCurrentUa}
              onChange={set('commonModeCurrentUa')}
            />
            <input
              type="number"
              min="0.1"
              max="3.0"
              step="0.1"
              value={inputs.cableLengthM}
              onChange={set('cableLengthM')}
            />
          </div>
        </Field>
        <Field label="Bridge Split w/ Stitching Cap">
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={Boolean(inputs.hasStitchCap)}
              onChange={set('hasStitchCap')}
            />
            <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
              {inputs.hasStitchCap ? '0402 Stitching Cap Active' : 'No Bridge (Open Split)'}
            </span>
          </label>
        </Field>
        {inputs.hasStitchCap && (
          <Field label="Stitch Cap C / ESL / ESR" hint="nF / nH / Ω">
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '6px' }}>
              <input
                type="number"
                min="0.1"
                max="1000"
                step="1"
                value={inputs.stitchCapNf}
                onChange={set('stitchCapNf')}
              />
              <input
                type="number"
                min="0.2"
                max="10"
                step="0.1"
                value={inputs.stitchCapEslNh}
                onChange={set('stitchCapEslNh')}
              />
              <input
                type="number"
                min="0.005"
                max="2"
                step="0.01"
                value={inputs.stitchCapEsrOhm}
                onChange={set('stitchCapEsrOhm')}
              />
            </div>
          </Field>
        )}

        <div className="panel-title" style={{ marginTop: '14px' }}>
          EMI Shield Can &amp; Aperture Leakage (Ott 2009)
        </div>
        <Field label="Shield Material">
          <select value={inputs.shieldMaterial} onChange={set('shieldMaterial')}>
            {Object.values(SHIELD_MATERIALS).map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Aperture Geometry">
          <select value={inputs.apertureShape} onChange={set('apertureShape')}>
            <option value="Rectangular Slot">Rectangular Slot / Seam (TE10)</option>
            <option value="Circular Vent Hole">Circular Vent Hole (TE11)</option>
          </select>
        </Field>
        <Field label="Max Aperture Dim / Wall t" hint="mm">
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
            <input
              type="number"
              min="0.5"
              max="150"
              step="0.5"
              value={inputs.apertureMaxDimMm}
              onChange={set('apertureMaxDimMm')}
            />
            <input
              type="number"
              min="0.08"
              max="5"
              step="0.05"
              value={inputs.shieldWallMm}
              onChange={set('shieldWallMm')}
            />
          </div>
        </Field>
        <Field label="Equal Aperture Count (N)" hint="-10 log10(N)">
          <input
            type="number"
            min="1"
            max="500"
            step="1"
            value={inputs.apertureCount}
            onChange={set('apertureCount')}
          />
        </Field>
      </div>

      <div className="panel-card">
        <StatusPill status={result.status} text={result.statusText} />

        <div className="kpi-grid-3" style={{ marginTop: '10px' }}>
          <div className="kpi-box">
            <span className="kpi-lbl">Effective Shield SE</span>
            <strong className="kpi-val">{result.effectiveSeDb.toFixed(1)} dB</strong>
            <span className="kpi-sub">Cutoff {result.apertureCutoffMhz.toFixed(0)} MHz</span>
          </div>
          <div className="kpi-box">
            <span className="kpi-lbl">Slot Resonance f₀</span>
            <strong className="kpi-val">
              {result.slotResFreqMhz >= 1000
                ? `${(result.slotResFreqMhz / 1000).toFixed(2)} GHz`
                : `${result.slotResFreqMhz.toFixed(0)} MHz`}
            </strong>
            <span className="kpi-sub">Surge +{result.radiationSurgeEffectiveDb.toFixed(1)} dB</span>
          </div>
          <div className="kpi-box">
            <span className="kpi-lbl">EMC Limit Margin</span>
            <strong
              className="kpi-val"
              style={{
                color:
                  result.emiMarginDb < 0
                    ? 'var(--danger)'
                    : result.emiMarginDb < 6
                    ? 'var(--warn)'
                    : 'var(--ok)',
              }}
            >
              {result.emiMarginDb >= 0 ? '+' : ''}
              {result.emiMarginDb.toFixed(1)} dB
            </strong>
            <span className="kpi-sub">Limit {result.limitDbUvM} dBµV/m</span>
          </div>
        </div>

        <div className="metric-table" style={{ marginTop: '10px' }}>
          <div className="metric-row">
            <span>DM Loop / CM Cable Emission</span>
            <strong>
              {result.eDmDbUvM.toFixed(1)} / {result.eCmDbUvM.toFixed(1)} dBµV/m
            </strong>
          </div>
          <div className="metric-row">
            <span>Split Detour Inductance / Stitching Gain</span>
            <strong>
              +{result.lDetourNh.toFixed(1)} nH / -{result.stitchReductionDb.toFixed(1)} dB
            </strong>
          </div>
          <div className="metric-row">
            <span>Solid Barrier SE (R + A) / Skin Depth δ</span>
            <strong>
              {result.barrierSeDb.toFixed(0)} dB / {result.skinDepthUm.toFixed(1)} µm
            </strong>
          </div>
          <div className="metric-row">
            <span>Max Slot for 20 dB SE / Fence Via Pitch (λ/20)</span>
            <strong>
              ≤ {result.maxSlotFor20DbMm.toFixed(1)} mm / ≤ {result.maxViaPitchMm.toFixed(2)} mm
            </strong>
          </div>
        </div>

        <div className="panel-title" style={{ marginTop: '14px' }}>
          Shielding Effectiveness Sweep (30 MHz – {(result.freqSweep[result.freqSweep.length - 1]?.fMhz / 1000 || 6).toFixed(1)} GHz)
        </div>
        <div style={{ width: '100%', height: 210 }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={result.freqSweep} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.16)" />
              <XAxis
                dataKey="fMhz"
                tick={{ fontSize: 10, fill: '#94a3b8' }}
                tickFormatter={(v) => (v >= 1000 ? `${(v / 1000).toFixed(1)}G` : `${Math.round(v)}M`)}
              />
              <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} domain={[0, 100]} unit=" dB" />
              <Tooltip
                contentStyle={{
                  background: '#0f172a',
                  border: '1px solid #334155',
                  fontSize: '11px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <ReferenceLine y={20} stroke="#f59e0b" strokeDasharray="4 4" />
              <Line
                type="monotone"
                dataKey="seEffectiveDb"
                name="Effective SE (dB)"
                stroke="#38bdf8"
                strokeWidth={2.4}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="seBarrierDb"
                name="Solid Wall SE (dB)"
                stroke="#34d399"
                strokeWidth={1.5}
                strokeDasharray="4 3"
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <ul className="rec-list" style={{ marginTop: '10px' }}>
          {result.recommendations.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}

// ============================================================================
// EXT-11: Power Plane DC IR Drop ("Swiss-Cheese") & Planar Transformer
// ============================================================================
export function ExtIrPlanarMagTab({ inputs, onChange, result }) {
  const set = (k) => (e) => {
    const val = e.target.type === 'number' ? Number(e.target.value) : e.target.value;
    onChange({ ...inputs, [k]: val });
  };

  const isPlanar = result.analysisMode === 'Planar Transformer';

  return (
    <div className="tab-grid-two">
      <div className="panel-card">
        <div className="panel-title">Analysis Mode Selector (Drives 3D Scene)</div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '12px' }}>
          {['Swiss-Cheese IR Drop', 'Planar Transformer'].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => onChange({ ...inputs, analysisMode: m })}
              style={{
                padding: '8px 10px',
                borderRadius: '8px',
                border:
                  inputs.analysisMode === m
                    ? '1px solid #38bdf8'
                    : '1px solid rgba(148,163,184,0.25)',
                background:
                  inputs.analysisMode === m ? 'rgba(56,189,248,0.16)' : 'rgba(15,23,42,0.55)',
                color: inputs.analysisMode === m ? '#e0f2fe' : '#94a3b8',
                fontWeight: 600,
                fontSize: '12px',
                cursor: 'pointer',
              }}
            >
              {m}
            </button>
          ))}
        </div>

        {!isPlanar ? (
          <>
            <div className="panel-title">Power Plane &amp; BGA Perforation</div>
            <Field label="Rail Voltage / Max Drop Budget" hint="V / %">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="0.5"
                  max="60"
                  step="0.1"
                  value={inputs.railVoltageV}
                  onChange={set('railVoltageV')}
                />
                <input
                  type="number"
                  min="0.5"
                  max="15"
                  step="0.5"
                  value={inputs.maxIrDropPct}
                  onChange={set('maxIrDropPct')}
                />
              </div>
            </Field>
            <Field label="Load Current (I_DC)" hint="A">
              <input
                type="number"
                min="0.5"
                max="300"
                step="1"
                value={inputs.loadCurrentAmps}
                onChange={set('loadCurrentAmps')}
              />
            </Field>
            <Field label="Plane Length / Width" hint="mm">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="2"
                  max="250"
                  step="1"
                  value={inputs.planeLengthMm}
                  onChange={set('planeLengthMm')}
                />
                <input
                  type="number"
                  min="2"
                  max="250"
                  step="1"
                  value={inputs.planeWidthMm}
                  onChange={set('planeWidthMm')}
                />
              </div>
            </Field>
            <Field label="Copper Weight / Parallel Planes" hint="oz / N">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="0.5"
                  max="6"
                  step="0.5"
                  value={inputs.planeCopperOz}
                  onChange={set('planeCopperOz')}
                />
                <input
                  type="number"
                  min="1"
                  max="6"
                  step="1"
                  value={inputs.parallelPlanes}
                  onChange={set('parallelPlanes')}
                />
              </div>
            </Field>
            <Field label="BGA Pitch / Anti-Pad Diam" hint="mm">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="0.4"
                  max="2.5"
                  step="0.05"
                  value={inputs.bgaPitchMm}
                  onChange={set('bgaPitchMm')}
                />
                <input
                  type="number"
                  min="0.1"
                  max="2.0"
                  step="0.05"
                  value={inputs.antipadDiamMm}
                  onChange={set('antipadDiamMm')}
                />
              </div>
            </Field>
            <Field label="Perforated Path Fraction" hint="%">
              <input
                type="number"
                min="0"
                max="100"
                step="5"
                value={inputs.perforatedFracPct}
                onChange={set('perforatedFracPct')}
              />
            </Field>
            <Field label="Power Via Count / Drill / Plating" hint="N / mm / µm">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="1"
                  max="200"
                  step="1"
                  value={inputs.powerViaCount}
                  onChange={set('powerViaCount')}
                />
                <input
                  type="number"
                  min="0.1"
                  max="0.8"
                  step="0.05"
                  value={inputs.viaDrillMm}
                  onChange={set('viaDrillMm')}
                />
                <input
                  type="number"
                  min="10"
                  max="50"
                  step="5"
                  value={inputs.viaPlatingUm}
                  onChange={set('viaPlatingUm')}
                />
              </div>
            </Field>
          </>
        ) : (
          <>
            <div className="panel-title">Planar Transformer / Qi Coil (Dowell 1966)</div>
            <Field label="Interleaving Topology">
              <select value={inputs.interleaveMode} onChange={set('interleaveMode')}>
                {Object.values(WINDING_INTERLEAVE_MODES).map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.label}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Switching Frequency" hint="kHz">
              <input
                type="number"
                min="20"
                max="5000"
                step="25"
                value={inputs.switchingFreqKhz}
                onChange={set('switchingFreqKhz')}
              />
            </Field>
            <Field label="Winding Copper / RMS Current" hint="oz / A">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="0.5"
                  max="6"
                  step="0.5"
                  value={inputs.windingCopperOz}
                  onChange={set('windingCopperOz')}
                />
                <input
                  type="number"
                  min="0.1"
                  max="100"
                  step="0.5"
                  value={inputs.windingRmsAmps}
                  onChange={set('windingRmsAmps')}
                />
              </div>
            </Field>
            <Field label="Layers per Winding / Turns per Layer">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="1"
                  max="8"
                  step="1"
                  value={inputs.layersPerWinding}
                  onChange={set('layersPerWinding')}
                />
                <input
                  type="number"
                  min="1"
                  max="20"
                  step="1"
                  value={inputs.turnsPerLayer}
                  onChange={set('turnsPerLayer')}
                />
              </div>
            </Field>
            <Field label="Mean Turn Length / Window Breadth" hint="mm">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="15"
                  max="300"
                  step="5"
                  value={inputs.meanTurnLengthMm}
                  onChange={set('meanTurnLengthMm')}
                />
                <input
                  type="number"
                  min="2"
                  max="60"
                  step="0.5"
                  value={inputs.windowBreadthMm}
                  onChange={set('windowBreadthMm')}
                />
              </div>
            </Field>
            <Field label="Core A_e / l_e / µ_eff" hint="mm² / mm">
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '6px' }}>
                <input
                  type="number"
                  min="10"
                  max="2000"
                  step="5"
                  value={inputs.coreAreaMm2}
                  onChange={set('coreAreaMm2')}
                />
                <input
                  type="number"
                  min="15"
                  max="250"
                  step="2"
                  value={inputs.coreEffPathMm}
                  onChange={set('coreEffPathMm')}
                />
                <input
                  type="number"
                  min="1"
                  max="5000"
                  step="50"
                  value={inputs.coreMuEff}
                  onChange={set('coreMuEff')}
                />
              </div>
            </Field>
          </>
        )}
      </div>

      <div className="panel-card">
        <StatusPill status={result.status} text={result.statusText} />

        {!isPlanar ? (
          <>
            <div className="kpi-grid-3" style={{ marginTop: '10px' }}>
              <div className="kpi-box">
                <span className="kpi-lbl">Total DC IR Drop</span>
                <strong className="kpi-val">{result.irDropMv.toFixed(1)} mV</strong>
                <span className="kpi-sub">{result.irDropPct.toFixed(2)}% of {result.railVoltageV} V</span>
              </div>
              <div className="kpi-box">
                <span className="kpi-lbl">Swiss-Cheese Penalty</span>
                <strong className="kpi-val">{result.swissCheesePenalty.toFixed(2)}×</strong>
                <span className="kpi-sub">Web {result.ligamentWebMm.toFixed(2)} mm</span>
              </div>
              <div className="kpi-box">
                <span className="kpi-lbl">Peak Via Current</span>
                <strong className="kpi-val">{result.peakViaCurrentA.toFixed(2)} A</strong>
                <span className="kpi-sub">Crowd {result.crowdingRatio.toFixed(2)}×</span>
              </div>
            </div>

            <div className="metric-table" style={{ marginTop: '10px' }}>
              <div className="metric-row">
                <span>Total PDN R_DC (Plane + Via Array)</span>
                <strong>
                  {result.rTotalPdnMohm.toFixed(2)} mΩ ({result.rPlaneMohm.toFixed(2)} + {result.rViaArrayMohm.toFixed(2)})
                </strong>
              </div>
              <div className="metric-row">
                <span>Web Current Density J_web / Porosity φ</span>
                <strong>
                  {result.webCurrentDensityAMm2.toFixed(1)} A/mm² / {result.porosityPct.toFixed(1)}%
                </strong>
              </div>
              <div className="metric-row">
                <span>Copper Sheet R_sq (@ {result.tempC.toFixed(0)}°C) / Joule Loss</span>
                <strong>
                  {result.rSheetMohmSq.toFixed(2)} mΩ/sq / {result.jouleLossW.toFixed(2)} W
                </strong>
              </div>
            </div>

            <div className="panel-title" style={{ marginTop: '14px' }}>
              IR Drop vs BGA Anti-Pad Diameter (Swiss-Cheese Knee)
            </div>
            <div style={{ width: '100%', height: 210 }}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.irSweep} margin={{ top: 8, right: 16, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.16)" />
                  <XAxis dataKey="antipadMm" tick={{ fontSize: 10, fill: '#94a3b8' }} unit="mm" />
                  <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} unit=" mV" />
                  <Tooltip
                    contentStyle={{
                      background: '#0f172a',
                      border: '1px solid #334155',
                      fontSize: '11px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line
                    type="monotone"
                    dataKey="irDropMv"
                    name="DC IR Drop (mV)"
                    stroke="#f59e0b"
                    strokeWidth={2.4}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="budgetMv"
                    name="Rail Budget (mV)"
                    stroke="#ef4444"
                    strokeWidth={1.5}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </>
        ) : (
          <>
            <div className="kpi-grid-3" style={{ marginTop: '10px' }}>
              <div className="kpi-box">
                <span className="kpi-lbl">Dowell F_R (R_ac/R_dc)</span>
                <strong className="kpi-val">{result.frActive.toFixed(2)}×</strong>
                <span className="kpi-sub">m={result.mActive} · Δ={result.deltaRatio.toFixed(2)}</span>
              </div>
              <div className="kpi-box">
                <span className="kpi-lbl">Leakage Inductance L_lk</span>
                <strong className="kpi-val">{result.lLeakNh.toFixed(1)} nH</strong>
                <span className="kpi-sub">k = {result.couplingK.toFixed(4)}</span>
              </div>
              <div className="kpi-box">
                <span className="kpi-lbl">AC Copper Loss</span>
                <strong className="kpi-val">{result.windingLossW.toFixed(2)} W</strong>
                <span className="kpi-sub">R_ac {result.rAcWindingMohm.toFixed(1)} mΩ</span>
              </div>
            </div>

            <div className="metric-table" style={{ marginTop: '10px' }}>
              <div className="metric-row">
                <span>F_R Comparison (Separated / Half / Full)</span>
                <strong>
                  {result.frSeparated.toFixed(2)}× / {result.frHalf.toFixed(2)}× / {result.frFull.toFixed(2)}×
                </strong>
              </div>
              <div className="metric-row">
                <span>Magnetizing L_m / Parasitic C_ps</span>
                <strong>
                  {result.lmUh.toFixed(1)} µH / {result.cPsPf.toFixed(1)} pF
                </strong>
              </div>
              <div className="metric-row">
                <span>Copper Thickness / Skin Depth δ</span>
                <strong>
                  {result.cuThickUm.toFixed(0)} µm / {result.skinDepthUm.toFixed(1)} µm
                </strong>
              </div>
            </div>

            <div className="panel-title" style={{ marginTop: '14px' }}>
              Dowell AC Resistance Multiplier F_R vs Switching Frequency
            </div>
            <div style={{ width: '100%', height: 210 }}>
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.dowellSweep} margin={{ top: 8, right: 16, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.16)" />
                  <XAxis dataKey="fKhz" tick={{ fontSize: 10, fill: '#94a3b8' }} unit="k" />
                  <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} unit="×" />
                  <Tooltip
                    contentStyle={{
                      background: '#0f172a',
                      border: '1px solid #334155',
                      fontSize: '11px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line
                    type="monotone"
                    dataKey="frSeparated"
                    name="Separated (PPPPSSSS)"
                    stroke="#ef4444"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="frHalf"
                    name="Half (PPSSPPSS)"
                    stroke="#f59e0b"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="frFull"
                    name="Interleaved (PSPSPSPS)"
                    stroke="#34d399"
                    strokeWidth={2.4}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </>
        )}

        <ul className="rec-list" style={{ marginTop: '10px' }}>
          {result.recommendations.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
