// ============================================================================
// Multi-Language Localization Engine (v9.0): EN / RU / DE / ZH
// ============================================================================

export const SUPPORTED_LANGUAGES = [
  { id: 'en', label: 'EN', name: 'English' },
  { id: 'ru', label: 'RU', name: 'Русский' },
  { id: 'de', label: 'DE', name: 'Deutsch' },
  { id: 'zh', label: 'ZH', name: '中文' },
];

export const TRANSLATIONS = {
  en: {
    menuFile: 'File',
    menuFunctions: 'Program Functions',
    menuTools: 'Tools & Export',
    menuOptions: 'Options',
    menuHelp: 'Help',
    shareLink: 'Share',
    pinA: 'Pin A',
    compareAb: 'A/B Diff',
    edaExport: 'EDA / MCP',
    signOff: 'Sign-Off',
    searchPlaceholder: 'Search 34 tools (Ctrl+K)',
    domains: {
      'si-hs': 'SI & High-Speed',
      'vias-hdi': 'Vias, HDI & BGA',
      'power-thermal': 'Power & Thermal',
      'safety-hv': 'Safety, HV & EMI',
      'dfm-smt': 'DFM & SMT',
      'rf-circuits': 'RF & Circuits',
    },
    importStackup: 'Import .kicad_pcb / IPC-2581',
    mcpStudio: 'MCP Server (35 Tools)',
  },
  ru: {
    menuFile: 'Файл',
    menuFunctions: 'Калькуляторы',
    menuTools: 'Инструменты и Экспорт',
    menuOptions: 'Настройки',
    menuHelp: 'Справка',
    shareLink: 'Ссылка',
    pinA: 'База A',
    compareAb: 'Сравн. A/B',
    edaExport: 'EDA / MCP',
    signOff: 'Отчёт PDF',
    searchPlaceholder: 'Поиск по 34 модулям (Ctrl+K)',
    domains: {
      'si-hs': 'SI и Высокоскорост.',
      'vias-hdi': 'Via, HDI и BGA',
      'power-thermal': 'Питание и Тепло',
      'safety-hv': 'Безопасн., HV и EMI',
      'dfm-smt': 'DFM и SMT',
      'rf-circuits': 'ВЧ и Цепи',
    },
    importStackup: 'Импорт .kicad_pcb / IPC-2581',
    mcpStudio: 'MCP-сервер (35 инстр.)',
  },
  de: {
    menuFile: 'Datei',
    menuFunctions: 'Module',
    menuTools: 'Werkzeuge & Export',
    menuOptions: 'Optionen',
    menuHelp: 'Hilfe',
    shareLink: 'Teilen',
    pinA: 'Ref A',
    compareAb: 'A/B Diff',
    edaExport: 'EDA / MCP',
    signOff: 'Freigabe',
    searchPlaceholder: '34 Rechner suchen (Ctrl+K)',
    domains: {
      'si-hs': 'SI & High-Speed',
      'vias-hdi': 'Vias, HDI & BGA',
      'power-thermal': 'Leistung & Thermik',
      'safety-hv': 'HV-Schutz & EMV',
      'dfm-smt': 'DFM & SMT',
      'rf-circuits': 'HF & Schaltungen',
    },
    importStackup: 'Import .kicad_pcb / IPC-2581',
    mcpStudio: 'MCP-Server (35 Tools)',
  },
  zh: {
    menuFile: '文件',
    menuFunctions: '工程模块',
    menuTools: '工具与导出',
    menuOptions: '选项',
    menuHelp: '帮助',
    shareLink: '分享',
    pinA: '基准 A',
    compareAb: 'A/B 对比',
    edaExport: 'EDA / MCP',
    signOff: '签核报告',
    searchPlaceholder: '搜索 34 个模块 (Ctrl+K)',
    domains: {
      'si-hs': '信号完整性 / 高速',
      'vias-hdi': '过孔 / HDI / BGA',
      'power-thermal': '电源与热设计',
      'safety-hv': '安规 / 高压 / EMI',
      'dfm-smt': 'DFM 与 SMT',
      'rf-circuits': '射频与电路',
    },
    importStackup: '导入 .kicad_pcb / IPC-2581',
    mcpStudio: 'MCP 服务 (35 工具)',
  },
};

export function t(lang, key) {
  const dict = TRANSLATIONS[lang] || TRANSLATIONS.en;
  if (key.includes('.')) {
    const [a, b] = key.split('.');
    return dict[a]?.[b] ?? TRANSLATIONS.en[a]?.[b] ?? key;
  }
  return dict[key] ?? TRANSLATIONS.en[key] ?? key;
}
