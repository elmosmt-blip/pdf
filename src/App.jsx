import React, { useState, useMemo, useCallback, useRef, useEffect } from 'react';
import {
  GripVertical,
  ShieldCheck,
  AlertTriangle,
  Info,
  Box,
  Film,
} from 'lucide-react';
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
import {
  captureDesignSnapshot,
  decodeProjectHash,
  encodeProjectHash,
} from './engine/projectState.js';
import { buildFabPresetPatch, FAB_PRESET_MAP } from './engine/fabPresets.js';
import {
  exportAltiumStackupXml,
  exportIpc2581Xml,
  exportKiCadDru,
  exportKiCadStackupJson,
  exportStackupBomCsv,
} from './engine/exporters/edaExporters.js';
import { buildSignOffReportHtml } from './engine/exporters/signOffReport.js';
import { parseExternalStackupFile } from './engine/importers/stackupImporter.js';
import TopMenuAndTabs from './components/TopMenuAndTabs.jsx';
import OptionsSidebar from './components/OptionsSidebar.jsx';
import Viewport3D from './components/Viewport3D.jsx';
import TabWorkspace from './components/TabWorkspace.jsx';
import ActiveCaseWorkbench from './components/ActiveCaseWorkbench.jsx';
import CaseVideoLabPane from './components/CaseVideoLabPane.jsx';
import FloatingCasePip from './components/FloatingCasePip.jsx';
import ModuleSweepChart from './components/ModuleSweepChart.jsx';
import ToolModals from './components/ToolModals.jsx';
import {
  CASE_LAB_MAP,
  UI_ONLY_INPUT_KEYS,
  buildEcoNoteText,
  findCaseLabItem,
  getCasesForModule,
} from './data/caseLab.js';

export default function App() {
  const [activeModuleId, setActiveModuleId] = useState('via-properties');
  const [globalOpts, setGlobalOpts] = useState(() => ({ ...DEFAULT_GLOBAL_OPTIONS }));
  const [programOpts, setProgramOpts] = useState(() => ({ ...DEFAULT_PROGRAM_OPTIONS }));
  const [moduleInputs, setModuleInputs] = useState(createInitialModuleInputs);
  const [solvePulse, setSolvePulse] = useState(0);
  const [activeModal, setActiveModal] = useState(null);
  const [designA, setDesignA] = useState(null);
  const [activeFabId, setActiveFabId] = useState(null);
  const [activeCaseState, setActiveCaseState] = useState(null); // { id, stepIndex, isCustomBoard }
  const [rightPaneMode, setRightPaneMode] = useState('3d'); // '3d' | 'video' (never squeezes 3D!)
  const [pipVideoState, setPipVideoState] = useState(null); // { caseId, startSec }
  const [videoSeekRequest, setVideoSeekRequest] = useState(null); // { tSec, autoPlay, seq }
  const [snapshotDataUrl, setSnapshotDataUrl] = useState(null);
  const [toast, setToast] = useState(null);
  const snapshotGetterRef = useRef(null);

  // Restore shareable #cfg= URL hash or ?case=XX&step=N&video=1 (or legacy ?reel=XX&mode=fail|fixed|ab) deep link on first load
  useEffect(() => {
    const validIds = new Set(MODULES.map((m) => m.id));
    const decoded = decodeProjectHash(window.location.hash, validIds);
    if (decoded) {
      if (decoded.globalOpts) {
        setGlobalOpts((prev) => ({ ...prev, ...decoded.globalOpts }));
      }
      if (decoded.activeInputs) {
        setModuleInputs((prev) => ({
          ...prev,
          [decoded.activeModuleId]: {
            ...(prev[decoded.activeModuleId] || {}),
            ...decoded.activeInputs,
          },
        }));
      }
      setActiveModuleId(decoded.activeModuleId);
      setSolvePulse((p) => p + 1);
      setToast(`Loaded shared configuration (${MODULE_MAP[decoded.activeModuleId]?.tabLabel || decoded.activeModuleId})`);
      return;
    }

    const searchParams = new URLSearchParams(window.location.search || '');
    const hashQuery = (window.location.hash || '').replace(/^#/, '');
    const hashParams =
      hashQuery.includes('case=') || hashQuery.includes('reel=') || hashQuery.includes('preset=')
        ? new URLSearchParams(hashQuery)
        : null;
    const caseParam =
      searchParams.get('case') ||
      searchParams.get('reel') ||
      searchParams.get('preset') ||
      hashParams?.get('case') ||
      hashParams?.get('reel') ||
      hashParams?.get('preset');
    const modeParam = (
      searchParams.get('mode') ||
      hashParams?.get('mode') ||
      ''
    ).toLowerCase();
    const stepParam = searchParams.get('step') ?? hashParams?.get('step');
    const videoParam = searchParams.get('video') ?? hashParams?.get('video');

    if (caseParam) {
      const caseItem = findCaseLabItem(caseParam);
      if (caseItem && MODULE_MAP[caseItem.moduleId]) {
        const mod = MODULE_MAP[caseItem.moduleId];
        const initGlobal = { ...DEFAULT_GLOBAL_OPTIONS };
        const initProgram = { ...DEFAULT_PROGRAM_OPTIONS };
        const sep = initProgram.decimalSeparator || '.';
        const revAInputs = { ...mod.defaultInputs, ...(caseItem.steps[0]?.inputs || caseItem.before) };
        const revBInputs = { ...mod.defaultInputs, ...(caseItem.steps[caseItem.steps.length - 1]?.inputs || caseItem.after) };

        if (modeParam === 'ab') {
          const bRes = mod.calculator(revAInputs, initGlobal, initProgram);
          const bKpi = buildModuleKpiSummary(mod, revAInputs, bRes, initGlobal, sep);
          setDesignA(
            captureDesignSnapshot({
              label: `${caseItem.caseCode} Rev A`,
              moduleMeta: mod,
              inputs: revAInputs,
              globalOpts: initGlobal,
              result: bRes,
              kpiSummary: bKpi,
            })
          );
          setModuleInputs((prev) => ({ ...prev, [caseItem.moduleId]: revBInputs }));
          setActiveModuleId(caseItem.moduleId);
          setActiveCaseState({ id: caseItem.id, stepIndex: caseItem.steps.length - 1, isCustomBoard: false });
          setActiveModal('ab-compare');
          setSolvePulse((p) => p + 1);
          setToast(`Loaded ${caseItem.caseCode} — Rev A vs Rev B Diff`);
        } else {
          let targetStepIdx = 0;
          if (stepParam !== null && stepParam !== undefined && stepParam !== '') {
            targetStepIdx = Math.max(0, Math.min(caseItem.steps.length - 1, Number(stepParam) || 0));
          } else if (modeParam === 'fixed' || modeParam === 'after' || modeParam === 'pass') {
            targetStepIdx = caseItem.steps.length - 1;
          }
          const stepObj = caseItem.steps[targetStepIdx] || caseItem.steps[0];
          const targetInputs = { ...mod.defaultInputs, ...(stepObj?.inputs || caseItem.before) };
          setModuleInputs((prev) => ({ ...prev, [caseItem.moduleId]: targetInputs }));
          setActiveModuleId(caseItem.moduleId);
          setActiveCaseState({ id: caseItem.id, stepIndex: targetStepIdx, isCustomBoard: false });
          if ((videoParam === '1' || videoParam === 'true') && caseItem.hasApprovedVideo) {
            setRightPaneMode('video');
            setVideoSeekRequest({ tSec: stepObj?.tSec || 0, autoPlay: false, seq: Date.now() });
          }
          setSolvePulse((p) => p + 1);
          setToast(`Loaded ${caseItem.caseCode} (${stepObj?.tag || 'Rev A'})`);
        }
      }
    }
  }, []);

  // Global Ctrl+K / Cmd+K (Command Palette) & Alt+R (Engineering Case Lab) shortcuts
  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setActiveModal((cur) => (cur === 'command-palette' ? null : 'command-palette'));
      } else if (e.altKey && e.key.toLowerCase() === 'r') {
        e.preventDefault();
        setActiveModal((cur) => (cur === 'case-lab' ? null : 'case-lab'));
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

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
    setGlobalOpts((prev) => {
      const next = { ...prev, ...patch };
      // Synchronize substrate tanD / Er into active extension modules when user picks a new global substrate
      if (patch.substrateId && patch.df !== undefined) {
        setModuleInputs((prevInputs) => ({
          ...prevInputs,
          'ext-loss-roughness': {
            ...prevInputs['ext-loss-roughness'],
            tanD: Number(patch.df),
          },
        }));
      }
      return next;
    });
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
      let changedKeys = [];
      if (typeof keyOrPatch === 'string') {
        changedKeys = [keyOrPatch];
        updateModuleInputs(activeModule.id, { [keyOrPatch]: maybeVal });
      } else if (keyOrPatch && typeof keyOrPatch === 'object') {
        changedKeys = Object.keys(keyOrPatch);
        updateModuleInputs(activeModule.id, keyOrPatch);
      }
      const hasEngineeringEdit = changedKeys.some((k) => !UI_ONLY_INPUT_KEYS.has(k));
      if (hasEngineeringEdit) {
        setActiveCaseState((cur) =>
          cur && CASE_LAB_MAP[cur.id]?.moduleId === activeModule.id
            ? { ...cur, isCustomBoard: true }
            : cur
        );
      }
    },
    [activeModule.id, updateModuleInputs]
  );

  // Real-time deterministic engineering calculation
  const result = useMemo(
    () => activeModule.calculator(activeInputs, globalOpts, programOpts),
    [activeModule, activeInputs, globalOpts, programOpts]
  );

  // Keep live EXT-1 Stackup & EXT-5 IEC Creepage solved results ready for EDA / DRC / Sign-Off exports
  const stackupResultForExport = useMemo(() => {
    const mod = MODULE_MAP['ext-stackup-planner'];
    if (!mod) return null;
    return mod.calculator(moduleInputs['ext-stackup-planner'] || mod.defaultInputs, globalOpts, programOpts);
  }, [moduleInputs, globalOpts, programOpts]);

  const iecResultForExport = useMemo(() => {
    const mod = MODULE_MAP['ext-iec-creepage'];
    if (!mod) return null;
    return mod.calculator(moduleInputs['ext-iec-creepage'] || mod.defaultInputs, globalOpts, programOpts);
  }, [moduleInputs, globalOpts, programOpts]);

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
    if (activeModule.id === 'ext-stackup-planner' && result?.achievable) {
      updateModuleInputs('ext-stackup-planner', {
        widthMils: Number(result.solvedWidthMils.toFixed(2)),
        spacingMils: Number(result.solvedSpacingMils.toFixed(2)),
        prepregHeightMils: Number(result.solvedHeightMils.toFixed(2)),
      });
    }
    setSolvePulse((p) => p + 1);
    showToast(`Solved ${activeModule.tabLabel}`);
  }, [activeModule.id, activeModule.tabLabel, result, updateModuleInputs, showToast]);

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
    setActiveFabId(null);
    setSolvePulse((p) => p + 1);
    showToast('Restored default PCB parameters');
  }, [showToast]);

  const handleImportStackupFile = useCallback(
    (file) => {
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const parsed = parseExternalStackupFile(String(reader.result || ''), file.name);
          setModuleInputs((prev) => ({
            ...prev,
            'ext-stackup-planner': {
              ...(prev['ext-stackup-planner'] || {}),
              layers: parsed.layers,
            },
          }));
          setActiveModuleId('ext-stackup-planner');
          setSolvePulse((p) => p + 1);
          showToast(
            `Imported ${parsed.copperCount}L stackup (${parsed.totalThicknessMm} mm) from ${file.name}`
          );
        } catch (err) {
          showToast(`Stackup import error: ${err.message}`);
        }
      };
      reader.readAsText(file);
    },
    [showToast]
  );

  const captureViewportSnapshot = useCallback(() => {
    const snap = snapshotGetterRef.current?.() ?? null;
    setSnapshotDataUrl(snap);
    return snap;
  }, []);

  const handlePrint = useCallback(() => {
    captureViewportSnapshot();
    setActiveModal('print');
  }, [captureViewportSnapshot]);

  const handleRegisterSnapshot = useCallback((getter) => {
    snapshotGetterRef.current = getter;
  }, []);

  const handleApplyFabPreset = useCallback(
    (presetId) => {
      const built = buildFabPresetPatch(presetId);
      if (!built) return;
      setActiveFabId(presetId);
      setGlobalOpts((prev) => ({ ...prev, ...built.globalPatch }));
      setModuleInputs((prev) => {
        const next = { ...prev };
        for (const [modId, patch] of Object.entries(built.modulePatches)) {
          if (next[modId]) next[modId] = { ...next[modId], ...patch };
        }
        return next;
      });
      setSolvePulse((p) => p + 1);
      showToast(`Applied ${built.preset.vendor} ${built.preset.code} stackup & DFM rules`);
    },
    [showToast]
  );

  const handleExportEda = useCallback(
    (format) => {
      const fabPreset = activeFabId ? FAB_PRESET_MAP[activeFabId] : null;
      const layers = moduleInputs['ext-stackup-planner']?.layers || [];
      const baseCode = (fabPreset?.code || `${layers.filter((l) => l.type === 'Signal' || l.type === 'Plane').length}L-custom`)
        .toLowerCase()
        .replace(/[^a-z0-9_-]+/g, '-');
      const params = {
        layers,
        globalOpts,
        fabPreset,
        stackupResult: stackupResultForExport,
      };
      let content = '';
      let mime = 'text/plain;charset=utf-8';
      let filename = `stackup-${baseCode}.txt`;

      if (format === 'ipc2581') {
        content = exportIpc2581Xml(params);
        mime = 'application/xml;charset=utf-8';
        filename = `stackup-${baseCode}.ipc2581.xml`;
      } else if (format === 'altium') {
        content = exportAltiumStackupXml(params);
        mime = 'application/xml;charset=utf-8';
        filename = `stackup-${baseCode}.stackupx`;
      } else if (format === 'kicad-stackup') {
        content = exportKiCadStackupJson(params);
        mime = 'application/json;charset=utf-8';
        filename = `stackup-${baseCode}.kicad-stackup.json`;
      } else if (format === 'kicad-dru') {
        content = exportKiCadDru({
          fabPreset,
          stackupResult: stackupResultForExport,
          iecResult: iecResultForExport,
        });
        mime = 'text/plain;charset=utf-8';
        filename = `rules-${baseCode}.kicad_dru`;
      } else {
        content = exportStackupBomCsv(params);
        mime = 'text/csv;charset=utf-8';
        filename = `stackup-bom-${baseCode}.csv`;
      }

      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
      showToast(`Exported ${filename}`);
    },
    [activeFabId, moduleInputs, globalOpts, stackupResultForExport, iecResultForExport, showToast]
  );

  const handleDownloadSignOffHtml = useCallback(() => {
    const snap = snapshotDataUrl || captureViewportSnapshot();
    const fabPreset = activeFabId ? FAB_PRESET_MAP[activeFabId] : null;
    const html = buildSignOffReportHtml({
      activeModule,
      activeInputs,
      activeResult: result,
      globalOpts,
      kpiSummary,
      fabPreset,
      stackupLayers: moduleInputs['ext-stackup-planner']?.layers || [],
      stackupResult: stackupResultForExport,
      snapshotDataUrl: snap,
    });
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `pcb-signoff-${activeModule.id}.html`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(`Downloaded standalone Sign-Off Sheet (${activeModule.tabLabel})`);
  }, [
    snapshotDataUrl,
    captureViewportSnapshot,
    activeFabId,
    activeModule,
    activeInputs,
    result,
    globalOpts,
    kpiSummary,
    moduleInputs,
    stackupResultForExport,
    showToast,
  ]);

  const handleCopyShareLink = useCallback(() => {
    const hash = encodeProjectHash({
      activeModuleId: activeModule.id,
      activeInputs,
      globalOpts,
    });
    const url = `${window.location.origin}${window.location.pathname}${hash}`;
    try {
      window.history.replaceState(null, '', hash);
    } catch {
      // ignore restricted history environments
    }
    if (navigator.clipboard?.writeText) {
      navigator.clipboard
        .writeText(url)
        .then(() => showToast('Copied shareable #cfg= URL to clipboard'))
        .catch(() => showToast('Updated browser URL with #cfg= link'));
    } else {
      showToast('Updated browser URL with #cfg= link');
    }
  }, [activeModule.id, activeInputs, globalOpts, showToast]);

  const handlePinDesignA = useCallback(() => {
    const snap = captureDesignSnapshot({
      label: 'Design A',
      moduleMeta: activeModule,
      inputs: activeInputs,
      globalOpts,
      result,
      kpiSummary,
    });
    setDesignA(snap);
    showToast(`Pinned Design A (${activeModule.tabLabel})`);
  }, [activeModule, activeInputs, globalOpts, result, kpiSummary, showToast]);

  const handleRestoreDesignA = useCallback(() => {
    if (!designA) return;
    if (designA.globalOpts) setGlobalOpts((prev) => ({ ...prev, ...designA.globalOpts }));
    if (designA.moduleId && designA.inputs) {
      setModuleInputs((prev) => ({
        ...prev,
        [designA.moduleId]: { ...prev[designA.moduleId], ...designA.inputs },
      }));
      setActiveModuleId(designA.moduleId);
    }
    setSolvePulse((p) => p + 1);
    showToast(`Restored Baseline Design A (${designA.moduleLabel})`);
  }, [designA, showToast]);

  const handleToggleUnits = useCallback(() => {
    setGlobalOpts((prev) => {
      const nextUnits = prev.units === 'Metric' ? 'Imperial' : 'Metric';
      showToast(`Switched global units to ${nextUnits}`);
      return { ...prev, units: nextUnits };
    });
  }, [showToast]);

  const handleSelectCaseStep = useCallback(
    (caseItem, stepIndex = 0, opts = {}) => {
      if (!caseItem || !MODULE_MAP[caseItem.moduleId]) return;
      const mod = MODULE_MAP[caseItem.moduleId];
      const clampedIdx = Math.max(0, Math.min(caseItem.steps.length - 1, Number(stepIndex) || 0));
      const stepObj = caseItem.steps[clampedIdx] || caseItem.steps[0];
      const targetInputs = { ...mod.defaultInputs, ...(stepObj?.inputs || caseItem.before) };

      setModuleInputs((prev) => ({
        ...prev,
        [caseItem.moduleId]: targetInputs,
      }));
      setActiveModuleId(caseItem.moduleId);
      setActiveCaseState({
        id: caseItem.id,
        stepIndex: clampedIdx,
        isCustomBoard: false,
      });
      setActiveModal(null);
      setSolvePulse((p) => p + 1);

      const allowVideo = Boolean(caseItem.hasApprovedVideo);
      if (opts.openVideo && allowVideo) {
        setRightPaneMode('video');
        setPipVideoState(null);
      } else if (!allowVideo) {
        setRightPaneMode('3d');
      }
      if (allowVideo && (opts.seekVideo || opts.openVideo)) {
        setVideoSeekRequest({
          tSec: stepObj?.tSec || 0,
          autoPlay: Boolean(opts.autoPlay),
          seq: Date.now() + Math.random(),
        });
      }
      try {
        const caseTag = String(caseItem.reelNumber).padStart(2, '0');
        const vidQ = allowVideo && (opts.openVideo || rightPaneMode === 'video') ? '&video=1' : '';
        window.history.replaceState(
          null,
          '',
          `${window.location.pathname}?case=${caseTag}&step=${clampedIdx}${vidQ}`
        );
      } catch {
        // ignore restricted history environments
      }
      showToast(`${caseItem.caseCode} · Loaded ${stepObj?.tag || 'Step'} (${stepObj?.label || ''})`);
    },
    [rightPaneMode, showToast]
  );

  const handleOpenCaseWithVideo = useCallback(
    (caseItem) => {
      handleSelectCaseStep(caseItem, 0, {
        openVideo: true,
        seekVideo: true,
        autoPlay: false,
      });
    },
    [handleSelectCaseStep]
  );

  const handleStartCheckMyBoard = useCallback(
    (caseItem) => {
      if (!caseItem || !MODULE_MAP[caseItem.moduleId]) return;
      const mod = MODULE_MAP[caseItem.moduleId];
      const sep = programOpts.decimalSeparator || '.';
      const revAInputs = { ...mod.defaultInputs, ...(caseItem.steps[0]?.inputs || caseItem.before) };
      const bRes = mod.calculator(revAInputs, globalOpts, programOpts);
      const bKpi = buildModuleKpiSummary(mod, revAInputs, bRes, globalOpts, sep);
      setDesignA(
        captureDesignSnapshot({
          label: `${caseItem.caseCode} Rev A`,
          moduleMeta: mod,
          inputs: revAInputs,
          globalOpts,
          result: bRes,
          kpiSummary: bKpi,
        })
      );
      if (activeCaseState?.id !== caseItem.id) {
        setModuleInputs((prev) => ({
          ...prev,
          [caseItem.moduleId]: revAInputs,
        }));
        setActiveModuleId(caseItem.moduleId);
      }
      setActiveCaseState({
        id: caseItem.id,
        stepIndex: activeCaseState?.id === caseItem.id ? activeCaseState.stepIndex : 0,
        isCustomBoard: true,
      });
      setSolvePulse((p) => p + 1);
      showToast(`Pinned ${caseItem.caseCode} Rev A as Design A — enter your PCB specs below`);
    },
    [activeCaseState, globalOpts, programOpts, showToast]
  );

  const handleOpenCaseAbDiff = useCallback(
    (caseItem) => {
      if (!caseItem || !MODULE_MAP[caseItem.moduleId]) return;
      const mod = MODULE_MAP[caseItem.moduleId];
      const sep = programOpts.decimalSeparator || '.';
      const revAInputs = { ...mod.defaultInputs, ...(caseItem.steps[0]?.inputs || caseItem.before) };
      const revBInputs = {
        ...mod.defaultInputs,
        ...(caseItem.steps[caseItem.steps.length - 1]?.inputs || caseItem.after),
      };
      const bRes = mod.calculator(revAInputs, globalOpts, programOpts);
      const bKpi = buildModuleKpiSummary(mod, revAInputs, bRes, globalOpts, sep);

      setDesignA(
        captureDesignSnapshot({
          label: `${caseItem.caseCode} Rev A`,
          moduleMeta: mod,
          inputs: revAInputs,
          globalOpts,
          result: bRes,
          kpiSummary: bKpi,
        })
      );
      // If user is already testing their own custom board on this module, keep their board as Live Design B!
      const keepCustomBoard =
        activeCaseState?.id === caseItem.id && activeCaseState.isCustomBoard && activeModule.id === caseItem.moduleId;
      if (!keepCustomBoard) {
        setModuleInputs((prev) => ({
          ...prev,
          [caseItem.moduleId]: revBInputs,
        }));
        setActiveModuleId(caseItem.moduleId);
        setActiveCaseState({
          id: caseItem.id,
          stepIndex: caseItem.steps.length - 1,
          isCustomBoard: false,
        });
      }
      setActiveModal('ab-compare');
      setSolvePulse((p) => p + 1);
      showToast(
        keepCustomBoard
          ? `Comparing ${caseItem.caseCode} Rev A vs Your Custom Board`
          : `Comparing ${caseItem.caseCode} Rev A (Defect) vs Rev B (Verified ECO)`
      );
    },
    [activeCaseState, activeModule.id, globalOpts, programOpts, showToast]
  );

  const handleToggleVideoLab = useCallback(
    (caseItem) => {
      if (!caseItem || !caseItem.hasApprovedVideo) return;
      const isSameCase = activeCaseState?.id === caseItem.id;
      if (isSameCase && rightPaneMode === 'video') {
        setRightPaneMode('3d');
        return;
      }
      setPipVideoState(null);
      if (!isSameCase) {
        handleSelectCaseStep(caseItem, 0, { openVideo: true, seekVideo: true, autoPlay: false });
      } else {
        const curStep = caseItem.steps[activeCaseState?.stepIndex || 0];
        setRightPaneMode('video');
        setVideoSeekRequest({
          tSec: curStep?.tSec || 0,
          autoPlay: false,
          seq: Date.now(),
        });
      }
    },
    [activeCaseState, rightPaneMode, handleSelectCaseStep]
  );

  const handleCopyEcoNote = useCallback(
    (caseItem, stepIndex = 0) => {
      if (!caseItem) return;
      const mod = MODULE_MAP[caseItem.moduleId] || activeModule;
      const note = buildEcoNoteText({
        caseItem,
        moduleMeta: mod,
        stepIndex,
        activeInputs,
        kpiSummary,
        originUrl: `${window.location.origin}${window.location.pathname}`,
      });
      if (navigator.clipboard?.writeText) {
        navigator.clipboard
          .writeText(note)
          .then(() => showToast(`Copied ${caseItem.caseCode} ECO / DFM Review Note to clipboard`))
          .catch(() => showToast(`Generated ${caseItem.caseCode} ECO Note`));
      } else {
        showToast(`Generated ${caseItem.caseCode} ECO Note`);
      }
    },
    [activeModule, activeInputs, kpiSummary, showToast]
  );

  const handleCopyCaseLink = useCallback(
    (caseItem) => {
      if (!caseItem) return;
      const caseTag = String(caseItem.reelNumber).padStart(2, '0');
      const vidSuffix = caseItem.hasApprovedVideo ? '&video=1' : '';
      const url = `${window.location.origin}${window.location.pathname}?case=${caseTag}${vidSuffix}`;
      if (navigator.clipboard?.writeText) {
        navigator.clipboard
          .writeText(url)
          .then(() => showToast(`Copied shareable link ?case=${caseTag}${vidSuffix}`))
          .catch(() => showToast(`Case link: ?case=${caseTag}${vidSuffix}`));
      } else {
        showToast(`Case link: ?case=${caseTag}${vidSuffix}`);
      }
    },
    [showToast]
  );

  // Active case shown in the right-hand Video Lab pane (scoped to current module, strictly gated to Real-Lab v2)
  const moduleCases = useMemo(() => getCasesForModule(activeModule.id), [activeModule.id]);
  const videoPaneCase = useMemo(() => {
    if (
      activeCaseState?.id &&
      CASE_LAB_MAP[activeCaseState.id] &&
      CASE_LAB_MAP[activeCaseState.id].moduleId === activeModule.id
    ) {
      return CASE_LAB_MAP[activeCaseState.id];
    }
    return moduleCases.find((c) => c.hasApprovedVideo) || moduleCases[0] || null;
  }, [activeCaseState, activeModule.id, moduleCases]);
  const hasApprovedVideoForPane = Boolean(videoPaneCase?.hasApprovedVideo);
  const effectiveRightPaneMode =
    rightPaneMode === 'video' && hasApprovedVideoForPane ? 'video' : '3d';

  const totalCu = getTotalCopperMils(globalOpts);
  const totalCuDisp = globalOpts.units === 'Metric' ? milsToMm(totalCu) : totalCu;
  const sUnit = globalOpts.units === 'Metric' ? 'mm' : 'mils';
  const sep = programOpts.decimalSeparator || '.';
  const actions = kpiSummary?.actions || [];

  const relTone = kpiSummary?.release?.tone;
  const relTextColor =
    relTone === 'red'
      ? 'text-[#f44336]'
      : relTone === 'amber'
      ? 'text-[#f6c343]'
      : 'text-[#4caf50]';

  return (
    <div className="site-shell min-h-screen lg:h-screen lg:overflow-hidden flex flex-col text-[#eceae4]">
      {/* SMTInsider Circuit-Theme Brand Header + Compact 4-Row 25-Tab Bar (5 + 7 + 7 + 6) */}
      <TopMenuAndTabs
        activeModuleId={activeModule.id}
        onSelectModule={(id) => setActiveModuleId(id)}
        onExportJSON={handleExportJSON}
        onImportJSON={handleImportJSON}
        onImportStackupFile={handleImportStackupFile}
        onCopyShareLink={handleCopyShareLink}
        onPinDesignA={handlePinDesignA}
        hasDesignA={Boolean(designA)}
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
          {/* COLUMN 2: Center Calculator + Full-Height Stretched Sweep Chart over 72px .site-shell grid */}
          <div className="flex-1 min-w-0 lg:h-full overflow-y-auto p-3.5 flex flex-col gap-3 bg-transparent">
            <ActiveCaseWorkbench
              moduleId={activeModule.id}
              activeCaseState={activeCaseState}
              activeInputs={activeInputs}
              rightPaneMode={effectiveRightPaneMode}
              onSelectCaseStep={handleSelectCaseStep}
              onStartCheckMyBoard={handleStartCheckMyBoard}
              onOpenAbCompare={handleOpenCaseAbDiff}
              onCopyEcoNote={handleCopyEcoNote}
              onToggleVideoLab={handleToggleVideoLab}
              onOpenCaseCatalog={() => setActiveModal('case-lab')}
            />

            <TabWorkspace
              activeModule={activeModule}
              inputs={activeInputs}
              result={result}
              globalOpts={globalOpts}
              programOpts={programOpts}
              onChangeInput={updateActiveInputs}
              onSendToWavelength={handleSendToWavelength}
              activeFabId={activeFabId}
              onApplyFabPreset={handleApplyFabPreset}
              onExportEda={handleExportEda}
              onOpenSignOff={handlePrint}
            />

            {/* Live Parametric Sweep Chart for all modules without an internal chart */}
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
            className="no-print hidden lg:flex w-1.5 shrink-0 cursor-col-resize bg-[#090d14] hover:bg-[#53d1cc]/35 active:bg-[#53d1cc]/65 border-x border-[rgba(146,165,185,0.16)] items-center justify-center transition group"
          >
            <GripVertical className="w-3 h-3 text-[#475569] group-hover:text-[#6edcd8]" />
          </div>

          {/* COLUMN 3: Right Studio -> Full-Width Mode Switcher (3D Studio | Video Lab) + Bottom Inspector */}
          <div
            className="w-full lg:w-[var(--vp-pct)] lg:h-full shrink-0 flex flex-col border-t lg:border-t-0 border-[rgba(146,165,185,0.18)] min-w-0 lg:min-w-[420px] bg-[#0b1119] overflow-hidden"
            style={{ '--vp-pct': `${viewportPct}%` }}
          >
            {/* Clean 2-Mode Studio Bar (3D Studio | Video Lab — strictly gated to approved Real-Lab v2 cases) */}
            {hasApprovedVideoForPane && (
              <div className="no-print shrink-0 px-2.5 py-1.5 bg-[#0d131d] border-b border-[rgba(146,165,185,0.18)] flex items-center justify-between gap-2">
                <div className="inline-flex items-center rounded-lg bg-[#080d14] border border-[rgba(146,165,185,0.2)] p-0.5 gap-0.5">
                  <button
                    type="button"
                    onClick={() => setRightPaneMode('3d')}
                    className={`px-2.5 py-0.5 rounded-md text-[10.5px] font-semibold inline-flex items-center gap-1.5 transition cursor-pointer ${
                      effectiveRightPaneMode === '3d'
                        ? 'bg-[#53d1cc]/20 text-[#6edcd8] border border-[#53d1cc]/45'
                        : 'text-slate-400 hover:text-white border border-transparent'
                    }`}
                  >
                    <Box className="w-3 h-3" />
                    3D Studio
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      setPipVideoState(null);
                      setRightPaneMode('video');
                    }}
                    className={`px-2.5 py-0.5 rounded-md text-[10.5px] font-semibold inline-flex items-center gap-1.5 transition cursor-pointer ${
                      effectiveRightPaneMode === 'video'
                        ? 'bg-[#ddbb83]/20 text-[#f4d9a6] border border-[#ddbb83]/50'
                        : 'text-slate-400 hover:text-white border border-transparent'
                    }`}
                  >
                    <Film className="w-3 h-3" />
                    Video Lab
                  </button>
                </div>

                {videoPaneCase && (
                  <span className="font-mono text-[10px] text-slate-400 truncate">
                    {videoPaneCase.caseCode} · Real-Lab v2 · {videoPaneCase.standard}
                  </span>
                )}
              </div>
            )}

            {/* TOP-RIGHT: flex-1 gives 100% full width to either 3D Studio OR Video Lab */}
            <div className="flex-1 min-h-[340px] w-full overflow-hidden">
              {effectiveRightPaneMode === '3d' ? (
                <Viewport3D
                  activeModule={activeModule}
                  inputs={activeInputs}
                  result={result}
                  globalOpts={globalOpts}
                  solvePulse={solvePulse}
                  defaultShowFields={programOpts.showFieldLines}
                  onRegisterSnapshot={handleRegisterSnapshot}
                />
              ) : (
                <CaseVideoLabPane
                  caseItem={videoPaneCase}
                  activeStepIndex={
                    activeCaseState?.id === videoPaneCase?.id
                      ? activeCaseState.stepIndex
                      : 0
                  }
                  seekRequest={videoSeekRequest}
                  onSelectStep={(idx, opts) =>
                    videoPaneCase && handleSelectCaseStep(videoPaneCase, idx, opts)
                  }
                  onStartCheckMyBoard={() =>
                    videoPaneCase && handleStartCheckMyBoard(videoPaneCase)
                  }
                  onOpenAbCompare={() =>
                    videoPaneCase && handleOpenCaseAbDiff(videoPaneCase)
                  }
                  onCopyEcoNote={() =>
                    videoPaneCase &&
                    handleCopyEcoNote(
                      videoPaneCase,
                      activeCaseState?.id === videoPaneCase.id ? activeCaseState.stepIndex : 0
                    )
                  }
                  onPopOutPip={(curSec) => {
                    if (videoPaneCase) {
                      setPipVideoState({ caseId: videoPaneCase.id, startSec: curSec || 0 });
                      setRightPaneMode('3d');
                    }
                  }}
                  onBackTo3d={() => setRightPaneMode('3d')}
                  onOpenCaseCatalog={() => setActiveModal('case-lab')}
                />
              )}
            </div>

            {/* BOTTOM-RIGHT: shrink-0 SMTInsider Release Signal & Engineering Verification Dock */}
            <div className="shrink-0 flex flex-col border-t border-[rgba(146,165,185,0.18)] bg-[#0d131c]">
              {kpiSummary && (
                <div className="grid grid-cols-3 divide-x divide-[rgba(146,165,185,0.14)] bg-[#10161e] border-b border-[rgba(146,165,185,0.16)]">
                  <div className="px-3 py-2 flex flex-col min-w-0">
                    <span className="text-[9px] font-mono uppercase tracking-wider text-[#94a3b8] truncate">
                      Release Signal
                    </span>
                    <span className={`text-[13px] font-mono font-bold truncate ${relTextColor}`}>
                      {kpiSummary.release?.signal}
                    </span>
                    <span className="text-[10px] text-[#94a3b8] truncate">
                      {activeModule.standard}
                    </span>
                  </div>

                  <div className="px-3 py-2 flex flex-col min-w-0">
                    <span className="text-[9px] font-mono uppercase tracking-wider text-[#94a3b8] truncate">
                      {kpiSummary.primary?.label}
                    </span>
                    <span className="text-[13.5px] font-mono font-bold text-[#53d1cc] tabular-nums truncate">
                      {kpiSummary.primary?.value}
                    </span>
                    <span className="text-[10px] text-[#94a3b8] truncate">
                      {kpiSummary.primary?.note}
                    </span>
                  </div>

                  <div className="px-3 py-2 flex flex-col min-w-0">
                    <span className="text-[9px] font-mono uppercase tracking-wider text-[#94a3b8] truncate">
                      {kpiSummary.secondary?.label}
                    </span>
                    <span className="text-[13.5px] font-mono font-bold text-[#ddbb83] tabular-nums truncate">
                      {kpiSummary.secondary?.value}
                    </span>
                    <span className="text-[10px] text-[#94a3b8] truncate">
                      {kpiSummary.secondary?.note}
                    </span>
                  </div>
                </div>
              )}

              {/* Compact Design Verification Checks */}
              <div className="max-h-[175px] overflow-y-auto p-2.5 flex flex-col gap-1.5">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#ddbb83]">
                    Design Verification &amp; Engineering Checks
                  </span>
                  <span className="font-mono text-[10px] text-[#94a3b8]">
                    {globalOpts.substrateId} · Dk {formatNum(globalOpts.er, 2, sep)}
                  </span>
                </div>

                {actions.map((item, idx) => {
                  const isWarn = item.level === 'WARN';
                  const isPass = item.level === 'PASS';
                  const badgeCls = isPass
                    ? 'bg-[#4caf50]/15 text-[#4caf50] border-[#4caf50]/40'
                    : isWarn
                    ? 'bg-[#ff9800]/15 text-[#f6c343] border-[#ff9800]/40'
                    : 'bg-[#53d1cc]/12 text-[#6edcd8] border-[#53d1cc]/40';
                  const Icon = isPass ? ShieldCheck : isWarn ? AlertTriangle : Info;
                  return (
                    <div
                      key={`${item.title}-${idx}`}
                      className="bg-[#111820] border border-[rgba(146,165,185,0.16)] rounded-lg px-2.5 py-1.5 flex items-start gap-2"
                    >
                      <span
                        className={`mt-0.5 font-mono text-[9px] font-bold px-1.5 py-0.5 rounded border inline-flex items-center gap-1 shrink-0 ${badgeCls}`}
                      >
                        <Icon className="w-3 h-3" />
                        {item.level}
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="text-[11px] font-semibold text-[#edf2f7] leading-tight">
                          {item.title}
                        </div>
                        <div className="text-[10.5px] text-[#94a3b8] leading-snug mt-0.5">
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

      {/* Slim Bottom SMTInsider Status Bar */}
      <footer className="no-print shrink-0 px-3.5 h-7 bg-[#0b1119] border-t border-[rgba(146,165,185,0.16)] flex items-center justify-between gap-2 text-[10.5px] font-mono text-[#94a3b8]">
        <div className="flex items-center gap-2.5 truncate">
          <span className="text-[#ddbb83] font-semibold">{activeModule.tabLabel}</span>
          <span className="text-[#334155]">|</span>
          <span>Std: {activeModule.standard}</span>
          <span className="text-[#334155] hidden sm:inline">|</span>
          <span className="hidden sm:inline">
            {globalOpts.substrateId} (Er={formatNum(globalOpts.er, 2, sep)}, Tg={globalOpts.tg}°C)
          </span>
          <span className="text-[#334155] hidden md:inline">|</span>
          <span className="hidden md:inline text-[#53d1cc]">
            Cu: {formatNum(totalCuDisp, globalOpts.units === 'Metric' ? 3 : 2, sep)} {sUnit}
          </span>
          <span className="text-[#334155] hidden xl:inline">|</span>
          <span className="hidden xl:inline">
            ΔT={globalOpts.tempRiseC}°C / Ta={globalOpts.ambientTempC}°C
          </span>
        </div>
        <div className="text-[#94a3b8] shrink-0 hidden sm:block">
          SMTInsider · {MODULES.length} Modules · Runs locally in browser
        </div>
      </footer>

      {pipVideoState && CASE_LAB_MAP[pipVideoState.caseId] && (
        <FloatingCasePip
          caseItem={CASE_LAB_MAP[pipVideoState.caseId]}
          initialTimeSec={pipVideoState.startSec}
          onExpandToVideoLab={() => {
            const c = CASE_LAB_MAP[pipVideoState.caseId];
            setPipVideoState(null);
            if (c) {
              setRightPaneMode('video');
              setVideoSeekRequest({ tSec: pipVideoState.startSec || 0, autoPlay: true, seq: Date.now() });
            }
          }}
          onClose={() => setPipVideoState(null)}
        />
      )}

      {toast && (
        <div className="no-print fixed bottom-9 right-4 z-[90] bg-[#10161e] border border-[#53d1cc]/55 text-[#6edcd8] px-3.5 py-2 rounded-lg shadow-[0_16px_40px_rgba(0,0,0,0.45)] text-[12px] font-medium">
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
        kpiSummary={kpiSummary}
        designA={designA}
        activeFabId={activeFabId}
        stackupLayers={moduleInputs['ext-stackup-planner']?.layers || []}
        stackupResult={stackupResultForExport}
        iecResult={iecResultForExport}
        snapshotDataUrl={snapshotDataUrl}
        onApplyFabPreset={handleApplyFabPreset}
        onExportEda={handleExportEda}
        onDownloadSignOffHtml={handleDownloadSignOffHtml}
        onRefreshSnapshot={captureViewportSnapshot}
        onPinDesignA={handlePinDesignA}
        onRestoreDesignA={handleRestoreDesignA}
        onCopyShareLink={handleCopyShareLink}
        onExportJSON={handleExportJSON}
        onToggleUnits={handleToggleUnits}
        activeCaseState={activeCaseState}
        onOpenCase={(caseItem, idx = 0) => handleSelectCaseStep(caseItem, idx, { seekVideo: false })}
        onOpenCaseWithVideo={handleOpenCaseWithVideo}
        onOpenCaseAbDiff={handleOpenCaseAbDiff}
        onCopyCaseLink={handleCopyCaseLink}
        onSelectModule={(id) => {
          if (id === '__open_ab__') {
            setActiveModal('ab-compare');
          } else if (id === '__open_eda__') {
            setActiveModal('eda-export');
          } else if (id === '__open_reels__' || id === '__open_caselab__') {
            setActiveModal('case-lab');
          } else if (id === '__open_print__') {
            handlePrint();
          } else {
            setActiveModuleId(id);
          }
        }}
      />
    </div>
  );
}
