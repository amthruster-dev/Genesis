from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import gear


def test_gear_pipeline(tmp_path: Path):
    params = {
        "module_mm": 2.0,
        "n_teeth": 24,
        "face_width_mm": 10.0,
        "input_torque_nm": 2.0,
        "mating_gear_teeth": 48,
    }
    output = run(gear, params)
    assert output.simulation.predictions["gear_ratio"] > 0
    assert output.simulation.predictions["bending_stress_mpa"] > 0
    paths = export(output, tmp_path, "test_gear")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
