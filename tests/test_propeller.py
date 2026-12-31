from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import propeller


def test_propeller_pipeline(tmp_path: Path):
    params = {
        "diameter_mm": 250.0,
        "hub_diameter_mm": 20.0,
        "chord_mm": 30.0,
        "n_blades": 2,
        "pitch_deg": 20.0,
        "rpm": 6000.0,
    }
    output = run(propeller, params)
    assert output.simulation.predictions["estimated_thrust_n"] >= 0
    assert output.simulation.predictions["tip_speed_m_s"] > 0
    paths = export(output, tmp_path, "test_propeller")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
