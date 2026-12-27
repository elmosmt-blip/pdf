import React, { useEffect, useRef, useState } from 'react';
import {
  RotateCcw,
  Scissors,
  Sparkles,
  Grid,
  Play,
  Pause,
  Compass,
  Maximize2,
  Minimize2,
  Box,
} from 'lucide-react';
import { SceneManager } from '../viewer3d/SceneManager.js';

/**
 * Compact Laboratory Phasor Diagram + 90° Quadrature AC Scope Overlay for XL-XC Reactance
 * Shows live V_L (+90°), V_C (-90°), and I (0°) phase relationship without occluding 3D board.
 */
function XlXcPhasorScope({ result }) {
  if (!result || !Number.isFinite(result.xlOhms) || !Number.isFinite(result.xcOhms)) return null;
  const isRes = result.dominantMode === 'Resonant';
  const xlAmp = isRes ? 0.85 : Math.max(0.14, Math.min(0.92, result.xlShare ?? 0.5));
  const xcAmp = isRes ? 0.85 : Math.max(0.14, Math.min(0.92, result.xcShare ?? 0.5));

  // Phasor vector lengths inside 72x72 box (center 36, 36)
  const cx = 36;
  const cy = 36;
  const maxR = 26;
  const yL = cy - xlAmp * maxR;
  const yC = cy + xcAmp * maxR;

  // Build smooth quadrature waveform paths inside 128x72 scope (x: 4..124, midY: 36)
  const buildWave = (amp, fn) => {
    const pts = [];
    for (let i = 0; i <= 40; i++) {
      const u = i / 40;
      const x = 4 + u * 120;
      const y = 36 - amp * 25 * fn(u * Math.PI * 2 * 1.5);
      pts.push(`${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`);
    }
    return pts.join(' ');
  };

  const iPath = buildWave(0.68, Math.sin);
  const vLPath = buildWave(xlAmp, Math.cos);          // Leads I by +90°
  const vCPath = buildWave(xcAmp, (a) => -Math.cos(a)); // Lags I by -90°

  return (
    <div className="no-print pointer-events-none hidden md:flex flex-col gap-1 absolute top-10 right-2.5 bg-[#0b1119]/86 backdrop-blur-md p-2 rounded-lg border border-[rgba(146,165,185,0.22)] shadow-lg">
      <div className="flex items-center justify-between text-[9px] font-mono text-[#94a3b8] px-0.5">
        <span>PHASOR (±90°)</span>
        <span>V_L / V_C / I(t)</span>
      </div>
      <div className="flex items-center gap-1.5">
        {/* Phasor Vector Diagram */}
        <svg width="72" height="72" viewBox="0 0 72 72" className="bg-[#080d14] rounded border border-[rgba(146,165,185,0.14)]">
          <line x1="6" y1={cy} x2="66" y2={cy} stroke="rgba(148,163,184,0.22)" strokeWidth="1" />
          <line x1={cx} y1="6" x2={cx} y2="66" stroke="rgba(148,163,184,0.22)" strokeWidth="1" />
          {/* Current reference phasor I (0°) */}
          <line x1={cx} y1={cy} x2={cx + 22} y2={cy} stroke="#e2e8f0" strokeWidth="1.5" strokeDasharray="2 1.5" />
          <text x="61" y={cy - 3} fill="#e2e8f0" fontSize="8" fontFamily="monospace">I</text>
          {/* Inductive phasor VL (+90° up) */}
          <line x1={cx} y1={cy} x2={cx} y2={yL} stroke="#f6c343" strokeWidth="2.4" strokeLinecap="round" />
          <circle cx={cx} cy={yL} r="2.3" fill="#f6c343" />
          <text x={cx + 4} y="12" fill="#f6c343" fontSize="8" fontFamily="monospace">+jXL</text>
          {/* Capacitive phasor VC (-90° down) */}
          <line x1={cx} y1={cy} x2={cx} y2={yC} stroke="#53d1cc" strokeWidth="2.4" strokeLinecap="round" />
          <circle cx={cx} cy={yC} r="2.3" fill="#53d1cc" />
          <text x={cx + 4} y="67" fill="#53d1cc" fontSize="8" fontFamily="monospace">−jXC</text>
        </svg>

        {/* Time-Domain 90° Quadrature AC Scope */}
        <svg width="128" height="72" viewBox="0 0 128 72" className="bg-[#080d14] rounded border border-[rgba(146,165,185,0.14)]">
          <line x1="4" y1="36" x2="124" y2="36" stroke="rgba(148,163,184,0.2)" strokeWidth="1" />
          <line x1="44" y1="6" x2="44" y2="66" stroke="rgba(148,163,184,0.1)" strokeWidth="1" strokeDasharray="2 2" />
          <line x1="84" y1="6" x2="84" y2="66" stroke="rgba(148,163,184,0.1)" strokeWidth="1" strokeDasharray="2 2" />
          <path d={iPath} fill="none" stroke="rgba(226,232,240,0.65)" strokeWidth="1.2" strokeDasharray="3 2" />
          <path d={vCPath} fill="none" stroke="#53d1cc" strokeWidth="1.8" />
          <path d={vLPath} fill="none" stroke="#f6c343" strokeWidth="1.8" />
        </svg>
      </div>
    </div>
  );
}

/**
 * Compact Laboratory Overlay for PPM-XTAL Calculator:
 *  - Left: Frequency Drift Window Spectrum (Tol + Temp + Aging vs ±50 ppm Ethernet/BLE guard)
 *  - Right: Live Pierce Tank Schematic (Y1 + C1 = C2 + C_stray -> CL)
 */
function XtalPierceHud({ result }) {
  if (!result || !Number.isFinite(result.totalPpm)) return null;
  const maxSpan = Math.max(60, result.totalPpm * 1.2);
  const cx = 62;
  const toDx = (ppm) => Math.min(54, (ppm / maxSpan) * 52);

  const wTol = toDx(result.ppmTolerance ?? 0);
  const wTemp = toDx((result.ppmTolerance ?? 0) + (result.tempDriftPpm ?? 0));
  const wTot = toDx(result.totalPpm ?? 0);
  const x50 = toDx(50);

  return (
    <div className="no-print pointer-events-none hidden md:flex flex-col gap-1 absolute top-10 right-2.5 bg-[#0b1119]/86 backdrop-blur-md p-2 rounded-lg border border-[rgba(146,165,185,0.22)] shadow-lg">
      <div className="flex items-center justify-between text-[9px] font-mono text-[#94a3b8] px-0.5">
        <span>DRIFT WINDOW (±ppm)</span>
        <span>PIERCE TANK</span>
      </div>
      <div className="flex items-center gap-1.5">
        {/* Spectrum Tolerance Window */}
        <svg width="124" height="72" viewBox="0 0 124 72" className="bg-[#080d14] rounded border border-[rgba(146,165,185,0.14)]">
          {/* Aging outer band */}
          <rect x={cx - wTot} y="16" width={wTot * 2} height="38" fill="rgba(251,146,60,0.22)" />
          {/* Temp mid band */}
          <rect x={cx - wTemp} y="16" width={wTemp * 2} height="38" fill="rgba(246,195,67,0.24)" />
          {/* Initial Tol core band */}
          <rect x={cx - wTol} y="16" width={wTol * 2} height="38" fill="rgba(83,209,204,0.28)" />
          {/* ±50 ppm Ethernet/BLE limit rails */}
          {x50 <= 54 && (
            <>
              <line x1={cx - x50} y1="10" x2={cx - x50} y2="56" stroke="#f87171" strokeWidth="1" strokeDasharray="2 2" />
              <line x1={cx + x50} y1="10" x2={cx + x50} y2="56" stroke="#f87171" strokeWidth="1" strokeDasharray="2 2" />
              <text x={cx + x50 - 13} y="13" fill="#f87171" fontSize="6.5" fontFamily="monospace">±50</text>
            </>
          )}
          {/* Baseline & sharp f0 quartz resonance spike */}
          <line x1="6" y1="54" x2="118" y2="54" stroke="rgba(148,163,184,0.35)" strokeWidth="1" />
          <path
            d={`M ${cx - 10} 54 Q ${cx - 2} 53 ${cx} 14 Q ${cx + 2} 53 ${cx + 10} 54`}
            fill="rgba(83,209,204,0.25)"
            stroke="#53d1cc"
            strokeWidth="1.6"
          />
          <text x={cx} y="66" textAnchor="middle" fill="#e2e8f0" fontSize="7.5" fontFamily="monospace">
            f₀ ±{result.totalPpm.toFixed(1)} ppm
          </text>
        </svg>

        {/* Mini Pierce Oscillator Schematic (Y1 + C1 + C2 + C_stray) */}
        <svg width="96" height="72" viewBox="0 0 96 72" className="bg-[#080d14] rounded border border-[rgba(146,165,185,0.14)]">
          {/* Top rail & Quartz Y1 symbol */}
          <line x1="16" y1="22" x2="36" y2="22" stroke="#53d1cc" strokeWidth="1.5" />
          <line x1="60" y1="22" x2="80" y2="22" stroke="#f6c343" strokeWidth="1.5" />
          <line x1="36" y1="15" x2="36" y2="29" stroke="#e2e8f0" strokeWidth="1.5" />
          <rect x="41" y="13" width="14" height="18" rx="1" fill="rgba(83,209,204,0.22)" stroke="#53d1cc" strokeWidth="1.4" />
          <line x1="60" y1="15" x2="60" y2="29" stroke="#e2e8f0" strokeWidth="1.5" />
          <text x="48" y="10" textAnchor="middle" fill="#6edcd8" fontSize="7" fontFamily="monospace">Y1</text>

          {/* Left branch C1 to GND */}
          <line x1="20" y1="22" x2="20" y2="38" stroke="#53d1cc" strokeWidth="1.3" />
          <line x1="13" y1="38" x2="27" y2="38" stroke="#f6c343" strokeWidth="1.8" />
          <line x1="13" y1="43" x2="27" y2="43" stroke="#f6c343" strokeWidth="1.8" />
          <line x1="20" y1="43" x2="20" y2="54" stroke="#94a3b8" strokeWidth="1.2" />
          <line x1="14" y1="54" x2="26" y2="54" stroke="#94a3b8" strokeWidth="1.3" />
          <text x="7" y="42" fill="#f6c343" fontSize="6.5" fontFamily="monospace">C1</text>

          {/* Right branch C2 to GND */}
          <line x1="76" y1="22" x2="76" y2="38" stroke="#f6c343" strokeWidth="1.3" />
          <line x1="69" y1="38" x2="83" y2="38" stroke="#f6c343" strokeWidth="1.8" />
          <line x1="69" y1="43" x2="83" y2="43" stroke="#f6c343" strokeWidth="1.8" />
          <line x1="76" y1="43" x2="76" y2="54" stroke="#94a3b8" strokeWidth="1.2" />
          <line x1="70" y1="54" x2="82" y2="54" stroke="#94a3b8" strokeWidth="1.3" />
          <text x="84" y="42" fill="#f6c343" fontSize="6.5" fontFamily="monospace">C2</text>

          {/* Dashed C_stray indicator in center */}
          <line x1="48" y1="32" x2="48" y2="51" stroke="#60a5fa" strokeWidth="1" strokeDasharray="2 2" />
          <text x="48" y="48" textAnchor="middle" fill="#93c5fd" fontSize="6.5" fontFamily="monospace">
            Cs {result.strayCapPf}p
          </text>

          {/* Live C1=C2 numeric badge */}
          <text
            x="48"
            y="66"
            textAnchor="middle"
            fill={result.strayExceedsCL ? '#f87171' : '#f6c343'}
            fontSize="7.5"
            fontFamily="monospace"
          >
            {result.strayExceedsCL ? 'C_stray ≥ CL!' : `C1=C2=${result.requiredLoadCapPf.toFixed(1)}pF`}
          </text>
        </svg>
      </div>
    </div>
  );
}

/**
 * Compact Live Schematic Overlay for Ohm's Law (All 9 Circuit Subtabs)
 * Gives the engineer an instant 2D schematic twin of the active 3D evaluation board.
 */
function OhmsCircuitHud({ result }) {
  if (!result || !result.activeSubtab) return null;
  const sub = result.activeSubtab;
  const fmtR = (v) => (v >= 1e3 ? `${(v / 1e3).toFixed(2)}k` : `${v.toFixed(v >= 100 ? 0 : 1)}Ω`);

  return (
    <div className="no-print pointer-events-none hidden md:flex flex-col gap-1 absolute top-10 right-2.5 bg-[#0b1119]/88 backdrop-blur-md p-2 rounded-lg border border-[rgba(146,165,185,0.22)] shadow-lg">
      <div className="flex items-center justify-between text-[9px] font-mono text-[#94a3b8] px-0.5 gap-3">
        <span>SCHEMATIC · {sub.toUpperCase()}</span>
        {sub === 'LED Bias' && result.led && (
          <span style={{ color: result.led.color?.glow || '#53d1cc' }}>
            I = {result.led.currentMa.toFixed(1)} mA
          </span>
        )}
      </div>

      <svg width="214" height="66" viewBox="0 0 214 66" className="bg-[#080d14] rounded border border-[rgba(146,165,185,0.14)]">
        {sub === 'LED Bias' && result.led && (
          <>
            {/* +V -> R -> LED -> GND */}
            <text x="8" y="31" fill="#fca5a5" fontSize="8" fontFamily="monospace">+{result.led.supplyV}V</text>
            <line x1="36" y1="28" x2="54" y2="28" stroke="#e2e8f0" strokeWidth="1.4" />
            <rect x="54" y="21" width="42" height="14" rx="2" fill="rgba(246,195,67,0.18)" stroke="#f6c343" strokeWidth="1.4" />
            <text x="75" y="31" textAnchor="middle" fill="#fde68a" fontSize="7.5" fontFamily="monospace">{fmtR(result.led.resistorOhms)}</text>
            <text x="75" y="15" textAnchor="middle" fill="#f6c343" fontSize="7" fontFamily="monospace">ΔV {result.led.vDropRes.toFixed(1)}V</text>
            <line x1="96" y1="28" x2="128" y2="28" stroke="#e2e8f0" strokeWidth="1.4" />
            {/* LED triangle + cathode bar */}
            <polygon points="128,20 128,36 144,28" fill={result.led.color?.hex || '#ef4444'} stroke="#e2e8f0" strokeWidth="1.2" />
            <line x1="145" y1="19" x2="145" y2="37" stroke="#e2e8f0" strokeWidth="1.8" />
            <text x="136" y="15" textAnchor="middle" fill={result.led.color?.glow || '#fca5a5'} fontSize="7" fontFamily="monospace">Vf {result.led.vf.toFixed(1)}V</text>
            <line x1="145" y1="28" x2="176" y2="28" stroke="#e2e8f0" strokeWidth="1.4" />
            {/* GND symbol */}
            <line x1="176" y1="28" x2="176" y2="38" stroke="#93c5fd" strokeWidth="1.4" />
            <line x1="168" y1="38" x2="184" y2="38" stroke="#93c5fd" strokeWidth="1.4" />
            <line x1="171" y1="42" x2="181" y2="42" stroke="#93c5fd" strokeWidth="1.2" />
            <text x="192" y="31" fill="#93c5fd" fontSize="7.5" fontFamily="monospace">GND</text>
            {/* Bottom bar: V_R vs V_LED ratio */}
            <text x="107" y="57" textAnchor="middle" fill="#94a3b8" fontSize="7.5" fontFamily="monospace">
              P_R={(result.led.resistorPowerW * 1000).toFixed(0)}mW ({result.led.recommendedPkg?.pkg}) · Eff {result.led.efficiencyPct.toFixed(0)}%
            </text>
          </>
        )}

        {(sub === 'PI Atten' || sub === 'T Atten') && result.atten && (
          sub === 'PI Atten' ? (
            <>
              <text x="6" y="21" fill="#6edcd8" fontSize="7.5" fontFamily="monospace">IN</text>
              <line x1="22" y1="18" x2="80" y2="18" stroke="#53d1cc" strokeWidth="1.4" />
              <rect x="80" y="12" width="52" height="12" rx="2" fill="rgba(246,195,67,0.18)" stroke="#f6c343" strokeWidth="1.3" />
              <text x="106" y="21" textAnchor="middle" fill="#fde68a" fontSize="7.5" fontFamily="monospace">R2 {fmtR(result.atten.piR2Series)}</text>
              <line x1="132" y1="18" x2="188" y2="18" stroke="#f6c343" strokeWidth="1.4" />
              <text x="191" y="21" fill="#fde047" fontSize="7.5" fontFamily="monospace">OUT</text>
              {/* Left & Right Shunt R1 */}
              {[50, 162].map((sx) => (
                <g key={sx}>
                  <line x1={sx} y1="18" x2={sx} y2="27" stroke="#6edcd8" strokeWidth="1.2" />
                  <rect x={sx - 15} y="27" width="30" height="18" rx="2" fill="rgba(83,209,204,0.15)" stroke="#53d1cc" strokeWidth="1.2" />
                  <text x={sx} y="39" textAnchor="middle" fill="#6edcd8" fontSize="7" fontFamily="monospace">{fmtR(result.atten.piR1Shunt)}</text>
                  <line x1={sx} y1="45" x2={sx} y2="54" stroke="#94a3b8" strokeWidth="1.2" />
                </g>
              ))}
              <line x1="24" y1="54" x2="188" y2="54" stroke="#94a3b8" strokeWidth="1.4" />
              <text x="106" y="63" textAnchor="middle" fill="#94a3b8" fontSize="7" fontFamily="monospace">
                Z0={result.atten.z0}Ω · −{result.atten.attenDb}dB (Vout {(result.atten.voltageRatio * 100).toFixed(1)}%)
              </text>
            </>
          ) : (
            <>
              <text x="6" y="21" fill="#6edcd8" fontSize="7.5" fontFamily="monospace">IN</text>
              <line x1="22" y1="18" x2="40" y2="18" stroke="#53d1cc" strokeWidth="1.4" />
              <rect x="40" y="12" width="44" height="12" rx="2" fill="rgba(246,195,67,0.18)" stroke="#f6c343" strokeWidth="1.3" />
              <text x="62" y="21" textAnchor="middle" fill="#fde68a" fontSize="7" fontFamily="monospace">R1 {fmtR(result.atten.tR1Series)}</text>
              <line x1="84" y1="18" x2="128" y2="18" stroke="#e2e8f0" strokeWidth="1.4" />
              <rect x="128" y="12" width="44" height="12" rx="2" fill="rgba(246,195,67,0.18)" stroke="#f6c343" strokeWidth="1.3" />
              <text x="150" y="21" textAnchor="middle" fill="#fde68a" fontSize="7" fontFamily="monospace">R1 {fmtR(result.atten.tR1Series)}</text>
              <line x1="172" y1="18" x2="188" y2="18" stroke="#f6c343" strokeWidth="1.4" />
              <text x="191" y="21" fill="#fde047" fontSize="7.5" fontFamily="monospace">OUT</text>
              {/* Center Shunt R2 */}
              <line x1="106" y1="18" x2="106" y2="27" stroke="#6edcd8" strokeWidth="1.2" />
              <rect x="86" y="27" width="40" height="18" rx="2" fill="rgba(83,209,204,0.15)" stroke="#53d1cc" strokeWidth="1.2" />
              <text x="106" y="39" textAnchor="middle" fill="#6edcd8" fontSize="7" fontFamily="monospace">{fmtR(result.atten.tR2Shunt)}</text>
              <line x1="106" y1="45" x2="106" y2="54" stroke="#94a3b8" strokeWidth="1.2" />
              <line x1="24" y1="54" x2="188" y2="54" stroke="#94a3b8" strokeWidth="1.4" />
              <text x="106" y="63" textAnchor="middle" fill="#94a3b8" fontSize="7" fontFamily="monospace">
                Z0={result.atten.z0}Ω · −{result.atten.attenDb}dB (Vout {(result.atten.voltageRatio * 100).toFixed(1)}%)
              </text>
            </>
          )
        )}

        {(sub === 'R Series' || sub === 'C Series' || sub === 'L Series') && (
          <>
            <line x1="10" y1="28" x2="204" y2="28" stroke="#e2e8f0" strokeWidth="1.3" />
            {[38, 86, 134, 180].slice(0, Math.min(4, (sub === 'R Series' ? result.rSeries?.values : sub === 'C Series' ? result.cap?.values : result.ind?.values)?.length || 4)).map((bx, i) => (
              <g key={bx}>
                <rect x={bx - 16} y="20" width="32" height="16" rx="2" fill="#0b1119" stroke={sub === 'C Series' ? '#53d1cc' : '#f6c343'} strokeWidth="1.3" />
                <text x={bx} y="31" textAnchor="middle" fill="#e2e8f0" fontSize="7" fontFamily="monospace">{sub[0]}{i + 1}</text>
              </g>
            ))}
            <text x="107" y="56" textAnchor="middle" fill="#6edcd8" fontSize="8" fontFamily="monospace">
              {sub === 'R Series'
                ? `R_eq = ${fmtR(result.rSeries.totalOhms)} · I = ${(result.rSeries.currentA * 1000).toFixed(2)} mA`
                : sub === 'C Series'
                ? `1/C_eq = Σ(1/Ci) → ${result.cap.seriesTotal.toFixed(3)} ${result.cap.unit}`
                : `L_eq = ΣLi → ${result.ind.seriesTotal.toFixed(2)} ${result.ind.unit}`}
            </text>
          </>
        )}

        {(sub === 'R Parallel' || sub === 'C Parallel' || sub === 'L Parallel') && (
          <>
            <line x1="16" y1="12" x2="198" y2="12" stroke="#fca5a5" strokeWidth="1.5" />
            <line x1="16" y1="44" x2="198" y2="44" stroke="#93c5fd" strokeWidth="1.5" />
            {[46, 86, 126, 166].slice(0, Math.min(4, (sub === 'R Parallel' ? result.rParallel?.values : sub === 'C Parallel' ? result.cap?.values : result.ind?.values)?.length || 4)).map((bx, i) => (
              <g key={bx}>
                <line x1={bx} y1="12" x2={bx} y2="44" stroke="#94a3b8" strokeWidth="1.1" />
                <rect x={bx - 12} y="20" width="24" height="16" rx="2" fill="#0b1119" stroke={sub === 'C Parallel' ? '#53d1cc' : '#f6c343'} strokeWidth="1.3" />
                <text x={bx} y="31" textAnchor="middle" fill="#e2e8f0" fontSize="7" fontFamily="monospace">{sub[0]}{i + 1}</text>
              </g>
            ))}
            <text x="107" y="59" textAnchor="middle" fill="#6edcd8" fontSize="8" fontFamily="monospace">
              {sub === 'R Parallel'
                ? `R_eq = ${fmtR(result.rParallel.totalOhms)} · I_tot = ${(result.rParallel.currentA * 1000).toFixed(1)} mA`
                : sub === 'C Parallel'
                ? `C_eq = ΣCi → ${result.cap.parallelTotal.toFixed(2)} ${result.cap.unit}`
                : `1/L_eq = Σ(1/Li) → ${result.ind.parallelTotal.toFixed(3)} ${result.ind.unit}`}
            </text>
          </>
        )}
      </svg>
    </div>
  );
}

/**
 * Compact 2D Vertical Cross-Section Overlay for Embedded Resistors (IPC-2316)
 * Instantly contrasts Additive PTF (Paste OVER Cu) vs Subtractive NiP/NiCr (Cu OVER Foil) vs Annular Coax.
 */
function EmbeddedResistorHud({ result }) {
  if (!result || typeof result.ohms !== 'number') return null;
  const isAnnular = result.isAnnular || result.processType === 'Embedded Annular Resistor';
  const isSubtractive = result.isSubtractive || result.processType === 'Subtractive copper nickel';
  const tag = isAnnular ? 'ANNULAR COAX' : isSubtractive ? 'SUBTRACTIVE NiP' : 'ADDITIVE PTF';
  const rText = result.ohms >= 1000 ? `${(result.ohms / 1000).toFixed(2)}kΩ` : `${result.ohms.toFixed(1)}Ω`;

  return (
    <div className="no-print pointer-events-none hidden md:flex flex-col gap-1 absolute top-10 right-2.5 bg-[#0b1119]/88 backdrop-blur-md p-2 rounded-lg border border-[rgba(146,165,185,0.22)] shadow-lg">
      <div className="flex items-center justify-between text-[9px] font-mono text-[#94a3b8] px-0.5 gap-3">
        <span>SECTION A-A · {tag}</span>
        <span className="text-[#6edcd8] font-semibold">
          {rText} · {(result.squares || 0).toFixed(2)}□
        </span>
      </div>

      <svg width="214" height="66" viewBox="0 0 214 66" className="bg-[#080d14] rounded border border-[rgba(146,165,185,0.14)]">
        {/* Stackup base: Prepreg, Core, L4 GND */}
        <rect x="10" y="13" width="194" height="17" fill="rgba(107,127,88,0.24)" />
        <rect x="10" y="34" width="194" height="14" fill="rgba(52,76,61,0.52)" />
        <rect x="10" y="48" width="194" height="4" fill="#b0642c" />
        {/* L1 Top traces & labels */}
        <text x="13" y="11" fill="#e5ba56" fontSize="6.5" fontFamily="monospace">L1</text>
        <text x="13" y="32" fill="#6edcd8" fontSize="6.5" fontFamily="monospace">L2</text>
        <text x="13" y="51.5" fill="#df823c" fontSize="6" fontFamily="monospace">L4</text>

        {isAnnular ? (
          <>
            {/* Central plated through-via + radial resistive ring -> outer microvia */}
            <rect x="96" y="8" width="8" height="44" fill="#df823c" />
            <rect x="98.5" y="8" width="3" height="44" fill="#080d14" />
            <rect x="90" y="30" width="20" height="4" fill="#df823c" />
            <rect x="52" y="30" width="16" height="4" fill="#df823c" />
            <rect x="132" y="30" width="34" height="4" fill="#df823c" />
            {/* Radial resistive annulus left & right of center via */}
            <rect x="66" y="30.5" width="26" height="3.5" fill="#475569" stroke="#f6c343" strokeWidth="0.6" />
            <rect x="108" y="30.5" width="26" height="3.5" fill="#475569" stroke="#f6c343" strokeWidth="0.6" />
            {/* Right blind microvia */}
            <polygon points="156,13 164,13 162,30 158,30" fill="#df823c" />
            <rect x="155" y="10" width="40" height="3" fill="#e5ba56" />
            <text x="100" y="61" textAnchor="middle" fill="#94a3b8" fontSize="6.8" fontFamily="monospace">
              Radial D_in → D_out · Hotspot K={(result.crowdingFactor || 1).toFixed(2)}×
            </text>
          </>
        ) : isSubtractive ? (
          <>
            {/* L1 outer launch traces + Left/Right laser blind microvias */}
            <rect x="18" y="10" width="36" height="3" fill="#e5ba56" />
            <rect x="160" y="10" width="36" height="3" fill="#e5ba56" />
            <polygon points="44,13 52,13 50,29 46,29" fill="#df823c" />
            <polygon points="162,13 170,13 168,29 164,29" fill="#df823c" />
            {/* Continuous NiP/NiCr foil ON BOTTOM running UNDER both Cu pads */}
            <rect x="38" y="32" width="138" height="2.6" fill="#94a3b8" />
            {/* Etched Cu electrodes ON TOP leaving window L */}
            <rect x="38" y="28" width="38" height="4" fill="#df823c" />
            <rect x="138" y="28" width="38" height="4" fill="#df823c" />
            <line x1="76" y1="24" x2="138" y2="24" stroke="#6edcd8" strokeWidth="1" />
            <text x="107" y="22.5" textAnchor="middle" fill="#6edcd8" fontSize="6.5" fontFamily="monospace">Etched Window L</text>
            <text x="107" y="61" textAnchor="middle" fill="#94a3b8" fontSize="6.8" fontFamily="monospace">
              Cu ON TOP of continuous NiP/NiCr foil · P_max={(result.maxPowerMw || 0).toFixed(1)}mW
            </text>
          </>
        ) : (
          <>
            {/* L1 outer launch traces + Left/Right laser blind microvias */}
            <rect x="18" y="10" width="36" height="3" fill="#e5ba56" />
            <rect x="160" y="10" width="36" height="3" fill="#e5ba56" />
            <polygon points="44,13 52,13 50,30 46,30" fill="#df823c" />
            <polygon points="162,13 170,13 168,30 164,30" fill="#df823c" />
            {/* L2 Copper pads ON BOTTOM */}
            <rect x="38" y="30" width="38" height="4" fill="#df823c" />
            <rect x="138" y="30" width="38" height="4" fill="#df823c" />
            {/* Stepped PTF Carbon Paste climbing UP & OVER both copper pads! */}
            <path
              d="M66,30 L66,27 L76,27 L80,30 L134,30 L138,27 L148,27 L148,30 L138,30 L138,34 L76,34 L76,30 Z"
              fill="#334155"
              stroke="#94a3b8"
              strokeWidth="0.7"
            />
            <rect x="66" y="26.5" width="10" height="2" fill="#b07a52" />
            <rect x="138" y="26.5" width="10" height="2" fill="#b07a52" />
            <text x="107" y="22.5" textAnchor="middle" fill="#f6c343" fontSize="6.5" fontFamily="monospace">Stepped PTF Overlap</text>
            <text x="107" y="61" textAnchor="middle" fill="#94a3b8" fontSize="6.8" fontFamily="monospace">
              PTF Paste OVER Cu pads · V_max={(result.maxVoltageV || 0).toFixed(2)}V · P_max={(result.maxPowerMw || 0).toFixed(1)}mW
            </text>
          </>
        )}
      </svg>
    </div>
  );
}

/**
 * Compact FLIR Ironbow Colorbar & Heat-Flux Split HUD for Thermal Management
 * Synced with 3D auto-ranged FLIR palette (Ta -> active Tj) with zero clipping.
 */
function ThermalFlowHud({ result }) {
  if (!result || typeof result.junctionTempC !== 'number') return null;
  const Ta = result.ambientTempC ?? 22;
  const Tj = result.junctionTempC;
  const Tb = result.boardTempC ?? Ta;
  const span = Math.max(25, Tj - Ta);
  const tbPos = Math.max(10, Math.min(82, ((Tb - Ta) / span) * 100));
  const topPct = Math.round((result.qTopFrac ?? 0.5) * 100);
  const botPct = Math.max(0, 100 - topPct);
  const overMax = Tj > (result.maxTjC || 125);

  return (
    <div className="no-print pointer-events-none hidden md:flex flex-col gap-1.5 absolute top-10 right-2.5 w-[252px] bg-[#0b1119]/90 backdrop-blur-md px-2.5 py-2 rounded-lg border border-[rgba(146,165,185,0.24)] shadow-lg">
      <div className="flex items-center justify-between gap-2 text-[9.5px] font-mono text-[#94a3b8]">
        <span>FLIR AUTO-SCALE</span>
        <span className={overMax ? 'text-rose-400 font-bold' : 'text-[#fde047] font-semibold'}>
          Tj {Tj.toFixed(1)}° / {result.maxTjC}°C
        </span>
      </div>

      {/* Ironbow Gradient Bar matching 3D auto-ranged FLIR shader */}
      <div className="relative pt-2.5 pb-0.5">
        <div
          className="h-2.5 rounded-sm border border-white/15"
          style={{
            background:
              'linear-gradient(90deg, #0f1d36 0%, #164e7a 18%, #22988a 36%, #d6b224 54%, #f57616 72%, #e8302a 88%, #fff49e 100%)',
          }}
        />
        <div
          className="absolute top-0 -translate-x-1/2 flex flex-col items-center"
          style={{ left: `${tbPos}%` }}
        >
          <span className="text-[8px] font-mono text-[#6edcd8] leading-none">Tb</span>
          <span className="w-0.5 h-3 bg-[#6edcd8]" />
        </div>
        <div
          className="absolute top-0 -translate-x-1/2 flex flex-col items-center"
          style={{ left: '96%' }}
        >
          <span className="text-[8px] font-mono text-[#fef08a] font-bold leading-none">Tj</span>
          <span className="w-0.5 h-3 bg-[#fef08a]" />
        </div>
      </div>

      <div className="flex items-center justify-between text-[9px] font-mono text-[#94a3b8] -mt-0.5">
        <span>Ta {Ta.toFixed(0)}°C</span>
        <span className="text-[#6edcd8]">Tb {Tb.toFixed(0)}°C</span>
        <span className="text-[#fde047]">{Tj.toFixed(0)}°C</span>
      </div>

      <div className="border-t border-[rgba(146,165,185,0.16)] pt-1.5 grid grid-cols-2 gap-1 text-[9px] font-mono">
        <span className="text-[#cbd5e1] truncate">↑ Top {topPct}% · {(result.qTopW || 0).toFixed(2)}W</span>
        <span className="text-[#f5b076] text-right truncate">↓ Vias {botPct}% · {(result.qBotW || 0).toFixed(2)}W</span>
      </div>
    </div>
  );
}

/**
 * Compact Quasi-TEM Field Split & Propagation HUD for Er Effective
 * Shows Air (Dk 1.0) vs Substrate (Dk Er_bulk) energy partition + v_p, t_pd, Z0.
 */
function ErEffectiveHud({ result }) {
  if (!result || typeof result.erEff !== 'number') return null;
  const airPct = Math.max(0, Math.min(100, result.airFieldPct ?? 37));
  const subPct = Math.max(0, Math.min(100, result.subFieldPct ?? 63));
  const vfPct = ((result.velocityFactor ?? 1 / Math.sqrt(result.erEff)) * 100).toFixed(1);
  const tpdIn = (result.tpdPsPerIn ?? 0).toFixed(1);
  const lamStr = Number.isFinite(result.lambdaEffMm)
    ? result.lambdaEffMm >= 1000
      ? `${(result.lambdaEffMm / 1000).toFixed(2)} m`
      : `${result.lambdaEffMm.toFixed(1)} mm`
    : 'DC';

  return (
    <div className="no-print pointer-events-none hidden md:flex flex-col gap-1.5 absolute top-10 right-2.5 w-[254px] bg-[#0b1119]/90 backdrop-blur-md px-2.5 py-2 rounded-lg border border-[rgba(146,165,185,0.24)] shadow-lg">
      <div className="flex items-center justify-between gap-2 text-[9.5px] font-mono text-[#94a3b8]">
        <span>QUASI-TEM E-FIELD SPLIT</span>
        <span className="text-[#6edcd8] font-semibold">Er_eff {result.erEff.toFixed(4)}</span>
      </div>

      {/* Air vs Substrate Proportional Bar */}
      <div className="h-2.5 w-full rounded-sm overflow-hidden border border-white/15 flex bg-[#111923]">
        <div style={{ width: `${airPct}%` }} className="h-full bg-[#38bdf8]" />
        <div style={{ width: `${subPct}%` }} className="h-full bg-[#f59e0b]" />
      </div>

      <div className="flex items-center justify-between text-[9px] font-mono">
        <span className="text-sky-300">Air {airPct.toFixed(1)}% (Dk 1.0)</span>
        <span className="text-amber-300">Sub {subPct.toFixed(1)}% (Dk {(result.erBulk || 4.6).toFixed(2)})</span>
      </div>

      <div className="border-t border-[rgba(146,165,185,0.16)] pt-1.5 grid grid-cols-2 gap-1 text-[9px] font-mono text-[#cbd5e1]">
        <span className="truncate">v_p {vfPct}% c · {tpdIn} ps/in</span>
        <span className="text-right truncate text-[#e2e8f0]">Z0 {(result.z0Ohms || 50).toFixed(1)}Ω · λ {lamStr}</span>
      </div>
    </div>
  );
}

/**
 * SMTInsider Circuit-Theme 3D WebGL CAD Studio Viewport
 * - ResizeObserver + THREE.Box3 bounding-sphere auto-fit guarantees ZERO mesh clipping
 * - Dedicated CAD Camera View Presets (ISO / TOP / FRONT / SIDE / Reset)
 * - Clean bottom control toolbar in SMTInsider palette (#0b1119, #53d1cc, #ddbb83)
 */
export default function Viewport3D({
  activeModule,
  inputs,
  result,
  globalOpts,
  solvePulse,
  defaultShowFields = true,
  onRegisterSnapshot = null,
}) {
  const containerRef = useRef(null);
  const managerRef = useRef(null);

  const [cutaway, setCutaway] = useState(true);
  const [wireframe, setWireframe] = useState(false);
  const [autoRotate, setAutoRotate] = useState(false);
  const [showFields, setShowFields] = useState(defaultShowFields);
  const [paused, setPaused] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [activeCam, setActiveCam] = useState('iso');
  const [hoverProbe, setHoverProbe] = useState(null);
  const [webglError, setWebglError] = useState(null);

  useEffect(() => {
    setShowFields(Boolean(defaultShowFields));
  }, [defaultShowFields]);

  useEffect(() => {
    if (!onRegisterSnapshot) return undefined;
    onRegisterSnapshot(() => managerRef.current?.captureSnapshotDataUrl?.() ?? null);
    return () => onRegisterSnapshot(null);
  }, [onRegisterSnapshot]);

  useEffect(() => {
    if (!expanded) return undefined;
    const onKey = (e) => {
      if (e.key === 'Escape') setExpanded(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [expanded]);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return undefined;
    let mgr;
    try {
      mgr = new SceneManager(el);
      mgr.setHoverProbeCallback(setHoverProbe);
      managerRef.current = mgr;
      setWebglError(null);
    } catch (err) {
      setWebglError(err?.message || 'WebGL initialization failed');
      return undefined;
    }

    const ro = new ResizeObserver(() => {
      mgr.resize();
    });
    ro.observe(el);

    return () => {
      ro.disconnect();
      mgr.dispose();
      managerRef.current = null;
    };
  }, []);

  useEffect(() => {
    setActiveCam('iso');
  }, [activeModule?.id]);

  useEffect(() => {
    const mgr = managerRef.current;
    if (!mgr || !activeModule) return;
    mgr.updateScene(activeModule.sceneKey, inputs, result, globalOpts, true);
  }, [activeModule, inputs, result, globalOpts]);

  useEffect(() => {
    const mgr = managerRef.current;
    if (!mgr) return;
    mgr.setCutaway(cutaway);
    mgr.setWireframe(wireframe);
    mgr.setAutoRotate(autoRotate);
    mgr.setShowFields(showFields);
    mgr.setPaused(paused);
  }, [cutaway, wireframe, autoRotate, showFields, paused]);

  useEffect(() => {
    if (solvePulse > 0 && managerRef.current) {
      managerRef.current.triggerSolvePulse();
    }
  }, [solvePulse]);

  useEffect(() => {
    const timer = setTimeout(() => {
      managerRef.current?.resize();
    }, 40);
    return () => clearTimeout(timer);
  }, [expanded]);

  const handleCameraPreset = (preset) => {
    setActiveCam(preset);
    managerRef.current?.setCameraPreset(preset);
  };

  const statusTone =
    result?.status === 'critical'
      ? 'bg-[#f44336]/15 text-[#f44336] border-[#f44336]/45'
      : result?.status === 'warn'
      ? 'bg-[#ff9800]/15 text-[#f6c343] border-[#ff9800]/45'
      : 'bg-[#53d1cc]/12 text-[#6edcd8] border-[#53d1cc]/40';

  const ctrlBtn = (active) =>
    `px-2 py-1 rounded-md text-[10.5px] font-semibold border transition inline-flex items-center gap-1 ${
      active
        ? 'bg-[#53d1cc]/18 border-[#53d1cc]/65 text-[#6edcd8]'
        : 'bg-[#111820] border-[rgba(146,165,185,0.2)] text-[#a6b2be] hover:text-white hover:border-[rgba(83,209,204,0.45)]'
    }`;

  return (
    <section
      className={`flex flex-col bg-[#0b1119] overflow-hidden ${
        expanded
          ? 'fixed inset-3 z-[80] rounded-xl border border-[rgba(146,165,185,0.28)] shadow-[0_24px_60px_rgba(0,0,0,0.6)]'
          : 'h-[360px] lg:h-full w-full'
      }`}
    >
      {/* Studio Viewport Header */}
      <div className="shrink-0 px-3 py-2 bg-[#10161e] border-b border-[rgba(146,165,185,0.16)] flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <Box className="w-4 h-4 text-[#ddbb83] shrink-0" />
          <span className="text-[12px] font-semibold text-[#eceae4] truncate">
            {activeModule?.sceneTitle || '3D Interactive Engineering Model'}
          </span>
        </div>

        {result?.statusText && (
          <span
            className={`font-mono text-[10.5px] font-semibold px-2.5 py-0.5 rounded-full border shrink-0 max-w-[46%] truncate ${statusTone}`}
            title={result.statusText}
          >
            {result.statusText}
          </span>
        )}
      </div>

      {/* 3D WebGL Canvas */}
      <div className="relative flex-1 min-h-0 w-full bg-[#0b1119]">
        <div ref={containerRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

        {webglError && (
          <div className="absolute inset-0 flex items-center justify-center bg-[#0b1119]/95 p-4 text-center">
            <div className="max-w-sm text-[12px] text-[#a6b2be]">
              <p className="font-semibold text-white mb-1">3D WebGL Preview Unavailable</p>
              <p>{webglError}</p>
            </div>
          </div>
        )}

        {/* Top-Left Subtle CAD Camera View Presets */}
        <div className="no-print absolute top-2.5 left-2.5 flex items-center gap-1 bg-[#0b1119]/85 backdrop-blur-md p-1 rounded-lg border border-[rgba(146,165,185,0.2)]">
          {[
            { id: 'iso', label: 'ISO' },
            { id: 'top', label: 'TOP' },
            { id: 'front', label: 'FRONT' },
            { id: 'side', label: 'SIDE' },
          ].map((cam) => (
            <button
              key={cam.id}
              type="button"
              onClick={() => handleCameraPreset(cam.id)}
              className={`px-2 py-0.5 rounded-md text-[10px] font-mono font-bold transition ${
                activeCam === cam.id
                  ? 'bg-[#53d1cc]/20 text-[#6edcd8] border border-[#53d1cc]/55'
                  : 'text-[#94a3b8] hover:text-white border border-transparent'
              }`}
            >
              {cam.label}
            </button>
          ))}
        </div>

        {/* Top-Right Compact 3D Color Key for Multi-Physics Scenes */}
        {activeModule?.id === 'ext-loss-roughness' && (
          <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#53d1cc]" /> Skin δ(f) &amp; J_RF
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#e58a42]" /> Cu Roughness
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#f44336]" /> E-Loss tanδ
            </span>
          </div>
        )}
        {activeModule?.id === 'xl-xc' && (
          <>
            <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#53d1cc]" /> E-Field (XC)
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#f6c343]" /> B-Field (XL)
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-white" /> AC i(t)
              </span>
            </div>
            <XlXcPhasorScope result={result} />
          </>
        )}
        {activeModule?.id === 'ppm-xtal' && (
          <>
            <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#53d1cc]" /> Piezo Shear
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#f6c343]" /> C1/C2 &amp; Clock
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#60a5fa]" /> C_stray → GND
              </span>
            </div>
            <XtalPierceHud result={result} />
          </>
        )}
        {activeModule?.id === 'ohms-law' && (
          <>
            <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#ef4444]" /> +V / RF IN
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#fde047]" /> Current I
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#3b82f6]" /> GND
              </span>
            </div>
            <OhmsCircuitHud result={result} />
          </>
        )}
        {activeModule?.id === 'embedded-resistors' && (
          <>
            <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#df823c]" /> L1/L2 Cu &amp; Microvia
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#94a3b8]" /> Resistive Film
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#f6c343]" /> Current I &amp; Heat
              </span>
            </div>
            <EmbeddedResistorHud result={result} />
          </>
        )}
        {activeModule?.id === 'thermal' && (
          <>
            <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#f97316]" /> Die Hotspot Tj
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#df823c]" /> Thermal Vias
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#38bdf8]" /> Airflow / Plume
              </span>
            </div>
            <ThermalFlowHud result={result} />
          </>
        )}
        {activeModule?.id === 'er-effective' && (
          <>
            <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#38bdf8]" /> Air E (Dk 1)
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#f59e0b]" /> Core E (Dk)
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#a78bfa]" /> H-Field &amp; Wave
              </span>
            </div>
            <ErEffectiveHud result={result} />
          </>
        )}
        {activeModule?.id === 'ext-ipc7351-land-pattern' && (
          <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#e5b842]" /> ENIG Pad
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#cfd6de]" /> SAC305 Fillet
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#53d1cc]" /> Courtyard
            </span>
          </div>
        )}
        {activeModule?.id === 'ext-flex-rigidflex' && (
          <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#c96a14]" /> Kapton PI
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#d97b38]" /> RA Cu / Hatch
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#53d1cc]" /> Neutral Axis / ε
            </span>
          </div>
        )}
        {activeModule?.id === 'ext-laminate-cavity-qa' && (
          <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
            {result?.activeSubtab === 'Cavities' ? (
              <>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#e5b842]" /> Wirebond / Floor
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#53d1cc]" /> PTH ≥30 mil
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#ddbb83]" /> Trace ≥20 mil
                </span>
              </>
            ) : result?.activeSubtab === 'QA & Coupons' ? (
              <>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#34d399]" /> Pass Coupon
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#53d1cc]" /> TDR Step
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#f59e0b]" /> Reflection / IST
                </span>
              </>
            ) : (
              <>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#eef4fa]" /> E-Glass Weave
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#d97b38]" /> PTH Barrel
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-[#34d399]" /> ΔZ Reflow Vector
                </span>
              </>
            )}
          </div>
        )}

        {activeModule?.id === 'ext-uhdi-msap' && (
          <div className="no-print pointer-events-none hidden sm:flex absolute top-2.5 right-2.5 items-center gap-2.5 bg-[#0b1119]/85 backdrop-blur-md px-2.5 py-1 rounded-lg border border-[rgba(146,165,185,0.2)] text-[9.5px] font-mono text-[#a6b2be]">
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#b86830]" /> Subtractive (72°)
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#f09446]" /> mSAP/SAP (88–89°)
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#67e8f9]" /> Cu Seed Film
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-[#eab949]" /> UV Microvia
            </span>
          </div>
        )}

        {/* Bottom-Left Subtle Orbit Hint */}
        <div className="no-print pointer-events-none absolute bottom-2.5 left-2.5 text-[10px] font-mono text-[#94a3b8] bg-[#0b1119]/80 backdrop-blur-sm px-2.5 py-0.5 rounded-md border border-[rgba(146,165,185,0.16)]">
          LMB Orbit · RMB Pan · Scroll Zoom
        </div>

        {/* Bottom-Right Thin CAD Hover-Probe (never occludes 3D geometry) */}
        {hoverProbe && (
          <div className="no-print pointer-events-none absolute bottom-2.5 right-2.5 max-w-[65%] truncate text-[10.5px] font-mono bg-[#0b1119]/88 backdrop-blur-sm px-2.5 py-0.5 rounded-md border border-[rgba(83,209,204,0.32)] text-[#eceae4]">
            <span className="text-[#6edcd8] font-semibold">{hoverProbe.label}</span>
            <span className="text-[#94a3b8] mx-1.5">·</span>
            <span>{hoverProbe.value}</span>
          </div>
        )}
      </div>

      {/* Dedicated CAD Viewport Control Toolbar */}
      <div className="no-print shrink-0 px-3 py-1.5 bg-[#0e141c] border-t border-[rgba(146,165,185,0.16)] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 flex-wrap">
          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            title={paused ? 'Resume animation' : 'Pause animation'}
            className={ctrlBtn(false)}
          >
            {paused ? <Play className="w-3 h-3" /> : <Pause className="w-3 h-3" />}
          </button>

          <button
            type="button"
            onClick={() => setCutaway((c) => !c)}
            title="Toggle cutaway cross-section"
            className={ctrlBtn(cutaway)}
          >
            <Scissors className="w-3 h-3" />
            <span>Cutaway</span>
          </button>

          <button
            type="button"
            onClick={() => setShowFields((f) => !f)}
            title="Toggle EM/thermal fields"
            className={ctrlBtn(showFields)}
          >
            <Sparkles className="w-3 h-3" />
            <span>Fields</span>
          </button>

          <button
            type="button"
            onClick={() => setWireframe((w) => !w)}
            title="Toggle wireframe"
            className={ctrlBtn(wireframe)}
          >
            <Grid className="w-3 h-3" />
            <span className="hidden xl:inline">Wire</span>
          </button>

          <button
            type="button"
            onClick={() => setAutoRotate((r) => !r)}
            title="Toggle auto-rotate"
            className={ctrlBtn(autoRotate)}
          >
            <Compass className="w-3 h-3" />
            <span className="hidden xl:inline">Orbit</span>
          </button>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => handleCameraPreset('iso')}
            title="Reset camera"
            className={ctrlBtn(false)}
          >
            <RotateCcw className="w-3 h-3" />
            <span>Reset</span>
          </button>
          <button
            type="button"
            onClick={() => setExpanded((e) => !e)}
            title={expanded ? 'Exit fullscreen' : 'Expand 3D Studio'}
            className={ctrlBtn(expanded)}
          >
            {expanded ? <Minimize2 className="w-3 h-3" /> : <Maximize2 className="w-3 h-3" />}
          </button>
        </div>
      </div>
    </section>
  );
}
