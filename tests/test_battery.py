from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import battery


def test_battery_pipeline(tmp_path: Path):
    params = {
        "cell_diameter_mm": 21.0,
        "cell_height_mm": 70.0,
        "series_count": 4,
        "parallel_count": 2,
        "cell_capacity_ah": 5.0,
        "chemistry": "li_ion_nmc",
    }
    output = run(battery, params)
    assert output.simulation.predictions["pack_voltage_v"] > 0
    assert output.simulation.predictions["pack_energy_wh"] > 0
    paths = export(output, tmp_path, "test_battery")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
