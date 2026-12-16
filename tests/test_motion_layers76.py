"""Non-rendering contract, planning, cache and rights tests for layered motion."""

import json

import pytest

from engine.assets import library
from engine.assets.catalogue import catalogue
from engine.core.models import (
    Asset,
    MotionLayer,
    MotionOptions,
    Object,
    Project,
    Render,
    Scene,
    Settings,
)
from engine.renderer import frames
from engine.renderer.stage.motion_layers import schedule
from engine.scene_compiler.plan import compile_plan


def test_window_rounding_and_collisions():
    assert "layers" not in MotionOptions().model_dump()
    with pytest.raises(ValueError):
        MotionLayer(clip_id="gesture", body="upper", at=0.1, duration=0.1, fade=0.2)
    with pytest.raises(ValueError):
        MotionOptions(layers=[{"clip_id": "jump", "at": 1}] * 9)
    cue = {"at": 0.5, "fade": 0.2, "clip_id": "second"}
    upper = {
        "at": 0.1,
        "body": "upper",
        "duration": 0.5,
        "fade": 0.1,
        "clip_id": "pose",
    }
    base, second, mask = schedule([upper, cue], 24, 24)
    assert (base.first, base.last) == (0, 17)
    assert (second.index, second.first, second.last, second.fade) == (1, 12, 23, 5)
    assert (mask.index, mask.first, mask.last, mask.upper) == (0, 2, 14, True)
    with pytest.raises(ValueError, match="crossfades"):
        schedule([cue, dict(cue, at=0.55)], 24, 24)
    with pytest.raises(ValueError, match="upper-body"):
        schedule([upper, dict(upper, at=0.25)], 24, 24)
    with pytest.raises(ValueError, match="inside"):
        schedule([dict(cue, at=0.91)], 24, 24)


def test_layer_assets_preflight_and_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "LIB", tmp_path)
    hierarchy = {"Pelvis": "", "Spine": "Pelvis", "Head": "Spine"}
    for side in (".L", ".R"):
        for parent, stems in (
            ("Pelvis", ("Thigh", "Shin", "Foot")),
            ("Spine", ("Arm", "Forearm", "Hand")),
        ):
            for stem in stems:
                hierarchy[stem + side] = parent
                parent = stem + side
    for key in ("performer", "walk", "turn", "wave"):
        target = key == "performer"
        path = tmp_path / (key + (".blend" if target else ".bvh"))
        path.write_bytes(key.encode())
        asset = Asset(
            id=key,
            name=key,
            source="Testing",
            license="Own",
            commercial_use="allowed",
            location=path.name,
            checksum=library.sha(path),
            category="model" if target else "animation",
            polygons=1000 if target else 0,
            skeleton="humanoid",
            hierarchy=hierarchy,
            bones=sorted(hierarchy),
            skin_audit={"status": "pass", "skinned_meshes": 1}
            if target
            else {"status": "clip"},
            clip_seconds={} if target else {key: 1.1},
            animations=[] if target else [key],
        )
        library.save(asset)
    motion = MotionOptions(
        action="walk",
        layers=[
            MotionLayer(clip_id="turn", at=0.75, fade=0.2),
            MotionLayer(clip_id="wave", body="upper", at=0.5, duration=0.8, fade=0.15),
        ],
    )
    obj = Object(id="operator", asset_id="performer", clip_id="walk", motion=motion)
    scene = Scene(
        title="Transfer",
        cinematic=True,
        template="model",
        asset_id="performer",
        duration_seconds=1.5,
        objects=[obj],
    )
    project = Project(
        name="Sequence", scenes=[scene], settings=Settings.preset("Preview")
    )
    request = Render(project=project)
    assert set(library.dependencies(project)) == {"performer", "walk", "wave", "turn"}
    revision = {"id": "project", "body": project.model_dump_json()}
    rows = catalogue([revision])["assets"]
    assert len(rows) == 4 and all(row["projects"] == ["project"] for row in rows)
    segment = compile_plan(request)[0][0]
    first = segment.key
    output = tmp_path / "job"
    output.mkdir()

    def capture(*args, **kwargs):
        raise InterruptedError("Inspect job before rendering")

    with monkeypatch.context() as patched:
        patched.setattr(frames, "BLENDER", "fixture")
        patched.setattr(frames.subprocess, "Popen", capture)
        with pytest.raises(InterruptedError, match="Inspect job"):
            list(
                frames.blender_frames(
                    segment, project, library.dependencies(project), [0], output, None
                )
            )
    job = json.loads((output / "job.json").read_text())
    assert set(job["clips"]) == {"walk", "wave", "turn"}
    assert set(job["models"]) == {"performer"}
    wave, source = library.fetch("wave")
    source.write_bytes(b"new wave")
    with pytest.raises(ValueError, match="changed asset"):
        compile_plan(request)
    wave.checksum = library.sha(source)
    library.save(wave)
    assert first != compile_plan(request)[0][0].key
    wave.commercial_use = "unknown"
    library.save(wave)
    with pytest.raises(ValueError, match="motion rights"):
        library.dependencies(project)
    wave.commercial_use = "allowed"
    wave.clip_seconds = {"wave": 0.2}
    library.save(wave)
    with pytest.raises(ValueError, match="Extend or loop"):
        library.dependencies(project)
    motion.layers[1].loop = True
    library.dependencies(project)
    obj.asset_id = "character"
    with pytest.raises(ValueError, match="imported"):
        library.dependencies(project)
