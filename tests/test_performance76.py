"""Public planning, cache and safety checks. No publication approval in fixtures."""

import json
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from engine.assets import library
from engine.core import config
from engine.core.models import Asset, Project, Scene, Surface
from engine.director import universal
from engine.renderer.stage.biome import entrance_grade
from engine.scene_compiler.plan import renderer_revision
from scripts.study_cave import route
from scripts.study_performance import exercise


@pytest.fixture
def performer(monkeypatch):
    if not config.BLENDER:
        monkeypatch.setattr(config, "BLENDER", "planning only")
    monkeypatch.setattr(universal, "records", list)
    return SimpleNamespace(
        id="test_actor",
        checksum="d" * 64,
        dimensions=[1.19, 0.62, 1.82],
        polygons=107024,
    )


def test_sequence_continuity(performer, monkeypatch, tmp_path):
    monkeypatch.setattr("scripts.study_cave.maps", lambda *_: {})
    project = route(tmp_path, performer, "sequence")
    assert Project.model_validate_json(project.model_dump_json()) == project
    assert sum(s.duration_seconds for s in project.scenes) == 30
    wide, walk, lift, portal, dive = project.scenes
    assert wide.world.vista
    assert portal.objects[0].asset_id == "cf_survey"
    assert {s.world.seed for s in project.scenes} == {37}
    assert {s.world.water_level for s in project.scenes} == {1.35}
    for s in (walk, lift, dive):
        assert s.objects[0].asset_id == performer.id
        assert s.world.objects[0].checksum == performer.checksum
        assert not s.tracks
    assert lift.objects[0].position[0] - walk.objects[0].position[0] == pytest.approx(
        2.43
    )
    for s in walk, lift:
        x, y, z = s.objects[0].position
        assert z == entrance_grade(x, y, s.world.seed)
    assert walk.objects[0].staged_case == pytest.approx((0, -2.849, 0.35))
    assert lift.objects[0].staged_case is None
    standalone = route(tmp_path, performer, "swim").scenes[0]
    assert standalone == dive
    assert dive.duration_seconds == 10 and len(dive.shots) == 4
    assert all(shot.camera.follow for shot in dive.shots)
    assert dive.objects[0].performance == "swim"
    dive.objects[0].position = (5, 0, 0)
    with pytest.raises(ValidationError, match="Fitted performance"):
        Scene.model_validate_json(dive.model_dump_json())


@pytest.mark.parametrize(
    "field,value",
    [("clip_id", "walk"), ("scale", 2), ("animation", "walk"), ("performance", "swim")],
)
def test_fitted_motion_cannot_double_transform(performer, field, value):
    s = exercise(performer, "stride").scenes[0]
    assert s.duration_seconds == 10
    assert len(s.shots) == 1 and not s.camera.follow and s.camera.end_position is None
    assert s == Scene.model_validate_json(s.model_dump_json())
    assert renderer_revision(s) != renderer_revision(
        exercise(performer, "lift").scenes[0]
    )
    setattr(s.objects[0], field, value)
    with pytest.raises(ValidationError):
        Scene.model_validate_json(s.model_dump_json())


def test_cave_maps_reject_ignored_parameters(performer, monkeypatch, tmp_path):
    monkeypatch.setattr("scripts.study_cave.maps", lambda *_: {})
    s = route(tmp_path, performer, "swim").scenes[0]
    s.film.surfaces = {"rock": Surface(maps={"height": "test"})}
    assert s == Scene.model_validate_json(s.model_dump_json())
    for surface in (Surface(maps={"normal": "wrong"}), Surface(coat=0.9)):
        s.film.surfaces["rock"] = surface
        with pytest.raises(ValidationError, match="Cave rock"):
            Scene.model_validate_json(s.model_dump_json())


def test_approved_suit_or_explicit_compatible_asset_required(
    performer, monkeypatch, tmp_path
):
    # Planner fixture only. Integrity and hierarchy checks run at submission.
    source = tmp_path / "fixture.blend"
    source.write_bytes(b"metadata test")
    hierarchy = json.loads((config.ROOT / "assets/phase76-operator.json").read_text())[
        "hierarchy"
    ]
    a = Asset(
        id=performer.id,
        name="Diver",
        location=source.name,
        category="model",
        source="Local",
        license="Original",
        commercial_use="allowed",
        checksum=library.sha(source),
        tags=["field-suit", "diver"],
        dimensions=performer.dimensions,
        skeleton="humanoid",
        bones=list(hierarchy),
        hierarchy=hierarchy,
        skin_audit={"status": "pass", "skinned_meshes": 1},
        quality="midground",
        polygons=performer.polygons,
        approved=True,
    )
    monkeypatch.setattr(universal, "records", lambda: [a])
    monkeypatch.setattr(library, "fetch", lambda _: (a, source))

    def plan(model):
        return universal.propose(
            universal.Brief(
                prompt="A diver swims through a flooded limestone cave",
                duration=10,
                world={"edits": {"diver": {"asset_id": model}}},
                quality="cycles",
            )
        )

    for key in (performer.id, None):
        result = plan(key)
        assert result.project, result.checks
        s = result.project.scenes[0]
        assert s.objects[0].performance == "swim"
        assert not s.tracks and s.world.objects[0].checksum == a.checksum
    assert plan("other").project is None
    a.skin_audit["status"] = "failed"
    assert plan(a.id).project is None
    a.skin_audit["status"] = "pass"
    source.write_bytes(b"changed")
    assert plan(a.id).project is None


def test_terrain_footprint_slope_rotation_and_unsupported_steps():
    from math import pi

    from engine.renderer.stage.support import contact

    flat = contact(lambda x, y: 0, 0, 0, 0)
    assert flat.z == 0 and flat.normal == (0, 0, 1)
    for angle in (0, 0.73, pi, -pi / 2):
        sample = contact(lambda x, y: 0.1 * x - 0.13 * y + 0.09, 1, 1, angle)
        assert sample.z > 0.06 and sample.unevenness < 1e-10
        assert sample.normal[0] / sample.normal[2] == pytest.approx(-0.1)
        assert sample.normal[1] / sample.normal[2] == pytest.approx(0.13)
    with pytest.raises(ValueError, match="Missing ground"):
        contact(lambda x, y: None if x < 0 else 0.1, 0, 0, 0)
    with pytest.raises(ValueError, match="Slope"):
        contact(lambda x, y: y, 0, 0, 0)
    with pytest.raises(ValueError, match="step"):
        contact(lambda x, y: 0.04 if y < -0.2 and x > 0 else 0, 0, 0, 0)
