from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import piping


def test_piping_pipeline(tmp_path: Path):
    params = {
        "outer_diameter_mm": 25.0,
        "wall_thickness_mm": 2.0,
        "length_mm": 1000.0,
        "flow_rate_m3s": 0.001,
        "fluid": "water",
        "fittings": ["elbow_90", "ball_valve_open"],
    }
    output = run(piping, params)
    assert output.simulation.predictions["total_pressure_drop_pa"] > 0
    assert output.simulation.predictions["flow_velocity_m_s"] > 0
    paths = export(output, tmp_path, "test_piping")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
