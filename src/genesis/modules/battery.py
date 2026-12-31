"""Battery pack module.

Theoretical model only. Generates a cylindrical cell-pack enclosure
geometry and estimates pack-level energy, voltage, capacity and
discharge characteristics from cell-level parameters (series/parallel
configuration).
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "battery"

# Approximate nominal voltage and energy density by chemistry.
CHEMISTRY = {
    "li_ion_nmc": {"nominal_v": 3.7, "wh_per_kg": 250.0, "wh_per_l": 650.0},
    "li_ion_lfp": {"nominal_v": 3.2, "wh_per_kg": 160.0, "wh_per_l": 350.0},
    "nimh": {"nominal_v": 1.2, "wh_per_kg": 80.0, "wh_per_l": 220.0},
    "lead_acid": {"nominal_v": 2.0, "wh_per_kg": 40.0, "wh_per_l": 90.0},
}


def _pack_enclosure_mesh(width: float, depth: float, height: float) -> Geometry:
    """Simple rectangular box enclosure."""

    w, d, h = width / 2, depth / 2, height
    verts = [
        (-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0),
        (-w, -d, h), (w, -d, h), (w, d, h), (-w, d, h),
    ]
    faces = [
        (0, 1, 2), (0, 2, 3),  # bottom
        (4, 6, 5), (4, 7, 6),  # top
        (0, 5, 1), (0, 4, 5),  # side
        (1, 6, 2), (1, 5, 6),
        (2, 7, 3), (2, 6, 7),
        (3, 4, 0), (3, 7, 4),
    ]
    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: cell_diameter_mm, cell_height_mm, series_count, parallel_count"""

    cell_d = params["cell_diameter_mm"]
    cell_h = params["cell_height_mm"]
    series = int(params["series_count"])
    parallel = int(params["parallel_count"])

    cols = math.ceil(math.sqrt(series * parallel))
    rows = math.ceil((series * parallel) / cols)
    margin = 2.0  # mm wall clearance

    width = cols * cell_d + margin * 2
    depth = rows * cell_d + margin * 2
    height = cell_h + margin * 2

    return _pack_enclosure_mesh(width, depth, height)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    series = int(params["series_count"])
    parallel = int(params["parallel_count"])
    cell_capacity_ah = params.get("cell_capacity_ah", 3.0)
    chemistry = params.get("chemistry", "li_ion_nmc")
    discharge_c_rate = params.get("discharge_c_rate", 1.0)
    cell_mass_g = params.get("cell_mass_g", 45.0)

    chem = CHEMISTRY.get(chemistry, CHEMISTRY["li_ion_nmc"])
    nominal_v = chem["nominal_v"]

    pack_voltage = nominal_v * series
    pack_capacity_ah = cell_capacity_ah * parallel
    pack_energy_wh = pack_voltage * pack_capacity_ah
    pack_mass_kg = (cell_mass_g * series * parallel) / 1000.0

    max_continuous_current_a = pack_capacity_ah * discharge_c_rate
    max_power_w = pack_voltage * max_continuous_current_a
    runtime_at_discharge_h = 1.0 / discharge_c_rate if discharge_c_rate > 0 else float("inf")

    energy_density_wh_per_kg = pack_energy_wh / pack_mass_kg if pack_mass_kg > 0 else 0.0

    warnings = []
    if discharge_c_rate > 3.0:
        warnings.append(
            f"Discharge rate ({discharge_c_rate}C) is aggressive; check the "
            "specific cell's datasheet max continuous discharge rating."
        )
    if series > 1 and parallel > 1:
        warnings.append(
            "Series-parallel pack requires cell balancing (BMS) and matched "
            "internal resistance across parallel groups."
        )

    return SimulationResult(
        predictions={
            "pack_voltage_v": round(pack_voltage, 2),
            "pack_capacity_ah": round(pack_capacity_ah, 2),
            "pack_energy_wh": round(pack_energy_wh, 1),
            "pack_mass_kg": round(pack_mass_kg, 3),
            "energy_density_wh_per_kg": round(energy_density_wh_per_kg, 1),
            "max_continuous_current_a": round(max_continuous_current_a, 2),
            "max_power_w": round(max_power_w, 1),
            "runtime_at_discharge_rate_h": round(runtime_at_discharge_h, 2),
        },
        warnings=warnings,
        notes=[
            "Nominal-voltage, datasheet-level model; does not include "
            "internal resistance, temperature effects, or aging/cycle life.",
            "A battery management system (BMS) is required for any "
            "multi-cell li-ion/LFP pack — this module does not design one.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Enclosure only — source actual cells and a BMS matched to the "
        "series/parallel configuration; do not 3D-print cell holders "
        "without verifying fire-safe material and ventilation.",
        "Add fused interconnects and nickel-strip or busbar welding plans "
        "separately; this model does not generate electrical interconnects.",
        "Battery work carries real fire/chemical hazard — follow the cell "
        "manufacturer's handling and charging guidance exactly.",
    ]
