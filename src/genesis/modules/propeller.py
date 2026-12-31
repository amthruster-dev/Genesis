"""Propeller / fan blade module.

Theoretical model only. Generates a simple twisted-blade propeller
geometry and estimates thrust and power using momentum (actuator
disk) theory — a standard first-pass propeller sizing method.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "propeller"

AIR_DENSITY = 1.225  # kg/m^3


def _blade_mesh(radius: float, hub_radius: float, chord: float, n_blades: int, pitch_deg: float) -> Geometry:
    """A simple flat-plate blade approximation, radially arrayed."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    pitch = math.radians(pitch_deg)

    for b in range(n_blades):
        blade_angle = 2 * math.pi * b / n_blades
        base = len(verts)
        for r_frac, c_frac in [(hub_radius / radius, 1.0), (1.0, 0.4)]:
            r = r_frac * radius
            c = c_frac * chord
            for sign in (-1, 1):
                x = r * math.cos(blade_angle)
                y = r * math.sin(blade_angle)
                z = sign * (c / 2) * math.sin(pitch)
                offset = sign * (c / 2) * math.cos(pitch)
                verts.append((x - offset * math.sin(blade_angle), y + offset * math.cos(blade_angle), z))
        i0, i1, i2, i3 = base, base + 1, base + 2, base + 3
        faces.append((i0, i1, i3))
        faces.append((i0, i3, i2))
        faces.append((i0, i3, i1))
        faces.append((i0, i2, i3))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: diameter_mm, hub_diameter_mm, chord_mm, n_blades, pitch_deg"""

    radius = params["diameter_mm"] / 2.0
    hub_radius = params["hub_diameter_mm"] / 2.0
    chord = params["chord_mm"]
    n_blades = int(params.get("n_blades", 2))
    pitch_deg = params.get("pitch_deg", 15.0)
    return _blade_mesh(radius, hub_radius, chord, n_blades, pitch_deg)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    diameter = params["diameter_mm"] / 1000.0
    rpm = params.get("rpm", 5000.0)
    pitch_deg = params.get("pitch_deg", 15.0)

    disk_area = math.pi * (diameter / 2) ** 2
    n_rev_s = rpm / 60.0
    tip_speed = math.pi * diameter * n_rev_s

    # Momentum (actuator disk) theory with a simplified thrust coefficient
    # derived from pitch angle (more pitch -> more thrust per rev, to a point).
    pitch_rad = math.radians(pitch_deg)
    thrust_coefficient = max(0.02, min(0.15, 0.1 * math.sin(2 * pitch_rad) + 0.05))
    thrust_n = thrust_coefficient * AIR_DENSITY * n_rev_s**2 * diameter**4

    induced_velocity = math.sqrt(thrust_n / (2 * AIR_DENSITY * disk_area)) if disk_area > 0 else 0.0
    ideal_power_w = thrust_n * induced_velocity
    figure_of_merit = 0.7  # typical small-propeller efficiency assumption
    shaft_power_w = ideal_power_w / figure_of_merit if figure_of_merit > 0 else 0.0

    torque_nm = shaft_power_w / (2 * math.pi * n_rev_s) if n_rev_s > 0 else 0.0

    warnings = []
    if tip_speed > 100:
        warnings.append(
            f"Blade tip speed ({tip_speed:.1f} m/s) approaches compressibility "
            "effects; consider lower RPM or smaller diameter."
        )
    if thrust_n <= 0:
        warnings.append("Estimated thrust is zero or negative; check pitch angle and RPM.")

    return SimulationResult(
        predictions={
            "tip_speed_m_s": round(tip_speed, 2),
            "estimated_thrust_n": round(thrust_n, 3),
            "induced_velocity_m_s": round(induced_velocity, 2),
            "shaft_power_w": round(shaft_power_w, 1),
            "torque_nm": round(torque_nm, 4),
        },
        warnings=warnings,
        notes=[
            "Simplified actuator-disk/momentum theory with an empirical "
            "thrust coefficient; real blade-element analysis (airfoil "
            "section, twist distribution) would be far more accurate.",
            "Flat-plate blade geometry is a placeholder for layout/clearance "
            "checks, not an aerodynamically efficient airfoil shape.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Flat-plate blades are for geometric reference only — replace with "
        "a proper airfoil profile (e.g. via a propeller design tool) before "
        "relying on this for real flight/thrust performance.",
        "Balance the printed propeller statically and dynamically before "
        "spinning at speed; an unbalanced prop can be dangerous.",
        "Use a rigid, lightweight material (PETG, nylon, carbon-reinforced) "
        "and avoid flexible filaments for any prop under real load.",
    ]
