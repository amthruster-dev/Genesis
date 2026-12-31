"""Structural bracket module.

Theoretical model only. Generates a simple rectangular cantilever
beam/bracket and estimates bending stress, deflection, and safety
factor using classic Euler-Bernoulli beam theory.
"""

from __future__ import annotations

from typing import Any

from genesis.core.pipeline import Geometry, SimulationResult

name = "structural_bracket"

# Approximate yield strength (MPa) and elastic modulus (GPa) for common materials.
MATERIALS = {
    "pla": {"yield_mpa": 50.0, "modulus_gpa": 3.5},
    "petg": {"yield_mpa": 50.0, "modulus_gpa": 2.1},
    "abs": {"yield_mpa": 40.0, "modulus_gpa": 2.3},
    "nylon": {"yield_mpa": 45.0, "modulus_gpa": 1.5},
    "aluminum_6061": {"yield_mpa": 275.0, "modulus_gpa": 69.0},
    "steel_mild": {"yield_mpa": 250.0, "modulus_gpa": 200.0},
}


def _box_mesh(length: float, width: float, height: float) -> Geometry:
    l, w, h = length, width / 2, height / 2
    verts = [
        (0, -w, -h), (l, -w, -h), (l, w, -h), (0, w, -h),
        (0, -w, h), (l, -w, h), (l, w, h), (0, w, h),
    ]
    faces = [
        (0, 1, 2), (0, 2, 3),
        (4, 6, 5), (4, 7, 6),
        (0, 5, 1), (0, 4, 5),
        (1, 6, 2), (1, 5, 6),
        (2, 7, 3), (2, 6, 7),
        (3, 4, 0), (3, 7, 4),
    ]
    return Geometry(vertices=verts, faces=faces)


def generate_geometry(params: dict[str, Any]) -> Geometry:
    """params: length_mm, width_mm, thickness_mm"""

    return _box_mesh(params["length_mm"], params["width_mm"], params["thickness_mm"])


def simulate(params: dict[str, Any], geometry: Geometry) -> SimulationResult:
    length = params["length_mm"] / 1000.0
    width = params["width_mm"] / 1000.0
    thickness = params["thickness_mm"] / 1000.0
    load_n = params.get("end_load_n", 50.0)
    material = params.get("material", "pla")

    mat = MATERIALS.get(material, MATERIALS["pla"])
    yield_pa = mat["yield_mpa"] * 1e6
    modulus_pa = mat["modulus_gpa"] * 1e9

    # Rectangular cross-section, second moment of area about bending axis
    i_section = (width * thickness**3) / 12.0

    # Cantilever beam, point load at free end:
    max_bending_moment = load_n * length
    c = thickness / 2.0
    max_bending_stress_pa = max_bending_moment * c / i_section if i_section > 0 else float("inf")

    max_deflection_m = (load_n * length**3) / (3 * modulus_pa * i_section) if i_section > 0 else float("inf")

    safety_factor = yield_pa / max_bending_stress_pa if max_bending_stress_pa > 0 else float("inf")

    warnings = []
    if safety_factor < 1.5:
        warnings.append(
            f"Safety factor ({safety_factor:.2f}) is below a typical minimum "
            "of 1.5-2x for this material; increase thickness or reduce load."
        )
    if max_deflection_m > length * 0.05:
        warnings.append(
            f"Deflection ({max_deflection_m * 1000:.2f} mm) exceeds 5% of "
            "length; this may be too flexible for a rigid bracket."
        )

    return SimulationResult(
        predictions={
            "max_bending_stress_mpa": round(max_bending_stress_pa / 1e6, 2),
            "max_deflection_mm": round(max_deflection_m * 1000, 3),
            "safety_factor": round(safety_factor, 2),
            "material_yield_mpa": mat["yield_mpa"],
        },
        warnings=warnings,
        notes=[
            "Simple cantilever Euler-Bernoulli beam model — a solid "
            "rectangular section, point end load, fixed root.",
            "Real brackets with holes, fillets, or complex load cases need "
            "FEA (e.g. FreeCAD FEM, CalculiX) for accurate stress concentration.",
        ],
    )


def manufacturing_notes(params: dict[str, Any], geometry: Geometry) -> list[str]:
    return [
        "For FDM printing, orient the bracket so layer lines run "
        "perpendicular to the primary bending load for best strength.",
        "Add fillets at the fixed (root) end in your CAD tool before "
        "printing — this model does not generate stress-relief fillets.",
        "Increase infill to 50-100% near the root if printing in plastic, "
        "where bending stress is highest.",
    ]
