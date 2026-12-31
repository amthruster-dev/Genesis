"""Registry of available Genesis modules."""

from __future__ import annotations

from genesis.modules import (
    actuator,
    antenna,
    battery,
    bearing,
    gear,
    heat_exchanger,
    heatsink,
    magnetism,
    muffler,
    piping,
    propeller,
    pump,
    rocket_motor,
    spring,
    structural_bracket,
)

MODULES = {
    muffler.name: muffler,
    rocket_motor.name: rocket_motor,
    actuator.name: actuator,
    heat_exchanger.name: heat_exchanger,
    magnetism.name: magnetism,
    battery.name: battery,
    structural_bracket.name: structural_bracket,
    pump.name: pump,
    propeller.name: propeller,
    gear.name: gear,
    spring.name: spring,
    antenna.name: antenna,
    piping.name: piping,
    heatsink.name: heatsink,
    bearing.name: bearing,
}
