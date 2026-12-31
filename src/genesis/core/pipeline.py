"""Core pipeline shared by every Genesis module.

    parameters -> geometry -> simulation -> output

Each module (muffler, battery, heat exchanger, ...) implements the
``Module`` interface below. The pipeline itself stays generic so new
domains can be added without touching this file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass
class Geometry:
    """A generated 3D shape, as a triangle mesh (STL-compatible)."""

    vertices: list[tuple[float, float, float]]
    faces: list[tuple[int, int, int]]
    units: str = "mm"

    def to_stl(self, path: Path) -> Path:
        import numpy as np
        from stl import mesh as stl_mesh

        verts = np.array(self.vertices)
        data = np.zeros(len(self.faces), dtype=stl_mesh.Mesh.dtype)
        for i, face in enumerate(self.faces):
            for j in range(3):
                data["vectors"][i][j] = verts[face[j]]
        out = stl_mesh.Mesh(data)
        path.parent.mkdir(parents=True, exist_ok=True)
        out.save(str(path))
        return path


@dataclass
class SimulationResult:
    """Theoretical performance predictions for a generated design."""

    predictions: dict[str, float] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class ModuleOutput:
    geometry: Geometry
    simulation: SimulationResult
    manufacturing_notes: list[str] = field(default_factory=list)


class Module(Protocol):
    """Interface every Genesis engineering module implements."""

    name: str

    def generate_geometry(self, params: dict[str, Any]) -> Geometry: ...

    def simulate(
        self, params: dict[str, Any], geometry: Geometry
    ) -> SimulationResult: ...

    def manufacturing_notes(
        self, params: dict[str, Any], geometry: Geometry
    ) -> list[str]: ...


def run(module: Module, params: dict[str, Any]) -> ModuleOutput:
    """Run the full pipeline for one module and one parameter set."""

    geometry = module.generate_geometry(params)
    simulation = module.simulate(params, geometry)
    notes = module.manufacturing_notes(params, geometry)
    return ModuleOutput(geometry=geometry, simulation=simulation, manufacturing_notes=notes)


def export(output: ModuleOutput, out_dir: Path, name: str) -> dict[str, Path]:
    """Write geometry (STL) and a plain-text performance report to disk."""

    out_dir.mkdir(parents=True, exist_ok=True)
    stl_path = output.geometry.to_stl(out_dir / f"{name}.stl")

    report_path = out_dir / f"{name}_report.txt"
    lines = ["Genesis performance report", "=" * 27, ""]
    lines.append("Predicted performance:")
    for key, value in output.simulation.predictions.items():
        lines.append(f"  {key}: {value}")
    if output.simulation.warnings:
        lines.append("")
        lines.append("Warnings:")
        for w in output.simulation.warnings:
            lines.append(f"  - {w}")
    if output.manufacturing_notes:
        lines.append("")
        lines.append("Manufacturing notes:")
        for n in output.manufacturing_notes:
            lines.append(f"  - {n}")
    report_path.write_text("\n".join(lines), encoding="utf-8")

    return {"stl": stl_path, "report": report_path}
