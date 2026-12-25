import React, { useState, useMemo, useCallback, useRef } from 'react';
import { GripVertical, ShieldCheck, AlertTriangle, Info } from 'lucide-react';
import {
  DEFAULT_GLOBAL_OPTIONS,
  DEFAULT_PROGRAM_OPTIONS,
  formatNum,
  getTotalCopperMils,
  milsToMm,
} from './engine/units.js';
import {
  MODULES,
  MODULE_MAP,
  createInitialModuleInputs,
} from './registry/modules.js';
import { buildModuleKpiSummary } from './engine/kpiSummary.js';
import TopMenuAndTabs from './components/TopMenuAndTabs.jsx';
import OptionsSidebar from './components/OptionsSidebar.jsx';
import Viewport3D from './components/Viewport3D.jsx';
import TabWorkspace from './components/TabWorkspace.jsx';
import ModuleSweepChart from './components/ModuleSweepChart.jsx';
import ToolModals from './components/ToolModals.jsx';

export default function App() {
  const [activeModuleId, setActiveModuleId] = useState('via-properties');
  const [globalOpts, setGlobalOpts] = useState(() => ({ ...DEFAULT_GLOBAL_OPTIONS }));
  const [programOpts, setProgramOpts] = useState(() => ({ ...DEFAULT_PROGRAM_OPTIONS }));
  const [moduleInputs, setModuleInputs] = useState(createInitialModuleInputs);
  const [solvePulse, setSolvePulse] = useState(0);
  const [activeModal, setActiveModal] = useState(null);
  const [toast, setToast] = useState(null);

  // Resizable Right Studio Column width percentage (default 48% -> balanced landscape 3D Studio)
  const [viewportPct, setViewportPct] = useState(48);
  const splitContainerRef = useRef(null);

  const showToast = useCallback((msg) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 2500);
  }, []);

  const activeModule = MODULE_MAP[activeModuleId] || MODULES[0];
  const activeInputs = moduleInputs[activeModule.id] || activeModule.defaultInputs;

  const updateGlobal = useCallback((patch) => {
    setGlobalOpts((prev) => ({ ...prev, ...patch }));
  }, []);

  const updateProgramOpts = useCallback((patch) => {
    setProgramOpts((prev) => ({ ...prev, ...patch }));
  }, []);

  const updateModuleInputs = useCallback((moduleId, patch) => {
    setModuleInputs((prev) => ({
      ...prev,
      [moduleId]: { ...prev[moduleId], ...patch },
    }));
  }, []);

  const updateActiveInputs = useCallback(
    (keyOrPatch, maybeVal) => {
      if (typeof keyOrPatch === 'string') {
        updateModuleInputs(activeModule.id, { [keyOrPatch]: maybeVal });
      } else if (keyOrPatch && typeof keyOrPatch === 'object') {
        updateModuleInputs(activeModule.id, keyOrPatch);
      }
    },
    [activeModule.id, updateModuleInputs]
  );

  // Real-time deterministic engineering calculation
  const result = useMemo(
    () => activeModule.calculator(activeInputs, globalOpts, programOpts),
    [activeModule, activeInputs, globalOpts, programOpts]
  );

  // Live telemetry & engineering verification checks across all 19 modules
  const kpiSummary = useMemo(
    () =>
      buildModuleKpiSummary(
        activeModule,
        activeInputs,
        result,
        globalOpts,
        programOpts.decimalSeparator || '.'
      ),
    [activeModule, activeInputs, result, globalOpts, programOpts.decimalSeparator]
  );

  // Smooth horizontal drag splitter between Center Calculator & Right 3D Studio + Inspector
  const handleStartResize = useCallback((e) => {
    e.preventDefault();
    const container = splitContainerRef.current;
    if (!container) return;

    const onMove = (ev) => {
      const rect = container.getBoundingClientRect();
      if (rect.width <= 0) return;
      const rightPx = rect.right - ev.clientX;
      const pct = (rightPx / rect.width) * 100;
      setViewportPct(Math.max(38, Math.min(62, pct)));
    };

    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
    };

    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  }, []);

  // Cross-tab workflow: Er Effective -> Send to Wavelength
  const handleSendToWavelength = useCallback(
    (erEffVal) => {
      updateModuleInputs('wavelength', { erEffective: Number(erEffVal.toFixed(4)) });
      setActiveModuleId('wavelength');
      setSolvePulse((p) => p + 1);
      showToast(`Sent Er_eff = ${erEffVal.toFixed(4)} to Wavelength`);
    },
    [updateModuleInputs, showToast]
  );

  const handleSolve = useCallback(() => {
    setSolvePulse((p) => p + 1);
    showToast(`Solved ${activeModule.tabLabel}`);
  }, [activeModule.tabLabel, showToast]);

  const handleExportJSON = useCallback(() => {
    const payload = {
      app: 'PCB Engineering Toolkit — 3D Interactive Workbench',
      exportedAt: new Date().toISOString(),
      activeModuleId,
      globalOpts,
      programOpts,
      moduleInputs,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `pcb-toolkit-config-${activeModuleId}.json`;
    a.click();
    URL.revokeObjectURL(url);
    showToast('Exported configuration JSON');
  }, [activeModuleId, globalOpts, programOpts, moduleInputs, showToast]);

  const handleImportJSON = useCallback(
    (file) => {
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const parsed = JSON.parse(String(reader.result));
          if (parsed.globalOpts) setGlobalOpts((prev) => ({ ...prev, ...parsed.globalOpts }));
          if (parsed.programOpts) setProgramOpts((prev) => ({ ...prev, ...parsed.programOpts }));
          const srcInputs = parsed.moduleInputs || parsed.tabStates;
          if (srcInputs) {
            setModuleInputs((prev) => {
              const merged = { ...prev };
              for (const k of Object.keys(srcInputs)) {
                if (merged[k]) merged[k] = { ...merged[k], ...srcInputs[k] };
              }
              return merged;
            });
          }
          if (parsed.activeModuleId && MODULE_MAP[parsed.activeModuleId]) {
            setActiveModuleId(parsed.activeModuleId);
          }
          setSolvePulse((p) => p + 1);
          showToast(`Imported ${file.name}`);
        } catch (err) {
          showToast(`Import error: ${err.message}`);
        }
      };
      reader.readAsText(file);
    },
    [showToast]
  );

  const handleResetDefaults = useCallback(() => {
    setGlobalOpts({ ...DEFAULT_GLOBAL_OPTIONS });
    setProgramOpts({ ...DEFAULT_PROGRAM_OPTIONS });
    setModuleInputs(createInitialModuleInputs());
    setSolvePulse((p) => p + 1);
    showToast('Restored default PCB parameters');
  }, [showToast]);

  const handlePrint = useCallback(() => {
    setActiveModal('print');
  }, []);

  const totalCu = getTotalCopperMils(globalOpts);
  const totalCuDisp = globalOpts.units === 'Metric' ? milsToMm(totalCu) : totalCu;
  const sUnit = globalOpts.units === 'Metric' ? 'mm' : 'mils';
  const sep = programOpts.decimalSeparator || '.';
  const actions = kpiSummary?.actions || [];

  const relTone = kpiSummary?.release?.tone;
  const relTextColor =
    relTone === 'red'
      ? 'text-red-400'
      : relTone === 'amber'
      ? 'text-amber-300'
      : 'text-emerald-400';

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden flex flex-col bg-[#242527] text-gray-100">
      {/* Classic Menu Bar + Compact 3-Row 19-Tab Bar (5 + 7 + 7) */}
      <TopMenuAndTabs
        activeModuleId={activeModule.id}
        onSelectModule={(id) => setActiveModuleId(id)}
        onExportJSON={handleExportJSON}
        onImportJSON={handleImportJSON}
        onResetDefaults={handleResetDefaults}
        onPrint={handlePrint}
        onOpenModal={(type) => setActiveModal(type)}
      />

      {/* Locked 3-Column Zero-Void Desktop CAD Workbench */}
      <main className="flex-1 min-h-0 flex flex-col lg:flex-row overflow-hidden">
        {/* COLUMN 1: Left Fixed CAD Rail (Global Options -> Live Telemetry -> Stack-up Spec) */}
        <OptionsSidebar
          globalOpts={globalOpts}
          programOpts={programOpts}
          activeModule={activeModule}
          kpiSummary={kpiSummary}
          onChangeGlobal={updateGlobal}
          onSolve={handleSolve}
          onPrint={handlePrint}
        />

        {/* COLUMNS 2 & 3: Resizable Split (Center Calculator + Live Sweep | Right 3D Studio + Inspector) */}
        <div
          ref={splitContainerRef}
          className="flex-1 min-w-0 min-h-0 flex flex-col lg:flex-row overflow-hidden"
        >
          {/* COLUMN 2: Center Calculator + Full-Height Stretched Sweep Chart (ZERO bottom void!) */}
          <div className="flex-1 min-w-0 lg:h-full overflow-y-auto p-3 flex flex-col gap-3 bg-[#242527]">
            <TabWorkspace
              activeModule={activeModule}
              inputs={activeInputs}
              result={result}
              globalOpts={globalOpts}
              programOpts={programOpts}
              onChangeInput={updateActiveInputs}
              onSendToWavelength={handleSendToWavelength}
            />

            {/* Live Parametric Sweep Chart for all modules without an internal chart (flex-1 -> zero gap!) */}
            <ModuleSweepChart
              activeModule={activeModule}
              inputs={activeInputs}
              globalOpts={globalOpts}
              programOpts={programOpts}
            />
          </div>

          {/* Interactive Drag Splitter (Desktop lg+) */}
          <div
            role="separator"
            aria-orientation="vertical"
            title="Drag to resize 3D Studio"
            onPointerDown={handleStartResize}
            className="no-print hidden lg:flex w-1.5 shrink-0 cursor-col-resize bg-[#18191b] hover:bg-emerald-500/40 active:bg-emerald-500/70 border-x border-[#323438] items-center justify-center transition group"
          >
            <GripVertical className="w-3 h-3 text-gray-600 group-hover:text-emerald-300" />
          </div>

          {/* COLUMN 3: Right Studio -> flex-1 Proportional 3D Viewport + shrink-0 Bottom Inspector (ZERO void!) */}
          <div
            className="w-full lg:w-[var(--vp-pct)] lg:h-full shrink-0 flex flex-col border-t lg:border-t-0 border-[#34363a] min-w-0 lg:min-w-[420px] bg-[#1a1b1e] overflow-hidden"
            style={{ '--vp-pct': `${viewportPct}%` }}
          >
            {/* TOP-RIGHT: flex-1 absorbs 100% of available height above the compact bottom dock! */}
            <div className="flex-1 min-h-[340px] w-full overflow-hidden">
              <Viewport3D
                activeModule={activeModule}
                inputs={activeInputs}
                result={result}
                globalOpts={globalOpts}
                solvePulse={solvePulse}
              />
            </div>

            {/* BOTTOM-RIGHT: shrink-0 natural height — sits flush against status bar with ZERO dead space! */}
            <div className="shrink-0 flex flex-col border-t border-[#34363a] bg-[#1c1d20]">
              {kpiSummary && (
                <div className="grid grid-cols-3 divide-x divide-[#32343a] bg-[#18191c] border-b border-[#34363a]">
                  <div className="px-3 py-2 flex flex-col min-w-0">
                    <span className="text-[9px] font-mono uppercase tracking-wider text-gray-400 truncate">
                      Release Check
                    </span>
                    <span className={`text-[13px] font-mono font-bold truncate ${relTextColor}`}>
                      {kpiSummary.release?.signal}
                    </span>
                    <span className="text-[10px] text-gray-500 truncate">
                      {activeModule.standard}
                    </span>
                  </div>

                  <div className="px-3 py-2 flex flex-col min-w-0">
                    <span className="text-[9px] font-mono uppercase tracking-wider text-gray-400 truncate">
                      {kpiSummary.primary?.label}
                    </span>
                    <span className="text-[13.5px] font-mono font-bold text-emerald-400 tabular-nums truncate">
                      {kpiSummary.primary?.value}
                    </span>
                    <span className="text-[10px] text-gray-500 truncate">
                      {kpiSummary.primary?.note}
                    </span>
                  </div>

                  <div className="px-3 py-2 flex flex-col min-w-0">
                    <span className="text-[9px] font-mono uppercase tracking-wider text-gray-400 truncate">
                      {kpiSummary.secondary?.label}
                    </span>
                    <span className="text-[13.5px] font-mono font-bold text-sky-400 tabular-nums truncate">
                      {kpiSummary.secondary?.value}
                    </span>
                    <span className="text-[10px] text-gray-500 truncate">
                      {kpiSummary.secondary?.note}
                    </span>
                  </div>
                </div>
              )}

              {/* Compact Design Verification Checks (natural height, max-h prevents crowding 3D) */}
              <div className="max-h-[175px] overflow-y-auto p-2.5 flex flex-col gap-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold uppercase tracking-wider text-gray-400">
                    Design Verification &amp; Engineering Checks
                  </span>
                  <span className="font-mono text-[10px] text-gray-500">
                    {globalOpts.substrateId} · Dk {formatNum(globalOpts.er, 2, sep)}
                  </span>
                </div>

                {actions.map((item, idx) => {
                  const isWarn = item.level === 'WARN';
                  const isPass = item.level === 'PASS';
                  const badgeCls = isPass
                    ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                    : isWarn
                    ? 'bg-amber-500/15 text-amber-300 border-amber-500/40'
                    : 'bg-sky-500/15 text-sky-300 border-sky-500/40';
                  const Icon = isPass ? ShieldCheck : isWarn ? AlertTriangle : Info;
                  return (
                    <div
                      key={`${item.title}-${idx}`}
                      className="bg-[#232428] border border-[#34363b] rounded px-2.5 py-1.5 flex items-start gap-2"
                    >
                      <span
                        className={`mt-0.5 font-mono text-[9px] font-bold px-1.5 py-0.5 rounded border inline-flex items-center gap-1 shrink-0 ${badgeCls}`}
                      >
                        <Icon className="w-3 h-3" />
                        {item.level}
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="text-[11px] font-semibold text-gray-100 leading-tight">
                          {item.title}
                        </div>
                        <div className="text-[10.5px] text-gray-400 leading-snug mt-0.5">
                          {item.detail}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* Slim Bottom CAD Status Bar */}
      <footer className="no-print shrink-0 px-3 h-7 bg-[#18191b] border-t border-[#34363a] flex items-center justify-between gap-2 text-[10.5px] font-mono text-gray-400">
        <div className="flex items-center gap-2.5 truncate">
          <span className="text-emerald-400 font-semibold">{activeModule.tabLabel}</span>
          <span className="text-gray-600">|</span>
          <span>Std: {activeModule.standard}</span>
          <span className="text-gray-600 hidden sm:inline">|</span>
          <span className="hidden sm:inline">
            {globalOpts.substrateId} (Er={formatNum(globalOpts.er, 2, sep)}, Tg={globalOpts.tg}°C)
          </span>
          <span className="text-gray-600 hidden md:inline">|</span>
          <span className="hidden md:inline">
            Cu: {formatNum(totalCuDisp, globalOpts.units === 'Metric' ? 3 : 2, sep)} {sUnit}
          </span>
          <span className="text-gray-600 hidden xl:inline">|</span>
          <span className="hidden xl:inline">
            ΔT={globalOpts.tempRiseC}°C / Ta={globalOpts.ambientTempC}°C
          </span>
        </div>
        <div className="text-gray-500 shrink-0 hidden sm:block">
          19 Modules · Drag divider to resize 3D Studio
        </div>
      </footer>

      {toast && (
        <div className="no-print fixed bottom-9 right-4 z-50 bg-[#1f2023] border border-emerald-500/60 text-emerald-300 px-3.5 py-2 rounded shadow-2xl text-[12px] font-medium">
          {toast}
        </div>
      )}

      <ToolModals
        modal={activeModal}
        onClose={() => setActiveModal(null)}
        programOpts={programOpts}
        onChangeProgramOpts={updateProgramOpts}
        activeModule={activeModule}
        activeInputs={activeInputs}
        activeResult={result}
        globalOpts={globalOpts}
        onSelectModule={(id) => setActiveModuleId(id)}
      />
    </div>
  );
}
