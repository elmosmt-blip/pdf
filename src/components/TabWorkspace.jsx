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
};

export default function TabWorkspace({
  activeModule,
  inputs,
  result,
  globalOpts,
  programOpts,
  onChangeInput,
  onSendToWavelength,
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
    />
  );
}
