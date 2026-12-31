"""Heatsink (finned enclosure/cooling) module.

Theoretical model only. Generates a rectangular finned heatsink and
estimates thermal resistance and natural/forced convection cooling
performance using standard fin-array heat-transfer equations.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "heatsink"

AIR_K = 0.026  # W/(m*K) thermal conductivity of air
AIR_DENSITY = 1.225
AIR_CP = 1005.0
AIR_VISCOSITY = 1.81e-5
AIR_PRANDTL = 0.71

MATERIAL_K = {
    "aluminum_6061": 167.0,
    "aluminum_1100": 222.0,
    "copper": 401.0,
    "pla_printed": 0.13,  # for reference only, plastic is a poor heatsink
}


def _fin_array_mesh(base_w: float, base_d: float, base_h: float, fin_h: float, fin_t: float, n_fins: float) -> Geometry:
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    def add_box(x0, x1, y0, y1, z0, z1):
        base = len(verts)
        pts = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        verts.extend(pts)
        idx = [
            (0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
            (0, 5, 1), (0, 4, 5), (1, 6, 2), (1, 5, 6),
            (2, 7, 3), (2, 6, 7), (3, 4, 0), (3, 7, 4),
        ]
        faces.extend([(base + a, base + b, base + c) for a, b, c in idx])

    add_box(-base_w / 2, base_w / 2, -base_d / 2, base_d / 2, 0, base_h)

    n = int(n_fins)
    spacing = base_w / n if n > 0 else base_w
    for i in range(n):
        x0 = -base_w / 2 + i * spacing + (spacing - fin_t) / 2
        x1 = x0 + fin_t
        add_box(x0, x1, -base_d / 2, base_d / 2, base_h, base_h + fin_h)

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: base_width_mm, base_depth_mm, base_thickness_mm, fin_height_mm, fin_thickness_mm, n_fins"""

    return _fin_array_mesh(
        params["base_width_mm"],
        params["base_depth_mm"],
        params["base_thickness_mm"],
        params["fin_height_mm"],
        params["fin_thickness_mm"],
        params["n_fins"],
    )


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    base_w = params["base_width_mm"] / 1000.0
    base_d = params["base_depth_mm"] / 1000.0
    fin_h = params["fin_height_mm"] / 1000.0
    fin_t = params["fin_thickness_mm"] / 1000.0
    n_fins = int(params["n_fins"])
    material = params.get("material", "aluminum_6061")
    heat_input_w = params.get("heat_input_w", 10.0)
    air_velocity_m_s = params.get("air_velocity_m_s", 0.0)  # 0 = natural convection
    delta_t_ambient_k = params.get("max_delta_t_k", 40.0)

    k_material = MATERIAL_K.get(material, MATERIAL_K["aluminum_6061"])
    fin_spacing = (base_w / n_fins) - fin_t if n_fins > 0 else base_w

    if air_velocity_m_s > 0.01:
        # Forced convection, flat-plate approximation over fin surface
        reynolds = AIR_DENSITY * air_velocity_m_s * base_d / AIR_VISCOSITY
        nusselt = 0.664 * reynolds**0.5 * AIR_PRANDTL ** (1 / 3) if reynolds > 0 else 1.0
        h_conv = nusselt * AIR_K / base_d if base_d > 0 else 5.0
        mode = "forced"
    else:
        # Natural convection, simplified vertical-plate correlation
        h_conv = 1.42 * (delta_t_ambient_k / fin_h) ** 0.25 if fin_h > 0 else 5.0
        mode = "natural"

    # Fin efficiency (straight rectangular fin, adiabatic tip approximation)
    m = math.sqrt((2 * h_conv) / (k_material * fin_t)) if k_material > 0 and fin_t > 0 else 0.0
    fin_efficiency = math.tanh(m * fin_h) / (m * fin_h) if m * fin_h > 0 else 1.0

    single_fin_area = 2 * fin_h * base_d  # two sides, ignore tip
    total_fin_area = n_fins * single_fin_area * fin_efficiency
    base_exposed_area = (base_w * base_d) - (n_fins * fin_t * base_d)
    total_area = total_fin_area + base_exposed_area

    thermal_resistance_k_per_w = 1.0 / (h_conv * total_area) if (h_conv * total_area) > 0 else float("inf")

    predicted_delta_t_k = heat_input_w * thermal_resistance_k_per_w

    warnings = []
    if material == "pla_printed":
        warnings.append(
            "Printed plastic has very low thermal conductivity vs metal; "
            "this will significantly underperform an aluminum heatsink of "
            "the same shape — use for enclosure/fit-check only."
        )
    if fin_spacing < 0.003:
        warnings.append(
            f"Fin spacing ({fin_spacing * 1000:.1f} mm) is tight for natural "
            "convection; boundary layers from adjacent fins may merge and "
            "reduce effective cooling."
        )
    if predicted_delta_t_k > delta_t_ambient_k:
        warnings.append(
            f"Predicted temperature rise ({predicted_delta_t_k:.1f} K) exceeds "
            f"your target max ({delta_t_ambient_k} K); add more fin area, "
            "increase airflow, or use a higher-conductivity material."
        )

    return SimulationResult(
        predictions={
            "convection_mode": mode,
            "convection_coefficient_w_m2k": round(h_conv, 2),
            "fin_efficiency": round(fin_efficiency, 3),
            "total_surface_area_m2": round(total_area, 5),
            "thermal_resistance_k_per_w": round(thermal_resistance_k_per_w, 3),
            "predicted_temp_rise_k": round(predicted_delta_t_k, 1),
        },
        warnings=warnings,
        notes=[
            "Simplified flat-plate/vertical-fin convection correlations; "
            "real finned-heatsink behavior (especially at close fin "
            "spacing or with forced airflow from a specific fan) benefits "
            "from CFD validation.",
            "Radiation heat transfer is not included (usually minor for "
            "typical electronics cooling temperature rises).",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "For real electronics cooling, print only as a fit-check/fixture "
        "unless printing in a thermally conductive filament — plastic "
        "heatsinks underperform metal significantly (see material warning).",
        "Thin fins may be fragile when 3D printed — verify minimum fin "
        "thickness against your printer/material's reliable wall limits.",
        "Add a flat, machined or sanded base-mounting surface for good "
        "thermal contact with the heat source; as-printed surfaces may "
        "need post-processing.",
    ]
