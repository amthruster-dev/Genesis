from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import bearing


def test_bearing_pipeline(tmp_path: Path):
    params = {
        "bore_diameter_mm": 10.0,
        "outer_diameter_mm": 30.0,
        "width_mm": 9.0,
        "ball_diameter_mm": 6.0,
        "n_balls": 8,
        "rpm": 1500.0,
        "radial_load_n": 300.0,
    }
    output = run(bearing, params)
    assert output.simulation.predictions["estimated_dynamic_load_rating_n"] > 0
    assert output.simulation.predictions["l10_life_hours"] > 0
    paths = export(output, tmp_path, "test_bearing")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
