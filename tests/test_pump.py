from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import pump


def test_pump_pipeline(tmp_path: Path):
    params = {
        "outer_diameter_mm": 80.0,
        "inlet_diameter_mm": 20.0,
        "blade_height_mm": 15.0,
        "n_blades": 6,
        "rpm": 2900.0,
    }
    output = run(pump, params)
    assert output.simulation.predictions["estimated_head_m"] >= 0
    assert output.simulation.predictions["blade_tip_speed_m_s"] > 0
    paths = export(output, tmp_path, "test_pump")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
