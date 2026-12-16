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
        production_class="approved", reviewed_checksum="example", production_note="Synthetic fixture",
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
        {"prompt": "A photorealistic car drives along the road in daylight."},
        {"prompt": "A realistic car drives along the road in daylight."},
        {"prompt": "A car drives along the road in daylight.", "quality": "production"},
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


def test_legacy_duplicate_updates_evidence_only(tmp_path, monkeypatch):
    from io import BytesIO

    from engine.assets import library

    monkeypatch.setattr(library, "LIB", tmp_path)
    model = tmp_path / "legacy.obj"
    model.write_bytes(b"v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    asset = Asset(
        id="legacy", name="Existing", category="model", location=model.name,
        source="Owner", license="Original", checksum=library.sha(model), approved=True,
    )
    library.save(asset)
    calls = []

    def measure(path, thumbnail, axis):
        calls.append(path)
        return {"uv_status": "missing", "geometry_issues": ["bare mesh"]}

    monkeypatch.setattr(library, "inspect_model", measure)
    for _ in range(2):
        result = library.ingest(BytesIO(model.read_bytes()), "copy.obj", "Other", "New", [])
        assert result.id == "legacy" and result.license == "Original"
        assert result.uv_status == "missing" and not result.approved
    assert calls == [model]
    assert len(list(library.records())) == 1


def test_studio_product_requires_review_at_final_framing(tmp_path, monkeypatch):
    from engine.assets import library
    from engine.core.models import Environment, Film, Project, Scene

    monkeypatch.setattr(library, "LIB", tmp_path)
    # Metadata and checksum fixture for compilation only. Never render this file.
    file = tmp_path / "fixture.glb"
    file.write_bytes(b"fixture")
    model = Asset(
        id="fixture", name="Fixture", category="model", location=file.name,
        source="Owner", license="Original", checksum=library.sha(file), approved=True,
        production_class="approved", reviewed_checksum=library.sha(file), production_note="Synthetic fixture",
        quality="hero", dimensions=[3, 1, 1], normalized_dimensions=[3, 1, 1],
        attribution="Owner", redistribution="restricted", commercial_use="allowed",
        materials=["paint"], material_quality="mapped", uv_status="valid",
        texture_sizes={"paint": (2048, 2048)}, polygons=1000,
    )
    library.save(model)
    scene = Scene(
        title="Review", template="model", asset_id=model.id, cinematic=True,
        environment=Environment(preset="studio"), film=Film(rig="product"),
        camera=Camera(position=(0, -8, 1), focal_length_mm=36),
    )
    project = Project(
        name="Product", scenes=[scene],
        settings=Settings.preset("1080p", fidelity="photorealistic", lod="full"),
    )
    compile_plan(Render(project=project))
    project.scenes[0].camera.end_position = (0, -3, 1)
    with pytest.raises(ValueError, match="closeup"):
        compile_plan(Render(project=project))
