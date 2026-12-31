"""Centrifugal pump / impeller module.

Theoretical model only. Generates a simple radial-blade impeller
geometry and estimates flow rate, head, and hydraulic power using
Euler's pump equation and affinity-law approximations.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "pump"

WATER_DENSITY = 997.0  # kg/m^3
GRAVITY = 9.80665  # m/s^2


def _impeller_mesh(outer_radius: float, inner_radius: float, height: float, n_blades: int, segments: int = 64) -> Geometry:
    """A simple two-disk radial-blade impeller approximation (shrouded disks + blade count noted)."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    def add_disk(radius: float, z: float, flip: bool) -> int:
        base = len(verts)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            verts.append((radius * math.cos(angle), radius * math.sin(angle), z))
        center = len(verts)
        verts.append((0.0, 0.0, z))
        for i in range(segments):
            i0, i1 = base + i, base + (i + 1) % segments
            if flip:
                faces.append((center, i1, i0))
            else:
                faces.append((center, i0, i1))
        return base

    add_disk(outer_radius, 0.0, flip=True)
    top_base = add_disk(outer_radius, height, flip=False)

    # connect outer rim
    for i in range(segments):
        i0, i1 = i, (i + 1) % segments
        t0, t1 = top_base + i, top_base + (i + 1) % segments
        faces.append((i0, t0, t1))
        faces.append((i0, t1, i1))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: outer_diameter_mm, inlet_diameter_mm, blade_height_mm, n_blades"""

    outer_r = params["outer_diameter_mm"] / 2.0
    inner_r = params["inlet_diameter_mm"] / 2.0
    height = params["blade_height_mm"]
    n_blades = int(params.get("n_blades", 6))
    return _impeller_mesh(outer_r, inner_r, height, n_blades)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    outer_d = params["outer_diameter_mm"] / 1000.0
    inlet_d = params["inlet_diameter_mm"] / 1000.0
    blade_height = params["blade_height_mm"] / 1000.0
    rpm = params.get("rpm", 2900.0)
    blade_exit_angle_deg = params.get("blade_exit_angle_deg", 25.0)
    n_blades = int(params.get("n_blades", 6))

    omega = 2 * math.pi * rpm / 60.0
    u2 = omega * (outer_d / 2.0)  # blade tip speed

    # Estimated flow rate from exit velocity triangle, simplified
    # (assumes radial inlet, no pre-swirl):
    beta2 = math.radians(blade_exit_angle_deg)
    slip_factor = 1 - (0.63 * math.pi / n_blades)  # Stodola slip factor approximation
    flow_area = math.pi * outer_d * blade_height
    # crude flow coefficient based on blade angle, bounded to reasonable range
    flow_coefficient = max(0.05, min(0.35, math.tan(beta2) * 0.3))
    flow_rate_m3s = flow_coefficient * u2 * flow_area

    vu2 = slip_factor * u2 - (flow_rate_m3s / flow_area) / max(math.tan(beta2), 0.05)
    euler_head_m = (u2 * vu2) / GRAVITY
    hydraulic_efficiency = 0.65  # typical small-pump assumption

    actual_head_m = max(euler_head_m * hydraulic_efficiency, 0.0)
    hydraulic_power_w = WATER_DENSITY * GRAVITY * flow_rate_m3s * actual_head_m
    shaft_power_w = hydraulic_power_w / hydraulic_efficiency if hydraulic_efficiency > 0 else 0.0

    specific_speed = (
        rpm * math.sqrt(flow_rate_m3s) / (actual_head_m**0.75) if actual_head_m > 0 else 0.0
    )

    warnings = []
    if u2 > 60:
        warnings.append(
            f"Blade tip speed ({u2:.1f} m/s) is high; check for cavitation "
            "risk and consider a larger inlet diameter."
        )
    if actual_head_m < 0.5:
        warnings.append(
            f"Estimated head ({actual_head_m:.2f} m) is low; increase RPM, "
            "outer diameter, or blade exit angle."
        )

    return SimulationResult(
        predictions={
            "blade_tip_speed_m_s": round(u2, 2),
            "estimated_flow_rate_m3_h": round(flow_rate_m3s * 3600, 2),
            "estimated_head_m": round(actual_head_m, 2),
            "hydraulic_power_w": round(hydraulic_power_w, 1),
            "shaft_power_w": round(shaft_power_w, 1),
            "specific_speed": round(specific_speed, 1),
        },
        warnings=warnings,
        notes=[
            "Simplified Euler pump-equation model with an assumed slip "
            "factor and hydraulic efficiency; actual performance depends "
            "heavily on volute/casing design, which this module does not generate.",
            "Treat as a first-pass sizing estimate, validate with a flow "
            "bench test before relying on these numbers.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Impeller geometry only, simplified as shrouded disks — actual "
        "curved blade profiles must be added in a CAD tool for real "
        "pumping performance.",
        "A matching volute/casing is required and not generated by this "
        "module; mismatch between impeller and casing significantly "
        "affects real performance.",
        "Print in a water-resistant material (PETG, ABS) and seal porous "
        "layers if used with liquids.",
    ]
