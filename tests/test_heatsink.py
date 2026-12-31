from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import heatsink


def test_heatsink_pipeline(tmp_path: Path):
    params = {
        "base_width_mm": 60.0,
        "base_depth_mm": 60.0,
        "base_thickness_mm": 4.0,
        "fin_height_mm": 20.0,
        "fin_thickness_mm": 2.0,
        "n_fins": 10,
        "material": "aluminum_6061",
        "heat_input_w": 15.0,
    }
    output = run(heatsink, params)
    assert output.simulation.predictions["thermal_resistance_k_per_w"] > 0
    assert output.simulation.predictions["predicted_temp_rise_k"] >= 0
    paths = export(output, tmp_path, "test_heatsink")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
