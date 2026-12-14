import json
import subprocess
from pathlib import Path

import pytest
from PIL import Image
from pydantic import ValidationError

from engine.assets.fidelity import footprint, model_gaps
from engine.core import config
from engine.core.models import Asset, Camera, Render, Settings, Surface
from engine.director.universal import Brief, propose
from engine.scene_compiler.plan import compile_plan
from scripts.verify_phase7 import review


@pytest.fixture
def director(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "discovery-only")
    return propose


def test_framing_depends_on_lens_and_closest_approach():
    c = Camera(position=(0, -10, 0), end_position=(0, -6, 0), focal_length_mm=36)
    assert footprint(c, 3, 1920) == (6, .5, 960)
    c.sensor_mm = 18
    assert footprint(c, 3, 1920) == (6, 1, 1920)
    c.follow = False
    assert footprint(c, 3, 1920) is None


def test_quality_requires_review_beyond_geometry():
    a = Asset(
        id="sample", name="Fixture", license="Own", source="Local", category="model",
        checksum="example", location="fixture.glb", polygons=750000, approved=True,
        quality="hero", materials=["paint"], material_quality="mapped",
        dimensions=[3, 1, 1], attribution="Fixture", commercial_use="allowed",
        redistribution="restricted", uv_status="valid", texture_sizes={"paint": (2048, 2048)},
    )
    assert not model_gaps(a, "hero", 2048)
    assert model_gaps(a, "closeup", 2048)
    a.uv_status = "degenerate"
    a.geometry_issues = ["missing surface"]
    assert len(model_gaps(a, "hero", 4096)) >= 3
    a.quality = "proxy"
    assert "approval" in model_gaps(a, "background", 1024)[0]


@pytest.mark.parametrize("name", ["airfield", "road", "rail"])
def test_daylight_studies(director, name):
    spec = Brief.model_validate_json((config.ROOT / f"templates/phase7/{name}.json").read_bytes())
    plan = director(spec)
    assert plan.project, plan.checks
    s = plan.project.scenes[0]
    assert s.film.rig == "natural"
    assert plan.complexity[0]["framing"]
    if name == "airfield":
        assert s.objects[0].position[2] == pytest.approx(3.525)
        assert len(s.shots) == 2
    plan.project.settings = Settings.preset("1080p", fidelity="photorealistic", lod="full")
    with pytest.raises(ValueError, match="reviewed"):
        compile_plan(Render(project=plan.project))


def test_no_silent_illustration(director):
    for args in [
        dict(prompt="A photorealistic car drives along the road in daylight."),
        dict(prompt="A realistic car drives along the road in daylight."),
        dict(prompt="A car drives along the road in daylight.", quality="production"),
    ]:
        blocked = director(Brief(**args))
        assert not blocked.project
        assert any("Photorealistic" in c.detail for c in blocked.checks)


def test_material_contract():
    with pytest.raises(ValidationError):
        Surface(displacement_m=.004)
    with pytest.raises(ValidationError):
        Surface(maps={"emission": "display"})
    assert Surface(coat=.3, ior=1.48, maps={"height": "map"}, displacement_m=.001)


def test_reference_review_explicit_and_local(tmp_path: Path):
    video = tmp_path / "probe.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=12:d=1",
        "-c:v", "libx264", str(video),
    ], check=True)
    folder = tmp_path / "inspection"
    assert review(video, folder)["status"] == "Reference images missing"
    ref = tmp_path / "fixture.png"
    Image.new("RGB", (50, 50), "#304f5a").save(ref)
    data = review(video, folder, [ref])
    assert data["frames"] == 12 and data["reference_count"] == 1
    assert json.loads((folder / "review.json").read_text())["samples"][0]["frame"] == 6
    with Image.open(folder / "review.jpg") as sheet:
        assert sheet.size == (992, 312)
