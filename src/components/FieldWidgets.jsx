import React, { useEffect, useState } from 'react';
import { formatNum } from '../engine/units.js';

/**
 * SMTInsider Circuit-Theme GroupBox Container
 */
export function GroupBox({ title, badge, children, className = '', headerRight = null }) {
  const stretch = className.includes('flex-1') || className.includes('h-full');
  return (
    <div className={`smt-card p-3.5 ${className}`}>
      {(title || headerRight || badge) && (
        <div className="shrink-0 flex items-center justify-between gap-2 pb-2 mb-2.5 border-b border-[rgba(146,165,185,0.16)]">
          <div className="flex items-center gap-2 min-w-0">
            <span className="smt-section-title truncate">{title}</span>
            {badge && (
              <span className="smt-gold-badge px-2 py-0.5 shrink-0">{badge}</span>
            )}
          </div>
          {headerRight}
        </div>
      )}
      <div className={stretch ? 'flex-1 min-h-0 flex flex-col' : ''}>{children}</div>
    </div>
  );
}

/**
 * Compact CAD Numeric Input
 */
export function NumField({
  label,
  value,
  onChange,
  unit = '',
  step = 'any',
  min,
  max,
  disabled = false,
  className = '',
  tooltip = '',
  hint = '',
}) {
  const [draft, setDraft] = useState(Number.isFinite(value) ? String(value) : '');
  const [focused, setFocused] = useState(false);

  useEffect(() => {
    if (!focused) {
      setDraft(Number.isFinite(value) ? String(value) : '');
    }
  }, [value, focused]);

  return (
    <div className={`flex flex-col gap-1 ${className}`} title={tooltip}>
      {(label || hint) && (
        <div className="flex items-center justify-between gap-1.5">
          {label && (
            <label className="text-[11px] text-[#a6b2be] font-medium leading-tight truncate">
              {label}
            </label>
          )}
          {hint && (
            <span className="text-[9.5px] font-mono text-[#ddbb83] shrink-0">{hint}</span>
          )}
        </div>
      )}
      <div className="relative flex items-center">
        <input
          type="number"
          step={step}
          min={min}
          max={max}
          disabled={disabled}
          value={focused ? draft : Number.isFinite(value) ? value : ''}
          onFocus={() => {
            setFocused(true);
            setDraft(Number.isFinite(value) ? String(value) : '');
          }}
          onBlur={() => {
            setFocused(false);
            const v = parseFloat(draft);
            if (Number.isFinite(v)) onChange(v);
            else setDraft(Number.isFinite(value) ? String(value) : '');
          }}
          onChange={(e) => {
            const raw = e.target.value;
            setDraft(raw);
            if (raw === '' || raw === '-' || raw === '.' || raw === '-.') return;
            const v = parseFloat(raw);
            if (Number.isFinite(v)) onChange(v);
          }}
          className={`smt-input w-full px-2 py-1 text-[12px] ${
            unit
              ? unit.length <= 2
                ? 'pr-8'
                : unit.length <= 4
                ? 'pr-10'
                : 'pr-12'
              : ''
          } ${disabled ? 'opacity-45 cursor-not-allowed' : ''}`}
        />
        {unit && (
          <span className="pointer-events-none absolute right-2 text-[10px] font-mono text-[#94a3b8]">
            {unit}
          </span>
        )}
      </div>
    </div>
  );
}

/**
 * Compact CAD Select
 */
export function SelectField({
  label,
  value,
  onChange,
  options = [],
  disabled = false,
  className = '',
}) {
  return (
    <div className={`flex flex-col gap-1 ${className}`}>
      {label && (
        <label className="text-[11px] text-[#a6b2be] font-medium leading-tight">
          {label}
        </label>
      )}
      <select
        value={value}
        disabled={disabled}
        onChange={(e) => onChange(e.target.value)}
        className={`smt-input w-full px-2.5 py-1 text-[12px] ${
          disabled ? 'opacity-45 cursor-not-allowed' : 'cursor-pointer'
        }`}
      >
        {options.map((opt) =>
          typeof opt === 'string' || typeof opt === 'number' ? (
            <option key={String(opt)} value={opt}>
              {String(opt)}
            </option>
          ) : (
            <option key={opt.value ?? opt.id} value={opt.value ?? opt.id}>
              {opt.label ?? opt.name}
            </option>
          )
        )}
      </select>
    </div>
  );
}

/**
 * Compact Engineering Readout Field — SMTInsider Signal Teal & Semantic Colors
 */
export function ReadoutField({
  label,
  value,
  decimals = 4,
  digits,
  unit = '',
  highlight = null,
  warn = false,
  sep = '.',
  separator,
  rawText = null,
  className = '',
}) {
  const dec = digits ?? decimals;
  const s = separator ?? sep;

  const display =
    rawText !== null
      ? rawText
      : typeof value === 'number'
      ? formatNum(value, dec, s)
      : value ?? '—';

  const valueColor =
    warn || highlight === 'amber'
      ? 'text-[#f6c343]'
      : highlight === 'red' || highlight === 'danger'
      ? 'text-[#f44336]'
      : highlight === 'emerald' || highlight === 'green' || highlight === true
      ? 'text-[#53d1cc]'
      : highlight === 'violet' || highlight === 'purple'
      ? 'text-[#a78bfa]'
      : highlight === 'cyan' || highlight === 'teal'
      ? 'text-[#6edcd8]'
      : highlight === 'gold'
      ? 'text-[#ddbb83]'
      : 'text-[#edf2f7]';

  return (
    <div className={`flex flex-col gap-0.5 ${className}`}>
      {label && (
        <span className="text-[10.5px] text-[#94a3b8] font-medium leading-tight truncate">
          {label}
        </span>
      )}
      <div
        className={`smt-readout px-2 py-1 text-[11.5px] flex items-center justify-between gap-1.5 ${
          warn || highlight === 'amber'
            ? 'border-[#ff9800]/50'
            : highlight === 'red'
            ? 'border-[#f44336]/60'
            : highlight === 'emerald' || highlight === 'green' || highlight === true
            ? 'border-[#53d1cc]/40'
            : highlight === 'gold'
            ? 'border-[#ddbb83]/45'
            : ''
        }`}
      >
        <span className={`truncate ${valueColor}`} title={typeof display === 'string' ? display : undefined}>
          {display}
        </span>
        {unit && (
          <span className="text-[9.5px] font-mono text-[#94a3b8] shrink-0">{unit}</span>
        )}
      </div>
    </div>
  );
}

/**
 * Compact Radio Option
 */
export function RadioOption({ checked, onChange, label, name, disabled = false }) {
  return (
    <label
      className={`inline-flex items-center gap-1.5 text-[11.5px] select-none ${
        disabled
          ? 'opacity-45 cursor-not-allowed text-slate-500'
          : checked
          ? 'cursor-pointer text-[#eceae4] font-semibold'
          : 'cursor-pointer text-[#a6b2be] hover:text-white'
      }`}
    >
      <input
        type="radio"
        name={name}
        checked={checked}
        disabled={disabled}
        onChange={() => onChange()}
        className="smt-radio w-3.5 h-3.5 cursor-pointer"
      />
      <span>{label}</span>
    </label>
  );
}

/**
 * Compact Radio Group
 */
export function RadioList({
  label,
  value,
  onChange,
  options = [],
  horizontal = false,
  inline = false,
  className = '',
}) {
  const isRow = horizontal || inline;
  return (
    <div className={`flex flex-col gap-1.5 ${className}`}>
      {label && <span className="text-[11px] text-[#a6b2be] font-medium">{label}</span>}
      <div className={isRow ? 'flex flex-wrap gap-x-3.5 gap-y-1.5' : 'flex flex-col gap-1.5'}>
        {options.map((opt) => {
          const val = typeof opt === 'string' ? opt : opt.value;
          const lbl = typeof opt === 'string' ? opt : opt.label;
          return (
            <RadioOption
              key={String(val)}
              label={lbl}
              checked={value === val}
              onChange={() => onChange(val)}
            />
          );
        })}
      </div>
    </div>
  );
}

/**
 * Compact Slider Field
 */
export function SliderField({
  label,
  value,
  min = 0,
  max = 100,
  step = 1,
  onChange,
  displayText = '',
  className = '',
}) {
  return (
    <div className={`flex flex-col gap-1 ${className}`}>
      <div className="flex items-center justify-between gap-2 text-[11px]">
        <span className="text-[#a6b2be] font-medium">{label}</span>
        {displayText && (
          <span className="font-mono text-[11px] text-[#53d1cc] font-semibold tabular-nums">
            {displayText}
          </span>
        )}
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={Number.isFinite(value) ? value : min}
        onChange={(e) => {
          const v = parseFloat(e.target.value);
          if (Number.isFinite(v)) onChange(v);
        }}
        className="smt-range w-full h-1.5 rounded bg-[#070b11] cursor-pointer"
      />
    </div>
  );
}

/**
 * Compact Checkbox Toggle
 */
export function ToggleSwitch({ checked, onChange, label, className = '' }) {
  return (
    <label
      className={`inline-flex items-center gap-2 cursor-pointer select-none text-[11.5px] text-[#eceae4] hover:text-white ${className}`}
    >
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="smt-checkbox w-3.5 h-3.5 cursor-pointer"
      />
      <span>{label}</span>
    </label>
  );
}

/**
 * Compact CAD Action Button
 */
export function ActionButton({
  children,
  onClick,
  primary = false,
  className = '',
  title = '',
  type = 'button',
}) {
  return (
    <button
      type={type}
      title={title}
      onClick={onClick}
      className={`smt-btn ${primary ? 'smt-btn-primary' : ''} px-3 py-1.5 text-[12px] inline-flex items-center justify-center gap-1.5 ${className}`}
    >
      {children}
    </button>
  );
}
