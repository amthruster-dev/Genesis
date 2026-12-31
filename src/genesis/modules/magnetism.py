"""Permanent-magnet module.

Theoretical model only. Generates a pair of cylindrical permanent
magnets (axially aligned, facing each other across a gap) and
estimates the attraction/repulsion force and field strength using
standard magnetic-dipole / magnetic-circuit approximations.

Good for things like magnetic couplings, latches, bearings, and
holding-force estimation. Not a substitute for FEA (e.g. FEMM,
Ansys Maxwell) for precise or non-axisymmetric designs.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "magnetism"

MU_0 = 4 * math.pi * 1e-7  # vacuum permeability, H/m

# Approximate remanence (Br, in Tesla) for common magnet grades.
MAGNET_GRADES = {
    "N35": 1.17,
    "N42": 1.30,
    "N52": 1.43,
    "ceramic": 0.39,
    "alnico": 1.25,
}


def _cylinder_pair_mesh(radius: float, thickness: float, gap: float, segments: int = 32) -> Geometry:
    """Two coaxial cylinders separated by a gap along the z axis."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    def add_cylinder(z0: float, z1: float) -> None:
        base = len(verts)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x, y = radius * math.cos(angle), radius * math.sin(angle)
            verts.append((x, y, z0))
            verts.append((x, y, z1))
        center0 = len(verts)
        verts.append((0.0, 0.0, z0))
        center1 = len(verts)
        verts.append((0.0, 0.0, z1))
        for i in range(segments):
            i0, i1 = base + i * 2, base + ((i + 1) % segments) * 2
            b0, t0, b1, t1 = i0, i0 + 1, i1, i1 + 1
            faces.append((b0, t0, t1))
            faces.append((b0, t1, b1))
            faces.append((center0, b1, b0))
            faces.append((center1, t0, t1))

    add_cylinder(0.0, thickness)
    add_cylinder(thickness + gap, thickness + gap + thickness)

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: magnet_diameter_mm, magnet_thickness_mm, gap_mm"""

    radius = params["magnet_diameter_mm"] / 2.0
    thickness = params["magnet_thickness_mm"]
    gap = params["gap_mm"]
    return _cylinder_pair_mesh(radius, thickness, gap)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    radius = params["magnet_diameter_mm"] / 1000.0 / 2.0
    thickness = params["magnet_thickness_mm"] / 1000.0
    gap = max(params["gap_mm"] / 1000.0, 1e-5)
    grade = params.get("grade", "N42")
    orientation = params.get("orientation", "attract")  # "attract" or "repel"

    br = MAGNET_GRADES.get(grade, params.get("br_tesla", 1.30))
    area = math.pi * radius**2

    # Gap-field approximation from a magnetic-dipole / "two parallel
    # magnetized disks" model (Gilbert model), reasonably accurate when
    # gap and thickness are both small relative to diameter:
    #   B(gap) ~ (Br/2) * [ (t+g)/sqrt(r^2+(t+g)^2) - g/sqrt(r^2+g^2) ]
    def axial_field(z: float) -> float:
        return (br / 2.0) * (
            (thickness + z) / math.sqrt(radius**2 + (thickness + z) ** 2)
            - z / math.sqrt(radius**2 + z**2)
        )

    b_gap = axial_field(gap)

    # Force via Maxwell stress tensor approximation at the gap:
    #   F ~ B^2 * A / (2*mu_0)
    force_n = (b_gap**2 * area) / (2 * MU_0)

    if orientation == "repel":
        force_label = "repulsive_force_n"
    else:
        force_label = "attractive_force_n"

    warnings = []
    if gap > radius:
        warnings.append(
            "Gap is larger than magnet radius; the dipole approximation "
            "becomes less accurate here, treat force as order-of-magnitude only."
        )
    if thickness / (2 * radius) > 1.0:
        warnings.append(
            "Magnet is longer than it is wide; consider FEA for accurate "
            "field prediction on high-aspect-ratio magnets."
        )

    return SimulationResult(
        predictions={
            "flux_density_at_gap_t": round(b_gap, 4),
            force_label: round(force_n, 2),
            "remanence_br_t": br,
        },
        warnings=warnings,
        notes=[
            "Analytical dipole/magnetic-circuit approximation, not FEA; "
            "accuracy degrades at small gap-to-diameter ratios or for "
            "non-axisymmetric geometry.",
            "Validate with a pull-force gauge before relying on this for "
            "a latch, coupling, or bearing design.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "This module generates placement/clearance geometry only — the "
        "magnets themselves are not 3D-printed; source actual N35-N52 "
        "neodymium (or ceramic/alnico) magnets at the specified size.",
        "Design the printed housing/pocket with a slight interference or "
        "slip fit per your printer's tolerance, and account for coating "
        "thickness (e.g. nickel-plated) on off-the-shelf magnets.",
        "Keep strong magnets away from electronics, credit cards, and "
        "pacemakers during handling and testing.",
    ]
