"""Metadata fixtures only. These are gate tests, never benchmark imagery."""

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from engine.assets import library
from engine.assets.intelligence import classification, requirement
from engine.assets.resolver import resolve
from engine.core.models import (
    Asset,
    Camera,
    Environment,
    Film,
    MotionOptions,
    Project,
    Render,
    Scene,
    Settings,
)
from engine.director.universal import Brief, propose, registry
from engine.scene_compiler.plan import compile_plan


@pytest.fixture
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "LIB", tmp_path)
    file = tmp_path / "source.glb"
    file.write_bytes(b"compile only")
    asset = Asset(
        id="fixture",
        name="Fixture",
        category="model",
        location=file.name,
        source="Local",
        license="Original",
        commercial_use="allowed",
        checksum=library.sha(file),
        approved=True,
        quality="hero",
        dimensions=[3, 1, 1],
        normalized_dimensions=[3, 1, 1],
        polygons=1000,
        materials=["paint"],
        material_quality="mapped",
        uv_status="valid",
        texture_sizes={"paint": (2048, 2048)},
        attribution="Local",
        redistribution="restricted",
    )
    library.save(asset)
    scene = Scene(
        title="Fixture",
        template="model",
        asset_id=asset.id,
        cinematic=True,
        environment=Environment(preset="studio"),
        film=Film(rig="product"),
        camera=Camera(position=(0, -8, 1), focal_length_mm=36),
    )
    project = Project(
        name="Technical gate",
        scenes=[scene],
        settings=Settings.preset("1080p", delivery="production", lod="full"),
    )
    return asset, project


def test_explicit_confirmation_bound_to_file_and_shot(studio):
    asset, p = studio
    assert p.settings.fidelity == "photorealistic"
    assert (
        Settings(delivery="preview", fidelity="photorealistic").delivery == "production"
    )
    client = TestClient(app)
    check = lambda: client.post(
        "/api/production-check", json={"project": p.model_dump(mode="json")}
    ).json()
    assert not check()["technical_eligibility"]
    with pytest.raises(ValueError, match="preview asset"):
        compile_plan(Render(project=p))
    payload = {
        "quality": "hero",
        "material_quality": "mapped",
        "rig_quality": "unrated",
        "approved": True,
        "production_class": "approved",
    }
    url = f"/api/assets/{asset.id}/quality"
    assert client.put(url, json=payload).status_code == 422
    payload.update(
        production_note="Test fixture confirmation", inspected_checksum="wrong"
    )
    assert client.put(url, json=payload).status_code == 422
    payload["inspected_checksum"] = asset.checksum
    response = client.put(url, json=payload)
    assert response.status_code == 200, response.text
    assert response.json()["reviewed_checksum"] == asset.checksum
    report = check()
    assert report["technical_eligibility"] and report["visual_approval"] == "pending"
    assert report["shots"][0]["production_class"] == "approved"
    compile_plan(Render(project=p))
    p.scenes[0].camera.end_position = (0, -3, 1)
    assert not check()["technical_eligibility"]
    p.scenes[0].camera.end_position = None
    (library.LIB / asset.location).write_bytes(b"changed")
    assert not check()["technical_eligibility"]
    assert client.put(url, json=payload).status_code == 422


def test_legacy_preview_and_rejected_assets(studio):
    a, p = studio
    a.polygons = 10
    library.save(a)
    assert classification(a) == "placeholder"
    p.settings = Settings.preset("Preview")
    compile_plan(Render(project=p))
    p.settings = Settings.preset("720p", delivery="preview")
    compile_plan(Render(project=p))
    p.settings.delivery = "study"
    with pytest.raises(ValueError, match="placeholder"):
        compile_plan(Render(project=p))
    p.settings.delivery = "preview"
    a.production_class = "rejected"
    library.save(a)
    with pytest.raises(ValueError, match="rejected"):
        compile_plan(Render(project=p))


def test_source_priority_explicit_choice_and_rights(studio):
    a, _ = studio
    plan = propose(Brief(prompt="A research vessel sails on the ocean"))
    e = plan.board.entities[0]
    a.name = "Research vessel"
    a.production_class = "approved"
    a.reviewed_checksum = a.checksum
    a.production_note = "Fixture only"
    library.save(a)
    scan = a.model_copy(update={"id": "scan", "origin": "scan"})
    licensed = a.model_copy(update={"id": "licensed", "origin": "licensed"})
    library.save(scan)
    library.save(licensed)

    def choose():
        return resolve(
            e,
            registry.providers["maritime"],
            {"sail"},
            [scan, licensed, a],
            {scan.id},
            requirement(plan.board, e),
        )[0]

    assert choose() == a.id
    e.geometry = scan.id
    assert choose() == scan.id
    e.geometry = None
    a.commercial_use = "restricted"
    library.save(a)
    assert classification(a) == "candidate"
    assert choose() == licensed.id
    licensed.production_class = "rejected"
    library.save(licensed)
    assert choose() == scan.id


def test_motion_requires_valid_target_and_compatible_source(studio):
    from engine.assets.matching import FIELD_JOINTS

    actor, p = studio
    p.settings = Settings(delivery="preview", profile="Preview")
    obj = p.scenes[0].objects[0]
    obj.performance = "inspect"
    with pytest.raises(ValueError, match="humanoid"):
        library.dependencies(p)
    actor.skeleton = "humanoid"
    actor.bones = ["root", "wrist.L", "lowerleg02.R", "upperarm01.L"] + [
        f"joint{i}" for i in range(159)
    ]
    actor.skin_audit = {"status": "review", "skinned_meshes": 1}
    library.save(actor)
    with pytest.raises(ValueError, match="field-suit"):
        library.dependencies(p)
    actor.tags = ["field-suit"]
    library.save(actor)
    with pytest.raises(ValueError, match="field-suit"):
        library.dependencies(p)
    # A tag, four bone names and the expected count cannot prove a working rig.
    names = sorted(FIELD_JOINTS)
    actor.bones = names + [f"joint{i}" for i in range(163 - len(names))]
    actor.hierarchy = dict.fromkeys(actor.bones, "root")
    actor.hierarchy["root"] = ""
    actor.hierarchy["head"] = "spine05"
    for side in (".L", ".R"):
        actor.hierarchy["upperarm01" + side] = "spine05"
        actor.hierarchy["lowerarm01" + side] = "upperarm01" + side
        actor.hierarchy["wrist" + side] = "lowerarm01" + side
        actor.hierarchy["lowerleg01" + side] = "upperleg01" + side
        actor.hierarchy["foot" + side] = "lowerleg01" + side
    library.save(actor)
    library.dependencies(p)
    obj.performance = None
    obj.motion = MotionOptions(category="locomotion")
    obj.clip_id = "take"
    clip = actor.model_copy(
        update={
            "id": "take",
            "category": "animation",
            "polygons": 0,
            "animations": ["walk"],
            "clip_seconds": {"walk": 2},
            "skeleton": "bird",
        }
    )
    library.save(clip)
    with pytest.raises(ValueError, match="skeletal motion"):
        library.dependencies(p)
    clip.skeleton = "humanoid"
    library.save(clip)
    library.dependencies(p)
    p.settings.delivery = "study"
    with pytest.raises(ValueError, match="last frame"):
        library.dependencies(p)
    obj.motion.loop = True
    library.dependencies(p)
    obj.motion.loop = False
    p.settings.delivery = "preview"
    obj.motion.stop = 2.5
    with pytest.raises(ValueError, match="Trim"):
        library.dependencies(p)
    obj.motion.stop = None
    clip.hierarchy["wrist.R"] = "lowerarm01.L"
    library.save(clip)
    with pytest.raises(ValueError, match="parent chain"):
        library.dependencies(p)
    clip.hierarchy["wrist.R"] = "lowerarm01.R"
    library.save(clip)
    obj.motion.mapping = {"head": "wrist.R"}
    with pytest.raises(ValueError, match="Ambiguous"):
        library.dependencies(p)
    obj.motion.mapping = {}
    clip.source = "unknown"
    library.save(clip)
    with pytest.raises(ValueError, match="motion rights"):
        library.dependencies(p)
    clip.source = actor.source
    library.save(clip)
    actor.skin_audit = {}
    library.save(actor)
    with pytest.raises(ValueError, match="humanoid"):
        library.dependencies(p)
    actor.skin_audit = {"status": "failed"}
    library.save(actor)
    with pytest.raises(ValueError, match="failed deformation"):
        library.dependencies(p)
    obj.asset_id = "cube"
    p.scenes[0].asset_id = None
    with pytest.raises(ValueError, match="humanoid"):
        library.dependencies(p)


@pytest.mark.parametrize(
    "channel", ["animations", "animated_keys", "native_actions", "control_constraints"]
)
def test_unassigned_native_motion_cannot_bypass_production(studio, channel):
    actor, p = studio
    actor.production_class = "approved"
    actor.reviewed_checksum = actor.checksum
    actor.production_note = "Synthetic fixture"
    if channel == "animations":
        actor.animations = ["Internal action"]
    else:
        actor.skin_audit = {channel: 1}
    library.save(actor)
    with pytest.raises(ValueError, match="embedded animation"):
        compile_plan(Render(project=p))
