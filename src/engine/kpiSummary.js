// ============================================================================
// SMTInsider KPI Summary & Engineering Action List Extractor (All 19 Modules)
// Maps live calculation outputs into Hero KPI cards, 6 compact metric tiles,
// and contextual PASS / WARN / INFO engineering review actions.
// ============================================================================
import {
  formatNum,
  largeLenUnit,
  smallLenUnit,
  toDisplayLargeLen,
  toDisplaySmallLen,
} from './units.js';

function releaseSignalFromStatus(status, statusText) {
  if (status === 'critical') {
    return {
      signal: 'CRITICAL LIMIT',
      tone: 'red',
      note: statusText || 'Design exceeds electrical or thermal safety margin.',
    };
  }
  if (status === 'warn') {
    return {
      signal: 'ENGINEERING REVIEW',
      tone: 'amber',
      note: statusText || 'Review thermal, SI, or fabrication margin before release.',
    };
  }
  return {
    signal: 'PRE-CHECK OK',
    tone: 'green',
    note: statusText || 'Pre-check passed; confirm with PCB fabricator field solver / coupon.',
  };
}

export function buildModuleKpiSummary(mod, inputs, res, globalOpts, sep = '.') {
  if (!mod || !res) return null;
  const f = (v, d = 3) => formatNum(v, d, sep);
  const sU = smallLenUnit(globalOpts.units);
  const lU = largeLenUnit(globalOpts.units);
  const dSmall = (mils) => toDisplaySmallLen(mils, globalOpts.units);
  const dLarge = (inches) => toDisplayLargeLen(inches, globalOpts.units);
  const release = releaseSignalFromStatus(res.status, res.statusText);

  const actions = [];
  if (res.status === 'ok') {
    actions.push({
      level: 'PASS',
      title: `${mod.tabLabel} within nominal engineering envelope`,
      detail: `${res.statusText}. Confirm final stack-up tolerances against fabricator capability and ${mod.standard}.`,
    });
  } else if (res.status === 'warn') {
    actions.push({
      level: 'WARN',
      title: 'Margin requires engineering review',
      detail: `${res.statusText}. Evaluate geometry, copper weight, or stack-up margin before fabrication release.`,
    });
  } else {
    actions.push({
      level: 'WARN',
      title: 'Critical engineering limit exceeded',
      detail: `${res.statusText}. Corrective layout, cooling, or dielectric adjustment is required prior to release.`,
    });
  }
  actions.push({
    level: 'INFO',
    title: `Active stack-up & standard (${mod.standard})`,
    detail: `Substrate ${globalOpts.substrateId} (Dk = ${f(globalOpts.er, 2)}, Tg = ${globalOpts.tg}°C), Ambient ${globalOpts.ambientTempC}°C, ΔT budget ${globalOpts.tempRiseC}°C, Units: ${globalOpts.units}.`,
  });

  switch (mod.id) {
    case 'via-properties': {
      if (res.propertyMode === 'Via Stub Length' && res.stubLengthMils > 0.1 && res.stubResonanceGHz < 12) {
        actions.unshift({
          level: 'WARN',
          title: 'Low via stub λ/4 resonance detected',
          detail: `Stub resonance at ${f(res.stubResonanceGHz, 2)} GHz may notch high-speed serial links. Consider back-drilling or blind/buried vias.`,
        });
      }
      return {
        release,
        primary: {
          label: 'CALCULATED VIA Z0',
          value: `${f(res.viaImpedanceOhms, 2)} Ω`,
          note: `${res.layerSet} · C=${f(res.viaCapacitancePf, 4)} pF · L=${f(res.viaInductanceNh, 4)} nH`,
        },
        secondary: {
          label: 'CURRENT CAPACITY',
          value: `${f(res.viaCurrentAmps, 4)} A`,
          note: `IPC-2152 @ ΔT=${globalOpts.tempRiseC}°C · J=${f(res.currentDensityAMil2, 4)} A/mil²`,
        },
        metrics: [
          { label: 'VIA AR', value: `${f(res.aspectRatio, 2)}:1`, note: 'Depth / drill', tone: res.aspectRatio > 10 ? 'amber' : 'green' },
          { label: 'VIA R', value: `${f(res.viaDcResistanceOhms * 1000, 3)} mΩ`, note: 'DC barrel estimate' },
          { label: 'VIA L', value: `${f(res.viaInductanceNh, 4)} nH`, note: 'Inductance approx.' },
          {
            label: 'STUB λ/4',
            value: res.stubLengthMils > 0.1 ? `${f(res.stubResonanceGHz, 1)} GHz` : 'No Stub',
            note: `Stub ${f(dSmall(res.stubLengthMils), 1)} ${sU}`,
          },
          { label: 'F_RES', value: `${f(res.resonantFreqMHz, 1)} MHz`, note: `Step ${f(res.stepResponsePs, 2)} ps` },
          { label: 'R_TH ARRAY', value: `${f(res.thermalResistancePerArrayCW, 1)} °C/W`, note: `${res.viaCount}× parallel vias` },
        ],
        actions,
      };
    }

    case 'bandwidth':
      return {
        release,
        primary: {
          label: 'SIGNAL BANDWIDTH',
          value: `${f(res.bandwidthMHz, 2)} MHz`,
          note: `IPC-2251 knee (0.35 / tr) · ${res.circuit}`,
        },
        secondary: {
          label: 'IPC MAX LENGTH',
          value: `${f(dLarge(res.maxLengthIpcInches), 4)} ${lU}`,
          note: `Sr=${res.srFactor} · Freq max ${f(dLarge(res.maxLengthFreqInches), 4)} ${lU}`,
        },
        metrics: [
          { label: 'PROP SPEED', value: `${f(res.propagationSpeedMs / 1e6, 2)} Mm/s`, note: 'c / √Er' },
          { label: 'PROP DELAY', value: `${f(res.tpdPsPerIn, 2)} ps/in`, note: `${f(res.tpdPsPerIn / 25.4, 2)} ps/mm` },
          { label: 'FULL λ (AIR)', value: `${f(dLarge(res.fullWavelengthAirInches), 3)} ${lU}`, note: 'Free-space λ' },
          { label: 'EFF. DK', value: f(res.erEff, 4), note: res.circuit },
          { label: 'DIVIDER', value: `λ / ${res.lambdaDivisor}`, note: 'Frequency domain' },
          { label: 'BOARD λ', value: `${f(dLarge(res.wavelengthInBoardInches), 3)} ${lU}`, note: `Dk ${f(globalOpts.er, 2)}` },
        ],
        actions,
      };

    case 'conductor-impedance':
      return {
        release,
        primary: {
          label: 'CALCULATED IMPEDANCE',
          value: `${f(res.z0, 2)} Ω`,
          note: `${res.topology} · Target ${f(res.targetZ0, 1)} Ω`,
        },
        secondary: {
          label: 'EFF. DK (ER_EFF)',
          value: f(res.erEff, 4),
          note: `IPC-2141 ref ${f(res.z0Ipc2141, 2)} Ω · Cu ${f(dSmall(res.copperThicknessMils), 2)} ${sU}`,
        },
        metrics: [
          { label: 'TARGET ΔZ', value: `${res.mismatchPct >= 0 ? '+' : ''}${f(res.mismatchPct, 2)}%`, note: 'vs target Z0', tone: Math.abs(res.mismatchPct) <= 10 ? 'green' : 'amber' },
          { label: 'PROP DELAY', value: `${f(res.tpdPsPerIn, 1)} ps/in`, note: `${f(res.tpdPsPerMm, 2)} ps/mm` },
          { label: 'L / INCH', value: `${f(res.lNhPerIn, 2)} nH/in`, note: `${f(res.lNhPerMm, 3)} nH/mm` },
          { label: 'C / INCH', value: `${f(res.cPfPerIn, 2)} pF/in`, note: `${f(res.cPfPerMm, 3)} pF/mm` },
          { label: 'TRACE W', value: `${f(dSmall(inputs.widthMils), 2)} ${sU}`, note: `H = ${f(dSmall(inputs.heightMils), 2)} ${sU}` },
          { label: 'VP SPEED', value: `${f(res.vpMs / 1e6, 2)} Mm/s`, note: 'Phase velocity' },
        ],
        actions,
      };

    case 'conductor-properties':
      return {
        release,
        primary: {
          label: 'MAX CURRENT (IPC-2152)',
          value: `${f(res.maxCurrentAmps, 3)} A`,
          note: `Applied ${f(inputs.currentAmps, 2)} A · ${globalOpts.conductorLayer}`,
        },
        secondary: {
          label: 'DC / AC RESISTANCE',
          value: `${f(res.rDcOhms * 1000, 2)} mΩ`,
          note: `AC R = ${f(res.rAcOhms * 1000, 2)} mΩ (×${f(res.acDcRatio, 2)} @ ${inputs.freqMHz} MHz)`,
        },
        metrics: [
          { label: 'SKIN DEPTH δ', value: `${f(res.skinDepthUm, 2)} µm`, note: `${f(res.skinDepthMils, 3)} mils` },
          { label: 'VOLTAGE DROP', value: `${f(res.voltageDropMv, 2)} mV`, note: `At ${inputs.currentAmps} A load` },
          { label: 'POWER LOSS', value: `${f(res.powerLossW, 4)} W`, note: 'I²R dissipation' },
          { label: 'CROSS AREA', value: `${f(res.areaSqMils, 2)} mil²`, note: `${f(res.areaMm2, 4)} mm²` },
          { label: 'TRACE L / C', value: `${f(res.indNh, 1)} nH`, note: `C = ${f(res.capTotalPf, 2)} pF` },
          { label: 'COPPER TEMP', value: `${f(res.conductorTempC, 1)} °C`, note: `ΔT = +${f(res.actualTempRiseC, 1)}°C`, tone: res.conductorTempC > globalOpts.tg ? 'red' : 'green' },
        ],
        actions,
      };

    case 'differential-pairs':
      return {
        release,
        primary: {
          label: 'DIFFERENTIAL Z_DIFF',
          value: `${f(res.zDiff, 2)} Ω`,
          note: `Target ${res.targetZdiff} Ω (${res.mismatchPct >= 0 ? '+' : ''}${f(res.mismatchPct, 1)}%) · ${res.topology}`,
        },
        secondary: {
          label: 'COUPLING FACTOR k',
          value: `${f(res.couplingK * 100, 1)}%`,
          note: `Z_odd ${f(res.zOdd, 2)} Ω · Z_even ${f(res.zEven, 2)} Ω`,
        },
        metrics: [
          { label: 'Z_ODD', value: `${f(res.zOdd, 2)} Ω`, note: 'Zdiff / 2' },
          { label: 'Z_EVEN', value: `${f(res.zEven, 2)} Ω`, note: 'Even-mode Z' },
          { label: 'Z_COMMON', value: `${f(res.zCommon, 2)} Ω`, note: 'Zeven / 2' },
          { label: 'NEXT', value: `${f(res.nextMv, 1)} mV`, note: `${f(res.nextDb, 1)} dB (${f(res.nextPct, 2)}%)` },
          { label: 'FEXT', value: `${f(res.fextMv, 1)} mV`, note: `${f(res.fextDb, 1)} dB (${f(res.fextPct, 2)}%)` },
          { label: 'EFF. DK', value: f(res.erEff, 3), note: `tpd ${f(res.tpdPsPerIn, 1)} ps/in` },
        ],
        actions,
      };

    case 'er-effective':
      return {
        release,
        primary: {
          label: 'ER EFFECTIVE (DISPERSION)',
          value: f(res.erEff, 4),
          note: `Hammerstad–Jensen + Kirschning–Jansen @ ${res.freqMHz} MHz`,
        },
        secondary: {
          label: 'MICROSTRIP Z0',
          value: `${f(res.z0Ohms, 2)} Ω`,
          note: `Static Er ${f(res.erEffStatic, 4)} · Dispersion +${f(res.dispersionDeltaPct, 3)}%`,
        },
        metrics: [
          { label: 'BULK DK', value: f(res.erBulk, 2), note: globalOpts.substrateId },
          { label: 'IPC-2141 ER', value: f(res.erEffIpc2141, 4), note: 'Simplified fit' },
          { label: 'TRACE W', value: `${f(dSmall(res.widthMils), 2)} ${sU}`, note: 'Width' },
          { label: 'HEIGHT H', value: `${f(dSmall(res.heightMils), 2)} ${sU}`, note: 'Dielectric H' },
          { label: 'TOTAL CU T', value: `${f(dSmall(res.totalCopperMils), 2)} ${sU}`, note: 'Base + plating' },
          { label: 'FREQ', value: `${f(res.freqMHz, 1)} MHz`, note: 'Dispersion point' },
        ],
        actions,
      };

    case 'wavelength':
      return {
        release,
        primary: {
          label: 'EFFECTIVE WAVELENGTH λ',
          value: `${f(dLarge(res.lambdaEffIn), 4)} ${lU}`,
          note: `Er_eff = ${f(res.erUsed, 4)} @ ${res.freqVal} ${res.freqUnit}`,
        },
        secondary: {
          label: 'QUARTER WAVE λ/4',
          value: `${f(dSmall(res.quarterWaveMils), 1)} ${sU}`,
          note: `${f(res.quarterWaveMm, 2)} mm · Matching / stub resonance`,
        },
        metrics: [
          { label: 'FREE SPACE λ0', value: `${f(dLarge(res.lambda0In), 4)} ${lU}`, note: 'In air / vacuum' },
          { label: 'HALF WAVE λ/2', value: `${f(res.halfWaveMm, 2)} mm`, note: 'Resonator length' },
          { label: 'λ/10 LUMPED', value: `${f(res.tenthWaveMm, 2)} mm`, note: 'Lumped threshold' },
          { label: 'VELOCITY VF', value: `${f(res.velocityFactor * 100, 1)}%`, note: '1 / √Er' },
          { label: 'ELEC. LENGTH', value: `${f(res.electricalLengthDeg, 1)}°`, note: `${f(res.electricalLengthRad, 3)} rad` },
          { label: `TARGET ${res.targetDeg}°`, value: `${f(dLarge(res.targetLenIn), 3)} ${lU}`, note: `${f(res.targetLenMm, 2)} mm` },
        ],
        actions,
      };

    case 'padstack':
      return {
        release,
        primary: {
          label: 'RECOMMENDED PAD OD',
          value: `${f(dSmall(res.padDiamMils), 2)} ${sU}`,
          note: `${res.densityLevel} · Drill ${f(dSmall(res.drillSizeMils), 2)} ${sU}`,
        },
        secondary: {
          label: 'ANNULAR RING',
          value: `${f(dSmall(res.actualAnnularRingMils), 2)} ${sU}`,
          note: `Min IPC spec ${f(dSmall(res.minAnnularRingSpecMils), 2)} ${sU}`,
        },
        metrics: [
          { label: 'FINISHED HOLE', value: `${f(dSmall(res.finishedHoleMils), 2)} ${sU}`, note: res.holeType },
          { label: 'FAB DRILL', value: `${f(dSmall(res.drillSizeMils), 2)} ${sU}`, note: 'Pre-plating tool' },
          { label: 'ANTIPAD OD', value: `${f(dSmall(res.antipadDiamMils), 2)} ${sU}`, note: 'Plane clearance' },
          { label: 'SOLDER MASK', value: `${f(dSmall(res.solderMaskOpeningMils), 2)} ${sU}`, note: `+${f(dSmall(res.solderMaskExpMils), 1)} exp.` },
          { label: 'ASPECT RATIO', value: `${f(res.aspectRatio, 2)}:1`, note: 'Thickness / drill', tone: res.aspectRatio > 10 ? 'amber' : 'green' },
          { label: 'THERMAL CAP', value: `${f(res.spokeCurrentCapAmps, 2)} A`, note: `${res.thermalSpokes}× spokes` },
        ],
        actions,
      };

    case 'mechanical':
      return {
        release,
        primary: {
          label: 'TOTAL BOARD THICKNESS',
          value: `${f(dSmall(res.totalThicknessMils), 2)} ${sU}`,
          note: `${res.layerCount}-Layer Stackup · ±${f(dSmall(res.thicknessTolMils), 2)} ${sU} (±${res.thicknessTolPct}%)`,
        },
        secondary: {
          label: 'ESTIMATED MASS',
          value: `${f(res.totalMassG, 2)} g`,
          note: `Cu ${f(res.copperMassG, 2)} g · FR-4 ${f(res.fr4MassG, 2)} g (${f(res.totalMassOz, 2)} oz)`,
        },
        metrics: [
          { label: 'LAYER COUNT', value: `${res.layerCount} L`, note: `${res.stackupLayers.length} stack items` },
          { label: 'ASPECT RATIO', value: `${f(res.aspectRatio, 2)}:1`, note: `Min drill ${f(dSmall(res.minDrillMils), 1)} ${sU}`, tone: res.aspectRatio > 9 ? 'amber' : 'green' },
          { label: 'TOTAL COPPER', value: `${f(dSmall(res.totalCopperMils), 2)} ${sU}`, note: `Dielectric ${f(dSmall(res.dielectricMils), 1)} ${sU}` },
          { label: 'BOARD AREA', value: `${f(res.areaSqIn, 2)} in²`, note: `${f(res.areaCm2, 1)} cm²` },
          { label: 'MAX BOW/TWIST', value: `${f(dSmall(res.maxBowTwistMils), 2)} ${sU}`, note: '0.75% IPC-6012' },
          { label: 'PTH DRILL TOL', value: `±${f(dSmall(res.drillTolPthMils), 2)} ${sU}`, note: `NPTH ±${f(dSmall(res.drillTolNpthMils), 2)}` },
        ],
        actions,
      };

    case 'min-spacing':
      return {
        release,
        primary: {
          label: 'REQUIRED CLEARANCE',
          value: `${f(dSmall(res.minMils), 2)} ${sU}`,
          note: `${res.standard} · Category ${res.category} @ ${res.voltage} Vpk`,
        },
        secondary: {
          label: 'RECOMMENDED (+25%)',
          value: `${f(dSmall(res.recommendedMils), 2)} ${sU}`,
          note: `${f(res.recommendedMm, 3)} mm · Altitude ${res.altitudeM} m`,
        },
        metrics: [
          { label: 'ACTUAL GAP', value: `${f(dSmall(res.actualSpacingMils), 2)} ${sU}`, note: `${f(res.actualSpacingMm, 3)} mm` },
          { label: 'SAFETY MARGIN', value: `${res.marginPct >= 0 ? '+' : ''}${f(res.marginPct, 1)}%`, note: 'Actual vs IPC min', tone: res.marginPct >= 0 ? 'green' : 'red' },
          { label: 'MIN SPACING', value: `${f(res.minMm, 3)} mm`, note: 'Metric limit' },
          { label: 'E-FIELD', value: `${f(res.eFieldKvPerMm, 3)} kV/mm`, note: `${f(res.eFieldVPerMil, 2)} V/mil` },
          { label: 'PEAK VOLTAGE', value: `${f(res.voltage, 1)} V`, note: 'Working peak' },
          { label: 'ALTITUDE', value: `${res.altitudeM} m`, note: 'Paschen check' },
        ],
        actions,
      };

    case 'pdn':
      return {
        release,
        primary: {
          label: 'TARGET PDN IMPEDANCE',
          value: `${f(res.targetImpedanceOhms, 4)} Ω`,
          note: `${res.voltageRail}V · ±${res.maxRipplePct}% ripple · ΔI = ${f(res.iTransient, 2)} A`,
        },
        secondary: {
          label: 'PLANE CAPACITANCE',
          value: `${f(res.totalPlaneCapPf, 2)} pF`,
          note: res.isDc
            ? 'DC Open Circuit (Xc = ∞)'
            : `Xc = ${f(res.capacitiveReactanceOhms, 4)} Ω @ ${res.freqMHz} MHz`,
        },
        metrics: [
          { label: 'ALLOWED RIPPLE', value: `${f(res.vRipple * 1000, 1)} mV`, note: 'Peak rail droop' },
          { label: 'MAX OPT |Z|', value: `${f(res.maxOptZ * 1000, 2)} mΩ`, note: 'Decoupled peak', tone: res.maxOptZ <= res.targetImpedanceOhms ? 'green' : 'amber' },
          { label: 'PLANE L', value: `${f(res.planeIndPh, 1)} pH`, note: 'Spreading inductance' },
          { label: 'CAVITY RES', value: `${f(res.firstCavityResMHz, 0)} MHz`, note: '1st plane mode' },
          { label: 'DECOUPLING', value: `${res.bulkCapCount}B / ${res.mlccCapCount}M`, note: 'Bulk / MLCC caps' },
          { label: 'PLANE GAP', value: `${f(dSmall(res.planeDistanceMils), 2)} ${sU}`, note: `Area ${res.planeAreaSqIn} in²` },
        ],
        actions,
      };

    case 'fusing-current':
      return {
        release,
        primary: {
          label: 'FUSING CURRENT (ONDERDONK)',
          value: `${f(res.fusingCurrentAmps, 4)} A`,
          note: `t = ${res.timeSeconds} s · Etch ${res.etchFactor}:1 · Mult ×${res.multiplier}`,
        },
        secondary: {
          label: 'CROSS-SECTION AREA',
          value: `${f(res.crossSectionSqMils, 2)} mil²`,
          note: `${f(res.crossSectionCircularMils, 2)} cmil · Cu T=${f(res.totalCopperMils, 2)} mils`,
        },
        metrics: [
          { label: 'MELTING TEMP', value: `${f(res.meltingTempC, 2)} °C`, note: 'Copper liquidus' },
          { label: 'TEST CURRENT', value: `${f(res.testCurrentAmps, 2)} A`, note: '3D fuse load' },
          { label: 'STRESS RATIO', value: `${f(res.stressRatio * 100, 1)}%`, note: 'Itest / Ifuse', tone: res.stressRatio >= 1 ? 'red' : res.stressRatio > 0.7 ? 'amber' : 'green' },
          {
            label: 'TIME TO FUSE',
            value: Number.isFinite(res.timeToFuseSec) ? `${f(res.timeToFuseSec, 2)} s` : '∞ (No Load)',
            note: 'At test current',
          },
          { label: 'EST. CU TEMP', value: `${f(res.estimatedTempC, 0)} °C`, note: 'Peak pulse temp' },
          { label: 'TOP WIDTH', value: `${f(dSmall(res.topWidthMils), 2)} ${sU}`, note: `Base ${f(dSmall(res.widthMils), 2)} ${sU}` },
        ],
        actions,
      };

    case 'thermal':
      return {
        release,
        primary: {
          label: 'JUNCTION TEMP T_J',
          value: `${f(res.junctionTempC, 1)} °C`,
          note: `Max limit ${res.maxTjC}°C · Cooling: ${res.coolingMode}`,
        },
        secondary: {
          label: 'TOTAL R_TH (J-A)',
          value: `${f(res.rJaTotalCW, 2)} °C/W`,
          note: `Power ${f(res.powerW, 2)} W · ΔT = +${f(res.tempRiseTotalC, 1)}°C`,
        },
        metrics: [
          { label: 'BOARD TEMP', value: `${f(res.boardTempC, 1)} °C`, note: `Substrate Tg ${globalOpts.tg}°C` },
          { label: 'COPPER PAD T', value: `${f(res.copperTempC, 1)} °C`, note: 'Under package' },
          {
            label: 'VIA ARRAY R_TH',
            value: Number.isFinite(res.rViaArrayCW) ? `${f(res.rViaArrayCW, 2)} °C/W` : 'No Vias',
            note: `${res.viaCount}× thermal vias`,
          },
          { label: 'CONVECTION h', value: `${f(res.hTotal, 1)} W/m²K`, note: `Conv ${f(res.hConv, 1)} + Rad ${f(res.hRad, 1)}` },
          { label: 'SPREADING R', value: `${f(res.rSpreadingCW, 1)} °C/W`, note: 'Copper plane' },
          { label: 'MARGIN TO MAX', value: `${f(res.maxTjC - res.junctionTempC, 1)} °C`, note: 'Thermal headroom', tone: res.junctionTempC > res.maxTjC ? 'red' : 'green' },
        ],
        actions,
      };

    case 'embedded-resistors':
      return {
        release,
        primary: {
          label: 'CALCULATED RESISTANCE',
          value: `${f(res.ohms, 3)} Ω`,
          note: `${res.processType} · ${res.sheetRes} Ω/□`,
        },
        secondary: {
          label: 'ELEMENT AREA',
          value: `${f(res.areaSqMils, 2)} mil²`,
          note: `${f(res.areaMm2, 3)} mm² · ${f(res.squares, 2)} squares`,
        },
        metrics: [
          { label: 'SHEET R', value: `${f(res.sheetRes, 1)} Ω/□`, note: 'Film resistivity' },
          { label: 'SQUARES', value: f(res.squares, 3), note: 'Effective L / W' },
          { label: 'MAX POWER', value: `${f(res.maxPowerW * 1000, 1)} mW`, note: `${f(res.maxPowerW, 4)} W rating` },
          { label: 'ASPECT RATIO', value: `${f(res.aspectRatio, 2)}:1`, note: 'Geometry ratio' },
          {
            label: res.processType === 'Embedded Annular Resistor' ? 'OUTER OD' : 'LENGTH',
            value: `${f(dSmall(res.processType === 'Embedded Annular Resistor' ? res.outerDiamMils : res.lengthMils), 1)} ${sU}`,
            note: 'Resistor span',
          },
          {
            label: res.processType === 'Embedded Annular Resistor' ? 'INNER ID' : 'WIDTH',
            value: `${f(dSmall(res.processType === 'Embedded Annular Resistor' ? res.innerDiamMils : res.widthMils), 1)} ${sU}`,
            note: 'Resistor width',
          },
        ],
        actions,
      };

    case 'planar-inductors':
      return {
        release,
        primary: {
          label: 'PLANAR INDUCTANCE L',
          value: `${f(res.inductanceNh, 2)} nH`,
          note: `${res.geometry} · N=${res.turns} turns (Modified Wheeler)`,
        },
        secondary: {
          label: 'QUALITY FACTOR Q',
          value: f(res.qFactor, 1),
          note: `@ ${res.freqMHz} MHz · SRF = ${f(res.srfMHz, 1)} MHz`,
        },
        metrics: [
          { label: 'SRF', value: `${f(res.srfMHz, 1)} MHz`, note: 'Self-resonance', tone: res.freqMHz > res.srfMHz * 0.6 ? 'amber' : 'green' },
          { label: 'FILL RATIO ρ', value: f(res.fillRatio, 3), note: '(Dout-Din)/(Dout+Din)' },
          { label: 'DC / AC R', value: `${f(res.rDcOhms, 3)} Ω`, note: `AC ${f(res.rAcOhms, 3)} Ω` },
          { label: 'XL REACTANCE', value: `${f(res.xlOhms, 1)} Ω`, note: `@ ${res.freqMHz} MHz` },
          { label: 'PARASITIC C', value: `${f(res.parasiticCapPf, 3)} pF`, note: 'Inter-turn + sub' },
          { label: 'WIRE LENGTH', value: `${f(dLarge(res.totalLengthIn), 3)} ${lU}`, note: `${f(res.totalLengthMm, 1)} mm` },
        ],
        actions,
      };

    case 'ppm-xtal':
      return {
        release,
        primary: {
          label: 'TOTAL FREQ ERROR',
          value: `±${f(res.totalPpm, 1)} ppm`,
          note: `Δf = ±${f(res.deltaFreqTotalHz, 1)} Hz @ ${res.nominalFreq} ${res.freqUnit}`,
        },
        secondary: {
          label: 'LOAD CAPS C1 = C2',
          value: `${f(res.requiredLoadCapPf, 1)} pF`,
          note: `For CL=${res.loadCapPf} pF, Cstray=${res.strayCapPf} pF`,
        },
        metrics: [
          { label: 'PK-PK SPAN', value: `${f(res.peakToPeakHz, 1)} Hz`, note: 'Total band' },
          { label: 'PERIOD', value: `${f(res.periodNs, 3)} ns`, note: `±${f(res.periodDeltaPs, 3)} ps` },
          { label: 'DRIFT / DAY', value: `±${f(res.driftSecPerDay, 2)} s`, note: 'RTC clock error' },
          { label: 'DRIFT / MONTH', value: `±${f(res.driftSecPerMonth, 1)} s`, note: '30.4-day sum' },
          { label: 'DRIFT / YEAR', value: `±${f(res.driftSecPerYear / 60, 2)} min`, note: `${f(res.driftSecPerYear, 0)} s/yr` },
          { label: 'AGING BUDGET', value: `±${f(res.agingPpmYr * res.years, 1)} ppm`, note: `${res.years} yr span` },
        ],
        actions,
      };

    case 'xl-xc':
      return {
        release,
        primary: {
          label: 'RESONANT FREQ F0',
          value: `${f(res.resonantFreqHz, 2)} Hz`,
          note: `${f(res.resonantFreqHz / 1e3, 4)} kHz · Dominant: ${res.dominantMode}`,
        },
        secondary: {
          label: 'XL / XC REACTANCE',
          value: `${f(res.xlOhms, 2)} / ${f(res.xcOhms, 4)} Ω`,
          note: `Net |XL − XC| = ${f(res.seriesImpedanceOhms, 2)} Ω`,
        },
        metrics: [
          { label: 'CAPACITIVE XC', value: `${f(res.xcOhms, 4)} Ω`, note: '1 / (2πfC)' },
          { label: 'INDUCTIVE XL', value: `${f(res.xlOhms, 4)} Ω`, note: '2πfL' },
          { label: 'TANK Z √(L/C)', value: `${f(res.charImpedanceLC, 2)} Ω`, note: 'Characteristic Z' },
          { label: 'SERIES |Z|', value: `${f(res.seriesImpedanceOhms, 2)} Ω`, note: 'Reactive mag.' },
          { label: 'MODE', value: res.dominantMode, note: `@ ${res.freqVal} ${res.freqUnit}` },
          { label: 'LC PAIR', value: `${res.capVal}${res.capUnit} · ${res.indVal}${res.indUnit}`, note: 'Entered values' },
        ],
        actions,
      };

    case 'ohms-law':
      return {
        release,
        primary: {
          label: 'OHM SOLVER (E · I · R)',
          value: `${f(res.volts, 4)} V`,
          note: `I = ${f(res.amps, 4)} A · R = ${f(res.ohms, 4)} Ω`,
        },
        secondary: {
          label: 'POWER DISSIPATION',
          value: `${f(res.watts, 4)} W`,
          note: `Active circuit tab: ${res.activeSubtab}`,
        },
        metrics: [
          { label: 'VOLTAGE E', value: `${f(res.volts, 4)} V`, note: 'Solved E' },
          { label: 'CURRENT I', value: `${f(res.amps, 4)} A`, note: 'Solved I' },
          { label: 'RESISTANCE R', value: `${f(res.ohms, 4)} Ω`, note: 'Solved R' },
          { label: 'LED BIAS R', value: `${f(res.led.resistorOhms, 1)} Ω`, note: `${f(res.led.resistorPowerW, 4)} W` },
          { label: 'R SERIES', value: `${f(res.rSeries.totalOhms, 1)} Ω`, note: `I=${f(res.rSeries.currentA * 1000, 2)} mA` },
          { label: 'R PARALLEL', value: `${f(res.rParallel.totalOhms, 1)} Ω`, note: 'Equivalent req' },
        ],
        actions,
      };

    case 'conversion': {
      const awgLabel =
        res.awg.awgNum <= 0 ? `${1 - res.awg.awgNum}/0` : `AWG ${res.awg.awgNum}`;
      return {
        release,
        primary: {
          label: 'LENGTH EQUIVALENT',
          value: `${f(res.length.mm, 4)} mm`,
          note: `${f(res.length.mils, 2)} mils · ${f(res.length.um, 1)} µm · ${f(res.length.inch, 5)} in`,
        },
        secondary: {
          label: 'RF / WIRE SNAPSHOT',
          value: `${f(res.rfPower.dBm, 2)} dBm`,
          note: `${f(res.rfPower.mW, 3)} mW · ${awgLabel} (${f(res.awg.diamMm, 3)} mm)`,
        },
        metrics: [
          { label: 'COPPER WEIGHT', value: `${f(res.copper.oz, 2)} oz`, note: `${f(res.copper.mils, 2)} mils / ${f(res.copper.um, 1)} µm` },
          { label: 'TEMPERATURE', value: `${f(res.temperature.C, 1)} °C`, note: `${f(res.temperature.F, 1)} °F / ${f(res.temperature.K, 1)} K` },
          { label: `RF VRMS (${res.rfPower.z0}Ω)`, value: `${f(res.rfPower.Vrms, 4)} V`, note: `Vpp ${f(res.rfPower.Vpp, 4)} V` },
          { label: 'AWG DIAMETER', value: `${f(res.awg.diamMm, 4)} mm`, note: `${f(res.awg.diamMils, 2)} mils` },
          { label: 'AWG R / KM', value: `${f(res.awg.ohmPerKm, 2)} Ω/km`, note: 'ASTM B258 Cu' },
          { label: 'AREA', value: `${f(res.area.mm2, 4)} mm²`, note: `${f(res.area.sqMils, 2)} mil²` },
        ],
        actions,
      };
    }

    default:
      return {
        release,
        primary: { label: 'STATUS', value: release.signal, note: mod.standard },
        secondary: { label: 'SUBSTRATE', value: globalOpts.substrateId, note: `Er ${globalOpts.er}` },
        metrics: [],
        actions,
      };
  }
}
