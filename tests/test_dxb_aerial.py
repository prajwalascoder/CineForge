import json
import shutil
import subprocess

import pytest
from PIL import Image

from scripts.render_dxb import MOTION, STILLS, V2_STILLS, encode, valid


def test_aerial_review_sets():
    assert V2_STILLS == (0, 60, 120, 180, 239)
    assert len(set(V2_STILLS) | set(MOTION)) == 16
    assert STILLS == (0, 120, 239)
    assert list(MOTION) == list(range(115, 127))
    assert len(set(STILLS) | set(MOTION)) == 14


def test_disk_recovery(tmp_path):
    path = tmp_path / "0120.png"
    assert not valid(path, 64, 36)
    Image.new("RGB", (64, 36), (99, 99, 99)).save(path)
    assert valid(path, 64, 36)
    assert not valid(path, 128, 72)
    data = path.read_bytes()
    for damaged in (data[:-2], data[:51] + b"bad" + data[54:], data[:-20]):
        path.write_bytes(damaged)
        assert not valid(path, 64, 36)


@pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="Needs FFmpeg"
)
def test_silent_sequence_export(tmp_path):
    # Synthetic codec test, no production imagery.
    for i in MOTION:
        Image.new("RGB", (64, 36), (i, i - 50, i - 60)).save(tmp_path / f"{i:04}.png")
    path = tmp_path / "codec.mp4"
    encode(tmp_path, MOTION, path, (64, 36))
    meta = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )
    assert len(meta["streams"]) == 1
    assert float(meta["streams"][0]["duration"]) == 0.5


def test_single_surface_for_nested_land_use():
    pytest.importorskip("shapely", minversion="2.1")
    from shapely import Polygon
    from scripts.dxb_layout import merge_land

    outer = [(0, 0), (4, 0), (4, 4), (0, 4), (0, 0)]
    inner = [(1, 1), (2, 1), (2, 2), (1, 2), (1, 1)]
    areas = merge_land([[1, "district", 0, outer], [2, "district", 0, inner]])
    assert sum(Polygon(p).area for _, _, _, p in areas) == 16


def test_overlaying_taxiways_have_single_roadbed():
    pytest.importorskip("shapely", minversion="2.1")
    from shapely import Polygon, unary_union
    from scripts.dxb_approach import paved

    cross = {
        1: dict(kind="taxiway", points=[(-100, 0), (100, 0)]),
        2: dict(kind="taxiway", points=[(0, -100), (0, 100)]),
    }
    for layer in ("taxi", "shoulder", "paint"):
        triangles = [Polygon(p) for p in paved(cross)[layer]]
        assert triangles
        assert sum(t.area for t in triangles) == pytest.approx(
            unary_union(triangles).area
        )


def test_decoded_review_detects_repackaged_pixels(tmp_path):
    from PIL.PngImagePlugin import PngInfo
    from scripts.dxb_review import measure

    for i in V2_STILLS:
        Image.new("RGB", (32, 18), (i, 55, 87)).save(tmp_path / f"{i:04}.png")
    assert len(measure(tmp_path, size=(32, 18))["frames"]) == 5
    with pytest.raises(ValueError, match="missing frame 115"):
        measure(tmp_path, motion=True, size=(32, 18))
    tags = PngInfo()
    tags.add_text("different", "metadata")
    with Image.open(tmp_path / "0000.png") as im:
        im.save(tmp_path / "0239.png", pnginfo=tags)
    with pytest.raises(ValueError, match="Duplicate decoded"):
        measure(tmp_path, size=(32, 18))
