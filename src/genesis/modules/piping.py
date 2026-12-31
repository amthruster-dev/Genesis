"""Piping / manifold module.

Theoretical model only. Generates a straight pipe/manifold run
geometry and estimates pressure drop and flow velocity using the
Darcy-Weisbach equation plus minor-loss coefficients for fittings.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "piping"

FLUIDS = {
    "water": {"density": 997.0, "viscosity": 8.9e-4},
    "air": {"density": 1.225, "viscosity": 1.81e-5},
    "oil_sae30": {"density": 880.0, "viscosity": 0.29},
}

# Minor loss (K) coefficients for common fittings.
FITTING_K = {
    "elbow_90": 0.9,
    "elbow_45": 0.4,
    "tee_through": 0.6,
    "tee_branch": 1.8,
    "gate_valve_open": 0.15,
    "ball_valve_open": 0.05,
    "check_valve": 2.0,
}


def _pipe_mesh(outer_radius: float, inner_radius: float, length: float, segments: int = 24) -> Geometry:
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    def add_cylinder(radius: float) -> int:
        base = len(verts)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x, y = radius * math.cos(angle), radius * math.sin(angle)
            verts.append((x, y, 0.0))
            verts.append((x, y, length))
        return base

    outer_base = add_cylinder(outer_radius)
    inner_base = add_cylinder(inner_radius)

    for i in range(segments):
        i0, i1 = outer_base + i * 2, outer_base + ((i + 1) % segments) * 2
        b0, t0, b1, t1 = i0, i0 + 1, i1, i1 + 1
        faces.append((b0, t0, t1))
        faces.append((b0, t1, b1))

    for i in range(segments):
        i0, i1 = inner_base + i * 2, inner_base + ((i + 1) % segments) * 2
        b0, t0, b1, t1 = i0, i0 + 1, i1, i1 + 1
        faces.append((b0, t1, t0))
        faces.append((b0, b1, t1))

    for i in range(segments):
        o0 = outer_base + i * 2
        i0 = inner_base + i * 2
        o1 = outer_base + ((i + 1) % segments) * 2
        i1 = inner_base + ((i + 1) % segments) * 2
        faces.append((o0, i0, i1))
        faces.append((o0, i1, o1))
        faces.append((o0 + 1, i1 + 1, i0 + 1))
        faces.append((o0 + 1, o1 + 1, i1 + 1))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: outer_diameter_mm, wall_thickness_mm, length_mm"""

    outer_r = params["outer_diameter_mm"] / 2.0
    wall = params["wall_thickness_mm"]
    inner_r = outer_r - wall
    length = params["length_mm"]
    return _pipe_mesh(outer_r, inner_r, length)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    outer_d = params["outer_diameter_mm"] / 1000.0
    wall = params["wall_thickness_mm"] / 1000.0
    inner_d = outer_d - 2 * wall
    length = params["length_mm"] / 1000.0
    flow_rate_m3s = params.get("flow_rate_m3s", 0.001)
    fluid = params.get("fluid", "water")
    fittings: list[str] = params.get("fittings", []) if isinstance(params.get("fittings"), list) else []
    roughness_mm = params.get("pipe_roughness_mm", 0.0015)  # drawn plastic/smooth default

    f = FLUIDS.get(fluid, FLUIDS["water"])
    density, viscosity = f["density"], f["viscosity"]

    area = math.pi * (inner_d / 2) ** 2
    velocity = flow_rate_m3s / area if area > 0 else 0.0

    reynolds = density * velocity * inner_d / viscosity if viscosity > 0 else 0.0
    relative_roughness = (roughness_mm / 1000.0) / inner_d if inner_d > 0 else 0.0

    if reynolds < 2300:
        friction_factor = 64 / max(reynolds, 1.0)
    else:
        # Swamee-Jain explicit approximation of Colebrook equation
        friction_factor = 0.25 / (
            math.log10(relative_roughness / 3.7 + 5.74 / reynolds**0.9) ** 2
        )

    major_loss_pa = friction_factor * (length / inner_d) * 0.5 * density * velocity**2 if inner_d > 0 else 0.0

    total_k = sum(FITTING_K.get(fit, 0.0) for fit in fittings)
    minor_loss_pa = total_k * 0.5 * density * velocity**2

    total_pressure_drop_pa = major_loss_pa + minor_loss_pa

    warnings = []
    if velocity > 3.0 and fluid == "water":
        warnings.append(
            f"Velocity ({velocity:.2f} m/s) exceeds typical 3 m/s water-piping "
            "guideline; consider a larger diameter to limit erosion/noise."
        )
    unrecognized = [fit for fit in fittings if fit not in FITTING_K]
    if unrecognized:
        warnings.append(f"Unrecognized fitting type(s) ignored: {unrecognized}")

    return SimulationResult(
        predictions={
            "flow_velocity_m_s": round(velocity, 3),
            "reynolds_number": round(reynolds, 0),
            "friction_factor": round(friction_factor, 4),
            "major_loss_pa": round(major_loss_pa, 1),
            "minor_loss_pa": round(minor_loss_pa, 1),
            "total_pressure_drop_pa": round(total_pressure_drop_pa, 1),
            "total_pressure_drop_psi": round(total_pressure_drop_pa / 6894.76, 3),
        },
        warnings=warnings,
        notes=[
            "Darcy-Weisbach major loss (Swamee-Jain friction factor "
            "approximation) plus summed K-value minor losses; does not "
            "include elevation change, pump curve, or compressible-flow "
            "effects for gases at high velocity/pressure ratio.",
            f"Recognized fitting types: {sorted(FITTING_K)}",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Straight run only — bends, tees, and valves are accounted for in "
        "the pressure-drop estimate via the 'fittings' parameter but are "
        "not generated as geometry here.",
        "For pressurized or liquid-tight use, verify wall thickness against "
        "burst/collapse pressure for your printed material, or use the "
        "model as a pattern/fixture for metal or proper plastic pipe stock.",
        "Thread or flange connection features are not included; add them "
        "in a CAD tool to mate with standard fittings.",
    ]
