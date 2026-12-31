"""Helical compression spring module.

Theoretical model only. Generates a helical coil spring geometry and
estimates spring rate, max stress, and solid height using standard
spring-design equations.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "spring"

MATERIALS = {
    "music_wire": {"shear_modulus_gpa": 79.3, "allowable_shear_mpa": 850.0},
    "stainless_302": {"shear_modulus_gpa": 69.0, "allowable_shear_mpa": 620.0},
    "spring_steel": {"shear_modulus_gpa": 77.0, "allowable_shear_mpa": 700.0},
}


def _helix_mesh(coil_radius: float, wire_radius: float, pitch: float, n_coils: float, segments_per_coil: int = 24) -> Geometry:
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    total_segments = max(int(n_coils * segments_per_coil), 8)
    circle_segments = 8

    for i in range(total_segments + 1):
        t = i / segments_per_coil
        angle = 2 * math.pi * t
        cx = coil_radius * math.cos(angle)
        cy = coil_radius * math.sin(angle)
        cz = pitch * t

        # Local frame tangent direction for the wire cross-section circle
        tx, ty = -math.sin(angle), math.cos(angle)
        for j in range(circle_segments):
            cangle = 2 * math.pi * j / circle_segments
            # offset in radial and axial directions (approximation, ignores full Frenet frame)
            rx = math.cos(cangle) * wire_radius
            rz = math.sin(cangle) * wire_radius
            x = cx + rx * math.cos(angle)
            y = cy + rx * math.sin(angle)
            z = cz + rz
            verts.append((x, y, z))

    for i in range(total_segments):
        for j in range(circle_segments):
            j1 = (j + 1) % circle_segments
            a = i * circle_segments + j
            b = i * circle_segments + j1
            c = (i + 1) * circle_segments + j1
            d = (i + 1) * circle_segments + j
            faces.append((a, b, c))
            faces.append((a, c, d))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: coil_diameter_mm, wire_diameter_mm, free_length_mm, n_coils"""

    coil_r = params["coil_diameter_mm"] / 2.0
    wire_r = params["wire_diameter_mm"] / 2.0
    n_coils = params["n_coils"]
    free_length = params["free_length_mm"]
    pitch = free_length / n_coils if n_coils > 0 else 0.0

    return _helix_mesh(coil_r, wire_r, pitch, n_coils)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    coil_d = params["coil_diameter_mm"] / 1000.0
    wire_d = params["wire_diameter_mm"] / 1000.0
    n_coils = params["n_coils"]
    free_length = params["free_length_mm"] / 1000.0
    material = params.get("material", "music_wire")
    applied_load_n = params.get("applied_load_n", 10.0)

    mat = MATERIALS.get(material, MATERIALS["music_wire"])
    shear_modulus_pa = mat["shear_modulus_gpa"] * 1e9
    allowable_shear_pa = mat["allowable_shear_mpa"] * 1e6

    mean_coil_d = coil_d - wire_d
    spring_index = mean_coil_d / wire_d if wire_d > 0 else 0.0

    # Spring rate: k = G*d^4 / (8*D^3*Na)
    spring_rate_n_per_m = (
        (shear_modulus_pa * wire_d**4) / (8 * mean_coil_d**3 * n_coils) if n_coils > 0 else 0.0
    )

    deflection_m = applied_load_n / spring_rate_n_per_m if spring_rate_n_per_m > 0 else 0.0

    # Wahl correction factor for stress concentration in coil springs
    wahl_factor = (
        (4 * spring_index - 1) / (4 * spring_index - 4) + 0.615 / spring_index
        if spring_index > 1
        else 1.2
    )

    max_shear_stress_pa = (8 * applied_load_n * mean_coil_d * wahl_factor) / (math.pi * wire_d**3) if wire_d > 0 else float("inf")

    solid_height_m = n_coils * wire_d  # fully compressed, coils stacked
    safety_factor = allowable_shear_pa / max_shear_stress_pa if max_shear_stress_pa > 0 else float("inf")

    warnings = []
    if spring_index < 4 or spring_index > 12:
        warnings.append(
            f"Spring index ({spring_index:.1f}) is outside the typical "
            "recommended range of 4-12; manufacturing and stress behavior "
            "may be non-ideal."
        )
    if safety_factor < 1.3:
        warnings.append(
            f"Safety factor ({safety_factor:.2f}) is low; increase wire "
            "diameter or coil diameter, or reduce load."
        )
    if deflection_m > (free_length - solid_height_m):
        warnings.append(
            "Estimated deflection exceeds available travel before the "
            "spring goes solid; reduce load or increase free length."
        )

    return SimulationResult(
        predictions={
            "spring_rate_n_per_mm": round(spring_rate_n_per_m / 1000, 3),
            "spring_index": round(spring_index, 2),
            "deflection_mm": round(deflection_m * 1000, 2),
            "max_shear_stress_mpa": round(max_shear_stress_pa / 1e6, 1),
            "solid_height_mm": round(solid_height_m * 1000, 2),
            "safety_factor": round(safety_factor, 2),
        },
        warnings=warnings,
        notes=[
            "Standard static helical-compression-spring equations (Wahl "
            "factor for stress concentration); no fatigue/cyclic life "
            "estimate included.",
            "3D-printed springs in plastic behave very differently from "
            "wound metal wire (much lower fatigue life, creep under "
            "sustained load) — for a functional spring, source actual "
            "wound wire stock matching these dimensions.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "For a real functional spring, this geometry is best used as a "
        "reference for sourcing an off-the-shelf or custom-wound wire "
        "spring, not for direct 3D printing.",
        "If printing anyway (for fit-check or very low-load use only), "
        "print axis vertical and expect significantly reduced spring rate "
        "and life versus wound wire.",
        "Ends shown are plain/open; specify closed, closed-and-ground, or "
        "squared ends separately depending on your application.",
    ]
