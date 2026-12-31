from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import antenna


def test_antenna_pipeline(tmp_path: Path):
    params = {
        "frequency_mhz": 146.0,
        "element_diameter_mm": 3.0,
        "feed_gap_mm": 5.0,
    }
    output = run(antenna, params)
    assert output.simulation.predictions["total_element_length_mm"] > 0
    assert output.simulation.predictions["feedpoint_resistance_ohm"] > 0
    paths = export(output, tmp_path, "test_antenna")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
