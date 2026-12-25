import React from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { AWG_CHOICES, OHMS_SUBTABS } from '../../engine/calculators/index.js';
import { formatNum } from '../../engine/units.js';
import {
  GroupBox,
  NumField,
  RadioList,
  ReadoutField,
  SelectField,
} from '../FieldWidgets.jsx';

// Interactive E-I-R-P Formula Wheel (Interactive E-I-R-P Formula Wheel)
function OhmsWheelSvg({ solveFor, onSelectSolve }) {
  const quadActive = (q) =>
    (q === 'E' && solveFor === 'Volts') ||
    (q === 'I' && solveFor === 'Amps') ||
    (q === 'R' && solveFor === 'Ohms');

  return (
    <svg viewBox="0 0 240 240" className="w-[185px] h-[185px] mx-auto select-none drop-shadow">
      {/* Outer ring background */}
      <circle cx="120" cy="120" r="114" fill="#f3f4f6" stroke="#64748b" strokeWidth="2" />
      {/* 4 Colored Outer Quadrants */}
      {/* Top-Left: I (Amps) */}
      <path
        d="M120,120 L120,8 A112,112 0 0,0 8,120 Z"
        fill={quadActive('I') ? '#f9d6df' : '#f4e4e8'}
        stroke="#94a3b8"
        strokeWidth="1"
        className="cursor-pointer transition hover:opacity-90"
        onClick={() => onSelectSolve('Amps')}
      />
      {/* Top-Right: E (Volts) */}
      <path
        d="M120,120 L232,120 A112,112 0 0,0 120,8 Z"
        fill={quadActive('E') ? '#fde68a' : '#f7efd2'}
        stroke="#94a3b8"
        strokeWidth="1"
        className="cursor-pointer transition hover:opacity-90"
        onClick={() => onSelectSolve('Volts')}
      />
      {/* Bottom-Right: R (Ohms) */}
      <path
        d="M120,120 L120,232 A112,112 0 0,0 232,120 Z"
        fill={quadActive('R') ? '#ddd6fe' : '#ece8f7'}
        stroke="#94a3b8"
        strokeWidth="1"
        className="cursor-pointer transition hover:opacity-90"
        onClick={() => onSelectSolve('Ohms')}
      />
      {/* Bottom-Left: P (Power) */}
      <path
        d="M120,120 L8,120 A112,112 0 0,0 120,232 Z"
        fill="#dff2e4"
        stroke="#94a3b8"
        strokeWidth="1"
      />

      {/* Sector dividers */}
      {[30, 60, 120, 150, 210, 240, 300, 330].map((deg) => {
        const rad = (deg * Math.PI) / 180;
        return (
          <line
            key={deg}
            x1={120 + Math.cos(rad) * 44}
            y1={120 + Math.sin(rad) * 44}
            x2={120 + Math.cos(rad) * 112}
            y2={120 + Math.sin(rad) * 112}
            stroke="#cbd5e1"
            strokeWidth="1"
          />
        );
      })}

      {/* Formulas around wheel */}
      <g fontSize="10.5" fontWeight="700" fill="#111827" textAnchor="middle" fontFamily="monospace">
        {/* I quadrant */}
        <text x="92" y="34">I=√(P/R)</text>
        <text x="54" y="64">I=P/E</text>
        <text x="36" y="102">I=E/R</text>
        {/* E quadrant */}
        <text x="150" y="34">E=√(P·R)</text>
        <text x="186" y="64">E=P/I</text>
        <text x="200" y="102">E=I·R</text>
        {/* R quadrant */}
        <text x="198" y="144">R=E/I</text>
        <text x="183" y="182">R=E²/P</text>
        <text x="148" y="212">R=P/I²</text>
        {/* P quadrant */}
        <text x="42" y="144">P=E·I</text>
        <text x="57" y="182">P=I²·R</text>
        <text x="92" y="212">P=E²/R</text>
      </g>

      {/* Inner Hub Quadrants */}
      <path
        d="M120,120 L120,76 A44,44 0 0,0 76,120 Z"
        fill="#6b5b95"
        stroke="#fff"
        strokeWidth="2"
        className="cursor-pointer"
        onClick={() => onSelectSolve('Amps')}
      />
      <path
        d="M120,120 L164,120 A44,44 0 0,0 120,76 Z"
        fill="#c97a3a"
        stroke="#fff"
        strokeWidth="2"
        className="cursor-pointer"
        onClick={() => onSelectSolve('Volts')}
      />
      <path
        d="M120,120 L120,164 A44,44 0 0,0 164,120 Z"
        fill="#3b82c4"
        stroke="#fff"
        strokeWidth="2"
        className="cursor-pointer"
        onClick={() => onSelectSolve('Ohms')}
      />
      <path
        d="M120,120 L76,120 A44,44 0 0,0 120,164 Z"
        fill="#2e8b57"
        stroke="#fff"
        strokeWidth="2"
      />

      <g fontWeight="800" fill="#ffffff" textAnchor="middle">
        <text x="102" y="106" fontSize="18" className="pointer-events-none">I</text>
        <text x="138" y="106" fontSize="18" className="pointer-events-none">E</text>
        <text x="102" y="145" fontSize="18" className="pointer-events-none">P</text>
        <text x="138" y="145" fontSize="18" className="pointer-events-none">R</text>
      </g>
    </svg>
  );
}

// Helper for editable component value arrays (R Series/Parallel, C Series/Parallel, L Series/Parallel)
function ComponentListEditor({ values, unit, label, onUpdate }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold text-slate-300">{label}</span>
        <button
          type="button"
          onClick={() => onUpdate([...values, values[values.length - 1] || 100])}
          className="smt-btn px-2 py-0.5 text-[10.5px] flex items-center gap-1"
        >
          <Plus className="w-3 h-3 text-emerald-400" />
          Add
        </button>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {values.map((val, idx) => (
          <div key={idx} className="flex items-center gap-1">
            <div className="relative flex-1">
              <input
                type="number"
                step="any"
                min="0.001"
                value={val}
                onChange={(e) => {
                  const n = Number(e.target.value);
                  if (Number.isFinite(n) && n > 0) {
                    const next = [...values];
                    next[idx] = n;
                    onUpdate(next);
                  }
                }}
                className="smt-input w-full px-2 py-1 pr-9 text-[12px]"
              />
              <span className="absolute right-1.5 top-1/2 -translate-y-1/2 text-[10px] text-slate-400">
                {unit}
              </span>
            </div>
            {values.length > 2 && (
              <button
                type="button"
                onClick={() => onUpdate(values.filter((_, i) => i !== idx))}
                className="p-1 text-slate-400 hover:text-red-400"
                title="Remove"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 18. Ohm's Law (Exact Screenshot 5 Wheel + All 9 Circuit Subtabs)
// ----------------------------------------------------------------------------
export function OhmsLawTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const sub = inputs.activeSubtab || 'LED Bias';

  return (
    <div className="flex flex-col gap-3">
      {/* Top: E-I-R-P Wheel & Primary Solver */}
      <GroupBox title="Ohm's Law — E - I - R - P">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-center">
          <div className="md:col-span-4">
            <OhmsWheelSvg
              solveFor={inputs.solveFor}
              onSelectSolve={(s) => onChange('solveFor', s)}
            />
          </div>

          <div className="md:col-span-3">
            <GroupBox title="Solve For" className="!p-2.5 !pt-3.5">
              <RadioList
                value={inputs.solveFor}
                onChange={(v) => onChange('solveFor', v)}
                options={['Volts', 'Amps', 'Ohms']}
              />
            </GroupBox>
          </div>

          <div className="md:col-span-5 grid grid-cols-2 gap-2.5">
            {inputs.solveFor !== 'Volts' && (
              <NumField
                label="Volts"
                value={inputs.volts}
                onChange={(v) => onChange('volts', v)}
                unit="Volts"
              />
            )}
            {inputs.solveFor !== 'Amps' && (
              <NumField
                label="Amps"
                value={inputs.amps}
                onChange={(v) => onChange('amps', v)}
                unit="Amps"
              />
            )}
            {inputs.solveFor !== 'Ohms' && (
              <NumField
                label="Ohms"
                value={inputs.ohms}
                onChange={(v) => onChange('ohms', v)}
                unit="Ohms"
              />
            )}

            <ReadoutField
              label={inputs.solveFor}
              value={
                inputs.solveFor === 'Volts'
                  ? result.volts
                  : inputs.solveFor === 'Amps'
                  ? result.amps
                  : result.ohms
              }
              decimals={4}
              unit={inputs.solveFor}
              sep={sep}
              highlight="emerald"
            />
            <ReadoutField
              label="Wattage"
              value={result.watts}
              decimals={4}
              unit="Watts"
              sep={sep}
              highlight="amber"
            />
          </div>
        </div>
      </GroupBox>

      {/* Bottom: ALL 9 Working Subtabs */}
      <div className="smt-card p-2.5">
        <div className="flex flex-wrap gap-1 border-b border-[#3c3e42] pb-2 mb-2.5">
          {OHMS_SUBTABS.map((t) => {
            const active = sub === t;
            return (
              <button
                key={t}
                type="button"
                onClick={() => onChange('activeSubtab', t)}
                className={`px-3 py-1.5 text-[11.5px] font-semibold rounded-lg border transition ${
                  active
                    ? 'bg-emerald-600/25 text-emerald-300 border-emerald-500/70'
                    : 'bg-[#1c1d1f] text-slate-300 border-[#3c3e42] hover:border-emerald-500/60 hover:text-white'
                }`}
              >
                {t}
              </button>
            );
          })}
        </div>

        {/* Subtab 1: LED Bias */}
        {sub === 'LED Bias' && (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 items-end">
            <NumField
              label="+V Value"
              value={inputs.ledSupplyV}
              onChange={(v) => onChange('ledSupplyV', v)}
              unit="Volts"
            />
            <NumField
              label="LED Voltage Drop"
              value={inputs.ledVf}
              onChange={(v) => onChange('ledVf', v)}
              unit="Volts"
              step={0.1}
            />
            {inputs.solveForLedCurrent ? (
              <NumField
                label="Resistor Value"
                value={inputs.ledResistorOhms}
                onChange={(v) => onChange('ledResistorOhms', v)}
                unit="Ohms"
              />
            ) : (
              <NumField
                label="LED Current"
                value={inputs.ledCurrentMa}
                onChange={(v) => onChange('ledCurrentMa', v)}
                unit="mA"
              />
            )}
            <ReadoutField
              label={inputs.solveForLedCurrent ? 'Solved LED Current' : 'Resistor Value'}
              value={inputs.solveForLedCurrent ? result.led.currentMa : result.led.resistorOhms}
              decimals={inputs.solveForLedCurrent ? 2 : 1}
              unit={inputs.solveForLedCurrent ? 'mA' : 'Ohms'}
              sep={sep}
              highlight="emerald"
            />
            <ReadoutField
              label="Resistor Power Dissipation"
              value={result.led.resistorPowerW}
              decimals={4}
              unit="Watts"
              sep={sep}
              highlight={result.led.resistorPowerW > 0.25 ? 'amber' : 'default'}
            />
            <label className="col-span-2 sm:col-span-3 flex items-center gap-2 text-[11.5px] text-slate-200 cursor-pointer pt-1">
              <input
                type="checkbox"
                checked={Boolean(inputs.solveForLedCurrent)}
                onChange={(e) => onChange('solveForLedCurrent', e.target.checked)}
                className="smt-checkbox"
              />
              <span>Solve for LED Current (enter Resistor Value instead of LED Current)</span>
            </label>
          </div>
        )}

        {/* Subtab 2: R Series */}
        {sub === 'R Series' && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label="Series Resistors (Ω)"
              values={inputs.rValues}
              unit="Ω"
              onUpdate={(arr) => onChange('rValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <NumField
                label="Supply Voltage"
                value={inputs.rSupplyV}
                onChange={(v) => onChange('rSupplyV', v)}
                unit="V"
              />
              <ReadoutField
                label="Total Series Resistance"
                value={result.rSeries.totalOhms}
                decimals={2}
                unit="Ohms"
                sep={sep}
                highlight="emerald"
              />
              <ReadoutField
                label="Series Current"
                value={result.rSeries.currentA * 1000}
                decimals={3}
                unit="mA"
                sep={sep}
              />
            </div>
          </div>
        )}

        {/* Subtab 3: R Parallel */}
        {sub === 'R Parallel' && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label="Parallel Resistors (Ω)"
              values={inputs.rValues}
              unit="Ω"
              onUpdate={(arr) => onChange('rValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <NumField
                label="Supply Voltage"
                value={inputs.rSupplyV}
                onChange={(v) => onChange('rSupplyV', v)}
                unit="V"
              />
              <ReadoutField
                label="Total Parallel Resistance"
                value={result.rParallel.totalOhms}
                decimals={3}
                unit="Ohms"
                sep={sep}
                highlight="emerald"
              />
              <ReadoutField
                label="Total Supply Current"
                value={result.rParallel.currentA * 1000}
                decimals={2}
                unit="mA"
                sep={sep}
              />
            </div>
          </div>
        )}

        {/* Subtab 4 & 5: PI Atten & T Atten */}
        {(sub === 'PI Atten' || sub === 'T Atten') && (
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
            <NumField
              label="Attenuation"
              value={inputs.attenDb}
              onChange={(v) => onChange('attenDb', v)}
              unit="dB"
              step={1}
              min={0.5}
            />
            <NumField
              label="System Impedance (Z0)"
              value={inputs.attenZ0}
              onChange={(v) => onChange('attenZ0', v)}
              unit="Ω"
              step={5}
            />
            <ReadoutField
              label={sub === 'PI Atten' ? 'R1 Shunt (×2)' : 'R1 Series (×2)'}
              value={sub === 'PI Atten' ? result.atten.piR1Shunt : result.atten.tR1Series}
              decimals={3}
              unit="Ω"
              sep={sep}
              highlight="emerald"
            />
            <ReadoutField
              label={sub === 'PI Atten' ? 'R2 Series (Bridge)' : 'R2 Shunt (Center)'}
              value={sub === 'PI Atten' ? result.atten.piR2Series : result.atten.tR2Shunt}
              decimals={3}
              unit="Ω"
              sep={sep}
              highlight="emerald"
            />
            <ReadoutField
              label="V_out / V_in Ratio"
              rawText={`${formatNum(result.atten.voltageRatio, 4, sep)} (${formatNum(
                result.atten.powerRatio * 100,
                1,
                sep
              )}% P)`}
            />
          </div>
        )}

        {/* Subtab 6 & 7: C Series & C Parallel */}
        {(sub === 'C Series' || sub === 'C Parallel') && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label={`Capacitors (${inputs.cUnit})`}
              values={inputs.cValues}
              unit={inputs.cUnit}
              onUpdate={(arr) => onChange('cValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <SelectField
                label="Capacitance Units"
                value={inputs.cUnit}
                onChange={(v) => onChange('cUnit', v)}
                options={['pF', 'nF', 'uF']}
              />
              <ReadoutField
                label="Series Equivalent (C_ser)"
                value={result.cap.seriesTotal}
                decimals={4}
                unit={inputs.cUnit}
                sep={sep}
                highlight={sub === 'C Series' ? 'emerald' : 'default'}
              />
              <ReadoutField
                label="Parallel Equivalent (C_par)"
                value={result.cap.parallelTotal}
                decimals={4}
                unit={inputs.cUnit}
                sep={sep}
                highlight={sub === 'C Parallel' ? 'emerald' : 'default'}
              />
            </div>
          </div>
        )}

        {/* Subtab 8 & 9: L Series & L Parallel */}
        {(sub === 'L Series' || sub === 'L Parallel') && (
          <div className="flex flex-col gap-2.5">
            <ComponentListEditor
              label={`Inductors (${inputs.lUnit})`}
              values={inputs.lValues}
              unit={inputs.lUnit}
              onUpdate={(arr) => onChange('lValues', arr)}
            />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <SelectField
                label="Inductance Units"
                value={inputs.lUnit}
                onChange={(v) => onChange('lUnit', v)}
                options={['nH', 'uH', 'mH']}
              />
              <ReadoutField
                label="Series Equivalent (L_ser)"
                value={result.ind.seriesTotal}
                decimals={4}
                unit={inputs.lUnit}
                sep={sep}
                highlight={sub === 'L Series' ? 'emerald' : 'default'}
              />
              <ReadoutField
                label="Parallel Equivalent (L_par)"
                value={result.ind.parallelTotal}
                decimals={4}
                unit={inputs.lUnit}
                sep={sep}
                highlight={sub === 'L Parallel' ? 'emerald' : 'default'}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ----------------------------------------------------------------------------
// 19. Conversion Calculator (Length, Copper, Temp, RF Power, AWG, Area)
// ----------------------------------------------------------------------------
const CONV_TABS = [
  { id: 'length', label: 'Length (mils / mm / µm / in)' },
  { id: 'copper', label: 'Copper Weight (oz / µm / mils)' },
  { id: 'temperature', label: 'Temperature (°C / °F / K)' },
  { id: 'rfPower', label: 'RF Power (dBm / mW / Vrms)' },
  { id: 'awg', label: 'AWG Wire Gauge' },
  { id: 'area', label: 'Area (Sq.mils / cmil / mm²)' },
];

export function ConversionTab({ inputs, result, programOpts, onChange }) {
  const sep = programOpts.decimalSeparator;
  const cat = inputs.category || 'length';

  return (
    <GroupBox title="Engineering Unit Conversion Calculator">
      <div className="flex flex-wrap gap-1.5 pb-2.5 mb-3 border-b border-[#3c3e42]">
        {CONV_TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => onChange('category', t.id)}
            className={`px-3 py-1.5 text-[11.5px] font-semibold rounded-lg border transition ${
              cat === t.id
                ? 'bg-emerald-600/25 text-emerald-300 border-emerald-500/70'
                : 'bg-[#1c1d1f] text-slate-300 border-[#3c3e42] hover:border-emerald-500/60 hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {cat === 'length' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="Input Value"
            value={inputs.lengthValue}
            onChange={(v) => onChange('lengthValue', v)}
          />
          <SelectField
            label="Input Unit"
            value={inputs.lengthUnit}
            onChange={(v) => onChange('lengthUnit', v)}
            options={['mils', 'mm', 'um', 'inch', 'cm']}
          />
          <ReadoutField label="Mils (thou)" value={result.length.mils} decimals={4} unit="mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Millimeters" value={result.length.mm} decimals={4} unit="mm" sep={sep} highlight="emerald" />
          <ReadoutField label="Micrometers (µm)" value={result.length.um} decimals={2} unit="µm" sep={sep} />
          <ReadoutField label="Inches" value={result.length.inch} decimals={5} unit="in" sep={sep} />
          <ReadoutField label="Centimeters" value={result.length.cm} decimals={5} unit="cm" sep={sep} />
        </div>
      )}

      {cat === 'copper' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="Copper Value"
            value={inputs.copperValue}
            onChange={(v) => onChange('copperValue', v)}
            step={0.5}
          />
          <SelectField
            label="Copper Unit"
            value={inputs.copperUnit}
            onChange={(v) => onChange('copperUnit', v)}
            options={['oz', 'mils', 'um', 'mm']}
          />
          <ReadoutField label="Copper Weight" value={result.copper.oz} decimals={3} unit="oz/ft²" sep={sep} highlight="emerald" />
          <ReadoutField label="Thickness (1.4 mil/oz)" value={result.copper.mils} decimals={3} unit="mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Thickness (µm)" value={result.copper.um} decimals={2} unit="µm" sep={sep} />
          <ReadoutField label="Thickness (mm)" value={result.copper.mm} decimals={4} unit="mm" sep={sep} />
          <ReadoutField
            label="Exact IPC Mass Ref"
            rawText={`${formatNum(result.copper.exactIpcMils, 2, sep)} mils (${formatNum(result.copper.exactIpcUm, 1, sep)} µm)`}
            className="col-span-2"
          />
        </div>
      )}

      {cat === 'temperature' && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <NumField
            label="Temperature"
            value={inputs.tempValue}
            onChange={(v) => onChange('tempValue', v)}
          />
          <SelectField
            label="Scale"
            value={inputs.tempUnit}
            onChange={(v) => onChange('tempUnit', v)}
            options={[
              { id: 'C', label: 'Celsius (°C)' },
              { id: 'F', label: 'Fahrenheit (°F)' },
              { id: 'K', label: 'Kelvin (K)' },
            ]}
          />
          <ReadoutField label="Celsius" value={result.temperature.C} decimals={2} unit="°C" sep={sep} highlight="emerald" />
          <ReadoutField label="Fahrenheit" value={result.temperature.F} decimals={2} unit="°F" sep={sep} highlight="emerald" />
          <ReadoutField label="Kelvin" value={result.temperature.K} decimals={2} unit="K" sep={sep} />
        </div>
      )}

      {cat === 'rfPower' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="RF Value"
            value={inputs.rfValue}
            onChange={(v) => onChange('rfValue', v)}
          />
          <SelectField
            label="Input Unit"
            value={inputs.rfUnit}
            onChange={(v) => onChange('rfUnit', v)}
            options={['dBm', 'dBW', 'mW', 'W', 'Vrms', 'Vpp']}
          />
          <NumField
            label="Reference Z0"
            value={inputs.rfZ0}
            onChange={(v) => onChange('rfZ0', v)}
            unit="Ω"
          />
          <ReadoutField label="dBm" value={result.rfPower.dBm} decimals={3} unit="dBm" sep={sep} highlight="emerald" />
          <ReadoutField label="Milliwatts" value={result.rfPower.mW} decimals={4} unit="mW" sep={sep} />
          <ReadoutField label="Watts" value={result.rfPower.W} decimals={6} unit="W" sep={sep} />
          <ReadoutField label="Vrms" value={result.rfPower.Vrms} decimals={4} unit="Vrms" sep={sep} highlight="emerald" />
          <ReadoutField label="Vpp (Peak-to-Peak)" value={result.rfPower.Vpp} decimals={4} unit="Vpp" sep={sep} />
        </div>
      )}

      {cat === 'awg' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <SelectField
            label="Select Wire Gauge (ASTM B258)"
            value={String(inputs.awgNum)}
            onChange={(v) => onChange('awgNum', Number(v))}
            options={AWG_CHOICES.map((a) => ({ id: String(a.num), label: a.label }))}
            className="col-span-2"
          />
          <ReadoutField label="Diameter (mils)" value={result.awg.diamMils} decimals={2} unit="mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Diameter (mm)" value={result.awg.diamMm} decimals={4} unit="mm" sep={sep} highlight="emerald" />
          <ReadoutField label="Cross Section" value={result.awg.areaMm2} decimals={4} unit="mm²" sep={sep} />
          <ReadoutField label="Circular Mils" value={result.awg.areaCmil} decimals={1} unit="cmil" sep={sep} />
          <ReadoutField label="Resistance (Ω/km)" value={result.awg.ohmPerKm} decimals={3} unit="Ω/km" sep={sep} />
          <ReadoutField label="Chassis Ampacity" value={result.awg.maxChassisAmps} decimals={2} unit="A" sep={sep} />
        </div>
      )}

      {cat === 'area' && (
        <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
          <NumField
            label="Area Value"
            value={inputs.areaValue}
            onChange={(v) => onChange('areaValue', v)}
          />
          <SelectField
            label="Area Unit"
            value={inputs.areaUnit}
            onChange={(v) => onChange('areaUnit', v)}
            options={[
              { id: 'sqMils', label: 'Sq.mils' },
              { id: 'cmil', label: 'Circular mils' },
              { id: 'sqIn', label: 'Sq.In' },
              { id: 'mm2', label: 'mm²' },
              { id: 'cm2', label: 'cm²' },
            ]}
          />
          <ReadoutField label="Sq.mils" value={result.area.sqMils} decimals={2} unit="Sq.mils" sep={sep} highlight="emerald" />
          <ReadoutField label="Circular Mils" value={result.area.cmil} decimals={2} unit="cmil" sep={sep} />
          <ReadoutField label="mm²" value={result.area.mm2} decimals={5} unit="mm²" sep={sep} highlight="emerald" />
          <ReadoutField label="Sq.In" value={result.area.sqIn} decimals={6} unit="Sq.In" sep={sep} />
        </div>
      )}
    </GroupBox>
  );
}
