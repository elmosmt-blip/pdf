import React, { useState, useRef, useEffect } from 'react';
import {
  Link2,
  GitCompare,
  Search,
  FlaskConical,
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
import { DOMAIN_CATEGORIES, MODULES, MODULE_GROUPS, MODULE_MAP, UNSUPPORTED_FUNCTIONS } from '../registry/modules.js';
import { CASE_LAB_ITEMS } from '../data/caseLab.js';

/**
 * Utility Menu Bar + Clean 2-Row Domain-Grouped Navigation Bar (6 Domains -> 34 Modules)
 * Note: Header owns `relative z-[60]` with solid opaque background so dropdown
 * menus (`z-[70]`) ALWAYS stack cleanly above `<main>` cards, sidebars, and WebGL.
 */
export default function TopMenuAndTabs({
  activeModuleId,
  onSelectModule,
  onExportJSON,
  onImportJSON,
  onImportStackupFile,
  onCopyShareLink,
  onPinDesignA,
  hasDesignA,
  onResetDefaults,
  onPrint,
  onOpenModal,
}) {
  const [openMenu, setOpenMenu] = useState(null);
  const [showUnsupportedSub, setShowUnsupportedSub] = useState(false);
  const barRef = useRef(null);
  const fileInputRef = useRef(null);
  const stackupInputRef = useRef(null);

  useEffect(() => {
    const handleOutside = (e) => {
      if (barRef.current && !barRef.current.contains(e.target)) {
        setOpenMenu(null);
        setShowUnsupportedSub(false);
      }
    };
    const handleKey = (e) => {
      if (e.key === 'Escape') {
        setOpenMenu(null);
        setShowUnsupportedSub(false);
      }
    };
    window.addEventListener('mousedown', handleOutside);
    window.addEventListener('keydown', handleKey);
    return () => {
      window.removeEventListener('mousedown', handleOutside);
      window.removeEventListener('keydown', handleKey);
    };
  }, []);

  const toggleMenu = (name) => {
    setOpenMenu((cur) => (cur === name ? null : name));
    setShowUnsupportedSub(false);
  };

  const closeMenus = () => {
    setOpenMenu(null);
    setShowUnsupportedSub(false);
  };

  const activeDomain =
    DOMAIN_CATEGORIES.find((cat) => cat.moduleIds.includes(activeModuleId)) ||
    DOMAIN_CATEGORIES[0];
  const domainModules = activeDomain.moduleIds
    .map((id) => MODULE_MAP[id])
    .filter(Boolean);

  const handleSelectDomain = (cat) => {
    closeMenus();
    if (!cat.moduleIds.includes(activeModuleId) && cat.moduleIds[0]) {
      onSelectModule(cat.moduleIds[0]);
    }
  };

  const menuBtnCls = (name) =>
    `px-2.5 py-1 rounded-md font-medium text-[11.5px] transition cursor-pointer ${
      openMenu === name
        ? 'bg-[#17222f] text-[#53d1cc]'
        : 'text-[#a6b2be] hover:bg-[#141d28] hover:text-[#eceae4]'
    }`;

  const dropdownPanelCls =
    'absolute left-0 top-full mt-1 bg-[#0e1520] border border-[rgba(146,165,185,0.28)] rounded-xl shadow-[0_24px_64px_rgba(0,0,0,0.85)] py-1.5 z-[70]';

  const renderGroupList = (grp) => (
    <div key={grp} className="mb-1.5 last:mb-0">
      <div className="px-3 py-1 text-[9.5px] font-mono uppercase tracking-wider text-[#ddbb83] bg-[#0a1018] border-y border-[rgba(146,165,185,0.12)] first:border-t-0">
        {MODULE_GROUPS[grp]}
      </div>
      <div className="py-0.5">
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
              className={`w-full px-3 py-1.5 text-left text-[11.5px] flex items-center justify-between gap-2 transition cursor-pointer ${
                active
                  ? 'bg-[#53d1cc]/18 text-[#6edcd8] font-semibold'
                  : 'text-[#edf2f7] hover:bg-[#172230] hover:text-white'
              }`}
            >
              <span className="truncate">{m.menuLabel}</span>
              <span className="text-[9.5px] font-mono text-[#94a3b8] shrink-0 max-w-[105px] truncate">
                {m.standard.split('/')[0].trim()}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );

  return (
    <header
      ref={barRef}
      className="no-print relative z-[60] shrink-0 select-none bg-[#0b1119] border-b border-[rgba(146,165,185,0.18)]"
    >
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
      <input
        ref={stackupInputRef}
        type="file"
        accept=".kicad_pcb,.xml,text/xml,application/xml"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onImportStackupFile?.(f);
          e.target.value = '';
        }}
      />

      {/* Utility Menu Bar */}
      <div className="px-3 h-9 flex items-center justify-between gap-2 border-b border-[rgba(146,165,185,0.14)] bg-[#0b1119]">
        <div className="flex items-center gap-1 min-w-0">
          {/* File Menu */}
          <div className="relative">
            <button
              type="button"
              aria-expanded={openMenu === 'file'}
              onClick={() => toggleMenu('file')}
              className={menuBtnCls('file')}
            >
              File
            </button>
            {openMenu === 'file' && (
              <div className={`${dropdownPanelCls} w-64`}>
                <button
                  type="button"
                  onClick={() => {
                    onExportJSON();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5 text-[#53d1cc]" />
                  Export Config (JSON)...
                </button>
                <button
                  type="button"
                  onClick={() => {
                    fileInputRef.current?.click();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <Upload className="w-3.5 h-3.5 text-[#ddbb83]" />
                  Import Config (JSON)...
                </button>
                <button
                  type="button"
                  onClick={() => {
                    stackupInputRef.current?.click();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#6edcd8] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer font-medium"
                >
                  <Upload className="w-3.5 h-3.5 text-[#53d1cc]" />
                  Import .kicad_pcb / IPC-2581
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onCopyShareLink?.();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <Link2 className="w-3.5 h-3.5 text-[#53d1cc]" />
                  Copy Shareable Link (#cfg=)
                </button>
                <div className="my-1 border-t border-[rgba(146,165,185,0.16)]" />
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('eda-export');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#6edcd8] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer font-medium"
                >
                  <FileCode2 className="w-3.5 h-3.5 text-[#53d1cc]" />
                  EDA Export Studio (IPC-2581 / Altium / KiCad)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onPrint();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <Printer className="w-3.5 h-3.5 text-[#ddbb83]" />
                  Design Sign-Off Report (PDF / HTML)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onResetDefaults();
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#f6c343] hover:bg-[#f6c343]/15 flex items-center gap-2 cursor-pointer"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  Reset All Defaults
                </button>
              </div>
            )}
          </div>

          {/* Program Function Menu — Clean 2-Column Non-Overflowing Catalog */}
          <div className="relative">
            <button
              type="button"
              aria-expanded={openMenu === 'function'}
              onClick={() => toggleMenu('function')}
              className={menuBtnCls('function')}
            >
              Program Function
            </button>
            {openMenu === 'function' && (
              <div
                className={`${dropdownPanelCls} w-[600px] max-w-[calc(100vw-24px)] max-h-[calc(100vh-52px)] overflow-y-auto !py-0`}
              >
                <div className="grid grid-cols-1 sm:grid-cols-2 divide-y sm:divide-y-0 sm:divide-x divide-[rgba(146,165,185,0.16)]">
                  <div className="py-1.5">
                    {['A', 'B', 'D'].map((grp) => renderGroupList(grp))}
                  </div>
                  <div className="py-1.5">
                    {['C', 'E'].map((grp) => renderGroupList(grp))}
                  </div>
                </div>

                <div className="border-t border-[rgba(146,165,185,0.18)] bg-[#0a1018]">
                  <button
                    type="button"
                    onClick={() => setShowUnsupportedSub((s) => !s)}
                    className="w-full px-3.5 py-2 text-left text-[11.5px] text-[#ddbb83] hover:bg-[#172230] flex items-center justify-between cursor-pointer"
                  >
                    <span>Legacy / Unsupported Functions ({UNSUPPORTED_FUNCTIONS.length})</span>
                    <ChevronRight
                      className={`w-3.5 h-3.5 transition-transform ${
                        showUnsupportedSub ? 'rotate-90' : ''
                      }`}
                    />
                  </button>
                  {showUnsupportedSub && (
                    <div className="border-t border-[rgba(146,165,185,0.14)] py-1 grid grid-cols-1 sm:grid-cols-2 gap-0.5 px-2">
                      {UNSUPPORTED_FUNCTIONS.map((u) => (
                        <button
                          key={u.id}
                          type="button"
                          onClick={() => {
                            onOpenModal('unsupported');
                            closeMenus();
                          }}
                          className="px-2 py-1 text-left text-[11px] text-[#94a3b8] hover:text-white hover:bg-[#15202d] rounded truncate cursor-pointer"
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
              aria-expanded={openMenu === 'tools'}
              onClick={() => toggleMenu('tools')}
              className={menuBtnCls('tools')}
            >
              Tools
            </button>
            {openMenu === 'tools' && (
              <div className={`${dropdownPanelCls} w-52`}>
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('calculator');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <Calculator className="w-3.5 h-3.5 text-[#53d1cc]" />
                  Calculator
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('ascii');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <FileCode2 className="w-3.5 h-3.5 text-[#6edcd8]" />
                  ASCII Editor
                </button>
                <div className="my-1 border-t border-[rgba(146,165,185,0.16)]" />
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('options');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <SlidersHorizontal className="w-3.5 h-3.5 text-[#ddbb83]" />
                  Program Options
                </button>
              </div>
            )}
          </div>

          {/* Help Menu */}
          <div className="relative">
            <button
              type="button"
              aria-expanded={openMenu === 'help'}
              onClick={() => toggleMenu('help')}
              className={menuBtnCls('help')}
            >
              Help
            </button>
            {openMenu === 'help' && (
              <div className={`${dropdownPanelCls} w-56`}>
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('help');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <BookOpen className="w-3.5 h-3.5 text-[#53d1cc]" />
                  IPC Formulas &amp; Help
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onOpenModal('about');
                    closeMenus();
                  }}
                  className="w-full px-3 py-1.5 text-left text-[12px] text-[#edf2f7] hover:bg-[#53d1cc]/15 hover:text-white flex items-center gap-2 cursor-pointer"
                >
                  <HelpCircle className="w-3.5 h-3.5 text-[#ddbb83]" />
                  About PCB Toolkit 3D
                </button>
              </div>
            )}
          </div>
        </div>

        {/* v10.0 Quick Productivity Toolbar: Engineering Case Lab, Command Palette (Ctrl+K), A/B Compare, Share Link */}
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={() => onOpenModal('case-lab')}
            title="Engineering Failure Analysis & ECO Case Lab — 25 cases with synced video & board checks (Alt+R)"
            className="px-2.5 py-0.5 rounded-md bg-gradient-to-r from-[#ddbb83]/22 to-[#53d1cc]/18 border border-[#ddbb83]/60 hover:border-[#ddbb83] text-[11px] font-semibold text-[#f5dfb0] hover:text-white flex items-center gap-1.5 transition cursor-pointer shadow-[0_0_12px_rgba(221,187,131,0.14)]"
          >
            <FlaskConical className="w-3.5 h-3.5 text-[#ddbb83]" />
            <span>Case Lab</span>
            <span className="px-1 py-0 rounded bg-[#0a1018]/80 border border-[#ddbb83]/40 text-[9.5px] font-mono text-[#ddbb83]">
              {CASE_LAB_ITEMS.length}
            </span>
          </button>

          <button
            type="button"
            onClick={() => onOpenModal('command-palette')}
            title="Jump to any of 35 calculators or actions (Ctrl+K / Cmd+K)"
            className="px-2 py-0.5 rounded-md bg-[#111924] border border-[rgba(146,165,185,0.22)] hover:border-[#53d1cc]/60 text-[11px] text-[#cbd5e1] hover:text-white flex items-center gap-1.5 transition cursor-pointer"
          >
            <Search className="w-3 h-3 text-[#53d1cc]" />
            <span className="hidden md:inline">Jump to Module</span>
            <kbd className="px-1 py-0.2 rounded bg-[#0a1018] border border-slate-700 text-[9.5px] font-mono text-[#94a3b8]">
              ⌘K
            </kbd>
          </button>

          <button
            type="button"
            onClick={() => onPinDesignA?.()}
            title="Pin current module inputs & results as Baseline Design A"
            className="px-2 py-0.5 rounded-md bg-[#111924] border border-[rgba(146,165,185,0.22)] hover:border-[#ddbb83]/60 text-[11px] font-mono text-[#ddbb83] hover:text-white flex items-center gap-1 transition cursor-pointer"
          >
            <span>{hasDesignA ? 'Re-Pin A' : 'Pin A'}</span>
          </button>

          <button
            type="button"
            onClick={() => onOpenModal('ab-compare')}
            title="Compare Baseline Design A vs current Live Design B side-by-side"
            className={`px-2 py-0.5 rounded-md border text-[11px] flex items-center gap-1 transition cursor-pointer ${
              hasDesignA
                ? 'bg-[#53d1cc]/15 border-[#53d1cc]/55 text-[#6edcd8] hover:bg-[#53d1cc]/25'
                : 'bg-[#111924] border-[rgba(146,165,185,0.22)] text-[#94a3b8] hover:text-white'
            }`}
          >
            <GitCompare className="w-3 h-3" />
            <span className="hidden sm:inline">A/B Compare</span>
          </button>

          <button
            type="button"
            onClick={() => onOpenModal('eda-export')}
            title="Export Stackup & DRC Rules to IPC-2581C, Altium .stackupx, KiCad .kicad_dru, or CSV BOM"
            className="px-2 py-0.5 rounded-md bg-[#111924] border border-[rgba(221,187,131,0.35)] hover:border-[#ddbb83]/80 text-[11px] font-mono text-[#ddbb83] hover:text-white flex items-center gap-1 transition cursor-pointer"
          >
            <FileCode2 className="w-3 h-3" />
            <span className="hidden xl:inline">EDA Export</span>
          </button>

          <button
            type="button"
            onClick={() => onCopyShareLink?.()}
            title="Copy shareable URL (#cfg=...) containing active module configuration"
            className="px-2 py-0.5 rounded-md bg-[#111924] border border-[rgba(146,165,185,0.22)] hover:border-[#53d1cc]/60 text-[11px] text-[#cbd5e1] hover:text-white flex items-center gap-1 transition cursor-pointer"
          >
            <Link2 className="w-3 h-3 text-[#53d1cc]" />
            <span className="hidden lg:inline">Share</span>
          </button>
        </div>
      </div>

      {/* v10.0 Clean 2-Row Domain-Grouped Navigation Bar (6 Engineering Domains -> 34 Modules) */}
      <div className="px-3 py-1.5 bg-[#0d1117] flex flex-col gap-1.5">
        <div className="flex flex-wrap items-center gap-1">
          {DOMAIN_CATEGORIES.map((cat) => {
            const isActiveDomain = cat.id === activeDomain.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => handleSelectDomain(cat)}
                className={`px-2.5 py-[4px] text-[11px] font-semibold rounded-md border transition whitespace-nowrap flex items-center gap-1.5 cursor-pointer ${
                  isActiveDomain
                    ? 'bg-[#53d1cc]/18 text-[#6edcd8] border-[#53d1cc]/70 shadow-[inset_0_-2px_0_#53d1cc]'
                    : 'bg-[#0f1620] text-[#94a3b8] border-[rgba(146,165,185,0.16)] hover:bg-[#15202e] hover:text-[#eceae4]'
                }`}
              >
                <span>{cat.label}</span>
                <span className="px-1 py-0 rounded bg-[#080d14] text-[9.5px] font-mono text-[#94a3b8]">
                  {cat.moduleIds.length}
                </span>
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap gap-1">
          {domainModules.map((mod) => {
            const active = mod.id === activeModuleId;
            return (
              <button
                key={mod.id}
                type="button"
                onClick={() => {
                  closeMenus();
                  onSelectModule(mod.id);
                }}
                title={`${mod.tabLabel} — ${mod.standard}`}
                className={`px-2.5 py-[4px] text-[11px] font-medium rounded-md border transition whitespace-nowrap flex-1 min-w-fit text-center cursor-pointer ${
                  active
                    ? 'bg-[#ddbb83]/15 text-[#ddbb83] border-[#ddbb83]/70 font-semibold shadow-[inset_0_-2px_0_#ddbb83]'
                    : 'bg-[#10161e] text-[#a6b2be] border-[rgba(146,165,185,0.16)] hover:bg-[#16202c] hover:border-[rgba(83,209,204,0.38)] hover:text-[#eceae4]'
                }`}
              >
                {mod.tabLabel}
              </button>
            );
          })}
        </div>
      </div>
    </header>
  );
}
