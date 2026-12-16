"""Phase 7.5 uses the public director and scene compiler, without network access."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from engine.core import config
from engine.core.modelling import WorldPlan
from engine.core.models import Project, Render
from engine.director.interpret import Brief
from engine.director.universal import propose
from engine.scene_compiler.plan import compile_plan
from scripts.benchmark_phase75 import STUDIES, check


@pytest.fixture(autouse=True)
def dependencies(monkeypatch):
    if not config.BLENDER:
        monkeypatch.setattr(config, "BLENDER", "planning only")


def generate(text="A stone arcade with a timber bench beside it", **world):
    return propose(Brief(prompt=text, quality="cycles", world=world))


def plate(project, **subset):
    return compile_plan(Render(project=project, **subset))[0][0].plate


@pytest.mark.parametrize("key", STUDIES)
def test_shared_compiler_and_persistence(key):
    brief = Brief.model_validate_json(
        (Path("templates/phase75") / (key + ".json")).read_bytes()
    )
    p = propose(brief)
    assert p.project, p.checks
    assert p.world and p.world == p.project.scenes[0].world
    restored = Project.model_validate_json(p.project.model_dump_json())
    assert plate(restored) == plate(p.project, first=2, last=3)
    assert p.world == propose(brief).world
    assert all(
        o.method != "manual review" and o.triangles_estimate > 0
        for o in p.world.objects
    )
    assert restored.scenes[0].classification == "Illustrative"
    if key == "thailand":
        assert not p.native and len(restored.scenes[0].shots) == 3
        assert len(restored.sources) == 2 and not any(
            s.verified for s in restored.sources
        )
        assert restored.scenes[0].tracks[0].keys[-1].value[0] == pytest.approx(15.5)
        assert len(p.world.regions) == 5
    replay = propose(
        Brief(
            mode="structured",
            quality="cycles",
            prompt=p.board.model_dump_json(),
            settings=brief.settings,
        )
    )
    assert replay.project, replay.checks
    assert replay.project.scenes == restored.scenes


def test_metric_language_and_edit():
    original = generate(
        "A 12 x 5 x 6 m historical stone arcade with a bench in front of it"
    )
    assert original.project
    a = original.world.objects[0]
    assert (
        a.dimensions == (12, 5, 6)
        and a.material == "stone"
        and a.generator_version == 2
    )
    p = generate(
        edits={
            "bench2": {
                "position": [0, -5, 0],
                "dimensions": [2, 0.5, 0.75],
                "yaw": 90,
                "material": "metal",
                "color": "#315bd1",
            }
        }
    )
    assert p.project, p.checks
    bench = p.project.scenes[0].objects[1]
    assert bench.rotation[2] == pytest.approx(1.570796)
    assert bench.parameters["width_cm"] == 200
    assert bench.color == "#315bd1" and bench.parameters["finish"] == 3
    assert p.world.objects[1].position == (0, -5, 0)
    assert plate(generate().project) != plate(p.project)
    assert plate(generate(seed=12).project) != plate(generate(seed=13).project)


def test_semantic_dimensions_and_collisions():
    p = generate(
        "A 28 m tall tower beside a bridge",
        edits={"bridge2": {"position": [0, 0, 0], "yaw": 40}},
    )
    assert not p.project and p.world
    assert p.world.objects[0].dimensions[2] == 28
    assert any("collision" in row.detail for row in p.checks)
    assert generate(edits={"arcade1": {"dimensions": [1, 2, 3]}}).project is None
    assert generate(edits={"another": {}}).project is None
    missing = generate(edits={"arcade1": {"asset_id": "missing"}})
    assert not missing.project and missing.world.objects[0].method == "manual review"


def test_cave_graph_and_cache_invalidation():
    p = generate("A diver swims through a flooded cave.")
    q = generate("A diver swims through a flooded cave.", water_level=1.44)
    assert plate(p.project) != plate(q.project)
    assert p.project.scenes[0].tracks != q.project.scenes[0].tracks
    data = p.world.model_dump()
    data["regions"][0]["links"] = []
    with pytest.raises(ValidationError, match="reciprocal"):
        WorldPlan.model_validate(data)
    assert not propose(Brief(prompt="A flooded cave", quality="native")).project


@pytest.mark.parametrize(
    "values",
    [
        {"water_level": 3},
        {"seed": -1},
        {"references": ["../bad"]},
        {"edits": {"bench2": {"position": [float("nan"), 0, 0]}}},
        {"edits": {"bench2": {"color": "blue"}}},
        {"edits": {"bench2": {"dimensions": [0, 1, 1]}}},
        {"edits": {"bench2": {"material": "custom"}}},
        {"edits": {"bench2": {"script": "untrusted"}}},
        {"script": "network"},
        {"edits": {"bench2": {"asset_id": "../../escape"}}},
    ],
)
def test_untrusted_controls(values):
    with pytest.raises(ValidationError):
        Brief(prompt="A bench", world=values)


def test_factual_limits_and_missing_sources():
    for text in (
        "A verified cave reconstruction",
        "A photorealistic tower",
        "A cave with an elephant",
        "A bridge and a spaceship",
        "A cave with divers",
    ):
        assert not generate(text).project, text
    assert not generate(references=["f" * 64]).project
    assert not generate("A tower", edits={"tower1": {"asset_id": "external"}}).project


def test_saved_metric_snapshot_rejects_drift():
    data = json.loads(generate().project.model_dump_json())
    data["scenes"][0]["world"]["objects"][0]["generator_version"] = 25
    with pytest.raises(ValidationError, match="version changed"):
        Project.model_validate(data)


def test_visual_gate():
    frame = {"bright_fraction": 0.01, "dark_fraction": 0.03, "luma_spread": 0.6}
    report = {"longest_repeated_pairs": 0, "samples": [{"frame": 1, "render": frame}]}
    check(report)
    with pytest.raises(ValueError, match="Repeated"):
        check({**report, "longest_repeated_pairs": 3})
    frame["dark_fraction"] = 0.99
    with pytest.raises(ValueError, match="clipping"):
        check(report)


def test_rotated_room_route_and_snapshot_consistency():
    p = generate(
        "A camera through two connected rooms",
        edits={"suite1": {"yaw": 90, "position": [3, 4, 0]}},
    )
    assert p.project, p.checks
    assert [r.kind for r in p.world.regions] == [
        "entry approach",
        "front room",
        "corridor",
        "rear room",
    ]
    assert p.world.regions[-1].origin == pytest.approx((-0.6, 4, 0.12))
    assert p.project.scenes[0].camera.position[0] == pytest.approx(9)
    snapshot = p.project.model_dump()
    snapshot["scenes"][0]["objects"][0]["parameters"]["width_cm"] = 900
    with pytest.raises(ValidationError, match="envelope"):
        Project.model_validate(snapshot)


@pytest.mark.parametrize("kind", ["river", "lake", "coast"])
def test_water_boundaries(kind):
    from engine.renderer.stage.banks import banks

    p = generate(f"A tower by a {kind}")
    assert p.project and p.world.shore == kind
    vertices, faces = banks(kind, 0, 5, 41, True)
    assert (vertices, faces) == banks(kind, 0, 5, 41, True)
    for f in faces:
        (x, y, _), (u, v, _), (a, b, _) = [vertices[i] for i in f[:3]]
        assert (u - x) * (b - y) > (a - x) * (v - y)


def test_cave_vista_and_clearance_errors():
    assert generate("An aerial cave approach").world.vista
    assert not generate("A 10000000000000000000 m tall tower").project
    assert not generate("A bridge across a lake").project
    p = generate("A glass tower")
    p.board.beats[0].environment = "studio"
    p.board.world = None
    assert not propose(
        Brief(mode="structured", prompt=p.board.model_dump_json())
    ).project


@pytest.mark.skipif(not config.BLENDER, reason="Needs headless Blender with Cycles")
def test_rendered_world_recovery_and_visual_regression(tmp_path):
    from engine.compositor.movie import render
    from scripts.verify_phase7 import review

    p = generate("A timber bench by a lake")
    request = Render(project=p.project, first=10, last=11)
    path = tmp_path / "test.mp4"
    assert render(request, path) == 0
    report = review(path, tmp_path)
    assert report["frames"] == 2
    check(report)
    assert render(request, path) == 2
    assert review(path, tmp_path)["samples"] == report["samples"]
