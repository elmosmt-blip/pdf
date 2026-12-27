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

    case 'er-effective': {
      const erChecks = [];
      const dispPct = res.dispersionDeltaPct ?? 0;
      const fGHz = (res.freqMHz || 0) / 1000;
      const fCut = res.cutoffSurfaceWaveGHz ?? 100;
      const subPct = res.subFieldPct ?? 63;
      const airPct = res.airFieldPct ?? 37;
      const wh = res.whRatio ?? (res.widthMils / Math.max(0.1, res.heightMils));

      // 1. Frequency Dispersion & Quasi-TEM Validity Check
      erChecks.push({
        level: dispPct > 5 || fGHz > fCut * 0.5 ? 'WARN' : dispPct > 2 ? 'INFO' : 'PASS',
        title:
          dispPct > 5
            ? `Strong frequency dispersion (+${f(dispPct, 2)}% above static Er) — non-TEM mode onset`
            : dispPct > 2
            ? `Moderate dispersion at ${f(res.freqMHz, 0)} MHz (+${f(dispPct, 2)}% · skew +${f(res.dispersionSkewPsPerIn, 2)} ps/in)`
            : `Clean Quasi-TEM regime at ${f(res.freqMHz, 0)} MHz (dispersion only +${f(dispPct, 3)}%)`,
        detail: `First TE1 surface-wave cutoff f_TE1 ≈ ${f(fCut, 1)} GHz for H = ${f(dSmall(res.heightMils), 2)} ${sU} on ${globalOpts.substrateId} (Dk ${f(res.erBulk, 2)}).`,
      });

      // 2. Air vs Substrate Field Partition & Soldermask Sensitivity
      erChecks.push({
        level: airPct > 42 ? 'INFO' : 'PASS',
        title: `E-field split: ${f(subPct, 1)}% in ${globalOpts.substrateId} (Dk ${f(res.erBulk, 2)}) · ${f(airPct, 1)}% in Air (Dk 1.0)`,
        detail:
          airPct > 42
            ? `High air fringing (${f(airPct, 0)}%) makes this narrow trace (W/H = ${f(wh, 2)}) sensitive to LPI soldermask (Dk ≈ 3.5), which will raise Er_eff and lower Z0 by ~2–4 Ω.`
            : `Balanced field confinement (W/H = ${f(wh, 2)}) keeps ${f(subPct, 0)}% of flux inside the core; soldermask coating shifts Z0 moderately (~1.5–3 Ω).`,
      });

      // 3. Propagation Delay & IPC-2141A Accuracy Comparison
      erChecks.push({
        level: Math.abs(res.ipc2141DelayErrorPct ?? 0) > 4 ? 'INFO' : 'PASS',
        title: `Propagation delay t_pd = ${f(res.tpdPsPerIn, 1)} ps/in (${f(res.tpdPsPerMm, 2)} ps/mm) · v_p = ${f((res.velocityFactor ?? 0.55) * 100, 1)}% c`,
        detail: `Simplified IPC-2141A predicts Er_eff = ${f(res.erEffIpc2141, 4)} (${f(res.ipc2141ErrorPct, 1)}% Dk error → ${f(res.ipc2141DelayErrorPct, 1)}% length-matching skew vs Hammerstad–Jensen).`,
      });

      // 4. Microstrip Characteristic Impedance Context
      erChecks.push({
        level: res.z0Ohms < 25 || res.z0Ohms > 120 ? 'WARN' : 'PASS',
        title: `Implied microstrip Z0 = ${f(res.z0Ohms, 2)} Ω (W/H = ${f(wh, 2)}, Cu t = ${f(dSmall(res.totalCopperMils), 2)} ${sU})`,
        detail:
          Number.isFinite(res.lambdaEffMm)
            ? `Effective wavelength λ_eff = ${res.lambdaEffMm >= 1000 ? `${f(res.lambdaEffMm / 1000, 3)} m` : `${f(res.lambdaEffMm, 1)} mm`} (λ/4 = ${f(res.lambdaEffMm / 4, 1)} mm) at ${f(res.freqMHz, 0)} MHz.`
            : `DC static regime — set Frequency > 0 MHz to evaluate wavelength and Kirschning–Jansen dispersion.`,
      });

      return {
        release,
        primary: {
          label: 'ER EFFECTIVE (QUASI-TEM)',
          value: f(res.erEff, 4),
          note: `Air ${f(airPct, 1)}% (Dk 1) · Sub ${f(subPct, 1)}% (Dk ${f(res.erBulk, 2)})`,
        },
        secondary: {
          label: 'MICROSTRIP Z0',
          value: `${f(res.z0Ohms, 2)} Ω`,
          note: `t_pd ${f(res.tpdPsPerIn, 1)} ps/in · v_p ${f((res.velocityFactor ?? 0.55) * 100, 1)}% c`,
        },
        metrics: [
          { label: 'SUBSTRATE q', value: `${f(subPct, 1)}%`, note: `Air ${f(airPct, 1)}% · Dk ${f(res.erBulk, 2)}` },
          { label: 'PROP DELAY', value: `${f(res.tpdPsPerIn, 1)} ps/in`, note: `${f(res.tpdPsPerMm, 2)} ps/mm` },
          { label: 'PHASE VEL', value: `${f((res.velocityFactor ?? 0.55) * 100, 1)}% c`, note: `${f(res.phaseVelocityMmNs, 1)} mm/ns` },
          { label: 'W / H RATIO', value: f(wh, 2), note: `${f(dSmall(res.widthMils), 1)} / ${f(dSmall(res.heightMils), 1)} ${sU}` },
          { label: 'IPC-2141 ER', value: f(res.erEffIpc2141, 4), note: `${f(res.ipc2141ErrorPct, 1)}% vs H–J` },
          { label: 'CUTOFF f_TE1', value: `${f(fCut, 1)} GHz`, note: `Disp +${f(dispPct, 2)}%` },
        ],
        actions: erChecks,
      };
    }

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

    case 'thermal': {
      const thChecks = [];
      const tjMargin = res.maxTjC - res.junctionTempC;
      const tgMargin = (res.substrateTgC ?? globalOpts.tg ?? 130) - res.boardTempC;
      const dom = res.dominantStage || { label: 'Board-to-Ambient Cooling', dtC: res.tempRiseTotalC * 0.5, sharePct: 50 };

      // 1. Junction Temp vs Max Spec + Max Safe Continuous Power
      thChecks.push({
        level: tjMargin < 0 ? 'WARN' : tjMargin < 15 ? 'WARN' : 'PASS',
        title:
          tjMargin < 0
            ? `Junction overtemperature: Tj = ${f(res.junctionTempC, 1)}°C exceeds ${res.maxTjC}°C limit by ${f(-tjMargin, 1)}°C`
            : tjMargin < 15
            ? `Tight junction headroom: Tj = ${f(res.junctionTempC, 1)}°C (${f(tjMargin, 1)}°C below ${res.maxTjC}°C max)`
            : `Junction thermal margin healthy: Tj = ${f(res.junctionTempC, 1)}°C (+${f(tjMargin, 1)}°C headroom)`,
        detail: `Max safe continuous dissipation at current cooling (R_ja = ${f(res.rJaTotalCW, 2)} °C/W) is P_max = ${f(res.maxSafePowerW, 2)} W vs active ${f(res.powerW, 2)} W.`,
      });

      // 2. Laminate Glass Transition Tg Safety (IPC-4101 20°C rule)
      const tgLim = res.substrateTgC ?? globalOpts.tg ?? 130;
      thChecks.push({
        level: tgMargin < 0 ? 'WARN' : tgMargin < 20 ? 'WARN' : 'PASS',
        title:
          tgMargin < 0
            ? `Board exceeds laminate Tg: Tb = ${f(res.boardTempC, 1)}°C > Tg ${tgLim}°C (delamination risk)`
            : tgMargin < 20
            ? `Board within 20°C of laminate Tg: Tb = ${f(res.boardTempC, 1)}°C vs Tg ${tgLim}°C`
            : `Laminate Tg margin safe: Tb = ${f(res.boardTempC, 1)}°C (${f(tgMargin, 1)}°C below Tg ${tgLim}°C)`,
        detail: `Copper pad beneath package runs at Tc = ${f(res.copperTempC, 1)}°C on ${globalOpts.substrateId || 'FR-4 STD'} (k = ${f(res.kSub ?? 0.3, 2)} W/m·K, ${f(res.cuThickMils ?? 2.1, 2)} mils Cu).`,
      });

      // 3. Dominant Bottleneck & Thermal Via Array Impact
      thChecks.push({
        level: res.viaCount === 0 && res.rSubCW > 20 ? 'WARN' : 'INFO',
        title:
          res.viaCount === 0
            ? `No thermal vias placed — bare substrate R_th = ${f(res.rSubCW, 1)} °C/W blocks bottom cooling`
            : `#1 bottleneck: ${dom.label} (+${f(dom.dtC, 1)}°C · ${f(dom.sharePct, 0)}% of ΔT)`,
        detail:
          res.viaCount > 0
            ? `${res.viaCount}× thermal vias (R_via = ${f(res.rViaArrayCW, 2)} °C/W) save ~${f(res.viaSavingsC, 1)}°C vs 0 vias. To lower Tj further, target the dominant stage above.`
            : `Adding 9–16 plated thermal vias under the exposed pad dramatically reduces through-board thermal resistance and activates bottom-plane spreading.`,
      });

      // 4. Dual-Sided Heat Flux & Convection/Radiation Balance
      thChecks.push({
        level: 'INFO',
        title: `Heat split: ${f((res.qTopFrac ?? 0.5) * 100, 0)}% Top (${f(res.qTopW, 2)} W) · ${f((res.qBotFrac ?? 0.5) * 100, 0)}% Bottom (${f(res.qBotW, 2)} W)`,
        detail: `Surface rejection h_total = ${f(res.hTotal, 1)} W/m²K — ${f((res.convFrac ?? 0.5) * 100, 0)}% Convection (${f(res.hConv, 1)}) + ${f((res.radFrac ?? 0.5) * 100, 0)}% Radiation (${f(res.hRad, 1)}) in ${res.coolingMode}.`,
      });

      return {
        release,
        primary: {
          label: 'JUNCTION TEMP T_J',
          value: `${f(res.junctionTempC, 1)} °C`,
          note: `Max ${res.maxTjC}°C · P_max ${f(res.maxSafePowerW, 2)} W · ${res.coolingMode}`,
        },
        secondary: {
          label: 'TOTAL R_TH (J-A)',
          value: `${f(res.rJaTotalCW, 2)} °C/W`,
          note: `Power ${f(res.powerW, 2)} W · ΔT = +${f(res.tempRiseTotalC, 1)}°C`,
        },
        metrics: [
          { label: 'BOARD TEMP', value: `${f(res.boardTempC, 1)} °C`, note: `Tg ${tgLim}°C (${f(tgMargin, 0)}° margin)` },
          { label: 'COPPER PAD T', value: `${f(res.copperTempC, 1)} °C`, note: `TIM ${f(res.rTimCW ?? 0.6, 1)} °C/W` },
          {
            label: 'VIA ARRAY R_TH',
            value: Number.isFinite(res.rViaArrayCW) ? `${f(res.rViaArrayCW, 2)} °C/W` : 'No Vias',
            note: res.viaCount > 0 ? `${res.viaCount}× vias (−${f(res.viaSavingsC, 1)}°C)` : 'Add vias under pad',
          },
          { label: 'CONVECTION h', value: `${f(res.hTotal, 1)} W/m²K`, note: `${f((res.convFrac ?? 0.5) * 100, 0)}% conv · ${f((res.radFrac ?? 0.5) * 100, 0)}% rad` },
          { label: 'HEAT SPLIT', value: `${f((res.qTopFrac ?? 0.5) * 100, 0)} / ${f((res.qBotFrac ?? 0.5) * 100, 0)}%`, note: 'Top ↑ vs Bottom ↓' },
          { label: 'MARGIN TO MAX', value: `${f(tjMargin, 1)} °C`, note: `P_max = ${f(res.maxSafePowerW, 2)} W`, tone: tjMargin < 0 ? 'red' : tjMargin < 15 ? 'amber' : 'green' },
        ],
        actions: thChecks,
      };
    }

    case 'embedded-resistors': {
      const embChecks = [];
      const pm = res.processMeta || {
        shortName: res.processType,
        minFeatureMils: 15,
        asFabTolPct: 15,
        laserTrimTolPct: 2,
      };

      // 1. Aspect Ratio / Annular Radial Crowding Check
      if (res.isAnnular) {
        embChecks.push({
          level: res.aspectOutOfSpec ? 'WARN' : res.aspectSubOptimal ? 'INFO' : 'PASS',
          title: res.aspectOutOfSpec
            ? `Inner-edge current crowding risk (D_out/D_in = ${f(res.aspectRatio, 2)}:1)`
            : `Coaxial radial ratio healthy (D_out/D_in = ${f(res.aspectRatio, 2)}:1)`,
          detail: `Radial current J(r) ∝ 1/r produces ${f(res.crowdingFactor, 2)}× peak-to-average power density at inner ring D_in (J_in/J_out = ${f(res.aspectRatio, 2)}×). Keep 1.3 ≤ D_out/D_in ≤ 4.0 for uniform thermal spreading.`,
        });
      } else {
        embChecks.push({
          level: res.aspectOutOfSpec ? 'WARN' : res.aspectSubOptimal ? 'INFO' : 'PASS',
          title: res.aspectOutOfSpec
            ? `Extreme aspect ratio (${f(res.aspectRatio, 2)}:1) — IPC-2316 tolerance risk`
            : res.aspectSubOptimal
            ? `Moderate aspect ratio (${f(res.aspectRatio, 2)}:1) — acceptable with tight registration`
            : `Optimal aspect ratio (${f(res.aspectRatio, 2)}:1 · ${f(res.squares, 2)} squares)`,
          detail: `IPC-2316 recommends 0.5:1 to 5:1 for tightest as-fabricated accuracy (hard limit 0.1:1 to 10:1). Adjust sheet resistivity Ω/□ if aspect ratio exceeds limits.`,
        });
      }

      // 2. Minimum Process Feature DFM Check
      const isMet = globalOpts.units === 'Metric';
      const minActualDisp = `${f(dSmall(res.minFeatureActualMils), isMet ? 2 : 1)} ${sU}`;
      const minSpecDisp = `${f(dSmall(pm.minFeatureMils), isMet ? 2 : 1)} ${sU}`;
      embChecks.push({
        level: res.featureBelowMin ? 'WARN' : 'PASS',
        title: res.featureBelowMin
          ? `Feature below ${pm.shortName} fab floor (${minActualDisp} < ${minSpecDisp})`
          : `Process DFM feature clearance OK (${minActualDisp} ≥ ${minSpecDisp})`,
        detail: res.isAnnular
          ? `Radial resistive span (D_out − D_in)/2 = ${minActualDisp}. ${pm.shortName} requires ≥ ${minSpecDisp} radial ring width.`
          : `${pm.shortName} minimum controllable ${res.isSubtractive ? 'photo-etched' : 'screen-printed'} dimension is ${minSpecDisp} (${pm.minFeatureMils} mils).`,
      });

      // 3. Thermal Power Density & Applied Load Envelope
      if (res.appliedVoltageV > 0) {
        const util = res.powerUtilizationPct;
        embChecks.push({
          level: util > 80 ? 'WARN' : 'PASS',
          title:
            util > 100
              ? `Thermal overload: ${f(res.appliedPowerMw, 1)} mW exceeds ${f(res.maxPowerMw, 1)} mW limit (${f(util, 0)}%)`
              : util > 80
              ? `Low thermal derating margin: ${f(res.appliedPowerMw, 1)} / ${f(res.maxPowerMw, 1)} mW (${f(util, 0)}%)`
              : `Thermal load within safe derating: ${f(res.appliedPowerMw, 1)} / ${f(res.maxPowerMw, 1)} mW (${f(util, 0)}%)`,
          detail: `At ${f(res.appliedVoltageV, 2)} V (${f(res.appliedCurrentMa, 1)} mA), film dissipates ${f(res.appliedPowerDensityWPerSqIn, 2)} W/in² vs ${f(res.powerDensityWPerSqIn, 1)} W/in² IPC-2316 limit. Max envelope: V_max=${f(res.maxVoltageV, 2)} V, I_max=${f(res.maxCurrentMa, 1)} mA.`,
        });
      } else {
        embChecks.push({
          level: 'PASS',
          title: `Max continuous rating: ${f(res.maxPowerMw, 1)} mW @ ${f(res.powerDensityWPerSqIn, 1)} W/in²`,
          detail: `Supports up to V_max = ${f(res.maxVoltageV, 2)} V RMS or I_max = ${f(res.maxCurrentMa, 1)} mA continuous across ${f(res.areaSqMils, 0)} mil² (${f(res.areaMm2, 3)} mm²). Enter an Operating Voltage to verify derating.`,
        });
      }

      // 4. Fabrication Tolerance & Laser-Trim Guidance
      embChecks.push({
        level: 'INFO',
        title: `Tolerance window: ±${pm.asFabTolPct}% as-fab (${f(res.rMinAsFab, 1)}–${f(res.rMaxAsFab, 1)} Ω) · ±${pm.laserTrimTolPct}% laser-trimmed`,
        detail: `${pm.techName}. Trimmed range: ${f(res.rMinTrim, 2)}–${f(res.rMaxTrim, 2)} Ω (TCR ≈ ±${pm.tcrPpmPerC} ppm/°C). Design nominal 15–20% low if passive laser trimming is planned.`,
      });

      return {
        release,
        primary: {
          label: 'CALCULATED RESISTANCE',
          value: `${f(res.ohms, 3)} Ω`,
          note: `${pm.shortName} · ${f(res.sheetRes, 1)} Ω/□ · ±${pm.asFabTolPct}% as-fab`,
        },
        secondary: {
          label: 'POWER & VOLTAGE ENVELOPE',
          value: `${f(res.maxPowerMw, 1)} mW`,
          note: `V_max ${f(res.maxVoltageV, 2)} V · I_max ${f(res.maxCurrentMa, 1)} mA · ${f(res.areaSqMils, 0)} mil²`,
        },
        metrics: [
          { label: 'SHEET R', value: `${f(res.sheetRes, 1)} Ω/□`, note: pm.shortName },
          { label: 'SQUARES', value: f(res.squares, 3), note: res.isAnnular ? 'ln(Do/Di)/2π' : 'Effective L / W' },
          { label: 'MAX POWER', value: `${f(res.maxPowerMw, 1)} mW`, note: `${f(res.powerDensityWPerSqIn, 1)} W/in² limit` },
          { label: 'V_MAX / I_MAX', value: `${f(res.maxVoltageV, 2)} V`, note: `${f(res.maxCurrentMa, 1)} mA max` },
          {
            label: res.isAnnular ? 'CROWDING K' : 'ASPECT RATIO',
            value: res.isAnnular ? `${f(res.crowdingFactor, 2)}×` : `${f(res.aspectRatio, 2)}:1`,
            note: res.isAnnular ? 'Inner edge p_peak/p_avg' : 'Geometry L : W',
            tone: res.aspectOutOfSpec ? 'amber' : 'teal',
          },
          {
            label: 'THERMAL LOAD',
            value: res.appliedVoltageV > 0 ? `${f(res.powerUtilizationPct, 0)}%` : '0%',
            note: res.appliedVoltageV > 0 ? `${f(res.appliedPowerMw, 1)} mW @ ${f(res.appliedVoltageV, 2)}V` : 'No V_op applied',
            tone: res.powerUtilizationPct > 100 ? 'red' : res.powerUtilizationPct > 80 ? 'amber' : 'green',
          },
        ],
        actions: embChecks,
      };
    }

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

    case 'ppm-xtal': {
      const xtalActions = [];
      if (res.strayExceedsCL) {
        xtalActions.push({
          level: 'WARN',
          title: `C_stray (${f(res.strayCapPf, 1)} pF) exceeds Crystal CL (${f(res.loadCapPf, 1)} pF)`,
          detail: 'Shorten XTAL traces, remove inner ground flood directly under crystal pads, or select a crystal with higher rated CL.',
        });
      } else {
        xtalActions.push({
          level: 'PASS',
          title: `Pierce Load Caps: C1 = C2 = ${f(res.requiredLoadCapPf, 1)} pF (E24: ${f(res.nearestE24Pf, 1)} pF C0G/NP0)`,
          detail: `Actual CL = ${f(res.actualClPf, 1)} pF with C_stray = ${f(res.strayCapPf, 1)} pF (pull offset ${res.loadPullErrorPpm >= 0 ? '+' : ''}${f(res.loadPullErrorPpm, 1)} ppm @ ~${f(res.pullSensitivityPpmPerPf, 1)} ppm/pF). Use ±1%/±5% C0G/NP0 dielectric only.`,
        });
      }
      if (res.totalPpm > 50) {
        xtalActions.push({
          level: 'WARN',
          title: `Budget ±${f(res.totalPpm, 1)} ppm exceeds IEEE 802.3 Ethernet / BLE (±50 ppm)`,
          detail: `Primary contributor: ${res.dominantSource}. Tighten crystal grade or lower aging/temp spec if targeting Ethernet, BLE, or Wi-Fi RF.`,
        });
      } else if (res.totalPpm > 45) {
        xtalActions.push({
          level: 'INFO',
          title: `Tight margin on ±50 ppm Ethernet/BLE limit (${f(50 - res.totalPpm, 1)} ppm left)`,
          detail: `Primary contributor: ${res.dominantSource}. Consider ±10–15 ppm initial tolerance to preserve PCB load-pull margin over ${res.years} yr life.`,
        });
      } else {
        xtalActions.push({
          level: 'PASS',
          title: `Passes Ethernet / BLE (±50 ppm) & CAN-FD (±100 ppm) with ${f(50 - res.totalPpm, 1)} ppm margin`,
          detail: `Primary drift contributor: ${res.dominantSource}. Surround Y1, C1 & C2 with a stitched GND guard ring and keep traces symmetric.`,
        });
      }
      return {
        release,
        primary: {
          label: 'TOTAL FREQ ERROR',
          value: `±${f(res.totalPpm, 1)} ppm`,
          note: `Δf = ±${f(res.deltaFreqTotalHz, 1)} Hz @ ${res.nominalFreq} ${res.freqUnit}`,
        },
        secondary: {
          label: 'LOAD CAPS C1 = C2',
          value: res.strayExceedsCL ? 'INVALID' : `${f(res.requiredLoadCapPf, 1)} pF`,
          note: res.strayExceedsCL
            ? `Cstray (${res.strayCapPf} pF) ≥ CL (${res.loadCapPf} pF)`
            : `E24: ${f(res.nearestE24Pf, 1)} pF C0G (CL=${res.loadCapPf} pF)`,
        },
        metrics: [
          { label: 'PK-PK SPAN', value: `${f(res.peakToPeakHz, 1)} Hz`, note: 'Total band' },
          { label: 'PERIOD', value: `${f(res.periodNs, 3)} ns`, note: `±${f(res.periodDeltaPs, 3)} ps` },
          { label: 'DRIFT / DAY', value: `±${f(res.driftSecPerDay, 2)} s`, note: 'RTC clock error' },
          { label: 'DRIFT / MONTH', value: `±${f(res.driftSecPerMonth, 1)} s`, note: '30.4-day sum' },
          { label: 'DRIFT / YEAR', value: `±${f(res.driftSecPerYear / 60, 2)} min`, note: `${f(res.driftSecPerYear, 0)} s/yr` },
          { label: 'AGING BUDGET', value: `±${f(res.agingPpmYr * res.years, 1)} ppm`, note: `${res.years} yr span` },
        ],
        actions: xtalActions,
      };
    }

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

    case 'ohms-law': {
      const sub = res.activeSubtab || 'LED Bias';
      const ohmActions = [];
      if (sub === 'LED Bias') {
        if (res.led.supplyV <= res.led.vf) {
          ohmActions.push({
            level: 'WARN',
            title: `Supply (+${f(res.led.supplyV, 1)} V) ≤ LED Forward Voltage (${f(res.led.vf, 2)} V)`,
            detail: 'LED will not conduct. Increase supply voltage above Vf or choose a lower-Vf LED.',
          });
        } else {
          ohmActions.push({
            level: res.led.resistorPowerW > 0.25 ? 'WARN' : 'PASS',
            title: `LED Bias R = ${f(res.led.resistorOhms, 1)} Ω (E24: ${f(res.led.nearestE24Ohms, 0)} Ω) · Min Pkg: ${res.led.recommendedPkg.label}`,
            detail: `Resistor drops ${f(res.led.vDropRes, 2)} V and dissipates ${f(res.led.resistorPowerW * 1000, 1)} mW (2× derated pkg). LED (${res.led.color.name}) runs at ${f(res.led.currentMa, 1)} mA (${f(res.led.efficiencyPct, 0)}% voltage efficiency).`,
          });
        }
      } else if (sub === 'PI Atten' || sub === 'T Atten') {
        const r1 = sub === 'PI Atten' ? res.atten.piR1Shunt : res.atten.tR1Series;
        const r2 = sub === 'PI Atten' ? res.atten.piR2Series : res.atten.tR2Shunt;
        const r1e = sub === 'PI Atten' ? res.atten.piR1E96 : res.atten.tR1E96;
        const r2e = sub === 'PI Atten' ? res.atten.piR2E96 : res.atten.tR2E96;
        ohmActions.push({
          level: 'PASS',
          title: `Matched ${f(res.atten.z0, 0)} Ω ${sub} (−${f(res.atten.attenDb, 1)} dB): R1=${f(r1, 2)} Ω, R2=${f(r2, 2)} Ω`,
          detail: `Use 1% E96 thin-film RF resistors (R1≈${f(r1e, 1)} Ω, R2≈${f(r2e, 1)} Ω) with short low-inductance shunt vias to GND. Passes ${f(res.atten.powerRatio * 100, 1)}% RF power.`,
        });
      } else if (sub === 'R Series' || sub === 'R Parallel') {
        const isSer = sub === 'R Series';
        const net = isSer ? res.rSeries : res.rParallel;
        const hot = (isSer ? net.drops : net.branches).reduce((a, b) => (b.powerW > a.powerW ? b : a));
        ohmActions.push({
          level: hot.powerW > 0.25 ? 'WARN' : 'PASS',
          title: `${sub}: R_eq = ${f(net.totalOhms, 2)} Ω · I_tot = ${f(net.currentA * 1000, 2)} mA`,
          detail: `Hottest element is ${hot.name} (${f(hot.r, 1)} Ω) dissipating ${f(hot.powerW * 1000, 1)} mW out of ${f(net.totalPowerW * 1000, 1)} mW total.`,
        });
      } else {
        const isCap = sub.startsWith('C ');
        const val = isCap
          ? sub === 'C Series'
            ? res.cap.seriesTotal
            : res.cap.parallelTotal
          : sub === 'L Series'
          ? res.ind.seriesTotal
          : res.ind.parallelTotal;
        const unitStr = isCap ? res.cap.unit : res.ind.unit;
        ohmActions.push({
          level: 'PASS',
          title: `${sub} Equivalent = ${f(val, 3)} ${unitStr}`,
          detail: isCap
            ? 'Series capacitors reduce net C (increase voltage rating); parallel capacitors sum directly (lower ESR/ESL).'
            : 'Series inductors sum directly; parallel inductors divide net L (higher saturation current capacity).',
        });
      }
      ohmActions.push({
        level: 'INFO',
        title: `Ohm's Law Solver: E = ${f(res.volts, 3)} V, I = ${f(res.amps, 3)} A, R = ${f(res.ohms, 3)} Ω, P = ${f(res.watts, 3)} W`,
        detail: `Active sub-circuit: ${sub}. Hover over any 3D board component to inspect node voltages, branch currents, and power.`,
      });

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
          note: `Active circuit tab: ${sub}`,
        },
        metrics: [
          { label: 'VOLTAGE E', value: `${f(res.volts, 4)} V`, note: 'Solved E' },
          { label: 'CURRENT I', value: `${f(res.amps, 4)} A`, note: 'Solved I' },
          { label: 'RESISTANCE R', value: `${f(res.ohms, 4)} Ω`, note: 'Solved R' },
          { label: 'LED BIAS R', value: `${f(res.led.resistorOhms, 1)} Ω`, note: `${f(res.led.resistorPowerW * 1000, 1)} mW` },
          { label: 'R SERIES', value: `${f(res.rSeries.totalOhms, 1)} Ω`, note: `I=${f(res.rSeries.currentA * 1000, 2)} mA` },
          { label: 'R PARALLEL', value: `${f(res.rParallel.totalOhms, 1)} Ω`, note: `I=${f(res.rParallel.currentA * 1000, 1)} mA` },
        ],
        actions: ohmActions,
      };
    }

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

      case 'ext-stackup-planner': {
        const extActions = [];
        if (res.achievable) {
          extActions.push({
            level: 'PASS',
            title: `Impedance converged: ${f(res.solvedImpedance, 2)} Ω (err ${f(res.errorPct, 2)}%)`,
            detail: `${res.lineType} W=${f(dSmall(res.solvedWidthMils), 2)} ${sU}${
              res.isDiff ? `, S=${f(dSmall(res.solvedSpacingMils), 2)} ${sU}` : ''
            }, H=${f(dSmall(res.solvedHeightMils), 2)} ${sU}.`,
          });
        } else {
          extActions.push({
            level: 'WARN',
            title: `Target ${f(res.targetImpedance, 1)} Ω unreachable within fab bounds`,
            detail: `Closest achievable: ${f(res.solvedImpedance, 2)} Ω (${f(res.errorPct, 1)}% error). Adjust Prepreg H or Er.`,
          });
        }
        extActions.push(
          res.symmetry?.isSymmetric
            ? {
                level: 'PASS',
                title: 'Centerline stackup symmetry verified',
                detail: `${res.copperLayerCount} Cu layers, total thickness ${f(dSmall(res.totalThicknessMils), 2)} ${sU}, zero bow/twist skew.`,
              }
            : {
                level: 'WARN',
                title: `Stackup asymmetry detected (${res.symmetry?.asymmetricIndices?.length || 0} layers)`,
                detail: `Centerline thickness skew ${f(res.symmetry?.skewPct || 0, 1)}% — balance mirror prepreg/copper pairs to prevent reflow warp.`,
              }
        );
        return {
          release,
          primary: {
            label: res.isDiff ? 'SOLVED Z_DIFF' : 'SOLVED Z_0',
            value: `${f(res.solvedImpedance, 2)} Ω`,
            note: `Target ${f(res.targetImpedance, 1)} Ω · err ${f(res.errorPct, 2)}%`,
          },
          secondary: {
            label: 'SOLVED GEOMETRY',
            value: `W=${f(dSmall(res.solvedWidthMils), globalOpts.units === 'Metric' ? 3 : 2)} ${sU}`,
            note: res.isDiff
              ? `S=${f(dSmall(res.solvedSpacingMils), 2)} ${sU} · H=${f(dSmall(res.solvedHeightMils), 2)} ${sU}`
              : `H=${f(dSmall(res.solvedHeightMils), 2)} ${sU} · Er_eff=${f(res.erEff, 3)}`,
          },
          metrics: [
            { label: 'COPPER LAYERS', value: `${res.copperLayerCount}L`, note: `${(res.layers || []).length} stack entries` },
            { label: 'TOTAL THICKNESS', value: `${f(dSmall(res.totalThicknessMils), 2)} ${sU}`, note: `${f(res.totalThicknessMm, 2)} mm` },
            { label: 'SYMMETRY', value: res.symmetry?.isSymmetric ? 'Balanced' : 'Asymmetric', note: `Skew ${f(res.symmetry?.skewPct || 0, 1)}%`, tone: res.symmetry?.isSymmetric ? 'green' : 'red' },
            { label: 'SOLVER', value: res.solverMethod, note: res.achievable ? 'Within fab limits' : 'Clamped' },
          ],
          actions: extActions,
        };
      }

      case 'ext-via-stitching': {
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' || w.severity === 'WARN' ? 'WARN' : 'INFO',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (extActions.length === 0) {
          extActions.push({
            level: 'PASS',
            title: 'Return path & stub resonance within EM limits',
            detail: `${res.stitchCount} GND stitching vias @ R=${f(dSmall(res.stitchRadiusMils), 1)} ${sU} (${res.stitchCompliance}); backdrill ${res.backdrillRecommendation}.`,
          });
        }
        return {
          release,
          primary: {
            label: 'STUB RESONANCE f_q',
            value: res.stubQuarterWaveGHz !== null ? `${f(res.stubQuarterWaveGHz, 2)} GHz` : 'No Stub',
            note: `f_knee = ${f(res.effectiveFreqGHz, 2)} GHz · Backdrill: ${res.backdrillRecommendation}`,
          },
          secondary: {
            label: 'RETURN LOOP L / |X_L|',
            value: `${f(res.returnInductanceNh, 3)} nH`,
            note: `|X_L|=${f(res.returnReactanceOhms, 1)} Ω · λ/10=${f(dSmall(res.pitchLambda10Mils), 1)} ${sU}`,
          },
          metrics: [
            { label: 'λ/10 PITCH', value: `${f(dSmall(res.pitchLambda10Mils), 1)} ${sU}`, note: `λ/20 = ${f(dSmall(res.pitchLambda20Mils), 1)} ${sU}` },
            { label: 'STITCH RING', value: `${res.stitchCount} vias`, note: `R=${f(dSmall(res.stitchRadiusMils), 1)} ${sU}` },
            { label: 'EFF. STUB', value: `${f(dSmall(res.effectiveStubMils), 1)} ${sU}`, note: res.backdrillEnabled ? 'Backdrilled' : 'Full through' },
            { label: 'ANTI-PAD', value: `Ø${f(dSmall(res.antiPadMils), 1)} ${sU}`, note: res.antiPadStatus },
          ],
          actions: extActions,
        };
      }

      case 'ext-dfm-mask-ring': {
        const extActions = (res.checks || []).map((c) => ({
          level: c.status === 'OK' ? 'PASS' : 'WARN',
          title: `${c.name}: ${c.status} (${c.marginMils >= 0 ? '+' : ''}${f(c.marginMils, 2)} mil / ${f(c.marginUm, 0)} µm)`,
          detail: c.message,
        }));
        return {
          release,
          primary: {
            label: 'ANNULAR RING',
            value: `${f(res.annularRingMils, 2)} mil`,
            note: `${f(res.annularRingUm, 0)} µm · Min ${f(res.minAnnularRingMils, 1)} mil (Class ${res.ipcClass})`,
          },
          secondary: {
            label: 'SOLDER MASK WEB',
            value: `${f(res.maskWebMils, 2)} mil`,
            note: `${f(res.maskWebUm, 0)} µm · Tombstone ${res.tombstoneRiskPct}%`,
          },
          metrics: [
            { label: 'AR MARGIN', value: `${res.arMarginMils >= 0 ? '+' : ''}${f(res.arMarginMils, 2)} mil`, note: `${f(res.arMarginUm, 0)} µm`, tone: res.arMarginMils < 0 ? 'red' : 'green' },
            { label: 'WEB MARGIN', value: `${res.webMarginMils >= 0 ? '+' : ''}${f(res.webMarginMils, 2)} mil`, note: `${f(res.webMarginUm, 0)} µm`, tone: res.webMarginMils < 0 ? 'red' : 'green' },
            { label: 'BRIDGING RISK', value: `${res.bridgingRiskPct}%`, note: `Gap ${f(res.padToPadGapMils, 1)} mil` },
            { label: `SMD ${res.smdPackage}`, value: `${res.tombstoneRiskPct}%`, note: `Imbalance ${res.padImbalancePct}%` },
          ],
          actions: extActions,
        };
      }

      case 'ext-loss-roughness': {
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' || w.severity === 'WARN' ? 'WARN' : 'INFO',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (extActions.length === 0) {
          extActions.push({
            level: 'PASS',
            title: `Insertion loss within channel budget (${f(res.totalLossDb, 2)} dB)`,
            detail: `δ(${f(res.selectedFreqGHz, 1)} GHz)=${f(res.skinDepthUm, 3)} µm, ${res.roughnessModel} K=${f(res.kRough, 2)}×.`,
          });
        }
        return {
          release,
          primary: {
            label: `TOTAL LOSS @ ${f(res.selectedFreqGHz, 1)} GHz`,
            value: `${f(res.totalLossDb, 2)} dB`,
            note: `α=${f(res.alphaTotalDbPerIn, 3)} dB/in (${f(res.alphaTotalDbPerM, 1)} dB/m)`,
          },
          secondary: {
            label: 'SKIN DEPTH & K_ROUGH',
            value: `δ=${f(res.skinDepthUm, 3)} µm`,
            note: `${res.roughnessModel} · K=${f(res.kRough, 2)}× (+${f(res.roughnessPenaltyPct, 0)}%)`,
          },
          metrics: [
            { label: 'α_COND SMOOTH', value: `${f(res.alphaCondSmoothDbPerIn, 4)} dB/in`, note: `${f(res.alphaCondSmoothDbPerM, 1)} dB/m` },
            { label: 'α_COND ROUGH', value: `${f(res.alphaCondRoughDbPerIn, 4)} dB/in`, note: `${f(res.alphaCondRoughDbPerM, 1)} dB/m` },
            { label: 'α_DIELECTRIC', value: `${f(res.alphaDielDbPerIn, 4)} dB/in`, note: `tanδ=${f(res.tanD, 4)}` },
            { label: 'LINE Z0', value: `${f(res.z0Ohms, 2)} Ω`, note: `Er_eff=${f(res.erEff, 3)}` },
          ],
          actions: extActions,
        };
      }

      case 'ext-iec-creepage': {
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' ? 'WARN' : w.severity === 'WARN' ? 'WARN' : 'INFO',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (res.clearancePass && res.creepagePass) {
          extActions.unshift({
            level: 'PASS',
            title: `${res.standardMode} ${res.insulationType} Insulation Certified PASS`,
            detail: `Clearance ${f(res.actualClearanceMm, 2)} ≥ ${f(res.requiredClearanceMm, 2)} mm (U_imp=${f(res.effectiveImpulseV / 1000, 2)} kV, k_alt=${f(res.altitudeFactor, 2)}×) · Creepage ${f(res.actualCreepageMm, 2)} ≥ ${f(res.requiredCreepageMm, 2)} mm.`,
          });
        }
        return {
          release,
          primary: {
            label: 'REQ. CREEPAGE / ACTUAL',
            value: `${f(res.requiredCreepageMm, 2)} / ${f(res.actualCreepageMm, 2)} mm`,
            note: `PD${res.effectivePd} · Group ${res.materialGroup} · ${res.insulationType}`,
          },
          secondary: {
            label: 'REQ. CLEARANCE / ACTUAL',
            value: `${f(res.requiredClearanceMm, 2)} / ${f(res.actualClearanceMm, 2)} mm`,
            note: `U_imp ${f(res.effectiveImpulseV / 1000, 2)} kV · Alt ${f(res.altitudeFactor, 2)}×`,
          },
          metrics: [
            {
              label: 'IMPULSE U_IMP',
              value: `${f(res.effectiveImpulseV / 1000, 2)} kV`,
              note: `OVC ${res.overvoltageCategory} (Base ${f(res.baseImpulseV / 1000, 2)} kV)`,
            },
            {
              label: 'ALTITUDE FACTOR',
              value: `${f(res.altitudeFactor, 2)}×`,
              note: `${res.altitudeM} m ASL`,
            },
            {
              label: 'SLOT MIN WIDTH X',
              value: `${f(res.minSlotWidthXMm, 2)} mm`,
              note: res.slotCountsForCreepage
                ? `Active (+${f(res.slotCreepageGainMm, 2)} mm gain)`
                : res.barrierType === 'None'
                ? 'No Slot'
                : 'Bridged / Inactive',
            },
            {
              label: 'CREEPAGE MARGIN',
              value: `${res.creepageMarginMm >= 0 ? '+' : ''}${f(res.creepageMarginMm, 2)} mm`,
              note: `${res.creepageMarginPct >= 0 ? '+' : ''}${f(res.creepageMarginPct, 1)}%`,
            },
          ],
          actions: extActions,
        };
      }

      case 'ext-stencil-spi': {
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' ? 'WARN' : w.severity === 'WARN' ? 'WARN' : 'INFO',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (extActions.length === 0) {
          extActions.push({
            level: 'PASS',
            title: `IPC-7525B Clean Paste Release (AR = ${f(res.areaRatio, 3)})`,
            detail: `TE ≈ ${f(res.transferEfficiencyPct, 1)}% (${f(res.predictedVolumeNl, 1)} nL), ${res.selectedPowder} fits ${f(res.ballsAcrossWidth, 1)} balls across width.`,
          });
        }
        return {
          release,
          primary: {
            label: 'AREA RATIO (AR)',
            value: f(res.areaRatio, 3),
            note: `Min ≥ ${f(res.arMinRequired, 2)} (${res.stencilTech.split(' ')[0]})`,
          },
          secondary: {
            label: 'TRANSFER EFF. / VOL',
            value: `${f(res.transferEfficiencyPct, 1)}% · ${f(res.predictedVolumeNl, 1)} nL`,
            note: `CoV ±${f(res.estimatedCovPct, 1)}% · h=${f(res.predictedDepositHeightUm, 0)} µm`,
          },
          metrics: [
            {
              label: 'ASPECT RATIO',
              value: `${f(res.aspectRatio, 2)}:1`,
              note: `Min ≥ ${f(res.aspectMinRequired, 2)}:1`,
            },
            {
              label: 'J-STD-005 POWDER',
              value: res.selectedPowder,
              note: `${f(res.ballsAcrossWidth, 1)} balls (≥5 req)`,
            },
            {
              label: 'MAX SAFE FOIL T',
              value: `${f(res.stepAnalysis.maxSafeThicknessMm, 3)} mm`,
              note: `${f(res.stepAnalysis.maxSafeThicknessMils, 2)} mil @ AR_min`,
            },
            {
              label: res.qfnWindow ? 'QFN COVERAGE' : 'STEP STENCIL',
              value: res.qfnWindow
                ? `${f(res.qfnWindow.actualCoveragePct, 1)}%`
                : res.stepAnalysis.stepNeeded
                ? `K1 ≥ ${f(res.stepAnalysis.requiredK1Mm, 2)} mm`
                : 'Flat Foil OK',
              note: res.qfnWindow
                ? `${res.qfnWindow.gridX}×${res.qfnWindow.gridY} · Void ${res.qfnWindow.voidingRisk}`
                : res.stepAnalysis.stepNeeded
                ? `ΔT=${f(res.stepAnalysis.stepDeltaMm, 3)} mm`
                : 'Single thickness',
            },
          ],
          actions: extActions,
        };
      }

      case 'ext-fiber-weave': {
        const extActions = (res.recommendations || []).map((rec) => ({
          level: res.status === 'critical' ? 'WARN' : res.status === 'warn' ? 'WARN' : 'PASS',
          title: res.isHalfPitchResonant ? 'Half-Pitch Resonance Alert' : 'Fiber Weave Mitigation',
          detail: rec,
        }));
        return {
          release,
          primary: {
            label: 'WORST INTRA-PAIR SKEW',
            value: `${f(res.totalSkewWorstPs, 2)} ps`,
            note: `Budget ≤ ${f(res.maxSkewPs, 1)} ps (${f(res.skewUiPct, 1)}% UI)`,
          },
          secondary: {
            label: 'DSE EXCEEDANCE / RATE',
            value: `${f(res.dseProbPct, 1)}% · ${f(res.effectiveSkewPerInPs, 2)} ps/in`,
            note: `Glass ${res.glassStyle} (${res.plyCount}-ply) @ ${f(res.angleDeg, 1)}°`,
          },
          metrics: [
            { label: 'YARN PITCH', value: `${f(res.yarnPitchMils, 1)} mil`, note: `${f(res.yarnPitchMm, 2)} mm (${res.routingAxis})` },
            { label: 'PAIR / YARN RATIO', value: f(res.pitchRatio, 2), note: res.isHalfPitchResonant ? 'Half-pitch hit!' : 'Non-resonant' },
            { label: 'LOCAL ΔDk', value: f(res.deltaDkEffective, 3), note: `${f(res.dkLow, 2)}–${f(res.dkHigh, 2)}` },
            { label: 'REC. ROTATION / ZIGZAG', value: `${res.recommendedAngleDeg}°`, note: `Leg ${f(res.zigZagLegMm, 1)} mm` },
          ],
          actions: extActions,
        };
      }

      case 'ext-hdi-bga': {
        const extActions = (res.warnings || []).map((msg) => ({
          level: res.status === 'critical' ? 'WARN' : res.status === 'warn' ? 'WARN' : 'PASS',
          title: 'IPC-2226A / IPC-WP-023 Check',
          detail: msg,
        }));
        return {
          release,
          primary: {
            label: 'MICROVIA ASPECT RATIO',
            value: `${f(res.aspectRatio, 2)}:1`,
            note: `IPC-2226A ≤ 1.0:1 · Sweet spot ≤ 0.8:1`,
          },
          secondary: {
            label: 'ESCAPE / WP-023 RISK',
            value: `${res.minSignalLayers} Sig L · ${f(res.riskScore, 0)}/100`,
            note: `${res.hdiArchitecture} (${res.viaArrangement})`,
          },
          metrics: [
            { label: 'FANOUT STRATEGY', value: res.dogboneFeasible ? 'Dogbone/VIPPO' : 'VIPPO Req.', note: `Pitch ${f(res.bgaPitchMm, 2)} mm` },
            { label: 'TRACKS / CHANNEL', value: `${res.tracksPerOuterChannel} / ${res.tracksPerInnerChannel}`, note: 'Outer / Inner gap' },
            { label: 'CAPTURE RING', value: `${f(res.captureAnnularRingUm, 0)} µm`, note: `≥ 50 µm Class 2/3` },
            { label: 'Z-CTE REFLOW STRAIN', value: `${f(res.zStrainPct, 2)}%`, note: `${res.reflowCycles}× 260°C · ${f(res.relativeCostIndex, 2)}× cost` },
          ],
          actions: extActions,
        };
      }

      case 'ext-serdes-channel': {
        const extActions = [
          {
            level: res.budgetHeadroomDb >= 2.5 ? 'PASS' : 'WARN',
            title: `Channel Budget @ ${f(res.nyquistGhz, 2)} GHz: ${f(res.totalInsertionLossDb, 1)} dB / ${f(res.totalBudgetDb, 1)} dB`,
            detail: `Trace ${f(res.traceLossDb, 1)} dB + Vias ${f(res.viaLossDb, 1)} dB + Conn ${f(res.connLossDb, 1)} dB + Pkg ${f(res.pkgLossDb, 1)} dB + Margin ${f(res.marginDb, 1)} dB. Max reach ≈ ${f(res.maxReachIn, 1)} in.`,
          },
          {
            level: res.returnLossNyquistDb >= res.maxReturnLossDb ? 'PASS' : 'WARN',
            title: `Return Loss (RL = ${f(res.returnLossNyquistDb, 1)} dB vs ≥ ${f(res.maxReturnLossDb, 0)} dB) & Causal Dispersion`,
            detail: `Djordjevic-Sarkar causal Dk(${f(res.nyquistGhz, 1)} GHz) = ${f(res.erAtNyquist, 3)}, tanδ = ${f(res.tanDAtNyquist, 4)} (drift −${f(res.dkDriftPctPerDecade, 2)}%/dec). Req CTLE ≈ ${f(res.reqCtleDb, 1)} dB.`,
          },
        ];
        return {
          release,
          primary: {
            label: `TOTAL IL @ ${f(res.nyquistGhz, 1)} GHz`,
            value: `${f(res.totalInsertionLossDb, 1)} dB`,
            note: `Headroom ${res.budgetHeadroomDb >= 0 ? '+' : ''}${f(res.budgetHeadroomDb, 1)} dB vs ${f(res.totalBudgetDb, 1)} dB`,
          },
          secondary: {
            label: 'SDD21 / RETURN LOSS',
            value: `${f(res.sdd21NyquistDb, 1)} / ${f(res.returnLossNyquistDb, 1)} dB`,
            note: `Max Reach ≈ ${f(res.maxReachIn, 1)} in · ${res.modulation}`,
          },
          metrics: [
            { label: 'CAUSAL Dk(f)', value: f(res.erAtNyquist, 3), note: `tanδ ${f(res.tanDAtNyquist, 4)}` },
            { label: 'TRACE LOSS / IN', value: `${f(res.traceLossPerInDb, 2)} dB/in`, note: `Huray K=${f(res.hurayKroughAtNyquist, 2)}` },
            { label: 'VIA / STUB f_q', value: `${f(res.viaLossDb, 2)} dB`, note: res.backdrilled ? 'Backdrilled' : `Stub ${f(res.fStubResGhz, 1)} GHz` },
            { label: 'CTLE / PAM4 PEN.', value: `${f(res.reqCtleDb, 1)} dB`, note: res.pam4PenaltyDb > 0 ? '−9.5 dB PAM4 SNR' : 'NRZ 2-level' },
          ],
          actions: extActions,
        };
      }

      case 'ext-emi-slot-shield': {
        const extActions = (res.recommendations || []).map((rec) => ({
          level: res.status === 'critical' ? 'WARN' : res.status === 'warn' ? 'WARN' : 'PASS',
          title: 'CISPR 32 / Ott Shielding Audit',
          detail: rec,
        }));
        return {
          release,
          primary: {
            label: 'EFFECTIVE SHIELD SE',
            value: `${f(res.effectiveSeDb, 1)} dB`,
            note: `Cutoff ${f(res.apertureCutoffMhz, 0)} MHz · Max Slot ≤ ${f(res.maxSlotFor20DbMm, 1)} mm`,
          },
          secondary: {
            label: 'EMC MARGIN / SPLIT SURGE',
            value: `${res.emiMarginDb >= 0 ? '+' : ''}${f(res.emiMarginDb, 1)} dB · +${f(res.radiationSurgeEffectiveDb, 1)} dB`,
            note: `Limit ${f(res.limitDbUvM, 0)} dBµV/m @ ${f(res.evalFreqMhz, 0)} MHz`,
          },
          metrics: [
            { label: 'SLOT RESONANCE', value: res.slotResFreqMhz >= 1000 ? `${f(res.slotResFreqMhz / 1000, 2)} GHz` : `${f(res.slotResFreqMhz, 0)} MHz`, note: `L=${f(res.slotLengthMm, 1)} mm` },
            { label: 'DM / CM EMISSION', value: `${f(res.eDmDbUvM, 1)} / ${f(res.eCmDbUvM, 1)}`, note: 'dBµV/m' },
            { label: 'DETOUR / STITCH', value: `+${f(res.lDetourNh, 1)} nH`, note: `Cap saves ${f(res.stitchReductionDb, 1)} dB` },
            { label: 'FENCE VIA PITCH', value: `≤ ${f(res.maxViaPitchMm, 2)} mm`, note: 'λ/20 in substrate' },
          ],
          actions: extActions,
        };
      }

      case 'ext-ir-planar-mag': {
        const isPlanar = res.analysisMode === 'Planar Transformer';
        const extActions = (res.recommendations || []).map((rec) => ({
          level: res.status === 'critical' ? 'WARN' : res.status === 'warn' ? 'WARN' : 'PASS',
          title: isPlanar ? 'Dowell Planar Magnetics Audit' : 'Swiss-Cheese PDN DC IR Audit',
          detail: rec,
        }));
        return isPlanar
          ? {
              release,
              primary: {
                label: 'DOWELL F_R (R_ac/R_dc)',
                value: `${f(res.frActive, 2)}×`,
                note: `m=${res.mActive} · Δ=${f(res.deltaRatio, 2)} · δ=${f(res.skinDepthUm, 0)} µm`,
              },
              secondary: {
                label: 'LEAKAGE L_lk / COUPLING k',
                value: `${f(res.lLeakNh, 1)} nH · ${f(res.couplingK, 4)}`,
                note: `${res.interleaveMode.toUpperCase()} · Loss ${f(res.windingLossW, 2)} W`,
              },
              metrics: [
                { label: 'R_AC / R_DC', value: `${f(res.rAcWindingMohm, 1)} mΩ`, note: `DC ${f(res.rDcWindingMohm, 1)} mΩ` },
                { label: 'MAGNETIZING L_m', value: `${f(res.lmUh, 1)} µH`, note: `${res.totalTurns} turns` },
                { label: 'PARASITIC C_ps', value: `${f(res.cPsPf, 1)} pF`, note: 'Inter-winding cap' },
                { label: 'SEP / HALF / FULL', value: `${f(res.frSeparated, 1)}/${f(res.frHalf, 1)}/${f(res.frFull, 1)}×`, note: 'Dowell F_R sweep' },
              ],
              actions: extActions,
            }
          : {
              release,
              primary: {
                label: 'TOTAL DC IR DROP',
                value: `${f(res.irDropMv, 1)} mV`,
                note: `${f(res.irDropPct, 2)}% of ${f(res.railVoltageV, 2)} V (≤ ${f(res.maxIrDropPct, 1)}%)`,
              },
              secondary: {
                label: 'SWISS-CHEESE / VIA CROWD',
                value: `${f(res.swissCheesePenalty, 2)}× · ${f(res.peakViaCurrentA, 2)} A`,
                note: `Web ${f(res.ligamentWebMm, 2)} mm · R=${f(res.rTotalPdnMohm, 2)} mΩ`,
              },
              metrics: [
                { label: 'PLANE / VIA R', value: `${f(res.rPlaneMohm, 2)} / ${f(res.rViaArrayMohm, 2)}`, note: 'mΩ' },
                { label: 'WEB J_MAX', value: `${f(res.webCurrentDensityAMm2, 1)} A/mm²`, note: `Porosity ${f(res.porosityPct, 0)}%` },
                { label: 'JOULE HEAT', value: `${f(res.jouleLossW, 2)} W`, note: `@ ${f(res.loadCurrentAmps, 0)} A` },
                { label: 'SHEET R_SQ', value: `${f(res.rSheetMohmSq, 2)} mΩ/□`, note: `${res.parallelPlanes}× ${res.planeCuOz} oz` },
              ],
              actions: extActions,
            };
      }

      case 'ext-field-solver-2d': {
        const extActions = (res.notes || []).map((note) => ({
          level: res.status === 'warn' ? 'WARN' : 'PASS',
          title: '2D Quasi-Static Laplace PDE Solution',
          detail: note,
        }));
        return {
          release,
          primary: {
            label: res.isDiff ? 'SOLVED Z_DIFF (2D PDE)' : 'SOLVED Z0 (2D PDE)',
            value: `${f(res.isDiff ? res.zDiffOhm : res.z0Ohm, 2)} Ω`,
            note: res.isDiff
              ? `Z_odd ${f(res.zOddOhm, 1)} / Z_even ${f(res.zEvenOhm, 1)} Ω`
              : `Δ vs Analyt ${res.deltaVsAnalyticalOhm >= 0 ? '+' : ''}${f(res.deltaVsAnalyticalOhm, 2)} Ω`,
          },
          secondary: {
            label: 'EFFECTIVE Dk / DELAY',
            value: `${f(res.erEff, 3)} · ${f(res.tpdPsPerIn, 1)} ps/in`,
            note: `${res.topology} (${res.gridNx}×${res.gridNy})`,
          },
          metrics: [
            { label: 'RLGC CAP C', value: `${f(res.cPfPerM, 1)} pF/m`, note: 'Gauss flux integral' },
            { label: 'RLGC IND L', value: `${f(res.lNhPerM, 0)} nH/m`, note: 'Vacuum dual-solve' },
            { label: 'ETCH W_TOP', value: `${f(res.wTopMils, 2)} mil`, note: `${res.etchAngleDeg}° sidewall` },
            { label: 'PEAK |E(x,y)|', value: `${f(res.peakEFieldVPerMil, 3)} V/mil`, note: `${res.totalIterations} SOR iters` },
          ],
          actions: extActions,
        };
      }

      case 'ext-ipc7351-land-pattern': {
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' ? 'FAIL' : 'WARN',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (extActions.length === 0) {
          extActions.push({
            level: 'PASS',
            title: `IPC-7351B ${res.ipcName}`,
            detail: `RSS land pattern compliant (${res.zeroOrientation}, Pin 1 ${res.pin1Location}).`,
          });
        }
        return {
          release,
          primary: {
            label: 'PAD SIZE (L × W)',
            value: `${f(res.padLengthMm, 2)} × ${f(res.padWidthMm, 2)} mm`,
            note: `${f(res.padLengthMils, 1)} × ${f(res.padWidthMils, 1)} mil`,
          },
          secondary: {
            label: 'COURTYARD (IPC-7351B)',
            value: `${f(res.courtyardLengthMm, 2)} × ${f(res.courtyardWidthMm, 2)} mm`,
            note: `Excess +${f(res.courtyardExcessMm, 2)} mm (${res.densityLevel})`,
          },
          metrics: [
            { label: 'Z_MAX OUTER', value: `${f(res.zMaxMm, 2)} mm`, note: 'Outer heel-to-toe' },
            { label: 'G_MIN GAP', value: `${f(res.gMinMm, 2)} mm`, note: 'Inner pad clearance' },
            { label: 'MASK WEB', value: `${f(res.adjMaskWebMm, 3)} mm`, note: 'Min 0.10 mm LPI dam' },
            { label: 'IPC NAME', value: res.ipcName, note: res.zeroOrientation },
          ],
          actions: extActions,
        };
      }

      case 'ext-flex-rigidflex': {
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' ? 'FAIL' : 'WARN',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (extActions.length === 0) {
          extActions.push({
            level: 'PASS',
            title: `IPC-2223E/F & IPC-6013E (${res.ipcClass})`,
            detail: `${res.flexType} ${res.applicationMode} bend radius, strain, and PTH/wrap plating pass.`,
          });
        }
        return {
          release,
          primary: {
            label: `MIN BEND RADIUS (${res.minRadiusMultiplier}×t)`,
            value: `${f(res.minBendRadiusMm, 2)} mm`,
            note: `Actual R=${f(res.bendRadiusMm, 2)} mm (${f(res.bendRatioActual, 1)}×t)`,
          },
          secondary: {
            label: 'CU BENDING STRAIN (ε)',
            value: `${f(res.cuStrainPct, 2)} %`,
            note: `Limit ≤ ${f(res.maxCuStrainLimitPct, 2)}% (${res.copperFoilType} Cu)`,
          },
          metrics: [
            { label: 'FLEX THICK', value: `${f(res.totalFlexThicknessUm, 0)} µm`, note: `${res.copperLayerCount}L ${res.adhesiveMode}` },
            { label: 'EST CYCLES', value: res.estFlexCycles >= 1e6 ? `${(res.estFlexCycles / 1e6).toFixed(1)}M+` : `${res.estFlexCycles}`, note: 'Coffin-Manson est.' },
            { label: 'IPC-6013E PTH', value: res.minPthAvgUm > 0 ? `≥${res.minPthAvgUm} µm` : 'N/A', note: `Actual ${f(res.pthWallPlatingUm, 0)} µm` },
            { label: 'CU WRAP', value: res.minWrapUm > 0 ? `≥${res.minWrapUm} µm` : 'N/A', note: `Actual ${f(res.cuWrapUm, 0)} µm` },
          ],
          actions: extActions,
        };
      }

      case 'ext-laminate-cavity-qa': {
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' ? 'FAIL' : 'WARN',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (extActions.length === 0) {
          extActions.push({
            level: 'PASS',
            title: `${res.selectedLaminate.standard} · ${res.cavityType} · IPC-TM-650`,
            detail: 'Selected laminate, embedded cavity keepouts, and QA coupons all pass.',
          });
        }
        return {
          release,
          primary: {
            label: 'SELECTED LAMINATE',
            value: res.selectedLaminate.standard,
            note: `Dk ${res.selectedLaminate.dk} · Df ${res.selectedLaminate.df} · Tg ${res.selectedLaminate.tgC}°C`,
          },
          secondary: {
            label: 'Z-CTE EXPANSION / CAVITY',
            value: `${f(res.selectedLaminate.zExpansionPct, 2)}% · ${f(res.remainingFloorMils, 1)} mil`,
            note: `${res.cavityType} floor ±${res.depthTolMils} mil`,
          },
          metrics: [
            { label: 'IST 2.6.26A', value: `${f(res.istDeltaRPct, 2)}%`, note: res.istPass ? 'PASS ≤10%' : 'FAIL >10%' },
            { label: 'REFLOW 2.6.27B', value: `${f(res.reflowDeltaRPct, 2)}%`, note: res.reflowPass ? 'PASS <5%' : 'FAIL ≥5%' },
            { label: 'TDR 2.5.5.7A', value: `${res.tdrErrorPct >= 0 ? '+' : ''}${f(res.tdrErrorPct, 2)}%`, note: `Limit ±${res.tdrLimitPct}%` },
            { label: 'REQ COUPONS', value: `${res.requiredCoupons.filter((c) => c.mandatory).length} / ${res.requiredCoupons.length}`, note: 'IPC-2221 App. A' },
          ],
          actions: extActions,
        };
      }

      case 'ext-uhdi-msap': {
        const active = res.active || {};
        const extActions = (res.warnings || []).map((w) => ({
          level: w.severity === 'FAIL' ? 'FAIL' : 'WARN',
          title: w.code.replace(/_/g, ' '),
          detail: w.message,
        }));
        if (extActions.length === 0) {
          extActions.push({
            level: 'PASS',
            title: `${res.processNode?.shortLabel || 'mSAP'} ${res.traceWidthUm}/${res.traceSpaceUm} µm (${res.ipcClass})`,
            detail: `Vertical ${active.sidewallDeg}° profile, UV-laser microvia AR ${f(res.microviaAR, 2)}:1, and ${res.bgaPitchMm} mm BGA escape pass.`,
          });
        }
        return {
          release,
          primary: {
            label: `${String(res.processNode?.shortLabel || 'mSAP').toUpperCase()} Z0 / Z_DIFF`,
            value: `${f(active.z0Ohm, 1)} / ${f(active.zDiffOhm, 1)} Ω`,
            note: `Tol ±${active.impedanceTolPct}% · ΔZ vs Subtractive ${f(res.etchImpedanceShiftOhm, 1)} Ω`,
          },
          secondary: {
            label: 'EXACT DC R & HF LOSS',
            value: `${f(active.rDcOhmPerIn, 2)} Ω/in`,
            note: `${f(res.totalLossDb, 2)} dB @ ${res.freqGHz} GHz (${res.traceLengthIn} in)`,
          },
          metrics: [
            { label: 'MICROVIA AR', value: `${f(res.microviaAR, 2)}:1`, note: `${res.microviaDrillUm} µm UV drill`, tone: res.microviaAR > 1 ? 'red' : 'green' },
            { label: 'CAPTURE RING', value: `${f(res.captureAnnularRingUm, 0)} µm`, note: `Req ≥${res.reqCaptureAnnularUm} µm` },
            { label: 'BGA ESCAPE', value: `${active.tracksPerChannel} trk/ch`, note: `${active.escapeSignalLayers} Sig Layers` },
            { label: 'IPC-2152 I_MAX', value: `${f(res.ipcMaxCurrentAmps, 2)} A`, note: `Drop ${f(res.dcVoltageDropMv, 1)} mV` },
          ],
          actions: extActions,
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
