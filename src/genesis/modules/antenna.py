"""Dipole antenna module.

Theoretical model only. Generates a simple half-wave dipole
geometry (two straight elements) sized from a target frequency, and
estimates element length, basic gain, and impedance using classic
antenna theory.
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "antenna"

SPEED_OF_LIGHT = 299_792_458.0  # m/s


def _dipole_mesh(element_length: float, element_diameter: float, gap: float, segments: int = 12) -> Geometry:
    """Two thin cylindrical rods separated by a feed gap, collinear along x."""

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    r = element_diameter / 2.0

    def add_rod(x0: float, x1: float) -> None:
        base = len(verts)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            y, z = r * math.cos(angle), r * math.sin(angle)
            verts.append((x0, y, z))
            verts.append((x1, y, z))
        for i in range(segments):
            i0, i1 = base + i * 2, base + ((i + 1) % segments) * 2
            b0, t0, b1, t1 = i0, i0 + 1, i1, i1 + 1
            faces.append((b0, t0, t1))
            faces.append((b0, t1, b1))

    half = element_length / 2.0
    add_rod(-half - gap / 2, -gap / 2)
    add_rod(gap / 2, half + gap / 2)

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: frequency_mhz, element_diameter_mm, feed_gap_mm, velocity_factor"""

    freq_hz = params["frequency_mhz"] * 1e6
    velocity_factor = params.get("velocity_factor", 0.95)
    wavelength = SPEED_OF_LIGHT / freq_hz
    element_length_m = (wavelength / 2.0) * velocity_factor  # total dipole length

    element_diameter = params.get("element_diameter_mm", 2.0)
    feed_gap = params.get("feed_gap_mm", 5.0)

    return _dipole_mesh(element_length_m * 1000, element_diameter, feed_gap)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    freq_hz = params["frequency_mhz"] * 1e6
    velocity_factor = params.get("velocity_factor", 0.95)
    element_diameter_mm = params.get("element_diameter_mm", 2.0)

    wavelength_m = SPEED_OF_LIGHT / freq_hz
    total_length_m = (wavelength_m / 2.0) * velocity_factor
    element_length_mm = (total_length_m / 2.0) * 1000

    # Theoretical half-wave dipole free-space feedpoint impedance (real part ~73 ohm)
    feedpoint_resistance_ohm = 73.0
    # Thin-wire theoretical gain over isotropic for a half-wave dipole
    gain_dbi = 2.15

    # Thickness ratio affects bandwidth (thicker element = wider bandwidth, rule of thumb)
    diameter_to_length_ratio = (element_diameter_mm / 1000.0) / total_length_m if total_length_m > 0 else 0
    estimated_bandwidth_pct = min(2.0 + diameter_to_length_ratio * 4000, 15.0)

    warnings = []
    if velocity_factor < 0.9 or velocity_factor > 0.98:
        warnings.append(
            "velocity_factor outside the typical 0.90-0.98 range for bare "
            "wire dipoles; double check your assumption."
        )
    if freq_hz < 1e6 or freq_hz > 6e9:
        warnings.append(
            "Frequency is outside the typical HF-to-low-microwave range "
            "where this simple dipole model is most applicable."
        )

    return SimulationResult(
        predictions={
            "wavelength_m": round(wavelength_m, 4),
            "total_element_length_mm": round(total_length_m * 1000, 2),
            "single_element_length_mm": round(element_length_mm, 2),
            "feedpoint_resistance_ohm": feedpoint_resistance_ohm,
            "estimated_gain_dbi": gain_dbi,
            "estimated_bandwidth_pct": round(estimated_bandwidth_pct, 1),
        },
        warnings=warnings,
        notes=[
            "Classic thin-wire half-wave dipole theory (free space); real "
            "feedpoint impedance and resonant length shift with nearby "
            "objects, height above ground, and element thickness.",
            "Use an antenna analyzer (e.g. NanoVNA) to trim to actual "
            "resonance after building — theoretical length is a starting point.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "Elements shown as plastic-diameter rods for layout only — build "
        "the actual radiating elements from bare copper/aluminum wire or "
        "rod, not 3D-printed plastic (plastic does not conduct).",
        "3D print only the center insulator/feedpoint support and end "
        "insulators; keep printed plastic out of the direct RF current path.",
        "Leave the feed gap accessible for a coax connector or balun.",
    ]
