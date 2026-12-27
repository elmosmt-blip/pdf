// ============================================================================
// Unified 34-Module / 35-Tool MCP Schema Registry & Dispatcher (v10.0)
// Exposes EVERY SINGLE ONE of the 34 PCB calculators + Stackup Importer as
// deterministic JSON-Schema callable tools for AI Agents & CI/CD pipelines.
// ============================================================================
import { MODULES, MODULE_MAP } from '../registry/modules.js';
import { DEFAULT_GLOBAL_OPTIONS, DEFAULT_PROGRAM_OPTIONS } from './units.js';
import { parseExternalStackupFile } from './importers/stackupImporter.js';

function inferJsonSchemaFromDefaults(defaults) {
  const properties = {};
  for (const [k, v] of Object.entries(defaults || {})) {
    if (typeof v === 'boolean') properties[k] = { type: 'boolean', default: v };
    else if (typeof v === 'number') properties[k] = { type: 'number', default: v };
    else if (typeof v === 'string') properties[k] = { type: 'string', default: v };
    else if (Array.isArray(v)) properties[k] = { type: 'array', description: `Array (${v.length} items)` };
    else if (v && typeof v === 'object') properties[k] = { type: 'object' };
  }
  return {
    type: 'object',
    properties,
  };
}

/**
 * Build full MCP tool catalog covering all 34 calculators + stackup importer (35 tools total)
 */
export function buildMcpToolCatalog() {
  const calcTools = MODULES.map((mod) => {
    const toolName = mod.llmSchema?.name || `calc_${mod.id.replace(/-/g, '_')}`;
    const inputSchema = mod.llmSchema?.inputSchema || inferJsonSchemaFromDefaults(mod.defaultInputs);
    return {
      name: toolName,
      moduleId: mod.id,
      description:
        mod.llmSchema?.description ||
        `${mod.menuLabel} (${mod.standard}). Returns deterministic PCB engineering calculation results.`,
      inputSchema: {
        ...inputSchema,
        properties: {
          ...(inputSchema.properties || {}),
          globalOpts: {
            type: 'object',
            description: 'Optional global PCB options override (units, er, ambientTempC, tempRiseC, baseCopperId).',
          },
        },
      },
    };
  });

  calcTools.push({
    name: 'import_cad_stackup',
    moduleId: 'ext-stackup-planner',
    description:
      'Parse a real KiCad (.kicad_pcb S-expression) or IPC-2581 (.xml) PCB stackup file into structured layers.',
    inputSchema: {
      type: 'object',
      properties: {
        content: { type: 'string', description: 'Raw file content of .kicad_pcb or IPC-2581 .xml' },
        filename: { type: 'string', description: 'Optional filename hint (.kicad_pcb or .xml)' },
      },
      required: ['content'],
    },
  });

  return calcTools;
}

export const MCP_TOOL_CATALOG = buildMcpToolCatalog();
const TOOL_BY_NAME = Object.fromEntries(MCP_TOOL_CATALOG.map((tool) => [tool.name, tool]));

/**
 * Execute any registered MCP tool deterministically and return compact JSON-safe output
 */
export function dispatchMcpToolCall(name, rawArgs = {}) {
  const tool = TOOL_BY_NAME[name];
  if (!tool) {
    throw new Error(`Unknown MCP tool "${name}". Available tools: ${MCP_TOOL_CATALOG.length}`);
  }

  if (name === 'import_cad_stackup') {
    return parseExternalStackupFile(rawArgs.content, rawArgs.filename || '');
  }

  const mod = MODULE_MAP[tool.moduleId];
  const { globalOpts: gOverride, ...inputPatch } = rawArgs || {};
  const mergedInputs = { ...structuredClone(mod.defaultInputs), ...inputPatch };
  const mergedGlobal = { ...DEFAULT_GLOBAL_OPTIONS, ...(gOverride || {}) };
  const res = mod.calculator(mergedInputs, mergedGlobal, DEFAULT_PROGRAM_OPTIONS);

  // Strip bulky raw 2D grid matrices when huge unless requested, preserving all engineering metrics
  if (tool.moduleId === 'ext-field-solver-2d' && res.fieldMap) {
    const { fieldMap, ...summary } = res;
    return { ...summary, fieldMapSize: `${res.mapW}x${res.mapH}` };
  }
  return res;
}

export function getMcpClientConfigSnippet() {
  return JSON.stringify(
    {
      mcpServers: {
        'pcb-engineering-toolkit-3d': {
          command: 'node',
          args: ['mcp/server.mjs'],
        },
      },
    },
    null,
    2
  );
}
