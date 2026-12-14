"""End-to-end planning, motion and interrupted frame recovery."""

import json

import pytest
from pydantic import ValidationError

from engine.core import config
from engine.core.models import Render, Scene
from engine.director import budget
from engine.director.universal import Brief, propose
from engine.renderer.frames import frames
from engine.renderer.stage.sea import attitude, spectrum
from engine.scene_compiler.plan import compile_plan


@pytest.fixture
def director(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "discovery-only")
    return lambda prompt: propose(Brief(prompt=prompt))


def test_tide_continuity_and_classification(director):
    result = director((config.ROOT / "templates/phase6/tide.txt").read_text())
    assert result.project, result.checks
    assert [s["start"] for s in result.simulations] == [0, 4, 8, 12, 16]
    a, b, c, d, _ = result.project.scenes
    assert a.simulation.ocean == b.simulation.ocean
    assert a.simulation.ocean.wind == 15
    assert c.simulation.modules == ["path", "submerged"]
    assert d.simulation.modules == ["mechanical"]
    assert all(s["modules"] == list(s["requirements"]) for s in result.simulations)
    assert a.objects[0].id == b.objects[0].id
    assert a.tracks[0].keys[-1].value == b.tracks[0].keys[0].value
    data = a.model_dump(mode="json")
    for grade in ("B", "C", "D"):
        data["simulation"]["accuracy"] = grade
        with pytest.raises(ValidationError):
            Scene.model_validate(data)


def test_road_rain_and_preflight(director, monkeypatch):
    prompt = "A car drives along the road in the rain."
    result = director(prompt)
    assert result.project, result.checks
    assert result.simulations[0]["modules"] == ["path", "weather"]
    monkeypatch.setattr(budget, "available_memory", lambda: 1)
    blocked = director(prompt)
    assert not blocked.project
    assert any("available RAM" in c.detail for c in blocked.checks)


@pytest.mark.parametrize(
    "property,value,message",
    [
        ("dimensions", [1, 2, 3], "diameter"),
        ("density", 200, "Density"),
        ("acceleration", [0, 1, 0], "solver"),
        ("angular_velocity", [1, 0, 0], "solver"),
    ],
)
def test_rigid_preflight(director, property, value, message):
    result = director("A steel bearing drops for 2 seconds")
    assert result.project.scenes[0].simulation.accuracy == "B"
    board = result.board.model_dump(mode="json")
    board["entities"][0]["physics"][property] = value
    blocked = propose(Brief(mode="structured", prompt=json.dumps(board)))
    assert not blocked.project
    assert any(message in check.detail for check in blocked.checks)


requires_viewport = pytest.mark.skipif(
    not config.BLENDER
    or not (config.ROOT / "engine/renderer/stage/raster.bin").exists(),
    reason="requires headless Blender and built CPU viewport",
)


@requires_viewport
def test_contact_bake_has_rebound_after_deck_contact():
    result = propose(
        Brief(prompt="A steel bearing drops for 2 seconds", quality="native")
    )
    project = result.project
    segments, files = compile_plan(Render(project=project, first=11, last=11))
    seg = segments[0]
    frames(seg, project, files, lambda *_: None, lambda: None)
    path = config.DATA / "render_cache" / seg.plate / "motion.jsonl"
    samples = [
        json.loads(line)["entities"]["bearing"]
        for line in path.read_text().splitlines()[1:]
    ]
    gaps = [s["deck_clearance"] for s in samples]
    assert len(gaps) == 24 and min(gaps) > -0.005
    assert gaps[7] < 0.01 and gaps[11] > 0.3
    assert samples[6]["velocity"][2] < 0 < samples[8]["velocity"][2]


@requires_viewport
def test_wave_clock_matches_evaluated_blender_and_recovers():
    result = propose(
        Brief(
            prompt="0-1s A ship sails in rough ocean conditions.\n1-2s A ship sails across the ocean."
        )
    )
    p = result.project
    assert p, result.checks
    p.settings.viewport = True
    segments, files = compile_plan(Render(project=p, first=11, last=13))
    first, second = segments
    assert first.stop == first.length == 12

    def render(seg):
        hits = []
        frames(seg, p, files, lambda hit, path: hits.append(hit), lambda: None)
        return sorted(hits)

    def cache(seg):
        return config.DATA / "render_cache" / seg.plate

    def rows(seg):
        return [
            json.loads(line)
            for line in (cache(seg) / "motion.jsonl").read_text().splitlines()
        ][1:]

    assert render(first) == [False]
    assert render(second) == [False, False]
    assert rows(first)[-1]["time"] == pytest.approx(11 / 12)
    actor = second.scene.objects[0]
    water = second.scene.simulation.ocean.model_dump()
    bands = list(spectrum(water, second.scene.seed))
    samples = rows(second)
    assert len(samples) == 12
    for i, frame in enumerate(samples):
        x, y, z = frame["entities"][actor.id]["position"]
        assert frame["time"] == 1 + i / 12
        assert z == pytest.approx(
            attitude(bands, x, y, 0, actor.scale, frame["time"], actor.wave_response)[
                0
            ],
            abs=1e-5,
        )
    assert samples[0]["entities"][actor.id]["position"][0] - rows(first)[-1][
        "entities"
    ][actor.id]["position"][0] == pytest.approx(2.2 / 12, abs=1e-5)
    selected = compile_plan(
        Render(project=p, scene_id=second.scene.scene_id, first=0, last=1)
    )[0][0]
    assert selected.plate == second.plate
    assert render(selected) == [True, True]
    image = cache(selected) / "0000000.jpg"
    old = image.read_bytes()
    image.write_bytes(b"interrupted")
    assert render(selected) == [False, True]
    assert image.read_bytes() == old
    (cache(selected) / "motion.jsonl").write_text("{}")
    assert render(selected) == [False, False]
    assert rows(selected) == samples
