import json

import pytest

from apps.api.main import review, study
from engine.compositor.movie import render
from engine.core import config
from engine.core.models import CutDecision, Project, Render
from engine.director.cuts import manifest
from engine.director.interpret import Brief
from engine.director.universal import propose
from engine.scene_compiler.plan import compile_plan
from scripts.handoff import markers, package


@pytest.fixture
def p(monkeypatch):
    # Only Blender discovery. No render is needed to inspect these plans.
    monkeypatch.setattr(config, "BLENDER", "available")
    return study("departure")


def test_sequence(p):
    plan = manifest(p)
    assert list(plan) == [f"part{i:03}" for i in range(1, 7)]
    assert [row[2] for row in markers(p, plan)] == [0, 120, 240, 360, 504, 624]
    assert sum(row[3] for row in markers(p, plan)) == 720
    assert plan["part002"]["warnings"] == []
    assert (
        plan["part001"]["exit"]["liner"]["location"]
        == plan["part002"]["entry"]["liner"]["location"]
    )
    assert len(plan["part005"]["warnings"]) == 4
    assert all(s.cinematic for s in p.scenes)
    assert p.settings.fps == 12 and not p.settings.viewport
    assert [o.asset_id for o in p.scenes[3].objects] == [
        o.asset_id for o in p.scenes[4].objects[:4]
    ]
    assert p.scenes[3].objects[0].interaction == "roller"
    assert p.scenes[2].objects[0].interaction == "guide"
    assert p.scenes[4].objects[0].interaction == "seated"
    assert p.scenes[-1].labels == ["London", "Rome"]


def test_continuity(p):
    scene = p.scenes[1]
    scene.tracks[0].keys[0].value = (50, 0, 0)
    scene.objects[1].color = "#020202"
    scene.simulation.start += 1
    warnings = " ".join(manifest(p)[scene.scene_id]["warnings"])
    assert all(item in warnings for item in ("location", "color", "clock"))


def test_cut_receipts_and_selective_regeneration(p):
    scene = p.scenes[0]
    scene.shots.append(scene.shots[0].model_copy(update={"id": "insert", "start": 4}))
    a, b = review(p)[:2]
    cut = a["cuts"][1]
    assert [cut["first"], cut["stop"]] == [48, 120]
    scene.decisions[cut["id"]] = CutDecision(status="Approved", digest=cut["digest"])
    assert review(p)[0]["cuts"][1]["status"] == "Approved"
    seg = compile_plan(
        Render(
            project=p,
            scene_id=scene.scene_id,
            first=cut["first"],
            last=cut["stop"] - 1,
            refresh=True,
        )
    )[0][0]
    assert (seg.start, seg.stop, seg.refresh) == (48, 120, True)
    scene.shots[1].camera = scene.camera.model_copy(update={"focal_length_mm": 52})
    rows = review(p)
    assert rows[0]["cuts"][1]["status"] == "Draft"
    assert rows[1]["cuts"] == b["cuts"]


def test_invalid_interactions(p):
    p.scenes[3].environment.preset = "airport"
    with pytest.raises(ValueError):
        Project.model_validate_json(p.model_dump_json())


@pytest.mark.parametrize(
    "prompt",
    [
        "A route map from Rome to Atlantis.",
        "9 passengers walk through boarding.",
        "A baggage handling conveyor in rain.",
    ],
)
def test_unsupported_travel(prompt):
    assert propose(Brief(prompt=prompt, duration=8)).project is None


def test_boarding_variants(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "available")
    plan = propose(
        Brief(
            prompt="3 passengers walk through boarding with luggage, 41 mm.", duration=7
        )
    )
    s = plan.project.scenes[0]
    assert len(s.objects) == 3 and s.shots[0].camera.focal_length_mm == 41
    assert len({a.start for a in s.actions if a.kind == "walk"}) == 3
    assert not plan.project.settings.viewport


@pytest.mark.skipif(not config.BLENDER, reason="Genuine Blender integration")
def test_baked_route_and_recovery(tmp_path):
    result = propose(
        Brief(
            prompt="Route map London to Paris.",
            duration=0.5,
            quality="cycles",
            preview_denoise=False,
        )
    )
    p = result.project
    p.settings.samples = 1
    r = Render(project=p)
    assert render(r, tmp_path / "first.mp4") == 0
    assert render(r, tmp_path / "again.mp4") == 6
    path = tmp_path / "edit"
    package(p, path, ["png", "exr"], True)
    assert len(list(path.glob("*/*.png"))) == 6
    assert len(list(path.glob("*/linear/*.exr"))) == 6
    take = json.loads((path / "sequence.json").read_bytes())["scenes"][
        p.scenes[0].scene_id
    ]
    assert take["evaluated"]["camera_step_m"]["max"] > 0
    line = take["evaluated"]["component_tracks"]["Journey"]["bevel_factor_end[0]"]
    assert line["first"] == 0 and line["last"] == 1
    assert line["moving_steps"] > 1


@pytest.mark.skipif(not config.BLENDER, reason="Genuine Blender integration")
def test_roller_elbow_and_grip(tmp_path):
    """Evaluate all baked poses even though we only render the first frame."""
    import subprocess

    plan = propose(
        Brief(
            prompt="2 passengers walk through boarding with luggage.",
            duration=4,
            quality="cycles",
            preview_denoise=False,
        )
    )
    p = plan.project
    assert p is not None
    p.settings.samples = 1
    request = Render(project=p, first=0, last=0)
    render(request, tmp_path / "probe.mp4")
    segment = compile_plan(request)[0][0]
    readback = tmp_path / "rig.json"
    subprocess.run(
        [
            config.BLENDER,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            str(config.DATA / "render_cache" / segment.plate / "scene.blend"),
            "--python-exit-code",
            "1",
            "--python",
            str(config.ROOT / "engine/renderer/stage/inspect_take.py"),
            "--",
            str(readback),
        ],
        check=True,
    )
    result = json.loads(readback.read_bytes())
    assert result["rigs"] == 2
    wheels = [
        data["rotation_euler[1]"]
        for name, data in result["component_tracks"].items()
        if name.startswith("Caster")
    ]
    assert len(wheels) == 8
    assert all(w["moving_steps"] > 30 for w in wheels)
    assert result["hand_to_grip_m"]["samples"] == 96
    assert result["hand_to_grip_m"]["max"] < 0.01
    assert result["minimum_spacing_m"] > 1.6
    assert result["joint_peaks"]["Forearm.R"]["degrees"] < 35
