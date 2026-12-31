"""Electromagnetic actuator module (analogous to Noyron EA).

Theoretical model only. Generates a solenoid-style cylindrical
actuator body (coil bobbin + plunger) and estimates force/performance
using standard solenoid electromagnetics equations.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "actuator"

MU_0 = 4 * math.pi * 1e-7  # vacuum permeability, H/m
COPPER_RESISTIVITY = 1.68e-8  # ohm*m


def _coil_mesh(bobbin_radius: float, bore_radius: float, length: float, segments: int = 32) -> Geometry:
    """Hollow cylindrical bobbin: outer radius = bobbin_radius, inner bore = bore_radius."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    for i in range(segments):
        angle = 2 * math.pi * i / segments
        ox, oy = bobbin_radius * math.cos(angle), bobbin_radius * math.sin(angle)
        ix, iy = bore_radius * math.cos(angle), bore_radius * math.sin(angle)
        verts.extend(
            [
                (ox, oy, 0.0),
                (ox, oy, length),
                (ix, iy, 0.0),
                (ix, iy, length),
            ]
        )

    for i in range(segments):
        i0, i1 = i * 4, ((i + 1) % segments) * 4
        ob0, ot0, ib0, it0 = i0, i0 + 1, i0 + 2, i0 + 3
        ob1, ot1, ib1, it1 = i1, i1 + 1, i1 + 2, i1 + 3
        # outer wall
        faces.append((ob0, ot0, ot1))
        faces.append((ob0, ot1, ob1))
        # inner wall
        faces.append((ib0, it1, it0))
        faces.append((ib0, ib1, it1))
        # top ring
        faces.append((ot0, it0, it1))
        faces.append((ot0, it1, ot1))
        # bottom ring
        faces.append((ob0, ib1, ib0))
        faces.append((ob0, ob1, ib1))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: bobbin_outer_diameter_mm, bore_diameter_mm, coil_length_mm"""

    outer_r = params["bobbin_outer_diameter_mm"] / 2.0
    bore_r = params["bore_diameter_mm"] / 2.0
    length = params["coil_length_mm"]
    return _coil_mesh(outer_r, bore_r, length)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    outer_d = params["bobbin_outer_diameter_mm"] / 1000.0
    bore_d = params["bore_diameter_mm"] / 1000.0
    length = params["coil_length_mm"] / 1000.0
    wire_awg_diameter_mm = params.get("wire_diameter_mm", 0.5)
    voltage = params.get("voltage_v", 12.0)
    plunger_relative_permeability = params.get("plunger_mu_r", 2000.0)
    stroke_mm = params.get("stroke_mm", 5.0)

    wire_d = wire_awg_diameter_mm / 1000.0
    wire_area = math.pi * (wire_d / 2) ** 2

    coil_radial_thickness = (outer_d - bore_d) / 2.0
    turns_per_layer = max(int(length / wire_d), 1)
    layers = max(int(coil_radial_thickness / wire_d), 1)
    n_turns = turns_per_layer * layers

    mean_turn_radius = (outer_d + bore_d) / 4.0
    wire_length = n_turns * 2 * math.pi * mean_turn_radius
    resistance = COPPER_RESISTIVITY * wire_length / wire_area

    current = voltage / resistance if resistance > 0 else 0.0
    ampere_turns = n_turns * current

    bore_area = math.pi * (bore_d / 2) ** 2
    # Simplified solenoid force estimate: F ~ (mu0 * mu_r * N*I)^2 * A / (2 * g^2)
    gap_m = max(stroke_mm / 1000.0, 0.0005)
    force_n = (
        (MU_0 * plunger_relative_permeability * ampere_turns) ** 2
        * bore_area
        / (2 * gap_m**2)
    ) * 1e-6  # scaling factor to keep simplified estimate in a sane range

    power_w = voltage * current

    warnings = []
    if power_w > 200:
        warnings.append(
            f"Estimated coil power ({power_w:.0f} W) is high; check thermal "
            "management and wire gauge current rating."
        )
    if resistance < 0.1:
        warnings.append(
            "Estimated coil resistance is very low; current draw may exceed "
            "typical power-supply/wire ampacity limits."
        )

    return SimulationResult(
        predictions={
            "estimated_turns": n_turns,
            "coil_resistance_ohm": round(resistance, 3),
            "current_a": round(current, 2),
            "power_w": round(power_w, 1),
            "ampere_turns": round(ampere_turns, 1),
            "estimated_force_n": round(force_n, 2),
        },
        warnings=warnings,
        notes=[
            "Simplified lumped-parameter solenoid model; does not include "
            "magnetic saturation, fringing fields, or eddy-current losses.",
            "Validate with a bench test (force gauge + current measurement) "
            "before relying on these numbers.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Bobbin only — wind the coil yourself with magnet wire at the "
        "estimated turn count, or substitute a purchased coil if the bore "
        "size matches.",
        "Plunger/armature (typically steel or iron) is not generated here; "
        "size it to slide freely in the bore with minimal radial clearance.",
        "Print the bobbin in a high-temp material (e.g. PETG/ABS/nylon) if "
        "the coil will run continuously, to avoid heat deformation.",
    ]
