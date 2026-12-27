// ============================================================================
// EDA Stackup, DRC Rules & Materials BOM Exporters (v6.5)
// Pure deterministic generators producing standards-compliant files for:
//   1. IPC-2581 Rev C (.xml) — Cadence Allegro, Altium, Siemens, Ansys SIwave, KiCad
//   2. Altium Designer Layer Stack Manager (.stackupx XML)
//   3. KiCad 8/9/10 Stackup JSON + Board (stackup ...) S-Expression (.json / .txt)
//   4. KiCad 8/9/10 Custom Design Rules (.kicad_dru) — reverse-order compliant!
//   5. Stackup Materials BOM (.csv)
// ============================================================================
import { MIL_TO_MM } from '../units.js';

function escXml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

function sanitizeId(str) {
  return String(str ?? 'LAYER')
    .replace(/[^A-Za-z0-9_]+/g, '_')
    .replace(/^_+|_+$/g, '') || 'LAYER';
}

function deterministicGuid(seedIdx, tag) {
  const hex = (n, len) => ((n >>> 0).toString(16)).padStart(len, '0').slice(-len);
  let hash = 2166136261;
  const s = `${tag}-${seedIdx}`;
  for (let i = 0; i < s.length; i++) {
    hash ^= s.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return `${hex(hash, 8)}-${hex(seedIdx + 0x1000, 4)}-4${hex(hash ^ 0x5a5a, 3)}-a${hex(seedIdx * 313, 3)}-${hex(hash ^ 0xdeadbeef, 8)}${hex(seedIdx * 97, 4)}`;
}

/**
 * Normalize stackup layers from EXT-1 into canonical mm + mils layer records
 * flanked by Top and Bottom LPI Solder Mask layers.
 */
export function normalizeStackupForExport({
  layers = [],
  globalOpts = {},
  fabPreset = null,
  stackupResult = null,
  projectName = 'PCB_Stackup',
}) {
  const tgC = Number(fabPreset?.substrate?.tg ?? globalOpts?.tg ?? 150) || 150;
  const maskMm = Number(fabPreset?.solderMaskThicknessMm ?? 0.01524);
  const maskEr = Number(fabPreset?.solderMaskEr ?? 3.8);
  const finish = fabPreset?.finish || 'ENIG';
  const vendor = fabPreset?.vendor || 'Generic Fab';
  const code = fabPreset?.code || `${layers.filter((l) => l.type === 'Signal' || l.type === 'Plane').length}L-CUSTOM`;

  const body = layers.map((l, idx) => {
    const thicknessMils = Number(l.thicknessMils) || 1.4;
    const thicknessMm = Number((thicknessMils * MIL_TO_MM).toFixed(4));
    const isCu = l.type === 'Signal' || l.type === 'Plane';
    const cuOz = isCu ? Number(l.cuOz) || Number((thicknessMils / 1.378).toFixed(2)) : 0;
    return {
      seq: idx + 2,
      name: l.name || `Layer ${idx + 1}`,
      refId: sanitizeId(l.name || `LAYER_${idx + 1}`),
      type: l.type,
      isCopper: isCu,
      thicknessMm,
      thicknessMils: Number(thicknessMils.toFixed(3)),
      cuOz,
      er: isCu ? 1.0 : Number(l.er) || Number(globalOpts?.er) || 4.2,
      tanD: isCu ? 0.0 : Number(l.tanD) || Number(globalOpts?.df) || 0.018,
      tgC,
      material: l.material || (isCu ? 'ED Copper Foil (IPC-4562)' : globalOpts?.substrateId || 'FR-4'),
      construction: l.construction || (isCu ? `${cuOz} oz` : l.type),
      resinPct: Number(l.resinPct) || 0,
    };
  });

  const topMask = {
    seq: 1,
    name: 'Top Solder Mask',
    refId: 'SOLDERMASK_TOP',
    type: 'SolderMask',
    isCopper: false,
    thicknessMm: Number(maskMm.toFixed(4)),
    thicknessMils: Number((maskMm / MIL_TO_MM).toFixed(3)),
    cuOz: 0,
    er: maskEr,
    tanD: 0.025,
    tgC,
    material: 'LPI Solder Mask (IPC-SM-840)',
    construction: 'Green LPI',
    resinPct: 0,
  };

  const botMask = {
    ...topMask,
    seq: body.length + 2,
    name: 'Bottom Solder Mask',
    refId: 'SOLDERMASK_BOTTOM',
  };

  const allLayers = [topMask, ...body, botMask];
  const totalCuDielMm = Number(body.reduce((acc, l) => acc + l.thicknessMm, 0).toFixed(4));
  const totalOverallMm = Number(allLayers.reduce((acc, l) => acc + l.thicknessMm, 0).toFixed(4));
  const tolMm = Number((totalOverallMm * 0.1).toFixed(4));
  const copperCount = body.filter((l) => l.isCopper).length;

  return {
    projectName: sanitizeId(projectName),
    vendor,
    code,
    finish,
    tgC,
    copperCount,
    totalCuDielMm,
    totalOverallMm,
    tolMm,
    solvedImpedance: stackupResult?.solvedImpedance ?? null,
    targetImpedance: stackupResult?.targetImpedance ?? null,
    solvedWidthMm: stackupResult?.solvedWidthMils
      ? Number((stackupResult.solvedWidthMils * MIL_TO_MM).toFixed(4))
      : null,
    solvedSpacingMm: stackupResult?.solvedSpacingMils
      ? Number((stackupResult.solvedSpacingMils * MIL_TO_MM).toFixed(4))
      : null,
    lineType: stackupResult?.lineType || 'Microstrip',
    allLayers,
    bodyLayers: body,
  };
}

/**
 * 1. IPC-2581 Rev C XML Stackup Export (.xml)
 * Follows IPC-2581B/C §8.2.2 (<Content>, <CadHeader><Spec>, <CadData><Layer>, <Stackup><StackupGroup><StackupLayer>).
 */
export function exportIpc2581Xml(params) {
  const norm = normalizeStackupForExport(params);
  const cuIndices = norm.allLayers
    .map((l, idx) => (l.isCopper ? idx : -1))
    .filter((i) => i >= 0);
  const firstCuIdx = cuIndices[0] ?? 1;
  const lastCuIdx = cuIndices[cuIndices.length - 1] ?? norm.allLayers.length - 2;

  const layerRefLines = norm.allLayers
    .map((l) => `    <LayerRef name="${escXml(l.refId)}"/>`)
    .join('\n');

  const specBlocks = norm.allLayers
    .map((l) => {
      const matTag = l.isCopper ? 'Conductor' : 'Dielectric';
      const extra = l.isCopper
        ? `        <Conductor type="CONDUCTIVITY"><Property value="58000000" unit="SIEMENS_PER_METER"/></Conductor>`
        : [
            `        <Dielectric type="DIELECTRIC_CONSTANT"><Property value="${l.er.toFixed(4)}"/></Dielectric>`,
            `        <Dielectric type="LOSS_TANGENT"><Property value="${l.tanD.toFixed(5)}"/></Dielectric>`,
            `        <Thermal type="GLASS_TRANSITION_TEMP"><Property value="${l.tgC}" unit="CELSIUS"/></Thermal>`,
          ].join('\n');
      return [
        `      <Spec name="SPEC_${escXml(l.refId)}">`,
        `        <General type="MATERIAL"><Property text="${escXml(l.material)} (${escXml(l.construction)})"/></General>`,
        `        <General type="OTHER"><Property text="${matTag}"/></General>`,
        extra,
        `      </Spec>`,
      ].join('\n');
    })
    .join('\n');

  const layerDefs = norm.allLayers
    .map((l, idx) => {
      let fn = 'DIELPREG';
      let side = 'INTERNAL';
      let polarity = 'POSITIVE';
      if (l.type === 'SolderMask') {
        fn = 'SOLDERMASK';
        side = idx === 0 ? 'TOP' : 'BOTTOM';
      } else if (l.type === 'Signal') {
        fn = 'SIGNAL';
        side = idx === firstCuIdx ? 'TOP' : idx === lastCuIdx ? 'BOTTOM' : 'INTERNAL';
      } else if (l.type === 'Plane') {
        fn = 'PLANE';
        side = 'INTERNAL';
        polarity = 'NEGATIVE';
      } else if (l.type === 'Core') {
        fn = 'DIELCORE';
        side = 'INTERNAL';
      }
      return `      <Layer name="${escXml(l.refId)}" layerFunction="${fn}" side="${side}" polarity="${polarity}"/>`;
    })
    .join('\n');

  const stackupLayers = norm.allLayers
    .map((l) => {
      // IPC-4101 thickness tolerances: Prepreg ±15% (B-stage resin flow), Core/Cu/Mask ±10%
      const tolFrac = l.type === 'Prepreg' ? 0.15 : 0.10;
      const tolVal = (l.thicknessMm * tolFrac).toFixed(4);
      return [
        `          <StackupLayer layerOrGroupRef="${escXml(l.refId)}" thickness="${l.thicknessMm.toFixed(4)}" tolPlus="${tolVal}" tolMinus="${tolVal}" sequence="${l.seq}">`,
        `            <SpecRef id="SPEC_${escXml(l.refId)}"/>`,
        `          </StackupLayer>`,
      ].join('\n');
    })
    .join('\n');

  return `<?xml version="1.0" encoding="UTF-8"?>
<IPC-2581 revision="C" xmlns="http://webstds.ipc.org/2581">
  <Content roleRef="Owner">
    <FunctionMode mode="FABRICATION" level="1"/>
    <StepRef name="${escXml(norm.projectName)}"/>
${layerRefLines}
  </Content>
  <Ecad name="${escXml(norm.projectName)}">
    <CadHeader units="MILLIMETER">
${specBlocks}
    </CadHeader>
    <CadData>
${layerDefs}
      <Stackup name="${escXml(norm.code)}" overallThickness="${norm.totalOverallMm.toFixed(4)}" tolPlus="${norm.tolMm.toFixed(4)}" tolMinus="${norm.tolMm.toFixed(4)}" whereMeasured="MASK">
        <StackupGroup name="GROUP_PRIMARY" thickness="${norm.totalOverallMm.toFixed(4)}" tolPlus="${norm.tolMm.toFixed(4)}" tolMinus="${norm.tolMm.toFixed(4)}">
${stackupLayers}
        </StackupGroup>
      </Stackup>
    </CadData>
  </Ecad>
</IPC-2581>
`;
}

/**
 * 2. Altium Designer Layer Stackup XML (.stackupx)
 * Compatible with Altium Designer Layer Stack Manager -> File -> Load Stackup From File.
 */
export function exportAltiumStackupXml(params) {
  const norm = normalizeStackupForExport(params);
  const stackGuid = deterministicGuid(0, norm.code);
  const PREPREG_GUID = '1a79611a-039d-4d40-a204-53c26c50f8b5';
  const CORE_GUID = '2f295006-7836-41e6-8b5b-3b4fd492a31e';
  const MASK_GUID = '5a11d498-2f2e-4f88-a9b4-8150c6dc2c10';
  const SIGNAL_GUID = 'b2d7a4c0-15b2-4e79-b702-a3e8b92df001';
  const PLANE_GUID = 'c3e8b5d1-26c3-4f8a-c813-b4f9ca3ef002';

  const layerBlocks = norm.allLayers
    .map((l, idx) => {
      const guid = deterministicGuid(idx + 1, l.refId);
      const typeGuid =
        l.type === 'SolderMask'
          ? MASK_GUID
          : l.type === 'Signal'
          ? SIGNAL_GUID
          : l.type === 'Plane'
          ? PLANE_GUID
          : l.type === 'Core'
          ? CORE_GUID
          : PREPREG_GUID;

      const props = [
        `        <Property Name="Name" Type="String">${escXml(l.name)}</Property>`,
        `        <Property Name="LayerType" Type="String">${escXml(l.type)}</Property>`,
        `        <Property Name="Thickness" Type="DimValue" Dimension="Length">${l.thicknessMm.toFixed(4)}mm</Property>`,
        `        <Property Name="Material" Type="String">${escXml(l.material)}</Property>`,
        `        <Property Name="Material.Construction" Type="String">${escXml(l.construction)}</Property>`,
      ];

      if (l.isCopper) {
        props.push(
          `        <Property Name="CopperWeight" Type="DimValue" Dimension="Weight">${l.cuOz}oz</Property>`,
          `        <Property Name="CopperResistivity" Type="DimValue" Dimension="Resistivity">17.24nOhm*m</Property>`,
          `        <Property Name="RoughnessModel" Type="String">Modified Hammerstad (Rq=1.0um, RF=2.0)</Property>`
        );
      } else {
        props.push(
          `        <Property Name="DielectricConstant" Type="DimValue" Dimension="Dimensionless">${l.er.toFixed(4)}</Property>`,
          `        <Property Name="LossTangent" Type="DimensionlessValue">${l.tanD.toFixed(5)}</Property>`,
          `        <Property Name="Material.Frequency" Type="FrequencyValue">1GHz</Property>`,
          `        <Property Name="Material.GlassTransTemp" Type="DimValue" Dimension="Temperature">${l.tgC}C</Property>`
        );
        if (l.resinPct > 0) {
          props.push(`        <Property Name="Material.ResinContent" Type="String">${l.resinPct}%</Property>`);
        }
      }

      return [
        `      <Layer Id="${guid}" TypeId="${typeGuid}" Sequence="${l.seq}">`,
        ...props,
        `      </Layer>`,
      ].join('\n');
    })
    .join('\n');

  const impBlock =
    norm.targetImpedance && norm.solvedWidthMm
      ? `  <ImpedanceProfiles>
    <Profile Name="${escXml(norm.lineType)}_${Math.round(norm.targetImpedance)}Ohm">
      <Property Name="LineType" Type="String">${escXml(norm.lineType)}</Property>
      <Property Name="TargetImpedance" Type="DimValue" Dimension="Impedance">${Number(norm.targetImpedance).toFixed(2)}Ohm</Property>
      <Property Name="SolvedImpedance" Type="DimValue" Dimension="Impedance">${Number(norm.solvedImpedance ?? norm.targetImpedance).toFixed(2)}Ohm</Property>
      <Property Name="TraceWidth" Type="DimValue" Dimension="Length">${norm.solvedWidthMm.toFixed(4)}mm</Property>
      ${norm.solvedSpacingMm ? `<Property Name="PairGap" Type="DimValue" Dimension="Length">${norm.solvedSpacingMm.toFixed(4)}mm</Property>` : ''}
    </Profile>
  </ImpedanceProfiles>`
      : '';

  return `<?xml version="1.0" encoding="utf-8"?>
<LayerStackup Version="2.0" Id="${stackGuid}" Name="${escXml(norm.code)}" Vendor="${escXml(norm.vendor)}" SurfaceFinish="${escXml(norm.finish)}">
  <Summary OverallThicknessMm="${norm.totalOverallMm.toFixed(4)}" CopperLayerCount="${norm.copperCount}" ToleranceMm="${norm.tolMm.toFixed(4)}"/>
  <Layers>
${layerBlocks}
  </Layers>
${impBlock}
</LayerStackup>
`;
}

/**
 * 3. KiCad 8/9/10 Stackup JSON + Board S-Expression Snippet
 */
export function exportKiCadStackupJson(params) {
  const norm = normalizeStackupForExport(params);
  let cuIdx = 0;
  let dielIdx = 0;

  const sexpLines = ['(stackup'];
  const jsonLayers = norm.allLayers.map((l) => {
    let kicadName = l.name;
    let kicadType = 'prepreg';
    if (l.refId === 'SOLDERMASK_TOP') {
      kicadName = 'F.Mask';
      kicadType = 'Top Solder Mask';
    } else if (l.refId === 'SOLDERMASK_BOTTOM') {
      kicadName = 'B.Mask';
      kicadType = 'Bottom Solder Mask';
    } else if (l.isCopper) {
      cuIdx++;
      if (cuIdx === 1) kicadName = 'F.Cu';
      else if (cuIdx === norm.copperCount) kicadName = 'B.Cu';
      else kicadName = `In${cuIdx - 1}.Cu`;
      kicadType = 'copper';
    } else {
      dielIdx++;
      kicadName = `dielectric ${dielIdx}`;
      kicadType = l.type === 'Core' ? 'core' : 'prepreg';
    }

    if (kicadType === 'copper') {
      sexpLines.push(`  (layer "${kicadName}" (type "copper") (thickness ${l.thicknessMm.toFixed(4)}))`);
    } else {
      sexpLines.push(
        `  (layer "${kicadName}" (type "${kicadType}") (thickness ${l.thicknessMm.toFixed(4)}) (material "${l.material}") (epsilon_r ${l.er.toFixed(3)}) (loss_tangent ${l.tanD.toFixed(4)}))`
      );
    }

    return {
      kicad_layer: kicadName,
      display_name: l.name,
      type: kicadType,
      thickness_mm: l.thicknessMm,
      thickness_mils: l.thicknessMils,
      copper_oz: l.cuOz,
      material: l.material,
      construction: l.construction,
      epsilon_r: l.er,
      loss_tangent: l.tanD,
    };
  });
  sexpLines.push(`  (copper_finish "${norm.finish}")`);
  sexpLines.push('  (dielectric_constraints yes)');
  sexpLines.push(')');

  return JSON.stringify(
    {
      format: 'kicad-stackup-v1',
      generator: 'PCB Engineering Toolkit 3D v6.5',
      vendor: norm.vendor,
      stackup_code: norm.code,
      copper_layers: norm.copperCount,
      overall_thickness_mm: norm.totalOverallMm,
      copper_finish: norm.finish,
      layers: jsonLayers,
      kicad_pcb_sexpr_snippet: sexpLines.join('\n'),
    },
    null,
    2
  );
}

/**
 * 4. KiCad 8/9/10 Custom Design Rules (.kicad_dru)
 * NOTE: KiCad evaluates `.kicad_dru` in REVERSE file order (last matching rule wins!),
 * so general board-wide fab floors are written FIRST and specific netclass overrides LAST.
 */
export function exportKiCadDru({
  fabPreset = null,
  stackupResult = null,
  iecResult = null,
}) {
  const dfm = fabPreset?.dfm || {
    minTraceWidthMm: 0.10,
    minTraceSpaceMm: 0.10,
    minDrillMm: 0.20,
    recommendedDrillMm: 0.25,
    minViaPadMm: 0.45,
    minAnnularRingMm: 0.125,
    minMaskWebMm: 0.10,
    edgeClearanceOuterMm: 0.30,
    edgeClearanceInnerMm: 0.40,
  };
  const label = fabPreset ? `${fabPreset.vendor} ${fabPreset.code}` : 'Custom PCB Stackup';

  const lines = [
    '(version 1)',
    `# Auto-generated by PCB Engineering Toolkit 3D v6.5 — Profile: ${label}`,
    '# KiCad evaluates .kicad_dru from BOTTOM to TOP (last matching rule wins).',
    '',
    '# 1. Board-wide Fabricator Minimums (General Floor)',
    `(rule "Fab Min Track Width"`,
    `  (condition "A.Type == 'Track'")`,
    `  (constraint track_width (min ${dfm.minTraceWidthMm.toFixed(3)}mm)))`,
    '',
    `(rule "Fab Min Copper Clearance"`,
    `  (constraint clearance (min ${dfm.minTraceSpaceMm.toFixed(3)}mm)))`,
    '',
    `(rule "Fab Min Via Drill & Pad"`,
    `  (condition "A.Type == 'Via'")`,
    `  (constraint hole_size (min ${dfm.minDrillMm.toFixed(3)}mm))`,
    `  (constraint via_diameter (min ${dfm.minViaPadMm.toFixed(3)}mm))`,
    `  (constraint annular_width (min ${dfm.minAnnularRingMm.toFixed(3)}mm)))`,
    '',
    `(rule "Fab Routed Edge Clearance (Outer)"`,
    `  (layer outer)`,
    `  (condition "A.Type == 'Track' || A.Type == 'Pad' || A.Type == 'Zone'")`,
    `  (constraint edge_clearance (min ${dfm.edgeClearanceOuterMm.toFixed(3)}mm)))`,
    '',
    `(rule "Fab Routed Edge Clearance (Inner)"`,
    `  (layer inner)`,
    `  (condition "A.Type == 'Track' || A.Type == 'Pad' || A.Type == 'Zone'")`,
    `  (constraint edge_clearance (min ${dfm.edgeClearanceInnerMm.toFixed(3)}mm)))`,
  ];

  if (stackupResult?.solvedWidthMils) {
    const wMm = (stackupResult.solvedWidthMils * MIL_TO_MM).toFixed(3);
    const sMm = stackupResult.solvedSpacingMils
      ? (stackupResult.solvedSpacingMils * MIL_TO_MM).toFixed(3)
      : null;
    const zTag = Math.round(stackupResult.targetImpedance || 50);
    lines.push(
      '',
      `# 2. Controlled-Impedance Netclass (${stackupResult.lineType} @ ${zTag} Ohm)`,
      `(rule "Impedance_${zTag}Ohm_Width"`,
      `  (condition "A.hasNetclass('IMP_${zTag}OHM') && A.Type == 'Track'")`,
      `  (constraint track_width (min ${wMm}mm) (opt ${wMm}mm) (max ${(Number(wMm) * 1.05).toFixed(3)}mm)))`
    );
    if (stackupResult.isDiff && sMm) {
      lines.push(
        `(rule "Impedance_${zTag}Ohm_DiffGap"`,
        `  (condition "A.hasNetclass('IMP_${zTag}OHM')")`,
        `  (constraint diff_pair_gap (min ${sMm}mm) (opt ${sMm}mm)))`
      );
    }
  }

  if (iecResult?.requiredClearanceMm && iecResult?.requiredCreepageMm) {
    lines.push(
      '',
      `# 3. High-Voltage Safety Override (${iecResult.standardMode} · ${iecResult.insulationType} · ${iecResult.workingVoltageVrms} Vrms)`,
      `(rule "IEC_HV_Clearance_And_Creepage"`,
      `  (condition "A.hasNetclass('HV_PRIMARY') && !B.hasNetclass('HV_PRIMARY')")`,
      `  (constraint clearance (min ${iecResult.requiredClearanceMm.toFixed(2)}mm))`,
      `  (constraint creepage (min ${iecResult.requiredCreepageMm.toFixed(2)}mm)))`
    );
  }

  return lines.join('\n') + '\n';
}

/**
 * 5. Stackup Materials BOM (.csv)
 */
export function exportStackupBomCsv(params) {
  const norm = normalizeStackupForExport(params);
  const header = [
    'Seq',
    'Layer_Name',
    'Type',
    'Material',
    'Construction',
    'Thickness_mm',
    'Thickness_mils',
    'Copper_oz',
    'Dk_Er',
    'Df_tanD',
    'Tg_C',
    'Fab_Vendor',
    'Stackup_Code',
  ].join(',');

  const rows = norm.allLayers.map((l) =>
    [
      l.seq,
      `"${l.name}"`,
      l.type,
      `"${l.material}"`,
      `"${l.construction}"`,
      l.thicknessMm.toFixed(4),
      l.thicknessMils.toFixed(3),
      l.cuOz,
      l.isCopper ? '' : l.er.toFixed(3),
      l.isCopper ? '' : l.tanD.toFixed(4),
      l.isCopper ? '' : l.tgC,
      `"${norm.vendor}"`,
      `"${norm.code}"`,
    ].join(',')
  );

  return [header, ...rows].join('\n') + '\n';
}
