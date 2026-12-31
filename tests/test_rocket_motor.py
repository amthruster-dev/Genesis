from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import rocket_motor


def test_rocket_motor_pipeline(tmp_path: Path):
    params = {
        "chamber_diameter_mm": 80.0,
        "chamber_length_mm": 150.0,
        "throat_diameter_mm": 20.0,
        "exit_diameter_mm": 60.0,
        "nozzle_length_mm": 100.0,
        "chamber_pressure_pa": 2_000_000.0,
    }

    output = run(rocket_motor, params)

    assert output.geometry.vertices
    assert output.geometry.faces
    assert output.simulation.predictions["thrust_n"] > 0
    assert output.simulation.predictions["specific_impulse_s"] > 0

    paths = export(output, tmp_path, "test_rocket_motor")
    assert paths["stl"].exists()
    assert paths["stl"].stat().st_size > 0
