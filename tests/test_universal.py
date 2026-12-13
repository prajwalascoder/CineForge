import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from engine.assets import library
from engine.assets.resolver import resolve
from engine.compositor.movie import render
from engine.core import config
from engine.core.models import Asset, Render
from engine.core.semantic import Entity
from engine.director.capabilities import registry
from engine.director.interpret import Brief, from_provider, interpret
from engine.director.universal import propose
from engine.scene_compiler.plan import compile_plan
from engine.scene_compiler.storyboard import compile_board


def demo(key):
    return Brief.model_validate_json(
        (config.ROOT / f"templates/universal/{key}.json").read_bytes()
    )


@pytest.mark.parametrize(
    "key,count", [("A", 72), ("B", 60), ("C", 72), ("D", 60), ("F", 720)]
)
def test_examples_plan_and_roundtrip(key, count, monkeypatch):
    # Only discovery is stubbed. The scene graph and compiler run normally.
    monkeypatch.setattr(config, "BLENDER", "stub")
    result = propose(demo(key))
    assert result.project, result.checks
    project = result.project
    segments, _ = compile_plan(Render(project=project))
    assert sum(s.length for s in segments) == count
    assert all(s.scene.cinematic or s.scene.template == "route" for s in segments)
    assert (
        propose(
            Brief(mode="structured", prompt=result.board.model_dump_json())
        ).project.scenes
        == project.scenes
    )
    if key == "F":
        assert len(project.characters) == 2
        keys = [s.key for s in segments]
        project.characters[0].coat = "#ab3414"
        new, _ = compile_plan(Render(project=project))
        assert [i for i, s in enumerate(new) if s.key != keys[i]] == [2]
    if key == "C":
        assert [
            t.target for t in project.scenes[0].tracks if t.channel == "location"
        ] == ["planet", "moon"]
        assert (
            result.transitions[0]["positions"]["moon"]
            != result.board.entities[-1].position
        )


def test_alternative_chapters_and_motion():
    board, gaps = interpret(
        Brief(
            prompt="# Day one\nA truck drives along a road for 3 seconds\n# Day two\nA truck drives for 2 seconds"
        )
    )
    assert not gaps
    p, states = compile_board(board, Brief(prompt="a").settings, {"road": "truck"})
    assert p.scenes[1].objects[0].position == states[0]["positions"]["road"]
    assert p.scenes[1].chapter == "Day two" and states[-1]["time"] == 5
    assert p.scenes[1].direction.links == ["scene1"]
    board, gaps = interpret(
        Brief(prompt="Top-down shot of a rotating abstract sculpture")
    )
    assert not gaps
    assert board.beats[0].cameras[0].preset == "Top down"


@pytest.mark.parametrize(
    "prompt",
    [
        "An avalanche",
        "A ship levitates",
        "A swimming motor",
        "A planet orbits",
        "A dolphin swims underwater",
    ],
)
def test_no_substitution(prompt):
    proposal = propose(Brief(prompt=prompt))
    assert not proposal.project and any(x.state != "Ready" for x in proposal.checks)


def test_unavailable_requirements():
    board, _ = interpret(demo("C"))
    board.classification = "Verified event"
    board.beats[0].environment = "missing"
    board.entities[0].physics.mode = "fluid"
    result = propose(Brief(mode="structured", prompt=board.model_dump_json()))
    assert not result.project
    assert {"sources", "scene1", "planet"} <= {
        c.subject for c in result.checks if c.state != "Ready"
    }


def test_asset_choice(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "LIB", tmp_path)
    obj = Entity(id="prop", kind="object", subject="object", geometry="custom")
    file = tmp_path / "custom.obj"
    file.write_bytes(b"o object")
    a = Asset(
        id="custom",
        name="Model",
        category="model",
        source="Studio",
        license="Owned",
        location=file.name,
        checksum=library.sha(file),
        polygons=100,
        dimensions=[1, 2, 3],
        quality="hero",
        commercial_use="allowed",
    )
    library.save(a)
    spec = registry.providers["prop"]
    assert resolve(obj, spec, {"rotate"}, [a])[0] == a.id
    file.write_bytes(b"changed")
    assert resolve(obj, spec, {"rotate"}, [a])[1].state == "Requires asset"
    a.missing = ["wood.png"]
    assert "textures" in resolve(obj, spec, {"rotate"}, [a])[1].detail


@pytest.mark.parametrize("native", [True, False])
def test_provider_json_only(monkeypatch, native):
    monkeypatch.setenv("CINEFORGE_DIRECTOR_URL", "http://localhost:9001")
    monkeypatch.setenv("CINEFORGE_DIRECTOR_MODEL", "mock")
    monkeypatch.setenv("CINEFORGE_DIRECTOR_FORMAT", "ollama" if native else "chat")
    board, _ = interpret(demo("B"))

    def reply(*args, **kwargs):
        body = {"message": {"content": json.dumps(payload)}}
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: body if native else {"choices": [body]},
        )

    monkeypatch.setattr("engine.director.interpret.httpx.post", reply)
    payload = board.model_dump()
    assert from_provider("ship") == board
    payload["python"] = "import os"
    with pytest.raises(ValueError):
        from_provider("ship")


def test_planning_api():
    with TestClient(app) as client:
        assert client.get("/api/capabilities").json()["providers"]
        blocked = client.post("/api/plan", json=demo("E").model_dump()).json()
        assert not blocked["project"]
        assert {"Requires asset", "Requires implementation"} <= {
            c["state"] for c in blocked["checks"]
        }
        assert (
            client.post("/api/plan", json={"prompt": "x", "shell": "x"}).status_code
            == 422
        )


@pytest.mark.skipif(not config.BLENDER, reason="Real Blender required")
def test_mixed_cast_and_mechanics(tmp_path):
    result = propose(demo("F"))
    req = Render(project=result.project, scene_id="scene5", first=79, last=79)
    render(req, tmp_path / "test.mp4")
    seg = compile_plan(req)[0][0]
    folder = config.DATA / "render_cache" / seg.plate
    assert (folder / "scene.blend").is_file()
    # A portrait cyclorama from a different shot used to hide the assembly.
    evidence = config.run(
        [
            config.BLENDER,
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            str(folder / "scene.blend"),
            "--python-exit-code",
            "1",
            "--python-expr",
            "import bpy; assert 'pin_rotor' in bpy.data.objects and 'Portrait floor' not in bpy.data.objects; print('MOTOR_OK')",
        ]
    )
    assert b"MOTOR_OK" in evidence


def test_mixed_capabilities(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "stub")
    result = propose(
        Brief(
            prompt="An engineer examines an electric motor in an exploded view.",
            duration=3,
        )
    )
    scene = result.project.scenes[0]
    assert {o.asset_id for o in scene.objects} == {"cast_0", "cf_motor"}
    assert {t.channel for t in scene.tracks} == {"spin", "explode"} and scene.actions[
        0
    ].kind == "point"
    assert {e.kind for e in result.board.entities} == {"machine", "human"}


def test_whole_beat_physics(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "stub")
    brief = Brief(prompt="A steel bearing drops for 2 seconds")
    result = propose(brief)
    assert result.project.scenes[0].objects[0].mass_kg == 1
    assert result.transitions[0]["bake_required"] == ["bearing"]
    result.board.entities[0].physics.velocity = (1, 0, 0)
    assert not propose(
        Brief(mode="structured", prompt=result.board.model_dump_json())
    ).project


def test_source_attribution_does_not_survive_provider(monkeypatch):
    monkeypatch.setenv("CINEFORGE_DIRECTOR_URL", "http://localhost:9001")
    monkeypatch.setenv("CINEFORGE_DIRECTOR_MODEL", "fixture")
    monkeypatch.setenv("CINEFORGE_DIRECTOR_FORMAT", "ollama")
    board, _ = interpret(demo("B"))
    payload = board.model_dump()
    payload["sources"] = [
        {"verified": True, "citation": "Example", "reference": "example"}
    ]
    payload["classification"] = "Verified event"

    def response(*args, **kwargs):
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"message": {"content": json.dumps(payload)}},
        )

    monkeypatch.setattr("engine.director.interpret.httpx.post", response)
    result = propose(Brief(prompt="ship", mode="provider"))
    assert not result.project and not result.board.sources[0].verified
    assert any(check.subject == "sources" for check in result.checks)


def expedition():
    return (
        (config.ROOT / "apps/studio/e2e/expedition.txt")
        .read_text(encoding="utf8")
        .strip()
    )


def test_timed_screenplay_roundtrip_and_progress(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "test")
    with TestClient(app) as client:
        response = client.post("/api/plan?stream=true", json={"prompt": expedition()})
        messages = [json.loads(line) for line in response.iter_lines()]
        data = messages[-1]["result"]
        assert (
            [m["stage"] for m in messages[:-1]]
            == data["stages"]
            == [
                "Interpreting prompt",
                "Planning scenes",
                "Asset requirements",
                "Validating capabilities",
                "Searching local assets",
                "Resolving assets",
                "Validating rigs and matching animations",
                "Compiling timeline",
                "Checking framing and render budget",
            ]
        )
        assert data["project"], data["checks"]
        stored = client.get("/api/plans/" + data["project"]["id"]).json()
        assert stored["result"] == data and stored["brief"]["prompt"] == expedition()
    from engine.core.semantic import Board

    board = Board.model_validate(data["board"])
    req = Render.model_validate({"project": data["project"]})
    segments, _ = compile_plan(req)
    assert [s.length for s in segments] == [120, 120, 144, 96]
    assert req.project.settings.size == (1920, 1080) and req.project.settings.fps == 24
    assert all(
        not s.scene.narration and s.scene.cinematic and not s.scene.asset_id
        for s in segments
    )
    assert [b.duration for b in board.beats] == [5, 5, 6, 4]
    assert board.beats[0].lighting == "Golden hour"
    assert board.beats[-1].cameras[0].preset == "Wide"
    sub = segments[1].scene.objects[0]
    assert sub.asset_id == "cf_submarine" and sub.color == "#ffbd16"
    assert sub.position[2] > segments[2].scene.objects[0].position[2]
    assert segments[2].scene.objects[1].asset_id == "cf_wreck"
    assert segments[3].scene.objects[0].position == tuple(
        data["transitions"][2]["positions"]["submarine"]
    )


@pytest.mark.parametrize(
    ("text", "assets", "env"),
    [
        ("A person walking through an office.", {"cast_0"}, "office"),
        ("A passenger aircraft flying above clouds.", {"aircraft"}, "airport"),
        ("A planet orbiting a star.", {"cf_planet", "cf_star"}, "space"),
        (
            "A mechanical assembly rotating and separating into components.",
            {"cf_motor"},
            "studio",
        ),
    ],
)
def test_cross_category_prompt(monkeypatch, text, assets, env):
    monkeypatch.setattr(config, "BLENDER", "test")
    r = propose(Brief(prompt=text))
    assert r.project, r.checks
    scene = r.project.scenes[0]
    assert {o.asset_id for o in scene.objects} == assets
    assert scene.environment.preset == env and scene.cinematic
    if env == "airport":
        assert scene.environment.weather == "clouds"
        assert all(
            k.value[0] == 1 for t in scene.tracks if t.channel == "gear" for k in t.keys
        )
        assert "gear" in {t.channel for t in scene.tracks}
    if env == "studio":
        assert {"spin", "explode"} <= {t.channel for t in scene.tracks}


@pytest.mark.parametrize(
    ("prompt", "durations"),
    [
        (expedition().splitlines()[0], [5] * 4),
        (
            "## Scene 1\n[00:00–00:03] A ship sails.\n**Scene 2** (00:03–00:09) A submarine descends.",
            [3, 6],
        ),
        (
            "Duration: 10 seconds\n1. A truck drives for 3 seconds\n2. A motor rotates.\nNo narration.",
            [3, 7],
        ),
        (
            "A 10-second video. A person walks through an office, then a plane flies above clouds.",
            [5, 5],
        ),
        (
            "An electric motor rotates\nwith smooth camera movements.\nCamera: Dolly in.\nLighting: Daylight.",
            [6],
        ),
        (
            "Duration: 8\n# Launch\nA planet orbits a star.\nUse smooth camera movements.",
            [8],
        ),
    ],
)
def test_markdown_paragraphs_and_numbered_scenes(monkeypatch, prompt, durations):
    monkeypatch.setattr(config, "BLENDER", "test")
    result = propose(Brief(prompt=prompt))
    assert result.project, result.checks
    assert [s.duration_seconds for s in result.project.scenes] == durations
    if "Lighting:" in prompt:
        assert result.project.scenes[0].lighting.preset == "Daylight"
        assert result.project.scenes[0].camera.preset == "Dolly in"


@pytest.mark.parametrize(
    "prompt",
    [
        "Create a 20-second video. Scene 1: 0–5 seconds A ship sails.",
        "0-3s A ship sails.\n4-8s A submarine descends.",
        "0-5s A ship sails.\n3-7s A submarine descends.",
        "0-0s A ship sails.",
        "Scene 2: A motor rotates.",
        "A ship sails. Resolution: 999x999.",
        "A ship sails. Frame rate: 60 fps.",
        "A ship sails. Aspect ratio: 1:1.",
        "A motor rotates. Use lightning bolts.",
        "A ship sails. Add narration.",
        "A submarine descends. Output: MOV.",
        "0–5 seconds A planet orbits a star.\nScene 2: A passenger aircraft flies.",
    ],
)
def test_invalid_timing_or_unsupported_output_blocks_render(prompt):
    result = propose(Brief(prompt=prompt))
    assert not result.project and any(
        c.state != "Ready" and c.subject != "Blender" for c in result.checks
    )


def test_export_format_and_overrides(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "test")
    prompt = "A ship sails.\nResolution: 720p\nAspect ratio: 9:16\nFrame rate: 30 FPS\nVisual style: Engineering\nNo narration."
    result = propose(Brief(prompt=prompt))
    assert result.project, result.checks
    assert result.project.style == "Engineering"
    assert result.project.settings.size == (720, 1280)
    assert result.project.settings.fps == 30
    result = propose(Brief(prompt=prompt, overrides=["vertical", "fps"]))
    assert (
        result.project.settings.size == (1280, 720)
        and result.project.settings.fps == 12
    )
