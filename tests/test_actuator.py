from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import actuator


def test_actuator_pipeline(tmp_path: Path):
    params = {
        "bobbin_outer_diameter_mm": 30.0,
        "bore_diameter_mm": 10.0,
        "coil_length_mm": 25.0,
        "wire_diameter_mm": 0.5,
        "voltage_v": 12.0,
    }

    output = run(actuator, params)

    assert output.geometry.vertices
    assert output.geometry.faces
    assert output.simulation.predictions["estimated_turns"] > 0
    assert output.simulation.predictions["coil_resistance_ohm"] > 0

    paths = export(output, tmp_path, "test_actuator")
    assert paths["stl"].exists()
    assert paths["stl"].stat().st_size > 0
