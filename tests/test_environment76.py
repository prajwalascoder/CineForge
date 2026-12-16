"""Deterministic terrestrial placement, contact surface and asset provenance."""

import math
from pathlib import Path

import pytest

from engine.renderer.stage.biome import entrance_grade, field, habitat
from engine.renderer.stage.karst_layout import elevation
from scripts.prepare_environment import verified_map


def test_exterior_contact_lane_is_level_and_datum_is_preserved():
    for seed in (0, 37, 2**31 - 1):
        for i in range(61):
            x = -0.45 * i
            for y in (-1.4, 0, 1.4):
                assert entrance_grade(x, y, seed) == 1.52
                assert elevation(x, y, seed) < 1.52
        assert max(entrance_grade(-9, k / 2, seed) for k in range(10, 20)) > 2.4


def test_density_responds_to_slope_biome_and_moisture():
    instances = [habitat(x, y, 4, 0.04, 37) for x in range(14) for y in range(24)]
    assert instances == [
        habitat(x, y, 4, 0.04, 37) for x in range(14) for y in range(24)
    ]
    assert {kind for probability, kind in instances} == {"tuft", "fern", "arum"}
    assert all(0 <= p <= 1 for p, _ in instances)
    assert min(p for p, _ in instances) < 0.1
    assert max(p for p, _ in instances) > 0.9
    assert habitat(2, 3, 3, 2, 37) == (0, None)
    assert habitat(2, 3, 310, 0.4, 37) == (0, None)
    assert habitat(2, 3, 3, 0.2, 37, "temperate")[1] in {"deciduous", "pine"}
    assert habitat(2, 3, 3, 1.42, 37)[0] < habitat(2, 3, 3, 0.02, 37)[0]


def test_hash_field_is_smooth_across_cells_and_varies_with_seed():
    for k in range(-4, 5):
        x = field(k, 1.52, 37)
        assert math.isfinite(x)
        assert abs(field(k + 1e-5, 1.52, 37) - x) < 0.001
        assert abs(field(k - 1e-5, 1.52, 37) - x) < 0.001
        assert x != field(k, 1.52, 103)


def test_unreviewed_map_bytes_rejected_before_library_import(tmp_path: Path):
    file = tmp_path / "rock_face_diff_1k.jpg"
    file.write_bytes(b"wrong content")
    with pytest.raises(ValueError, match="Review the terms and bytes"):
        verified_map(file)
