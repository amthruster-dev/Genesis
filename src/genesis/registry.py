"""Registry of available Genesis modules."""

from __future__ import annotations

from genesis.modules import actuator, heat_exchanger, magnetism, muffler, rocket_motor

MODULES = {
    muffler.name: muffler,
    rocket_motor.name: rocket_motor,
    actuator.name: actuator,
    heat_exchanger.name: heat_exchanger,
    magnetism.name: magnetism,
}
