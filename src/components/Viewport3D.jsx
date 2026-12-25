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
 * Proportional 4:3 Landscape 3D WebGL CAD Studio Viewport
 * - ResizeObserver + THREE.Box3 bounding-sphere auto-fit guarantees ZERO mesh clipping at any window size
 * - Dedicated CAD Camera View Presets (ISO / TOP / FRONT / SIDE / Reset)
 * - Dedicated CAD Toolbar below the canvas so controls never obstruct 3D geometry
 */
export default function Viewport3D({
  activeModule,
  inputs,
  result,
  globalOpts,
  solvePulse,
}) {
  const containerRef = useRef(null);
  const managerRef = useRef(null);

  const [cutaway, setCutaway] = useState(true);
  const [wireframe, setWireframe] = useState(false);
  const [autoRotate, setAutoRotate] = useState(false);
  const [showFields, setShowFields] = useState(true);
  const [paused, setPaused] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [activeCam, setActiveCam] = useState('iso');
  const [webglError, setWebglError] = useState(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return undefined;
    let mgr;
    try {
      mgr = new SceneManager(el);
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
    const mgr = managerRef.current;
    if (!mgr || !activeModule) return;
    setActiveCam('iso');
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
      ? 'bg-red-500/20 text-red-300 border-red-500/50'
      : result?.status === 'warn'
      ? 'bg-amber-500/20 text-amber-300 border-amber-500/50'
      : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40';

  const ctrlBtn = (active) =>
    `px-2 py-1 rounded text-[10.5px] font-semibold border transition inline-flex items-center gap-1 ${
      active
        ? 'bg-emerald-600/30 border-emerald-400/70 text-emerald-200'
        : 'bg-[#232428] border-[#3d4047] text-gray-300 hover:text-white hover:border-gray-400'
    }`;

  return (
    <section
      className={`flex flex-col bg-[#1b1d21] overflow-hidden ${
        expanded
          ? 'fixed inset-3 z-50 rounded-lg border border-[#45484f] shadow-2xl'
          : 'h-[360px] lg:h-full w-full'
      }`}
    >
      {/* Studio Viewport Header */}
      <div className="shrink-0 px-3 py-1.5 bg-[#232427] border-b border-[#34363a] flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <Box className="w-4 h-4 text-emerald-400 shrink-0" />
          <span className="text-[12px] font-bold text-gray-100 truncate">
            {activeModule?.sceneTitle || '3D Interactive Engineering Model'}
          </span>
        </div>

        {result?.statusText && (
          <span
            className={`font-mono text-[10.5px] font-semibold px-2 py-0.5 rounded border shrink-0 max-w-[46%] truncate ${statusTone}`}
            title={result.statusText}
          >
            {result.statusText}
          </span>
        )}
      </div>

      {/* Proportional 4:3 Landscape 3D WebGL Canvas */}
      <div className="relative flex-1 min-h-0 w-full bg-[#1b1d21]">
        <div ref={containerRef} className="w-full h-full cursor-grab active:cursor-grabbing" />

        {webglError && (
          <div className="absolute inset-0 flex items-center justify-center bg-[#1b1d21]/95 p-4 text-center">
            <div className="max-w-sm text-[12px] text-gray-300">
              <p className="font-semibold text-white mb-1">3D WebGL Preview Unavailable</p>
              <p>{webglError}</p>
            </div>
          </div>
        )}

        {/* Top-Left Subtle CAD Camera View Presets */}
        <div className="no-print absolute top-2 left-2.5 flex items-center gap-1 bg-[#18191c]/85 backdrop-blur-sm p-1 rounded border border-[#383a40]">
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
              className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold transition ${
                activeCam === cam.id
                  ? 'bg-emerald-500/25 text-emerald-300 border border-emerald-500/50'
                  : 'text-gray-400 hover:text-white border border-transparent'
              }`}
            >
              {cam.label}
            </button>
          ))}
        </div>

        {/* Bottom-Left Subtle Orbit Hint */}
        <div className="no-print pointer-events-none absolute bottom-2 left-2.5 text-[10px] font-mono text-gray-400 bg-[#18191c]/75 px-2 py-0.5 rounded border border-[#32343a]">
          LMB Orbit · RMB Pan · Scroll Zoom
        </div>
      </div>

      {/* Dedicated CAD Viewport Control Toolbar */}
      <div className="no-print shrink-0 px-3 py-1.5 bg-[#202124] border-t border-[#34363a] flex flex-wrap items-center justify-between gap-2">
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
