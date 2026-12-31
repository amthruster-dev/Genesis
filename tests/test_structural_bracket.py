from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import structural_bracket


def test_structural_bracket_pipeline(tmp_path: Path):
    params = {
        "length_mm": 100.0,
        "width_mm": 20.0,
        "thickness_mm": 5.0,
        "end_load_n": 20.0,
        "material": "pla",
    }
    output = run(structural_bracket, params)
    assert output.simulation.predictions["max_bending_stress_mpa"] > 0
    assert output.simulation.predictions["safety_factor"] > 0
    paths = export(output, tmp_path, "test_structural_bracket")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
