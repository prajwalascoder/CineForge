import json
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from engine.assets.library import fetch, ingest, listing
from engine.assets.models import embed_gltf
from engine.compositor.movie import render
from engine.core.config import BLENDER, DATA, ROOT
from engine.core.models import Environment, Object, Project, Render, Scene, Settings
from engine.scene_compiler.motion import stage_data
from engine.scene_compiler.plan import compile_plan


def study(key):
    return Project.model_validate_json(
        (ROOT / "templates/phase2" / f"{key}.json").read_bytes()
    )


def test_integrated_edit_and_cache():
    movie = study("D")
    plan, _ = compile_plan(Render(project=movie))
    assert [s.length for s in plan] == [180, 120, 180]
    assert [s.key for s in plan] == [
        compile_plan(Render(project=study(k)))[0][0].key for k in "ACB"
    ]
    movie.characters[0].coat = "#112233"
    updated, _ = compile_plan(Render(project=movie))
    assert [a.key != b.key for a, b in zip(plan, updated)] == [True, False, False]
    for s in plan:
        assert stage_data(s.scene) == s.scene.model_dump()
        assert s.scene.asset_id is None and s.scene.cinematic
    with TestClient(app) as client:
        assert client.get("/api/studies/D").json()["name"] == movie.name
        assert client.get("/api/studies/E").status_code == 404
        assert len(client.get("/api/assets?limit=2").json()) == 2
        assert client.get("/api/licences").json()


@pytest.mark.parametrize(
    "bad", ["track", "target", "actor", "overlap", "cut", "time", "camera"]
)
def test_inconsistent_timeline(bad):
    d = study("A").model_dump()
    s = d["scenes"][0]
    if bad == "actor":
        s["actions"][0]["target"] = "set"
    if bad == "target":
        s["tracks"][0]["target"] = "elsewhere"
    if bad == "track":
        s["tracks"].append(s["tracks"][0])
    if bad == "overlap":
        s["actions"][1]["start"] = 1
    if bad == "cut":
        s["shots"][0]["duration"] = 10
    if bad == "camera":
        s["shots"][0]["camera"]["target"] = "unknown"
    if bad == "time":
        s["tracks"][0]["keys"][1]["time"] = 0
    with pytest.raises(ValueError):
        Project.model_validate(d)


def test_relink():
    doc = {"images": [{"uri": "textures/a.jpg"}]}
    with pytest.raises(ValueError):
        embed_gltf(doc, {"p/a.jpg": b"x", "q/a.jpg": b"y"})
    with pytest.raises(ValueError):
        embed_gltf(doc, {})
    assert json.loads(embed_gltf(doc, {"a.jpg": b"xx"}))["images"][0]["uri"].startswith(
        "data:image/jpeg;base64,"
    )


@pytest.mark.parametrize("duration", [5, 10, 30, 1800])
def test_auto_track(duration):
    s = Scene(
        title="Taxi", template="aircraft", cinematic=True, duration_seconds=duration
    )
    p = Project(name="Motion", scenes=[s], settings=Settings.preset("720p"))
    assert compile_plan(Render(project=p))[0][0].length == duration * 24
    assert stage_data(s)["tracks"][0]["keys"][-1]["value"][0] == duration * 14
    assert Settings.preset("4K", fps=30, vertical=True).size == (2160, 3840)


blender = pytest.mark.skipif(not BLENDER, reason="Blender needed")


@blender
def test_vehicle_last_frames_and_repair(tmp_path):
    scene = Scene(
        title="Drive",
        cinematic=True,
        template="vehicle",
        objects=[Object(id="freight", asset_id="truck", animation="drive")],
        duration_seconds=30,
        environment=Environment(preset="road"),
    )
    r = Render(
        project=Project(
            name="Test",
            scenes=[scene],
            settings=Settings.preset("Preview", lod="proxy"),
        ),
        first=358,
        last=359,
    )
    folder = DATA / "render_cache" / compile_plan(r)[0][0].key
    render(r, tmp_path / "drive.mp4")
    first = folder / "0000358.jpg"
    assert first.read_bytes() != (folder / "0000359.jpg").read_bytes()
    assert (folder / "scene.blend").is_file()
    first.write_bytes(b"truncated")
    render(r, tmp_path / "resume.mp4")
    assert json.loads((folder / "runs.jsonl").read_text().splitlines()[-1])[
        "requested"
    ] == [358]


@blender
def test_model_and_bvh(tmp_path):
    obj = b"v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n"
    model = ingest(BytesIO(obj), "panel.obj", "Original", "Fixture", [], axis="Z")
    assert model.thumbnail and model.dimensions == pytest.approx([1, 1, 0])
    assert listing(query="panel", category="model")[0].scale == pytest.approx(3)
    raw = b"""HIERARCHY
ROOT Hips
{
 OFFSET 0 0 0
 CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation
 JOINT Head
 {
 OFFSET 0 1 0
 CHANNELS 3 Zrotation Xrotation Yrotation
 End Site
 {
 OFFSET 0 0.2 0
 }
 }
}
MOTION
Frames: 3
Frame Time: 0.083333
0 0 0 0 0 0 0 0 0
0 0 0 0 0 0 0 0 25
0 0 0 0 0 0 0 0 45
"""
    a = ingest(BytesIO(raw), "head.bvh", "Original", "Fixture", [])
    assert a.animations and "Head" in a.bones and fetch(a.id)[1].is_file()
    s = Scene(
        title="Retarget",
        cinematic=True,
        duration_seconds=0.25,
        template="character",
        objects=[Object(clip_id=a.id, asset_id="character")],
        environment=Environment(preset="studio"),
    )
    r = Render(
        project=Project(name="Test", scenes=[s], settings=Settings.preset("Preview"))
    )
    render(r, tmp_path / "motion.mp4")
    folder = DATA / "render_cache" / compile_plan(r)[0][0].key
    assert (folder / "0000000.jpg").read_bytes() != (
        folder / "0000002.jpg"
    ).read_bytes()


def test_asset_identity(tmp_path, monkeypatch):
    from engine.assets import library

    asset = library.fetch("airport")[0]
    monkeypatch.setattr(library, "LIB", tmp_path)
    (tmp_path / "other.json").write_text(asset.model_dump_json(), encoding="utf-8")
    with pytest.raises(ValueError, match="identity"):
        library.fetch("other")
