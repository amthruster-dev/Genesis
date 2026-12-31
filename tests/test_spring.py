from pathlib import Path

from genesis.core.pipeline import export, run
from genesis.modules import spring


def test_spring_pipeline(tmp_path: Path):
    params = {
        "coil_diameter_mm": 20.0,
        "wire_diameter_mm": 2.0,
        "free_length_mm": 50.0,
        "n_coils": 8,
        "material": "music_wire",
        "applied_load_n": 15.0,
    }
    output = run(spring, params)
    assert output.simulation.predictions["spring_rate_n_per_mm"] > 0
    assert output.simulation.predictions["safety_factor"] > 0
    paths = export(output, tmp_path, "test_spring")
    assert paths["stl"].exists() and paths["stl"].stat().st_size > 0
