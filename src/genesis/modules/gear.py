"""Spur gear module.

Theoretical model only. Generates a simple spur gear tooth-profile
approximation (involute-like outline via trapezoidal teeth) and
estimates ratio, torque, and basic tooth bending stress using the
Lewis equation.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "gear"

# Lewis form factor approximation (simplified, varies with tooth count).
def _lewis_form_factor(n_teeth: int) -> float:
    # Rough interpolation of standard Lewis form factor tables for 20-deg
    # full-depth involute teeth.
    table = {12: 0.245, 17: 0.277, 24: 0.302, 36: 0.314, 60: 0.332, 150: 0.342}
    keys = sorted(table)
    if n_teeth <= keys[0]:
        return table[keys[0]]
    if n_teeth >= keys[-1]:
        return table[keys[-1]]
    for i in range(len(keys) - 1):
        if keys[i] <= n_teeth <= keys[i + 1]:
            k0, k1 = keys[i], keys[i + 1]
            frac = (n_teeth - k0) / (k1 - k0)
            return table[k0] + frac * (table[k1] - table[k0])
    return 0.3


def _gear_mesh(pitch_radius: float, n_teeth: int, face_width: float, addendum: float, dedendum: float) -> Geometry:
    """Simplified gear disk with trapezoidal tooth bumps (visual/print approximation)."""

    outer_r = pitch_radius + addendum
    root_r = pitch_radius - dedendum
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    points_per_tooth = 4
    total_points = n_teeth * points_per_tooth

    def add_ring(z: float) -> int:
        base = len(verts)
        for t in range(n_teeth):
            a0 = 2 * math.pi * t / n_teeth
            tooth_span = (2 * math.pi / n_teeth) * 0.5
            angles = [a0, a0 + tooth_span * 0.3, a0 + tooth_span * 0.7, a0 + tooth_span]
            radii = [root_r, outer_r, outer_r, root_r]
            for a, r in zip(angles, radii):
                verts.append((r * math.cos(a), r * math.sin(a), z))
        center = len(verts)
        verts.append((0.0, 0.0, z))
        return base, center

    base_b, center_b = add_ring(0.0)
    base_t, center_t = add_ring(face_width)

    for i in range(total_points):
        i0, i1 = base_b + i, base_b + (i + 1) % total_points
        faces.append((center_b, i1, i0))
    for i in range(total_points):
        i0, i1 = base_t + i, base_t + (i + 1) % total_points
        faces.append((center_t, i0, i1))
    for i in range(total_points):
        i0, i1 = base_b + i, base_b + (i + 1) % total_points
        t0, t1 = base_t + i, base_t + (i + 1) % total_points
        faces.append((i0, t0, t1))
        faces.append((i0, t1, i1))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: module_mm, n_teeth, face_width_mm"""

    module = params["module_mm"]
    n_teeth = int(params["n_teeth"])
    face_width = params["face_width_mm"]

    pitch_radius = (module * n_teeth) / 2.0
    addendum = module
    dedendum = 1.25 * module

    return _gear_mesh(pitch_radius, n_teeth, face_width, addendum, dedendum)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    module = params["module_mm"] / 1000.0
    n_teeth = int(params["n_teeth"])
    face_width = params["face_width_mm"] / 1000.0
    input_torque_nm = params.get("input_torque_nm", 1.0)
    mating_teeth = int(params.get("mating_gear_teeth", n_teeth))
    material_allowable_stress_mpa = params.get("allowable_bending_stress_mpa", 55.0)

    gear_ratio = mating_teeth / n_teeth if n_teeth > 0 else 0.0
    pitch_diameter = module * n_teeth
    pitch_radius = pitch_diameter / 2.0

    tangential_force_n = input_torque_nm / pitch_radius if pitch_radius > 0 else 0.0

    # Lewis equation: sigma = Ft / (face_width * module * Y)
    y_factor = _lewis_form_factor(n_teeth)
    bending_stress_pa = tangential_force_n / (face_width * module * y_factor) if (face_width * module * y_factor) > 0 else float("inf")
    bending_stress_mpa = bending_stress_pa / 1e6

    safety_factor = material_allowable_stress_mpa / bending_stress_mpa if bending_stress_mpa > 0 else float("inf")

    output_torque_nm = input_torque_nm * gear_ratio

    warnings = []
    if safety_factor < 1.5:
        warnings.append(
            f"Tooth bending safety factor ({safety_factor:.2f}) is low; "
            "increase module, face width, or reduce torque."
        )
    if n_teeth < 12:
        warnings.append(
            f"Tooth count ({n_teeth}) is low; undercutting may occur with "
            "standard involute tooling, weakening the tooth root."
        )

    return SimulationResult(
        predictions={
            "pitch_diameter_mm": round(pitch_diameter * 1000, 2),
            "gear_ratio": round(gear_ratio, 3),
            "tangential_force_n": round(tangential_force_n, 2),
            "bending_stress_mpa": round(bending_stress_mpa, 2),
            "safety_factor": round(safety_factor, 2),
            "output_torque_nm": round(output_torque_nm, 3),
        },
        warnings=warnings,
        notes=[
            "Lewis bending-stress equation (static, no dynamic/shock factor); "
            "does not include contact (Hertzian) stress, which often governs "
            "gear life in practice.",
            "Tooth profile here is a simplified trapezoidal approximation, "
            "not a true involute — use a dedicated gear-generation tool "
            "(e.g. a gear CAD plugin) for mating-accurate teeth before "
            "cutting or printing a functional gear train.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Tooth geometry is a visual/layout approximation, not a true "
        "involute profile — real meshing gears need a proper involute "
        "gear generator (e.g. FreeCAD's gear workbench) before printing.",
        "For printed plastic gears, add backlash (0.05-0.1mm per side "
        "typical) beyond standard metal-gear tolerances.",
        "Print with teeth oriented so layer lines run along the tooth "
        "root-to-tip direction for best bending strength.",
    ]
