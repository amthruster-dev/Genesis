"""Rocket motor module (analogous to Noyron RP).

Theoretical model only. Generates a converging-diverging (de Laval)
nozzle plus combustion chamber, and estimates performance with
classic rocket-propulsion equations (isentropic flow relations).

This is a simplified, uncalibrated model for early-stage design
exploration and print-and-test prototyping — not a substitute for
proper propulsion analysis or structural/thermal qualification.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "rocket_motor"

G0 = 9.80665  # m/s^2
R_UNIVERSAL = 8314.0  # J/(kmol*K)


def _revolve_profile(radii: list[float], z_positions: list[float], segments: int = 32) -> Geometry:
    """Build a body-of-revolution mesh from a radius profile along z."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    rings = len(radii)

    for ring_idx in range(rings):
        r = radii[ring_idx]
        z = z_positions[ring_idx]
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            verts.append((r * math.cos(angle), r * math.sin(angle), z))

    for ring_idx in range(rings - 1):
        base0 = ring_idx * segments
        base1 = (ring_idx + 1) * segments
        for i in range(segments):
            i0, i1 = i, (i + 1) % segments
            a, b, c, d = base0 + i0, base0 + i1, base1 + i1, base1 + i0
            faces.append((a, b, c))
            faces.append((a, c, d))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: chamber_diameter_mm, chamber_length_mm, throat_diameter_mm,
    exit_diameter_mm, nozzle_length_mm
    """

    cd = params["chamber_diameter_mm"] / 2.0
    cl = params["chamber_length_mm"]
    tr = params["throat_diameter_mm"] / 2.0
    er = params["exit_diameter_mm"] / 2.0
    nl = params["nozzle_length_mm"]

    radii = [cd, cd, tr, er]
    z = [0.0, cl, cl + nl * 0.3, cl + nl]
    return _revolve_profile(radii, z)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    throat_d = params["throat_diameter_mm"] / 1000.0
    exit_d = params["exit_diameter_mm"] / 1000.0
    chamber_pressure_pa = params.get("chamber_pressure_pa", 2_000_000.0)
    ambient_pressure_pa = params.get("ambient_pressure_pa", 101_325.0)
    gamma = params.get("gamma", 1.2)  # ratio of specific heats, typical combustion gas
    molar_mass = params.get("molar_mass_kg_per_kmol", 22.0)
    chamber_temp_k = params.get("chamber_temp_k", 3000.0)

    throat_area = math.pi * (throat_d / 2) ** 2
    exit_area = math.pi * (exit_d / 2) ** 2
    expansion_ratio = exit_area / throat_area

    r_specific = R_UNIVERSAL / molar_mass

    # Characteristic velocity (c*)
    c_star = math.sqrt(r_specific * chamber_temp_k / gamma) / (
        (2 / (gamma + 1)) ** ((gamma + 1) / (2 * (gamma - 1)))
    )

    # Solve exit Mach number from area ratio (isentropic relation), via
    # a simple bisection since it has no closed form.
    def area_ratio_from_mach(m: float) -> float:
        term = (2 / (gamma + 1)) * (1 + (gamma - 1) / 2 * m**2)
        return (1 / m) * term ** ((gamma + 1) / (2 * (gamma - 1)))

    lo, hi = 1.001, 20.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if area_ratio_from_mach(mid) < expansion_ratio:
            lo = mid
        else:
            hi = mid
    mach_exit = (lo + hi) / 2

    exit_temp_k = chamber_temp_k / (1 + (gamma - 1) / 2 * mach_exit**2)
    exit_pressure_pa = chamber_pressure_pa * (exit_temp_k / chamber_temp_k) ** (gamma / (gamma - 1))
    exit_velocity = mach_exit * math.sqrt(gamma * r_specific * exit_temp_k)

    mass_flow = chamber_pressure_pa * throat_area / c_star

    thrust_n = mass_flow * exit_velocity + (exit_pressure_pa - ambient_pressure_pa) * exit_area
    isp_s = thrust_n / (mass_flow * G0) if mass_flow > 0 else 0.0

    warnings = []
    if exit_pressure_pa < 0.4 * ambient_pressure_pa:
        warnings.append(
            "Nozzle is significantly overexpanded at these ambient conditions; "
            "flow separation is likely in testing."
        )
    if expansion_ratio > 50:
        warnings.append(
            f"Expansion ratio ({expansion_ratio:.1f}) is very high for a simplified "
            "model; verify against a proper nozzle-contour design tool."
        )

    return SimulationResult(
        predictions={
            "expansion_ratio": round(expansion_ratio, 2),
            "exit_mach_number": round(mach_exit, 3),
            "exit_velocity_m_s": round(exit_velocity, 1),
            "mass_flow_kg_s": round(mass_flow, 4),
            "thrust_n": round(thrust_n, 1),
            "specific_impulse_s": round(isp_s, 1),
            "exit_pressure_pa": round(exit_pressure_pa, 1),
        },
        warnings=warnings,
        notes=[
            "Theoretical isentropic-flow model; no combustion chemistry, "
            "boundary-layer loss, or thermal/structural analysis included.",
            "Treat chamber_pressure_pa, gamma, molar_mass_kg_per_kmol, and "
            "chamber_temp_k as placeholders for your actual propellant combo.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "For cold-flow (air/water) print-and-test only: do NOT fire a "
        "3D-printed nozzle with real propellant without proper material, "
        "thermal, and structural qualification by a qualified engineer.",
        "Throat region sees the highest thermal and pressure load; if "
        "testing with real combustion, this geometry is for layout "
        "reference only, not a flight/test article.",
        "Print orientation: axis vertical, nozzle tip up, to avoid "
        "overhangs in the converging section.",
    ]
