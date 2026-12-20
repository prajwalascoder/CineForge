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


@pytest.fixture
def fake_stage(monkeypatch, tmp_path):
    """Replace only the headless process. Never publish fixture frames."""
    monkeypatch.setattr(location, "DATA", tmp_path)
    calls = []

    def render(job, indices, folder, *args):
        calls.append(list(indices))
        cache = folder.parent
        (cache / "scene.blend").write_bytes(b"fixture")
        cfg = job["settings"]
        stage = {
            "generator": "airport_site/7.8B",
            "inputs_sha256": job["inputs_sha256"],
            "build_id": job["build_id"],
            "render": {
                "size": list(job["size"]),
                "fps": 24,
                "percent": 100,
                "engine": "CYCLES",
                "samples": cfg["samples"],
                "detail": cfg["lod"],
                "device": cfg["backend"],
                "motion_blur": cfg["motion_blur"],
                "denoise": True,
                "view_transform": "AgX",
                "threshold": cfg["threshold"],
            },
            "textures": [],
            "materials": 1,
            "images": {},
            "lights": {"sun": 1},
            "components": dict.fromkeys(
                (
                    "Window reveal",
                    "Fan axis",
                    "Belt loader",
                    "Hydraulic jack",
                    "Scissor jack",
                    "Ear defender",
                ),
                1,
            ),
        }
        (cache / "stage.json").write_text(json.dumps(stage))
        (cache / "runs.jsonl").touch()
        with (cache / "blender.log").open("a") as log:
            print(job["build_id"], file=log)
        for index in indices:
            Image.new("RGB", job["size"], (index * 2, index, index)).save(
                folder / f"{index}.png"
            )
            yield index

    monkeypatch.setattr(location, "background", render)
    return calls


def test_location_cache_repair(fake_stage, tmp_path):
    called = fake_stage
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
    assert result.mapped_site == "omdb"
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


def test_quality_settings_and_texture_budget():
    cfg = profile("omdb")
    assert location.PROFILES["production"] == (1920, 1080, 128)
    assert location.PROFILES["preview"] == (960, 540, 16)
    assert location.PROFILES["cinematic"] == (3840, 2160, 256)
    assert location.map_resolution(cfg, 1920) == 2048
    assert location.map_resolution(cfg, 3840) == 4096
    cfg["camera"]["end"][2] = 4
    assert location.map_resolution(cfg, 3840) == 8192
    cfg["camera"]["end"][2] = -1
    with pytest.raises(ValueError):
        location.map_resolution(cfg, 3840)
    for level in ("2048", "4096", "8192"):
        maps = location.MAPS[level]
        assert set(maps) == {"rough", "nor_gl", "disp", "diff"}
        assert all(size > 0 and len(sha) == 64 for size, sha in maps.values())


def test_location_cancel_before_blender(tmp_path, monkeypatch):
    monkeypatch.setattr(location, "DATA", tmp_path)
    flag = tmp_path / "stop"
    flag.touch()
    with pytest.raises(InterruptedError):
        location.execute(
            {"profile": profile("omdb")},
            {},
            "preview",
            3,
            "CPU",
            [0],
            tmp_path / "test",
            cancel_file=flag,
        )
    assert not (tmp_path / "test/scene.blend").exists()


def test_masked_input_integrity(tmp_path, monkeypatch):
    monkeypatch.setattr(location, "load_site", lambda *args: {"sources": {}})
    maps = {}
    for name in ("diff", "rough", "nor_gl", "disp"):
        path = tmp_path / (name + "-4096.jpg")
        path.write_bytes(b"texture")
        maps[name] = (path.stat().st_size, sha(path))
    monkeypatch.setattr(location, "MAPS", {"4096": maps})
    site, paths = location.prepare({}, tmp_path, False, 4096)
    assert site["sources"]["disp"]["licence"] == "CC0"
    assert paths["rough"].endswith("rough-4096.jpg")
    (tmp_path / "disp-4096.jpg").write_bytes(b"edited!")
    with pytest.raises(ValueError, match="Unexpected texture"):
        location.prepare({}, tmp_path, False, 4096)


def test_highlight_and_flat_region_metrics():
    import numpy as np

    from scripts.verify_location import detail_metrics

    flat = np.full((60, 100), 128, dtype=np.uint8)
    assert detail_metrics(flat)["flat_laplacian_p90"] == 0
    flat[:6] = 255
    assert detail_metrics(flat)["clipped"] == pytest.approx(0.1)
    noisy = np.random.default_rng(19).integers(
        110, 146, size=flat.shape, dtype=np.uint8
    )
    assert detail_metrics(noisy)["flat_laplacian_p90"] > 28


def test_force_recovery_and_versioning(fake_stage, tmp_path, monkeypatch):
    site = {"profile": profile("omdb"), "sources": {}}

    def take(name, **options):
        return location.execute(
            site,
            {},
            "production",
            128,
            "CPU",
            [0, 60, 119],
            tmp_path / name,
            blender_version="4.5",
            **options,
        )

    old = take("old")
    fresh = take("fresh", force=True)
    assert fresh["reused"] == [] and old["cache"] != fresh["cache"]
    assert fresh["frames"]["0"]["built_by"] == fresh["job_id"] != old["job_id"]
    assert fresh["size"] == (1920, 1080)
    assert (tmp_path / "fresh/blender.log").read_text().strip() == fresh["job_id"]
    image = tmp_path / "render_cache" / fresh["cache"] / "0000060.png"
    Image.new("RGB", (1920, 1080), "blue").save(image)
    fixed = take("fixed", resume=fresh)
    assert fake_stage[-1] == [60] and fixed["reused"] == [0, 119]
    assert (tmp_path / "fresh/frame-060.png").read_bytes() == image.read_bytes()
    monkeypatch.setattr(
        location.evidence, "source", lambda: {"sha256": {"stage": "changed"}}
    )
    assert take("revision")["cache"] != old["cache"]
    with pytest.raises(ValueError, match="changed"):
        take("outdated", resume=fresh)


def test_stale_movie_preserved(fake_stage, tmp_path):
    dest = tmp_path / "job"
    dest.mkdir()
    (dest / "reconstruction.mp4").write_bytes(b"old footage")
    with pytest.raises(FileExistsError):
        location.execute(
            {"profile": profile("omdb")}, {}, "preview", 2, "CPU", [0], dest
        )
    assert (dest / "reconstruction.mp4").read_bytes() == b"old footage"
    assert not fake_stage


def test_wrong_blender_settings_fail_closed(fake_stage, tmp_path, monkeypatch):
    real = location.background

    def wrong(*args):
        folder = args[2]
        for i in real(*args):
            path = folder.parent / "stage.json"
            stage = json.loads(path.read_text())
            stage["render"]["percent"] = 50
            path.write_text(json.dumps(stage))
            yield i

    monkeypatch.setattr(location, "background", wrong)
    dest = tmp_path / "invalid"
    with pytest.raises(ValueError, match="Wrong Blender"):
        location.execute(
            {"profile": profile("omdb")}, {}, "production", 128, "CPU", [0], dest
        )
    assert json.loads((dest / "provenance.json").read_text())["status"] == "failed"
    assert (dest / "blender.log").stat().st_size > 0
    assert not (dest / "reconstruction.mp4").exists()


def test_queue_location_review_and_playback(fake_stage, tmp_path, monkeypatch):
    # Real FastAPI queue, file validation, FFmpeg and FFprobe. No network or bpy.
    import time

    from fastapi.testclient import TestClient

    from apps.api import locations
    from apps.api.main import app
    from scripts import verify_location

    monkeypatch.setattr(locations, "DATA", tmp_path)
    monkeypatch.setattr(
        locations, "capabilities", lambda: {"gpu": [], "blender": "fixture"}
    )
    monkeypatch.setattr(locations, "inspect_scene", lambda dest: None)
    monkeypatch.setattr(verify_location, "verify", lambda *a, **kw: None)
    monkeypatch.setitem(location.PROFILES, "preview", (160, 90, 16))
    monkeypatch.setattr(
        location, "prepare", lambda cfg, *args: ({"profile": cfg, "sources": {}}, {})
    )
    with TestClient(app) as client:

        def finish(url, body):
            result = client.post(url, json=body)
            assert result.status_code == 200, result.text
            key = result.json()["id"]
            for _ in range(400):
                row = next(j for j in client.get("/api/jobs").json() if j["id"] == key)
                if row["state"] not in ("queued", "running"):
                    assert row["state"] == "complete", row
                    return key
                time.sleep(0.05)
            pytest.fail("Queue timeout")

        request = {"project": "alpine-flight", "profile": "preview", "force": True}
        key = finish("/api/locations/omdb", request)
        assert client.get(f"/api/jobs/{key}/evidence/frame-000.png").content.startswith(
            b"\x89PNG"
        )
        assert client.get(f"/api/output/{key}.mp4").status_code == 404
        invalid = request | {"reviewed": key, "profile": "production", "force": False}
        assert client.post("/api/locations/omdb", json=invalid).status_code == 409
        film = finish(f"/api/jobs/{key}/film", {})
        assert len(fake_stage[-1]) == 117
        manifest = client.get(f"/api/jobs/{film}/evidence/provenance.json").json()
        assert manifest["reused"] == [0, 60, 119] and manifest["resume_of"] == key
        assert manifest["video"]["width"] == 160
        clip = client.get(f"/api/output/{film}.mp4")
        assert (
            clip.headers["cache-control"] == "no-store" and clip.content[4:8] == b"ftyp"
        )
        path = tmp_path / "outputs/omdb/preview" / film / "reconstruction.mp4"
        with pytest.raises(ValueError, match="native"):
            location.evidence.probe(path, (1920, 1080))
        Image.new("RGB", (160, 90), "white").save(path.parent / "frame-060.png")
        with pytest.raises(ValueError, match="differs from the native render"):
            location.evidence.match_stills(path, path.parent, (160, 90))
        path.write_bytes(b"some other movie")
        assert client.get(f"/api/output/{film}.mp4").status_code == 409
