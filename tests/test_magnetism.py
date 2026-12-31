from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import magnetism


def test_magnetism_pipeline(tmp_path: Path):
    params = {
        "magnet_diameter_mm": 20.0,
        "magnet_thickness_mm": 5.0,
        "gap_mm": 2.0,
        "grade": "N42",
        "orientation": "attract",
    }

    output = run(magnetism, params)

    assert output.geometry.vertices
    assert output.geometry.faces
    assert output.simulation.predictions["flux_density_at_gap_t"] > 0
    assert output.simulation.predictions["attractive_force_n"] > 0

    paths = export(output, tmp_path, "test_magnetism")
    assert paths["stl"].exists()
    assert paths["stl"].stat().st_size > 0
