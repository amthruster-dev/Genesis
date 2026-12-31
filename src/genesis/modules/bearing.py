"""Rolling-element bearing module.

Theoretical model only. Generates a simple ball-bearing geometry
(inner race, outer race, ball ring) and estimates basic dynamic load
rating and L10 fatigue life using standard bearing-design equations
(simplified from ISO 281 / ABMA).
"""

from __future__ import annotations

import math
from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "bearing"


def _bearing_mesh(bore_radius: float, outer_radius: float, width: float, ball_diameter: float, n_balls: int, segments: int = 24) -> Geometry:
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    def add_ring(radius: float, w: float) -> int:
        base = len(verts)
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x, y = radius * math.cos(angle), radius * math.sin(angle)
            verts.append((x, y, 0.0))
            verts.append((x, y, w))
        return base

    inner_base = add_ring(bore_radius, width)
    outer_base = add_ring(outer_radius, width)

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

    pitch_radius = (bore_radius + outer_radius) / 2.0
    ball_r = ball_diameter / 2.0
    for b in range(n_balls):
        angle = 2 * math.pi * b / n_balls
        cx, cy, cz = pitch_radius * math.cos(angle), pitch_radius * math.sin(angle), width / 2.0
        base = len(verts)
        ball_segments = 8
        for i in range(ball_segments):
            lat = math.pi * i / (ball_segments - 1) - math.pi / 2
            for j in range(ball_segments):
                lon = 2 * math.pi * j / ball_segments
                x = cx + ball_r * math.cos(lat) * math.cos(lon)
                y = cy + ball_r * math.cos(lat) * math.sin(lon)
                z = cz + ball_r * math.sin(lat)
                verts.append((x, y, z))
        for i in range(ball_segments - 1):
            for j in range(ball_segments):
                j1 = (j + 1) % ball_segments
                a = base + i * ball_segments + j
                bb = base + i * ball_segments + j1
                c = base + (i + 1) * ball_segments + j1
                d = base + (i + 1) * ball_segments + j
                faces.append((a, bb, c))
                faces.append((a, c, d))

    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: bore_diameter_mm, outer_diameter_mm, width_mm, ball_diameter_mm, n_balls"""

    bore_r = params["bore_diameter_mm"] / 2.0
    outer_r = params["outer_diameter_mm"] / 2.0
    width = params["width_mm"]
    ball_d = params["ball_diameter_mm"]
    n_balls = int(params["n_balls"])
    return _bearing_mesh(bore_r, outer_r, width, ball_d, n_balls)


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    bore_d = params["bore_diameter_mm"]
    outer_d = params["outer_diameter_mm"]
    ball_d = params["ball_diameter_mm"]
    n_balls = int(params["n_balls"])
    rpm = params.get("rpm", 1000.0)
    radial_load_n = params.get("radial_load_n", 500.0)

    pitch_diameter_mm = (bore_d + outer_d) / 2.0

    # Simplified dynamic load rating estimate (Stribeck-type formula,
    # ball bearings): C ~ f_c * (i*cos(alpha))^0.7 * Z^(2/3) * D^1.8
    # where f_c depends on d*cos(alpha)/pitch_diameter; alpha=0 (radial contact)
    f_c = 3.0 * (ball_d / pitch_diameter_mm) ** 0.3 if pitch_diameter_mm > 0 else 3.0
    dynamic_load_rating_n = f_c * n_balls ** (2 / 3) * ball_d**1.8 * 100  # scaled to Newtons

    load_ratio = dynamic_load_rating_n / radial_load_n if radial_load_n > 0 else float("inf")
    l10_revolutions = load_ratio**3 * 1e6  # ball bearing life exponent p=3
    l10_hours = l10_revolutions / (60 * rpm) if rpm > 0 else float("inf")

    warnings = []
    if load_ratio < 2:
        warnings.append(
            f"Dynamic load rating is only {load_ratio:.1f}x the applied load; "
            "life will be short. Consider a larger bearing or lower load."
        )
    if n_balls < 6:
        warnings.append(
            f"Low ball count ({n_balls}) reduces load capacity; typical "
            "small bearings use 7-10+ balls."
        )

    return SimulationResult(
        predictions={
            "pitch_diameter_mm": round(pitch_diameter_mm, 2),
            "estimated_dynamic_load_rating_n": round(dynamic_load_rating_n, 1),
            "load_ratio_c_over_p": round(load_ratio, 2),
            "l10_life_revolutions": round(l10_revolutions, 0),
            "l10_life_hours": round(l10_hours, 1),
        },
        warnings=warnings,
        notes=[
            "Simplified ISO/ABMA-style dynamic load rating and L10 life "
            "estimate; real bearing design accounts for contact angle, "
            "raceway conformity, lubrication, and manufacturing precision "
            "in far more detail.",
            "This module is for layout/sizing reference — sourcing a "
            "certified off-the-shelf bearing is strongly recommended over "
            "fabricating races and balls directly.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "3D-printed races and balls will not perform anywhere near "
        "steel/ceramic bearing specs — use this geometry primarily to "
        "verify envelope/fit for a purchased standard bearing (bore x OD x width).",
        "If printing a placeholder bushing instead of a real bearing, "
        "expect much higher friction and wear, suitable for low-speed, "
        "low-load prototypes only.",
        "Standard metric bearing sizes (bore x OD x width) are common; "
        "check if your dimensions match a stock bearing before fabricating one.",
    ]
