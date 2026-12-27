// ============================================================================
// Stackup Importer (v9.0): Real .kicad_pcb (S-Expression) & IPC-2581 (XML)
// Parses real CAD stackups into EXT-1 Stackup Planner layers seamlessly!
// ============================================================================
import { MIL_TO_MM } from '../units.js';
const MM_TO_MIL = 1 / MIL_TO_MM;

function guessOzFromMils(mils) {
  if (mils >= 3.5) return 3;
  if (mils >= 2.2) return 2;
  if (mils >= 1.1) return 1;
  return 0.5;
}

/**
 * Parse a KiCad 7/8/9 .kicad_pcb (or standalone stackup S-expression) file.
 * Extracts every `(layer "Name" (type "...") (thickness X) (epsilon_r Y) (loss_tangent Z))`
 * inside `(stackup ...)`.
 */
export function parseKicadPcbStackup(text) {
  if (!text || typeof text !== 'string') {
    throw new Error('Empty KiCad file input');
  }
  const stackupIdx = text.indexOf('(stackup');
  if (stackupIdx === -1) {
    throw new Error('No (stackup ...) section found in KiCad PCB file');
  }

  // Extract balanced S-expression for (stackup ...)
  let depth = 0;
  let endIdx = -1;
  for (let i = stackupIdx; i < text.length; i++) {
    if (text[i] === '(') depth++;
    else if (text[i] === ')') {
      depth--;
      if (depth === 0) {
        endIdx = i;
        break;
      }
    }
  }
  const block = endIdx > stackupIdx ? text.slice(stackupIdx, endIdx + 1) : text.slice(stackupIdx);

  // Scan each `(layer ...)` sub-block
  const layerRegex = /\(layer\s+"([^"]+)"([\s\S]*?)(?=\n\s*\(layer\s+"|\n\s*\(copper_finish|\n\s*\(dielectric_constraints|\n\s*\)\s*$)/g;
  const rawLayers = [];
  let m;
  while ((m = layerRegex.exec(block)) !== null) {
    const name = m[1];
    const body = m[2];
    const typeM = body.match(/\(type\s+"([^"]+)"\)/i);
    const thickM = body.match(/\(thickness\s+([0-9.]+)\)/i);
    const erM = body.match(/\(epsilon_r\s+([0-9.]+)\)/i);
    const dfM = body.match(/\(loss_tangent\s+([0-9.]+)\)/i);
    const matM = body.match(/\(material\s+"([^"]+)"\)/i);
    rawLayers.push({
      name,
      rawType: (typeM?.[1] || '').toLowerCase(),
      thicknessMm: thickM ? parseFloat(thickM[1]) : 0.035,
      er: erM ? parseFloat(erM[1]) : 4.2,
      tanD: dfM ? parseFloat(dfM[1]) : 0.02,
      material: matM?.[1] || 'FR-4',
    });
  }

  if (rawLayers.length === 0) {
    throw new Error('Could not find any (layer ...) entries inside KiCad (stackup ...)');
  }

  // Filter out solder mask / paste / silkscreen and map to EXT-1 layers
  const layers = [];
  let copperCount = 0;
  for (const rl of rawLayers) {
    if (
      rl.rawType.includes('mask') ||
      rl.rawType.includes('paste') ||
      rl.rawType.includes('silk') ||
      rl.name.endsWith('.Mask') ||
      rl.name.endsWith('.Paste') ||
      rl.name.endsWith('.SilkS')
    ) {
      continue;
    }
    const thickMils = Number((rl.thicknessMm * MM_TO_MIL).toFixed(3));
    if (rl.rawType === 'copper' || rl.name.endsWith('.Cu')) {
      copperCount++;
      const isOuter = rl.name === 'F.Cu' || rl.name === 'B.Cu';
      const ozVal = guessOzFromMils(thickMils || 1.378);
      layers.push({
        name: rl.name,
        type: isOuter ? 'Signal' : copperCount % 2 === 0 ? 'Plane' : 'Signal',
        thicknessMils: thickMils || 1.378,
        cuOz: ozVal,
        er: 1,
        tanD: 0,
      });
    } else if (rl.rawType === 'core' || rl.rawType === 'prepreg' || rl.rawType.includes('dielectric')) {
      const isCore = rl.rawType === 'core';
      layers.push({
        name: rl.material || (isCore ? 'Core' : 'Prepreg'),
        type: isCore ? 'Core' : 'Prepreg',
        thicknessMils: thickMils || 4.0,
        cuOz: 0,
        er: rl.er || 4.2,
        tanD: rl.tanD || 0.02,
      });
    }
  }

  return {
    format: 'kicad_pcb',
    copperCount,
    totalThicknessMm: Number(
      layers.reduce((acc, l) => acc + l.thicknessMils / MM_TO_MIL, 0).toFixed(3)
    ),
    layers,
  };
}

/**
 * Parse an IPC-2581 Rev B/C XML stackup (including our own exported IPC-2581C files!).
 */
export function parseIpc2581Stackup(xmlText) {
  if (!xmlText || typeof xmlText !== 'string' || !xmlText.includes('<')) {
    throw new Error('Invalid IPC-2581 XML input');
  }

  // Detect units from <CadHeader units="MILLIMETER|INCH|MICRON">
  const unitM = xmlText.match(/units="([^"]+)"/i);
  const unitStr = (unitM?.[1] || 'MILLIMETER').toUpperCase();
  const toMils = (val) => {
    if (unitStr.includes('INCH')) return val * 1000;
    if (unitStr.includes('MICRON')) return (val / 1000) * MM_TO_MIL;
    return val * MM_TO_MIL; // MILLIMETER default
  };

  // Extract Spec dielectric Er / Df map by spec name
  const specMap = {};
  const specRegex = /<Spec\s+name="([^"]+)"[^>]*>([\s\S]*?)<\/Spec>/gi;
  let sm;
  while ((sm = specRegex.exec(xmlText)) !== null) {
    const sName = sm[1];
    const body = sm[2];
    const erM = body.match(/type="DIELECTRIC_CONSTANT"[^>]*>(?:<Property\s+[^>]*?)?value="([0-9.]+)"/i)
      || body.match(/type="DIELECTRIC_CONSTANT"[^>]*value="([0-9.]+)"/i);
    const dfM = body.match(/type="LOSS_TANGENT"[^>]*>(?:<Property\s+[^>]*?)?value="([0-9.]+)"/i)
      || body.match(/type="LOSS_TANGENT"[^>]*value="([0-9.]+)"/i);
    specMap[sName] = {
      er: erM ? parseFloat(erM[1]) : 4.2,
      tanD: dfM ? parseFloat(dfM[1]) : 0.02,
    };
  }

  // Extract Layer function map (SIGNAL, PLANE, DIELCORE, DIELPREG, SOLDERMASK)
  const layerFnMap = {};
  const layerTagRegex = /<Layer\s+([^>]+)\/?>/gi;
  let lm;
  while ((lm = layerTagRegex.exec(xmlText)) !== null) {
    const attrs = lm[1];
    const nameM = attrs.match(/name="([^"]+)"/i);
    const fnM = attrs.match(/layerFunction="([^"]+)"/i);
    if (nameM && fnM) layerFnMap[nameM[1]] = fnM[1].toUpperCase();
  }

  // Extract <StackupLayer layerOrGroupRef="..." thickness="..." ...> (including child <SpecRef id="..."/>)
  const suLayerRegex = /<StackupLayer\s+([^>]+)(?:\/>|>([\s\S]*?)<\/StackupLayer>)/gi;
  const layers = [];
  let copperCount = 0;
  let sl;
  while ((sl = suLayerRegex.exec(xmlText)) !== null) {
    const attrs = sl[1];
    const innerBody = sl[2] || '';
    const refM = attrs.match(/layerOrGroupRef="([^"]+)"/i);
    const thickM = attrs.match(/thickness="([0-9.]+)"/i);
    const specRefAttr = attrs.match(/specRef="([^"]+)"/i);
    const specRefChild = innerBody.match(/<SpecRef\s+id="([^"]+)"/i);
    if (!refM) continue;
    const name = refM[1];
    const fn = layerFnMap[name] || '';
    if (fn.includes('MASK') || fn.includes('SILK') || fn.includes('PASTE')) continue;

    const thickMils = Number(toMils(thickM ? parseFloat(thickM[1]) : 0.035).toFixed(3));
    const specKey = specRefAttr?.[1] || specRefChild?.[1] || `SPEC_${name}`;
    const sp = specMap[specKey] || { er: 4.2, tanD: 0.02 };

    if (fn.includes('SIGNAL') || fn.includes('PLANE') || fn.includes('CONDUCTOR') || fn.includes('MIXED')) {
      copperCount++;
      layers.push({
        name,
        type: fn.includes('PLANE') ? 'Plane' : 'Signal',
        thicknessMils: thickMils || 1.378,
        cuOz: guessOzFromMils(thickMils || 1.378),
        er: 1,
        tanD: 0,
      });
    } else if (fn.includes('DIEL') || fn.includes('CORE') || fn.includes('PREG')) {
      const isCore = fn.includes('CORE');
      layers.push({
        name,
        type: isCore ? 'Core' : 'Prepreg',
        thicknessMils: thickMils || 4.0,
        cuOz: 0,
        er: sp.er,
        tanD: sp.tanD,
      });
    }
  }

  if (layers.length === 0) {
    throw new Error('No <StackupLayer> entries found in IPC-2581 XML');
  }

  return {
    format: 'ipc2581_xml',
    copperCount,
    totalThicknessMm: Number(
      layers.reduce((acc, l) => acc + l.thicknessMils / MM_TO_MIL, 0).toFixed(3)
    ),
    layers,
  };
}

/**
 * Auto-detect and parse either .kicad_pcb S-expression or IPC-2581 XML stackup
 */
export function parseExternalStackupFile(content, filename = '') {
  const fn = String(filename || '').toLowerCase();
  const trimmed = String(content || '').trim();
  if (fn.endsWith('.xml') || trimmed.startsWith('<?xml') || trimmed.includes('<IPC-2581')) {
    return parseIpc2581Stackup(trimmed);
  }
  if (fn.endsWith('.kicad_pcb') || trimmed.includes('(stackup')) {
    return parseKicadPcbStackup(trimmed);
  }
  throw new Error('Unsupported stackup file format. Expected .kicad_pcb or IPC-2581 .xml.');
}
