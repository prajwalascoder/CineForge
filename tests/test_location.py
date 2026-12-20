import json
import math
import subprocess

import pytest
from PIL import Image

from engine.assets.models import validate_container
from engine.core.config import BLENDER
from engine.geospatial.site import (
    acquire,
    height,
    import_osm,
    profile,
    projection,
    sha,
    solar,
)
from scripts import location


def test_control_frame_and_sun():
    cfg = profile("omdb")
    lon, lat = cfg["origin"]
    to_site = projection(cfg["origin"], cfg["axis_deg"])
    assert to_site(lon, lat) == [0, 0]
    assert math.hypot(*to_site(lon + 0.001, lat)) == pytest.approx(100.76, abs=0.1)
    sun = solar(cfg["origin"], cfg["time"], cfg["axis_deg"])
    assert sun["azimuth"] == pytest.approx(98.33, abs=0.05)
    assert sun["elevation"] == pytest.approx(11.69, abs=0.05)
    assert math.hypot(*sun["vector"]) == pytest.approx(1)
    with pytest.raises(ValueError):
        solar(cfg["origin"], "2026-09-30T07:05:00")
    with pytest.raises(ValueError):
        profile("../omdb")


def test_osm_tile_deduplication_and_missing_nodes(tmp_path):
    xml = tmp_path / "tile"
    data = """<osm version="0.6">
    <node id="1" lon="55" lat="25"><tag k="aeroway" v="gate"/><tag k="ref" v="C15"/></node>
    <node id="2" lon="55.01" lat="25"><tag k="barrier" v="gate"/></node>
    <way id="1"><nd ref="1"/><nd ref="2"/><tag k="aeroway" v="terminal"/>
    <tag k="height" v="17.5 m"/></way></osm>"""
    xml.write_text(data)
    geo = import_osm([xml, xml], [55, 25])
    assert set(geo) == {"n1", "1"}
    assert geo["n1"]["ref"] == "C15"
    assert geo["1"]["height"] == 17.5
    assert height({"building:levels": "4"}) == (13, "building:levels")
    assert height({"height": "nan"}) == (None, "unknown")
    xml.write_text(data.replace('nd ref="2"', 'nd ref="3"'))
    with pytest.raises(ValueError, match="Incomplete"):
        import_osm([xml], [55, 25])


def test_offline_and_digest(tmp_path):
    p = tmp_path / "diff.jpg"
    with pytest.raises(FileNotFoundError):
        acquire("https://example.invalid", p, False)
    p.write_bytes(b"original")
    expected = sha(p)
    assert acquire("https://example.invalid", p, False, expected) == expected
    p.write_bytes(b"edited")
    with pytest.raises(ValueError):
        acquire("https://example.invalid", p, False, expected)


@pytest.mark.parametrize(
    "fragment",
    [
        '<instance_geometry url="other.dae#x"/>',
        "<init_from>local.jpg</init_from>",
        "<image/>",
        "<script/>",
        '<node xml:base="file:///"/>',
    ],
)
def test_closed_collada(tmp_path, fragment):
    p = tmp_path / "local.dae"
    p.write_text(f"<COLLADA>{fragment}</COLLADA>")
    with pytest.raises(ValueError):
        validate_container(p)


def test_location_cache_repair(monkeypatch, tmp_path):
    # Mock only the Blender process. Exercise real PNG and metadata checks.
    monkeypatch.setattr(location, "DATA", tmp_path)
    called = []

    def render(job, indices, folder, *args):
        called.append(indices)
        (folder.parent / "scene.blend").write_bytes(b"fixture")
        (folder.parent / "stage.json").write_text("{}")
        (folder.parent / "runs.jsonl").touch()
        for index in indices:
            Image.new("RGB", job["size"]).save(folder / f"{index}.png")
            yield index

    monkeypatch.setattr(location, "background", render)
    dest = tmp_path / "render"
    site = {"profile": profile("omdb"), "sources": {}, "audit": {}}

    def execute():
        location.execute(site, {}, "preview", 2, "CPU", [0, 60, 119], dest)

    execute()
    execute()
    assert called == [[0, 60, 119]]
    manifest = json.loads((dest / "provenance.json").read_text())
    assert not manifest["visual_approval"]
    assert "OpenStreetMap" in (dest / "credits.txt").read_text(encoding="utf8")
    (tmp_path / "render_cache" / manifest["cache"] / "0000060.png").write_bytes(
        b"broken"
    )
    execute()
    assert called[-1] == [60]
    site["profile"]["camera"]["lens"] = 49
    execute()
    assert called[-1] == [0, 60, 119]


@pytest.mark.skipif(not BLENDER, reason="Requires Blender 4.5 LTS")
def test_genuine_collada_cycle(tmp_path):
    from engine.assets.models import inspect_model

    p = tmp_path / "fixture.dae"
    subprocess.run(
        [
            BLENDER,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python-expr",
            "import bpy,sys; bpy.ops.wm.collada_export(filepath=sys.argv[-1],selected=True)",
            "--",
            str(p),
        ],
        check=True,
        timeout=60,
    )
    validate_container(p)
    result = inspect_model(p, tmp_path / "test.jpg", "AUTO")
    assert result["dimensions"] == pytest.approx([2, 2, 2])
    assert result["polygons"] > 0


def test_location_recognized_before_generic_airport():
    from engine.director.interpret import Brief
    from engine.director.universal import propose
    from engine.geospatial.site import identify

    assert identify("DXB")["id"] == "omdb"
    assert identify("exampledxb") is None
    result = propose(
        Brief(prompt="Show a plane parked at gate C15 at Dubai International Airport")
    )
    assert not result.project
    assert any("scripts.location omdb" in issue.detail for issue in result.checks)


def test_control_alignment_rejects_wrong_concourse(monkeypatch, tmp_path):
    from engine.geospatial import site

    cfg = site.profile("omdb")
    cfg["tiles"] = {}
    cfg["assumptions"]["neighbors"] = []
    points = [[-50, -8], [50, -8], [50, -30], [-50, -30], [-50, -8]]
    geo = {
        "n1": {"kind": "gate", "ref": "C15", "points": [[0, 0]]},
        "stand": {"kind": "parking_position", "ref": "F8", "points": [[5, 25]]},
        cfg["features"]["concourse"]: {"kind": "terminal", "points": points},
        cfg["features"]["terminal"]: {
            "kind": "terminal",
            "points": [[x + 900, y] for x, y in points],
        },
        cfg["features"]["bridge"]: {
            "kind": "jet_bridge",
            "points": [[40, 20], [7, -8]],
        },
        cfg["features"]["arm"]: {"kind": "jet_bridge", "points": [[30, 10], [40, 20]]},
    }
    monkeypatch.setattr(site, "import_osm", lambda *args: geo)
    assert site.load_site(cfg, tmp_path)["audit"]["gate_to_concourse_m"] == 8
    geo["n1"]["points"] = [[80, 80]]
    with pytest.raises(ValueError, match="mismatch"):
        site.load_site(cfg, tmp_path)


def test_hgt_crop_and_north_order(tmp_path):
    import gzip

    import numpy as np

    from engine.geospatial.site import surface_grid

    p = tmp_path / "N25E055.hgt.gz"
    cells = np.zeros((3601, 3601), dtype=">i2")
    cells[0, 0] = 11
    cells[1, 0] = 22
    with gzip.open(p, "wb", compresslevel=1) as out:
        out.write(cells)
    cfg = profile("omdb")
    cfg["tiles"] = {"crop": [55, 25.9996, 55.0004, 26]}
    cfg["elevation"]["sha256"] = sha(p)
    grid = surface_grid(cfg, tmp_path)
    assert grid["rows"] == grid["columns"] == 2
    assert [p[-1] for p in grid["xyz_m"]] == [11, 0, 22, 0]
