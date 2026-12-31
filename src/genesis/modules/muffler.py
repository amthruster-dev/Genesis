"""Muffler / exhaust-flow module.

Theoretical model only (no proprietary or real test data):
 - Geometry: a straight perforated-core cylindrical muffler with an
   outer shell, built from parameters.
 - Flow: estimated backpressure via pipe-flow pressure-drop equations
   (Darcy-Weisbach + area-ratio restriction loss).
 - Acoustic: a simple expansion-chamber transmission-loss estimate.

This is meant for first-pass, print-and-test design iteration, not
certified engineering analysis.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "muffler"

AIR_DENSITY = 1.225  # kg/m^3 at sea level, 15C
SPEED_OF_SOUND = 343.0  # m/s
AIR_VISCOSITY = 1.81e-5  # Pa*s


def _cylinder_mesh(radius: float, length: float, segments: int = 32) -> Geometry:
    """Build a simple hollow-cylinder (shell) mesh, capped at both ends."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    for i in range(segments):
        angle = 2 * math.pi * i / segments
        x, y = radius * math.cos(angle), radius * math.sin(angle)
        verts.append((x, y, 0.0))
        verts.append((x, y, length))

    center_bottom = len(verts)
    verts.append((0.0, 0.0, 0.0))
    center_top = len(verts)
    verts.append((0.0, 0.0, length))

    for i in range(segments):
        i0, i1 = i * 2, ((i + 1) % segments) * 2
        b0, t0, b1, t1 = i0, i0 + 1, i1, i1 + 1
        faces.append((b0, t0, t1))
        faces.append((b0, t1, b1))
        faces.append((center_bottom, b1, b0))
        faces.append((center_top, t0, t1))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: inlet_diameter_mm, body_diameter_mm, length_mm"""

    body_radius = params["body_diameter_mm"] / 2.0
    length = params["length_mm"]
    return _cylinder_mesh(body_radius, length)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    inlet_d = params["inlet_diameter_mm"] / 1000.0
    body_d = params["body_diameter_mm"] / 1000.0
    length = params["length_mm"] / 1000.0
    flow_rate_m3s = params.get("flow_rate_m3s", 0.05)

    inlet_area = math.pi * (inlet_d / 2) ** 2
    body_area = math.pi * (body_d / 2) ** 2
    velocity_inlet = flow_rate_m3s / inlet_area
    velocity_body = flow_rate_m3s / body_area

    # Darcy-Weisbach pressure drop through the body length, plus a
    # sudden-expansion/contraction restriction loss at inlet/outlet.
    reynolds = AIR_DENSITY * velocity_inlet * inlet_d / AIR_VISCOSITY
    friction_factor = 0.3164 * reynolds**-0.25 if reynolds > 2300 else 64 / max(reynolds, 1)
    dp_friction = friction_factor * (length / body_d) * 0.5 * AIR_DENSITY * velocity_body**2

    area_ratio = inlet_area / body_area
    k_expansion = (1 - area_ratio) ** 2
    dp_restriction = k_expansion * 0.5 * AIR_DENSITY * velocity_inlet**2

    backpressure_pa = dp_friction + 2 * dp_restriction

    # Simple single expansion-chamber transmission loss estimate (dB),
    # theoretical low-frequency approximation:
    #   TL = 10*log10(1 + 0.25*(m - 1/m)^2 * sin^2(k*L))
    m = body_area / inlet_area
    f_est = params.get("target_frequency_hz", 150.0)
    k = 2 * math.pi * f_est / SPEED_OF_SOUND
    tl_db = 10 * math.log10(1 + 0.25 * (m - 1 / m) ** 2 * math.sin(k * length) ** 2)

    warnings = []
    if backpressure_pa > 5000:
        warnings.append(
            f"Estimated backpressure ({backpressure_pa:.0f} Pa) is high; "
            "consider a larger body diameter or shorter restriction length."
        )
    if tl_db < 3:
        warnings.append(
            f"Estimated transmission loss ({tl_db:.1f} dB) is low at the target "
            "frequency; try a different body/inlet area ratio or length."
        )

    return SimulationResult(
        predictions={
            "estimated_backpressure_pa": round(backpressure_pa, 1),
            "estimated_transmission_loss_db": round(tl_db, 2),
            "inlet_velocity_m_s": round(velocity_inlet, 2),
            "reynolds_number": round(reynolds, 0),
        },
        warnings=warnings,
        notes=[
            "Theoretical model, not calibrated against real test data.",
            "Validate with a physical print + flow/sound test before production use.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Print as a hollow shell; verify wall thickness >= 2x your printer's "
        "minimum reliable wall for the chosen material.",
        "For a functional prototype, test with a non-combustible flow source "
        "(shop vac / leaf blower) before any engine use.",
        "This model does not include perforated-tube internals; add baffles "
        "manually in a CAD tool if needed for your design.",
    ]
