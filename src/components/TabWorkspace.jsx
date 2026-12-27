import React from 'react';
import {
  BandwidthTab,
  ConductorImpedanceTab,
  ConductorPropertiesTab,
  DifferentialPairsTab,
  ErEffectiveTab,
  WavelengthTab,
} from './tabs/GroupATabs.jsx';
import {
  MechanicalTab,
  MinSpacingTab,
  PadstackTab,
  ViaPropertiesTab,
} from './tabs/GroupBTabs.jsx';
import {
  EmbeddedResistorsTab,
  FusingCurrentTab,
  PdnTab,
  PlanarInductorsTab,
  PpmXtalTab,
  ThermalTab,
  XlXcTab,
} from './tabs/GroupCTabs.jsx';
import { ConversionTab, OhmsLawTab } from './tabs/GroupDTabs.jsx';
import {
  ExtDfmMaskRingTab,
  ExtIecCreepageTab,
  ExtLossRoughnessTab,
  ExtStackupPlannerTab,
  ExtStencilSpiTab,
  ExtViaStitchingTab,
} from './tabs/GroupETabs.jsx';
import {
  ExtFiberWeaveTab,
  ExtHdiBgaTab,
  ExtSerdesChannelTab,
} from './tabs/GroupFTabs.jsx';
import {
  ExtEmiSlotShieldTab,
  ExtIrPlanarMagTab,
} from './tabs/GroupGTabs.jsx';
import FieldSolver2dTab from './tabs/FieldSolver2dTab.jsx';
import {
  ExtIpc7351Tab,
  ExtFlexRigidFlexTab,
  ExtLaminateCavityQaTab,
} from './tabs/Wave2IpcTabs.jsx';
import { ExtUhdiMsapTab } from './tabs/Wave3UhdiTab.jsx';

const TAB_COMPONENTS = {
  bandwidth: BandwidthTab,
  'conductor-impedance': ConductorImpedanceTab,
  'conductor-properties': ConductorPropertiesTab,
  'differential-pairs': DifferentialPairsTab,
  'er-effective': ErEffectiveTab,
  wavelength: WavelengthTab,
  'via-properties': ViaPropertiesTab,
  padstack: PadstackTab,
  mechanical: MechanicalTab,
  'min-spacing': MinSpacingTab,
  pdn: PdnTab,
  'fusing-current': FusingCurrentTab,
  thermal: ThermalTab,
  'embedded-resistors': EmbeddedResistorsTab,
  'planar-inductors': PlanarInductorsTab,
  'ppm-xtal': PpmXtalTab,
  'xl-xc': XlXcTab,
  'ohms-law': OhmsLawTab,
  conversion: ConversionTab,
  'ext-stackup-planner': ExtStackupPlannerTab,
  'ext-via-stitching': ExtViaStitchingTab,
  'ext-dfm-mask-ring': ExtDfmMaskRingTab,
  'ext-loss-roughness': ExtLossRoughnessTab,
  'ext-iec-creepage': ExtIecCreepageTab,
  'ext-stencil-spi': ExtStencilSpiTab,
  'ext-fiber-weave': ExtFiberWeaveTab,
  'ext-hdi-bga': ExtHdiBgaTab,
  'ext-serdes-channel': ExtSerdesChannelTab,
  'ext-emi-slot-shield': ExtEmiSlotShieldTab,
  'ext-ir-planar-mag': ExtIrPlanarMagTab,
  'ext-field-solver-2d': FieldSolver2dTab,
  'ext-ipc7351-land-pattern': ExtIpc7351Tab,
  'ext-flex-rigidflex': ExtFlexRigidFlexTab,
  'ext-laminate-cavity-qa': ExtLaminateCavityQaTab,
  'ext-uhdi-msap': ExtUhdiMsapTab,
};

export default function TabWorkspace({
  activeModule,
  inputs,
  result,
  globalOpts,
  programOpts,
  onChangeInput,
  onSendToWavelength,
  activeFabId = null,
  onApplyFabPreset = null,
  onExportEda = null,
  onOpenSignOff = null,
}) {
  const Component = TAB_COMPONENTS[activeModule.id];
  if (!Component) return null;

  return (
    <Component
      inputs={inputs}
      result={result}
      globalOpts={globalOpts}
      programOpts={programOpts}
      onChange={onChangeInput}
      onSendToWavelength={onSendToWavelength}
      activeFabId={activeFabId}
      onApplyFabPreset={onApplyFabPreset}
      onExportEda={onExportEda}
      onOpenSignOff={onOpenSignOff}
    />
  );
}
