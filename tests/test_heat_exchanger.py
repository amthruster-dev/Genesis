from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import heat_exchanger


def test_heat_exchanger_pipeline(tmp_path: Path):
    params = {
        "shell_diameter_mm": 60.0,
        "tube_outer_diameter_mm": 10.0,
        "length_mm": 300.0,
        "n_tubes": 7,
        "hot_mass_flow_kg_s": 0.1,
        "cold_mass_flow_kg_s": 0.1,
    }

    output = run(heat_exchanger, params)

    assert output.geometry.vertices
    assert output.geometry.faces
    assert 0 <= output.simulation.predictions["effectiveness"] <= 1
    assert output.simulation.predictions["heat_duty_w"] > 0

    paths = export(output, tmp_path, "test_heat_exchanger")
    assert paths["stl"].exists()
    assert paths["stl"].stat().st_size > 0
