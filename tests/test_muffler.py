from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import muffler


def test_muffler_pipeline(tmp_path: Path):
    params = {
        "inlet_diameter_mm": 50.0,
        "body_diameter_mm": 120.0,
        "length_mm": 300.0,
        "flow_rate_m3s": 0.05,
        "target_frequency_hz": 150.0,
    }

    output = run(muffler, params)

    assert output.geometry.vertices
    assert output.geometry.faces
    assert "estimated_backpressure_pa" in output.simulation.predictions
    assert "estimated_transmission_loss_db" in output.simulation.predictions

    paths = export(output, tmp_path, "test_muffler")
    assert paths["stl"].exists()
    assert paths["report"].exists()
    assert paths["stl"].stat().st_size > 0
