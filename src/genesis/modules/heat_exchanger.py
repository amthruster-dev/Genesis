"""Heat exchanger module (analogous to Noyron HX).

Theoretical model only. Generates a shell-and-tube style heat
exchanger core (straight tube bundle inside a shell) and estimates
thermal performance using the effectiveness-NTU method.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "heat_exchanger"

WATER_CP = 4186.0  # J/(kg*K)
WATER_DENSITY = 997.0  # kg/m^3
WATER_K = 0.6  # W/(m*K) thermal conductivity
WATER_VISCOSITY = 8.9e-4  # Pa*s
WATER_PRANDTL = 6.0


def _tube_bundle_mesh(
    shell_radius: float, tube_radius: float, length: float, n_tubes: int, segments: int = 16
) -> Geometry:
    """A shell (outer cylinder) plus a ring of parallel tubes inside it."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    def add_cylinder(cx: float, cy: float, radius: float) -> None:
        base = len(verts)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x, y = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
            verts.append((x, y, 0.0))
            verts.append((x, y, length))
        for i in range(segments):
            i0, i1 = base + i * 2, base + ((i + 1) % segments) * 2
            b0, t0, b1, t1 = i0, i0 + 1, i1, i1 + 1
            faces.append((b0, t0, t1))
            faces.append((b0, t1, b1))

    add_cylinder(0.0, 0.0, shell_radius)

    tube_ring_radius = shell_radius * 0.6
    for t in range(n_tubes):
        angle = 2 * math.pi * t / n_tubes
        cx, cy = tube_ring_radius * math.cos(angle), tube_ring_radius * math.sin(angle)
        add_cylinder(cx, cy, tube_radius)

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: shell_diameter_mm, tube_outer_diameter_mm, length_mm, n_tubes"""

    shell_r = params["shell_diameter_mm"] / 2.0
    tube_r = params["tube_outer_diameter_mm"] / 2.0
    length = params["length_mm"]
    n_tubes = int(params.get("n_tubes", 7))
    return _tube_bundle_mesh(shell_r, tube_r, length, n_tubes)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    tube_od = params["tube_outer_diameter_mm"] / 1000.0
    tube_wall = params.get("tube_wall_mm", 1.0) / 1000.0
    tube_id = tube_od - 2 * tube_wall
    length = params["length_mm"] / 1000.0
    n_tubes = int(params.get("n_tubes", 7))

    hot_mass_flow = params.get("hot_mass_flow_kg_s", 0.1)
    cold_mass_flow = params.get("cold_mass_flow_kg_s", 0.1)
    hot_inlet_temp_k = params.get("hot_inlet_temp_k", 353.15)  # 80C
    cold_inlet_temp_k = params.get("cold_inlet_temp_k", 293.15)  # 20C
    k_wall = params.get("tube_wall_conductivity_w_mk", 15.0)  # stainless-ish

    tube_flow_area = n_tubes * math.pi * (tube_id / 2) ** 2
    velocity = (cold_mass_flow / WATER_DENSITY) / tube_flow_area if tube_flow_area > 0 else 0

    reynolds = WATER_DENSITY * velocity * tube_id / WATER_VISCOSITY
    if reynolds > 2300:
        nusselt = 0.023 * reynolds**0.8 * WATER_PRANDTL**0.4  # Dittus-Boelter, heating
        h_inside = nusselt * WATER_K / tube_id
    else:
        h_inside = 3.66 * WATER_K / tube_id  # laminar, constant wall temp

    h_outside = h_inside * 0.8  # simplifying assumption, shell-side similar order

    tube_surface_area = n_tubes * math.pi * tube_od * length

    r_wall = tube_wall / k_wall
    u_overall = 1.0 / (1.0 / h_inside + r_wall + 1.0 / h_outside)

    c_hot = hot_mass_flow * WATER_CP
    c_cold = cold_mass_flow * WATER_CP
    c_min = min(c_hot, c_cold)
    c_max = max(c_hot, c_cold)
    c_ratio = c_min / c_max if c_max > 0 else 0

    ntu = u_overall * tube_surface_area / c_min if c_min > 0 else 0

    if c_ratio < 0.999:
        effectiveness = (1 - math.exp(-ntu * (1 - c_ratio))) / (
            1 - c_ratio * math.exp(-ntu * (1 - c_ratio))
        )
    else:
        effectiveness = ntu / (1 + ntu)

    q_max = c_min * (hot_inlet_temp_k - cold_inlet_temp_k)
    q_actual = effectiveness * q_max

    cold_outlet_temp_k = cold_inlet_temp_k + q_actual / c_cold if c_cold > 0 else cold_inlet_temp_k
    hot_outlet_temp_k = hot_inlet_temp_k - q_actual / c_hot if c_hot > 0 else hot_inlet_temp_k

    warnings = []
    if velocity > 3.0:
        warnings.append(
            f"Tube-side velocity ({velocity:.1f} m/s) is high; check erosion/pressure-drop limits."
        )
    if effectiveness < 0.3:
        warnings.append(
            f"Effectiveness ({effectiveness:.2f}) is low; consider more tubes, "
            "more length, or counter-flow arrangement."
        )

    return SimulationResult(
        predictions={
            "overall_u_w_m2k": round(u_overall, 1),
            "heat_transfer_area_m2": round(tube_surface_area, 4),
            "ntu": round(ntu, 3),
            "effectiveness": round(effectiveness, 3),
            "heat_duty_w": round(q_actual, 1),
            "cold_outlet_temp_c": round(cold_outlet_temp_k - 273.15, 1),
            "hot_outlet_temp_c": round(hot_outlet_temp_k - 273.15, 1),
            "tube_side_velocity_m_s": round(velocity, 2),
            "reynolds_number": round(reynolds, 0),
        },
        warnings=warnings,
        notes=[
            "Effectiveness-NTU model assuming water on both sides as a "
            "theoretical default; override fluid properties for other media.",
            "Assumes a simplified counter-flow arrangement with uniform "
            "tube distribution; real baffle/shell-side flow is more complex.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Shell and tubes printed separately recommended; tube bundle may "
        "need support material removed from inside each tube bore.",
        "For pressure-containing use, do not rely on 3D-printed plastic "
        "parts without proper pressure-rating validation.",
        "Seal tube-to-shell interfaces (e.g. with epoxy or gaskets) — this "
        "model does not generate tube-sheet sealing features.",
    ]
