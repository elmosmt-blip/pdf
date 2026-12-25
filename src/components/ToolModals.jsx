import React, { useState } from 'react';
import {
  ArrowRight,
  Calculator,
  Copy,
  Download,
  FileCode2,
  HelpCircle,
  Info,
  Printer,
  Settings,
  X,
} from 'lucide-react';
import { UNSUPPORTED_FUNCTIONS } from '../registry/modules.js';

function ModalFrame({ title, icon: Icon, onClose, widthClass = 'max-w-xl', children }) {
  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        className={`w-full ${widthClass} bg-[#2c2d30] border border-[#45474c] rounded-2xl shadow-2xl overflow-hidden flex flex-col max-h-[86vh]`}
      >
        <div className="flex items-center justify-between px-5 py-3.5 bg-[#1c1d1f] border-b border-[#3c3e42]">
          <div className="flex items-center gap-2.5 text-[14px] font-semibold text-white">
            {Icon && <Icon className="w-4 h-4 text-emerald-400" />}
            <span>{title}</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/[0.06] transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto text-[13px] text-slate-200">{children}</div>
      </div>
    </div>
  );
}

// Safe scientific expression parser (supports scientific notation 1e6 / 1e-6 and Euler's constant e)
function evalScientific(expr, ansVal = 0) {
  const cleaned = expr
    .replace(/\bAns\b/gi, `(${ansVal})`)
    .replace(/\bpi\b/gi, `(${Math.PI})`)
    .replace(/(?<![0-9.])\be\b(?![+\-0-9])/gi, `(${Math.E})`)
    .replace(/×/g, '*')
    .replace(/÷/g, '/')
    .replace(/\^/g, '**')
    .replace(/\bsqrt\(/gi, 'Math.sqrt(')
    .replace(/\bsin\(/gi, 'Math.sin(')
    .replace(/\bcos\(/gi, 'Math.cos(')
    .replace(/\btan\(/gi, 'Math.tan(')
    .replace(/\blog10\(/gi, 'Math.log10(')
    .replace(/\blog\(/gi, 'Math.log10(')
    .replace(/\bln\(/gi, 'Math.log(')
    .replace(/\babs\(/gi, 'Math.abs(');

  if (!/^[0-9eE+\-*/().,\sMathsqrtincoalgb]+$/.test(cleaned)) {
    throw new Error('Invalid characters in expression');
  }
  // eslint-disable-next-line no-new-func
  const res = Function(`"use strict"; return (${cleaned});`)();
  if (typeof res !== 'number' || !Number.isFinite(res)) {
    throw new Error('Result is not finite');
  }
  return res;
}

function ScientificCalculatorModal({ onClose }) {
  const [expr, setExpr] = useState('1/(2*pi*1e6*1e-6)');
  const [ans, setAns] = useState(0.159155);
  const [error, setError] = useState('');
  const [history, setHistory] = useState([
    { expr: '0.35 / 1e-9 / 1e6', res: '350' },
  ]);

  const runEval = () => {
    try {
      const val = evalScientific(expr, ans);
      setAns(val);
      setError('');
      setHistory((h) => [{ expr, res: String(Number(val.toPrecision(10))) }, ...h.slice(0, 7)]);
    } catch (e) {
      setError(e.message);
    }
  };

  const keys = [
    ['7', '8', '9', '/', 'sqrt('],
    ['4', '5', '6', '*', 'log('],
    ['1', '2', '3', '-', 'ln('],
    ['0', '.', 'e', '+', 'pi'],
    ['(', ')', '^', 'Ans', 'C'],
  ];

  return (
    <ModalFrame title="Engineering Scientific Calculator" icon={Calculator} onClose={onClose} widthClass="max-w-md">
      <div className="flex flex-col gap-3">
        <div className="smt-card-deep p-3">
          <input
            type="text"
            value={expr}
            onChange={(e) => setExpr(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && runEval()}
            className="w-full bg-transparent text-white font-mono text-[14px] focus:outline-none"
            placeholder="Enter expression e.g. 2*pi*1e6*1e-3"
          />
          <div className="mt-1.5 flex items-center justify-between text-[12px] font-mono">
            <span className="text-[#f87171]">{error}</span>
            <span className="text-emerald-400 font-bold text-[16px]">
              = {Number.isFinite(ans) ? Number(ans.toPrecision(10)) : 'Err'}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-5 gap-1.5">
          {keys.flat().map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => {
                if (k === 'C') {
                  setExpr('');
                  setError('');
                } else {
                  setExpr((prev) => prev + k);
                }
              }}
              className="smt-btn py-2 text-[12px] font-mono"
            >
              {k}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={runEval}
          className="smt-btn smt-btn-primary py-2.5 text-[13px]"
        >
          = Evaluate
        </button>

        {history.length > 0 && (
          <div className="smt-card-deep p-2.5 max-h-32 overflow-y-auto">
            <div className="font-mono text-[10px] uppercase tracking-wider text-slate-500 mb-1.5">
              History
            </div>
            {history.map((item, i) => (
              <button
                key={i}
                type="button"
                onClick={() => setExpr(item.expr)}
                className="w-full flex justify-between text-[11.5px] font-mono py-0.5 hover:text-emerald-400"
              >
                <span className="truncate text-slate-400">{item.expr}</span>
                <span className="text-emerald-400 ml-2">{item.res}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </ModalFrame>
  );
}

function AsciiEditorModal({ onClose }) {
  const [text, setText] = useState('PCB Engineering Toolkit PCB Workbench — Stack-up Notes\nFR-4 STD | Dk=4.6 | Tg=130C');
  const [copied, setCopied] = useState(false);

  const hex = Array.from(text)
    .map((ch) => ch.charCodeAt(0).toString(16).toUpperCase().padStart(2, '0'))
    .join(' ');
  const dec = Array.from(text)
    .map((ch) => ch.charCodeAt(0))
    .join(' ');

  const downloadTxt = () => {
    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'pcb-workbench-notes.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <ModalFrame title="ASCII Editor & Hex / Dec Inspector" icon={FileCode2} onClose={onClose} widthClass="max-w-2xl">
      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <span className="font-mono text-[11px] text-slate-400">
            Length: {text.length} chars · {text.split('\n').length} lines
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => {
                navigator.clipboard?.writeText(hex);
                setCopied(true);
                setTimeout(() => setCopied(false), 1200);
              }}
              className="smt-btn px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
            >
              <Copy className="w-3.5 h-3.5" />
              {copied ? 'Copied Hex!' : 'Copy Hex'}
            </button>
            <button
              type="button"
              onClick={downloadTxt}
              className="smt-btn smt-btn-primary px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" />
              Save .TXT
            </button>
          </div>
        </div>

        <textarea
          rows={5}
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="smt-input w-full p-3 text-[12.5px] font-mono resize-y"
        />

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <div className="text-[11px] font-semibold text-slate-300 mb-1.5">Hexadecimal (ASCII)</div>
            <div className="smt-readout p-2.5 text-[11px] h-24 overflow-y-auto break-all text-emerald-400">
              {hex || '—'}
            </div>
          </div>
          <div>
            <div className="text-[11px] font-semibold text-slate-300 mb-1.5">Decimal Codes</div>
            <div className="smt-readout p-2.5 text-[11px] h-24 overflow-y-auto break-all text-[#a78bfa]">
              {dec || '—'}
            </div>
          </div>
        </div>

        <div className="smt-card-deep p-3">
          <div className="text-[11px] font-semibold text-slate-300 mb-2">
            Printable ASCII Quick Reference (Click to Insert)
          </div>
          <div className="grid grid-cols-8 sm:grid-cols-12 gap-1 max-h-32 overflow-y-auto font-mono text-[10.5px]">
            {Array.from({ length: 95 }, (_, i) => i + 32).map((code) => (
              <button
                key={code}
                type="button"
                onClick={() => setText((t) => t + String.fromCharCode(code))}
                className="bg-[#2c2d30] hover:bg-[#53d1cc]/20 border border-[#3c3e42] hover:border-emerald-500/60 rounded px-1 py-0.5 text-center transition"
                title={`Dec ${code} | Hex 0x${code.toString(16).toUpperCase()}`}
              >
                <div className="text-white font-bold">{code === 32 ? 'SP' : String.fromCharCode(code)}</div>
                <div className="text-[9px] text-slate-500">{code.toString(16).toUpperCase()}</div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </ModalFrame>
  );
}

export default function ToolModals({
  modal,
  onClose,
  programOpts,
  onChangeProgramOpts,
  activeModule,
  activeInputs,
  activeResult,
  globalOpts,
  onSelectModule,
}) {
  if (!modal) return null;

  if (modal === 'calculator') return <ScientificCalculatorModal onClose={onClose} />;
  if (modal === 'ascii') return <AsciiEditorModal onClose={onClose} />;

  if (modal === 'options') {
    return (
      <ModalFrame title="Program Options" icon={Settings} onClose={onClose} widthClass="max-w-md">
        <div className="flex flex-col gap-3">
          <div className="flex items-center justify-between smt-card-deep p-3">
            <div>
              <div className="font-semibold text-white">Decimal Separator</div>
              <div className="text-[11px] text-slate-400">Match US (.) or EU/RU (,) notation</div>
            </div>
            <div className="flex gap-1.5">
              {['.', ','].map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => onChangeProgramOpts({ decimalSeparator: s })}
                  className={`px-3 py-1 rounded-lg text-[12px] font-mono font-semibold border transition ${
                    programOpts.decimalSeparator === s
                      ? 'bg-emerald-600/25 border-emerald-500/70 text-emerald-300'
                      : 'bg-[#2c2d30] border-[#45474c] text-slate-300'
                  }`}
                >
                  {s === '.' ? 'Dot (.)' : 'Comma (,)'}
                </button>
              ))}
            </div>
          </div>

          <label className="flex items-center justify-between smt-card-deep p-3 cursor-pointer">
            <div>
              <div className="font-semibold text-white">5-Digit Engineering π Precision (3.14159)</div>
              <div className="text-[11px] text-slate-400">
                Use 3.14159 for deterministic LC resonance &amp; reactance parity
              </div>
            </div>
            <input
              type="checkbox"
              checked={programOpts.useSaturnPi}
              onChange={(e) => onChangeProgramOpts({ useSaturnPi: e.target.checked })}
              className="smt-checkbox w-4 h-4"
            />
          </label>

          <label className="flex items-center justify-between smt-card-deep p-3 cursor-pointer">
            <div>
              <div className="font-semibold text-white">Real-Time Auto-Solve</div>
              <div className="text-[11px] text-slate-400">
                Recalculate &amp; update 3D geometry immediately on every input edit
              </div>
            </div>
            <input
              type="checkbox"
              checked={programOpts.autoSolve}
              onChange={(e) => onChangeProgramOpts({ autoSolve: e.target.checked })}
              className="smt-checkbox w-4 h-4"
            />
          </label>

          <label className="flex items-center justify-between smt-card-deep p-3 cursor-pointer">
            <div>
              <div className="font-semibold text-white">Show 3D E/B Field Lines by Default</div>
              <div className="text-[11px] text-slate-400">
                Display animated electric &amp; magnetic flux overlays in WebGL viewport
              </div>
            </div>
            <input
              type="checkbox"
              checked={programOpts.showFieldLines}
              onChange={(e) => onChangeProgramOpts({ showFieldLines: e.target.checked })}
              className="smt-checkbox w-4 h-4"
            />
          </label>
        </div>
      </ModalFrame>
    );
  }

  if (modal === 'unsupported') {
    return (
      <ModalFrame title="Legacy / Deprecated Calculations" icon={Info} onClose={onClose}>
        <p className="text-slate-400 mb-3.5 leading-relaxed">
          Legacy PCB calculations superseded by updated IPC standards are listed below with direct
          links to their modern replacements:
        </p>
        <div className="flex flex-col gap-2.5">
          {UNSUPPORTED_FUNCTIONS.map((uf) => (
            <div
              key={uf.id}
              className="smt-card-deep p-3.5 flex flex-col gap-1.5"
            >
              <div className="font-semibold text-[#f0b355]">{uf.name}</div>
              <div className="text-[12px] text-slate-300 leading-relaxed">{uf.reason}</div>
              <button
                type="button"
                onClick={() => {
                  onSelectModule(uf.replacementId);
                  onClose();
                }}
                className="self-start mt-1.5 smt-btn smt-btn-primary px-3 py-1.5 text-[11.5px] flex items-center gap-1.5"
              >
                Open Modern Replacement
                <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      </ModalFrame>
    );
  }

  if (modal === 'help' || modal === 'about') {
    return (
      <ModalFrame title="Engineering Standards & Formula Reference" icon={HelpCircle} onClose={onClose} widthClass="max-w-2xl">
        <div className="space-y-2.5 text-[12.5px]">
          {[
            ['IPC-2251 (Bandwidth & Max Length)', 'BW = 0.35 / tr; Microstrip propagation speed & λ/k frequency-domain critical trace length.'],
            ['IPC-2141A & Hammerstad–Jensen (Impedance & Er_eff)', 'Accurate microstrip, embedded microstrip, stripline, asymmetric stripline, and grounded coplanar waveguide Z0 & Kirschning–Jansen frequency dispersion.'],
            ['IPC-2152 w/ Modifiers (Via & Conductor Current)', 'Current-carrying capacity, electroplated via barrel DC resistance, thermal array Rth, LC resonance, and copper skin-depth AC resistance.'],
            ['IPC-2221B & IPC-9592B (Min Spacing & Padstack)', 'Table 6-1 peak-voltage clearance with >3050m Paschen altitude derating and IPC-2222 density level padstacks & thermal relief spokes.'],
            ['Onderdonk Equation (Fusing Current)', 'Short-duration copper fusing current (< 5s) with trapezoidal etch factor cross-section.'],
            ['IPC-2316 (Embedded Resistors)', 'PTF additive screened, subtractive NiCr, and embedded annular ring resistors.'],
            ['Modified Wheeler (Planar Inductors)', 'Mohan et al. (1999) square, hexagonal, octagonal, circular spiral & meander PCB inductor inductance, Q(f), and SRF.'],
          ].map(([title, desc]) => (
            <div key={title} className="smt-card-deep p-3">
              <div className="font-semibold text-emerald-400">{title}</div>
              <div className="text-slate-300 mt-0.5 leading-relaxed">{desc}</div>
            </div>
          ))}
        </div>
      </ModalFrame>
    );
  }

  if (modal === 'print') {
    const scalarResults = Object.entries(activeResult || {}).filter(
      ([, v]) => typeof v === 'number' || typeof v === 'string'
    );
    return (
      <ModalFrame title={`Engineering Report — ${activeModule.tabLabel}`} icon={Printer} onClose={onClose} widthClass="max-w-2xl">
        <div className="space-y-3.5">
          <div className="flex flex-wrap items-center justify-between gap-2 smt-card-deep p-3">
            <div>
              <div className="font-bold text-white text-[15px]">{activeModule.tabLabel}</div>
              <div className="text-[11.5px] font-mono text-emerald-400 mt-0.5">
                {activeModule.standard} · {globalOpts.substrateId} (Dk={globalOpts.er}, Tg={globalOpts.tg}°C) · {globalOpts.units}
              </div>
            </div>
            <button
              type="button"
              onClick={() => window.print()}
              className="smt-btn smt-btn-primary px-3.5 py-2 text-[12px] flex items-center gap-1.5"
            >
              <Printer className="w-3.5 h-3.5" />
              Print / Save PDF
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="smt-card-deep p-3">
              <div className="smt-kicker text-[10px] mb-2">ACTIVE INPUTS</div>
              <div className="space-y-1 font-mono text-[11px]">
                {Object.entries(activeInputs || {}).map(([k, v]) => (
                  <div key={k} className="flex justify-between border-b border-[#34363a] pb-1">
                    <span className="text-slate-400">{k}</span>
                    <span className="text-slate-100">{Array.isArray(v) ? v.join(', ') : String(v)}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="smt-card-deep p-3">
              <div className="smt-kicker text-[10px] mb-2">SOLVED OUTPUTS</div>
              <div className="space-y-1 font-mono text-[11px] max-h-64 overflow-y-auto">
                {scalarResults.map(([k, v]) => (
                  <div key={k} className="flex justify-between border-b border-[#34363a] pb-1">
                    <span className="text-slate-400">{k}</span>
                    <span className="text-emerald-400">
                      {typeof v === 'number' ? Number(v.toPrecision(6)) : v}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </ModalFrame>
    );
  }

  return null;
}
