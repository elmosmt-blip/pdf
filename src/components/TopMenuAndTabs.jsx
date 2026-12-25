import React, { useState, useRef, useEffect } from 'react';
import {
  Cpu,
  Download,
  Upload,
  Printer,
  RotateCcw,
  Calculator,
  FileCode2,
  SlidersHorizontal,
  BookOpen,
  HelpCircle,
  ChevronRight,
} from 'lucide-react';
import { MODULES, MODULE_GROUPS, UNSUPPORTED_FUNCTIONS } from '../registry/modules.js';

/**
 * Classic Dark Graphite Desktop Menu Bar + Compact 3-Row 19-Module Tab Bar (5 + 7 + 7)
 * Zero Contact Saturn menu, clean PCB Engineering Toolkit 3D identity.
 */
export default function TopMenuAndTabs({
  activeModuleId,
  onSelectModule,
  onExportJSON,
  onImportJSON,
  onResetDefaults,
  onPrint,
  onOpenModal,
}) {
  const [openMenu, setOpenMenu] = useState(null);
  const [showUnsupportedSub, setShowUnsupportedSub] = useState(false);
  const barRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    const handleOutside = (e) => {
      if (barRef.current && !barRef.current.contains(e.target)) {
        setOpenMenu(null);
        setShowUnsupportedSub(false);
      }
    };
    window.addEventListener('mousedown', handleOutside);
    return () => window.removeEventListener('mousedown', handleOutside);
  }, []);

  const toggleMenu = (name) => {
    setOpenMenu((cur) => (cur === name ? null : name));
    setShowUnsupportedSub(false);
  };

  const closeMenus = () => {
    setOpenMenu(null);
    setShowUnsupportedSub(false);
  };

  const row1 = MODULES.filter((m) => m.tabRow === 1);
  const row2 = MODULES.filter((m) => m.tabRow === 2);
  const row3 = MODULES.filter((m) => m.tabRow === 3);

  const renderTabRow = (rowMods, rowIdx) => (
    <div key={rowIdx} className="flex flex-wrap gap-1">
      {rowMods.map((mod) => {
        const active = mod.id === activeModuleId;
        return (
          <button
            key={mod.id}
            type="button"
            onClick={() => onSelectModule(mod.id)}
            title={`${mod.tabLabel} — ${mod.standard}`}
            className={`px-2 py-[3px] text-[11px] font-semibold rounded-t border transition whitespace-nowrap flex-1 min-w-fit text-center ${
              active
                ? 'bg-[#2c2d30] text-emerald-400 border-emerald-500/75 border-b-[#2c2d30] shadow-sm'
                : 'bg-[#1f2023] text-gray-300 border-[#36383d] hover:bg-[#2a2b2f] hover:text-white'
            }`}
          >
            {mod.tabLabel}
          </button>
        );
      })}
    </div>
  );

  return (
    <header ref={barRef} className="no-print shrink-0 select-none bg-[#1b1c1e] border-b border-[#34363a]">
      <input
        ref={fileInputRef}
        type="file"
        accept="application/json,.json"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onImportJSON(f);
          e.target.value = '';
        }}
      />

      {/* Classic Compact Top Desktop Menu Bar */}
      <div className="px-3 h-8 flex items-center justify-between border-b border-[#2e3034] bg-[#18191b]">
        <div className="flex items-center gap-1 text-[11.5px]">
          <div className="flex items-center gap-2 pr-3 mr-1 border-r border-[#33353a]">
            <Cpu className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            <span className="font-bold text-gray-100 tracking-tight whitespace-nowrap">
              PCB Engineering Toolkit 3D
            </span>
          </div>

          {/* File Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => toggleMenu('file')}
              className={`px-2 py-0.5 rounded font-medium transition ${
                openMenu === 'file'
                  ? 'bg-[#2c2d30] text-white'
                  : 'text-gray-300 hover:bg-[#252629] hover:text-white'
              }`}
            >
              File
            </button>
            {openMenu === 'file' && (
              <div className="absolute left-0 top-full mt-0.5 w-56 bg-[#26272a] border border-[#42454b] rounded-md shadow-2xl py-1 z-50">
                <button
                  type="button"
                  onClick={() => {
                    onExportJSON();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <Download className="w-3.5 h-3.5 text-emerald-400" />
                  Export Config (JSON)...
                </button>
                <button
                  type="button"
                  onClick={() => {
                    fileInputRef.current?.click();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <Upload className="w-3.5 h-3.5 text-sky-400" />
                  Import Config (JSON)...
                </button>
                <div className="my-1 border-t border-[#3b3d42]" />
                <button
                  type="button"
                  onClick={() => {
                    onPrint();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <Printer className="w-3.5 h-3.5 text-gray-300" />
                  Print Engineering Sheet
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onResetDefaults();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-amber-300 hover:bg-amber-500/20 flex items-center gap-2"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  Reset All Defaults
                </button>
              </div>
            )}
          </div>

          {/* Program Function Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => toggleMenu('function')}
              className={`px-2 py-0.5 rounded font-medium transition ${
                openMenu === 'function'
                  ? 'bg-[#2c2d30] text-white'
                  : 'text-gray-300 hover:bg-[#252629] hover:text-white'
              }`}
            >
              Program Function
            </button>
            {openMenu === 'function' && (
              <div className="absolute left-0 top-full mt-0.5 w-80 max-h-[80vh] overflow-y-auto bg-[#26272a] border border-[#42454b] rounded-md shadow-2xl py-1 z-50">
                {['A', 'B', 'C', 'D'].map((grp) => (
                  <div key={grp} className="mb-1">
                    <div className="px-3 py-1 text-[10px] font-mono uppercase tracking-wider text-gray-400 bg-[#1f2023]">
                      {MODULE_GROUPS[grp]}
                    </div>
                    {MODULES.filter((m) => m.group === grp).map((m) => {
                      const active = m.id === activeModuleId;
                      return (
                        <button
                          key={m.id}
                          type="button"
                          onClick={() => {
                            onSelectModule(m.id);
                            closeMenus();
                          }}
                          className={`w-full px-3 py-1.5 text-left text-[12px] flex items-center justify-between gap-2 ${
                            active
                              ? 'bg-emerald-600/25 text-emerald-300 font-semibold'
                              : 'text-gray-200 hover:bg-[#323438] hover:text-white'
                          }`}
                        >
                          <span className="truncate">{m.menuLabel}</span>
                          <span className="text-[10px] font-mono text-gray-400 shrink-0">
                            {m.standard.split('/')[0]}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                ))}

                <div className="mt-1 pt-1 border-t border-[#3b3d42]">
                  <button
                    type="button"
                    onClick={() => setShowUnsupportedSub((s) => !s)}
                    className="w-full px-3 py-1.5 text-left text-[12px] text-amber-300 hover:bg-[#323438] flex items-center justify-between"
                  >
                    <span>Unsupported Functions</span>
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                  {showUnsupportedSub && (
                    <div className="bg-[#1e1f22] border-t border-[#33353a] py-1">
                      {UNSUPPORTED_FUNCTIONS.map((u) => (
                        <button
                          key={u.id}
                          type="button"
                          onClick={() => {
                            onOpenModal('unsupported');
                            closeMenus();
                          }}
                          className="w-full px-4 py-1 text-left text-[11.5px] text-gray-400 hover:text-white hover:bg-[#2c2d30] truncate"
                        >
                          • {u.name}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Tools Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => toggleMenu('tools')}
              className={`px-2 py-0.5 rounded font-medium transition ${
                openMenu === 'tools'
                  ? 'bg-[#2c2d30] text-white'
                  : 'text-gray-300 hover:bg-[#252629] hover:text-white'
              }`}
            >
              Tools
            </button>
            {openMenu === 'tools' && (
              <div className="absolute left-0 top-full mt-0.5 w-52 bg-[#26272a] border border-[#42454b] rounded-md shadow-2xl py-1 z-50">
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('calculator');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <Calculator className="w-3.5 h-3.5 text-emerald-400" />
                  Calculator
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('ascii');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <FileCode2 className="w-3.5 h-3.5 text-sky-400" />
                  ASCII Editor
                </button>
                <div className="my-1 border-t border-[#3b3d42]" />
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('options');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <SlidersHorizontal className="w-3.5 h-3.5 text-amber-400" />
                  Program Options
                </button>
              </div>
            )}
          </div>

          {/* Help Menu */}
          <div className="relative">
            <button
              type="button"
              onClick={() => toggleMenu('help')}
              className={`px-2 py-0.5 rounded font-medium transition ${
                openMenu === 'help'
                  ? 'bg-[#2c2d30] text-white'
                  : 'text-gray-300 hover:bg-[#252629] hover:text-white'
              }`}
            >
              Help
            </button>
            {openMenu === 'help' && (
              <div className="absolute left-0 top-full mt-0.5 w-56 bg-[#26272a] border border-[#42454b] rounded-md shadow-2xl py-1 z-50">
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('help');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <BookOpen className="w-3.5 h-3.5 text-emerald-400" />
                  IPC Formulas & Help
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('about');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-gray-200 hover:bg-emerald-600/25 hover:text-white flex items-center gap-2"
                >
                  <HelpCircle className="w-3.5 h-3.5 text-sky-400" />
                  About PCB Toolkit 3D
                </button>
              </div>
            )}
          </div>
        </div>

        <div className="hidden md:flex items-center gap-2 text-[10.5px] font-mono text-gray-400">
          <span>IPC-2152 · IPC-2141A · IPC-2221B · IPC-2316</span>
        </div>
      </div>

      {/* Compact 3-Row Synchronized 19-Module Tab Bar (5 + 7 + 7) */}
      <div className="px-2.5 py-1.5 bg-[#1e1f22] flex flex-col gap-1">
        {renderTabRow(row1, 1)}
        {renderTabRow(row2, 2)}
        {renderTabRow(row3, 3)}
      </div>
    </header>
  );
}
