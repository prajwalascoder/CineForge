import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from engine.assets import characters
from engine.core import config
from engine.core.models import Gesture, MotionOptions, Project, Render, Scene
from engine.director.blocking import Performance
from engine.director.humans import ScreenTest, case, cast
from engine.scene_compiler.plan import compile_plan


def test_canonical_project():
    project = case()
    assert project == Project.model_validate_json(
        (config.ROOT / "templates/phase4/file07.json").read_bytes()
    )
    seg = compile_plan(Render(project=project))[0][0]
    assert seg.length == 672
    s = project.scenes[0]
    assert len(s.shots) == 9 and {a.target for a in s.actions} == {"lead"}
    project.characters[0].persona.collection = "medical"
    assert seg.key != compile_plan(Render(project=project))[0][0].key


def test_character_api(tmp_path, monkeypatch):
    monkeypatch.setattr(characters, "DATA", tmp_path)
    with TestClient(app) as client:
        iris = client.get("/api/characters").json()[0]
        assert iris["id"] == "iris"
        iris["persona"]["collection"] = "aviation"
        v = client.post("/api/characters", json=iris).json()
        assert v["persona"]["version"] == 2
        assert client.post("/api/characters", json=iris).status_code == 422
        assert len(client.get("/api/characters").json()) == 4
        assert (
            client.get("/api/characters/iris/portrait").headers["content-type"]
            == "image/jpeg"
        )
        assert (
            client.get("/api/studies/file07").json()["characters"][0]["persona"][
                "collection"
            ]
            == "business"
        )
        shots = client.post(
            "/api/screen-test", json={"character": v, "kind": "views"}
        ).json()["scenes"][0]["shots"]
        assert len(shots) == 3
        assert (
            client.post(
                "/api/screen-test", json={"character": v, "kind": "clip"}
            ).status_code
            == 422
        )


@pytest.mark.parametrize(
    "kind",
    [
        "views",
        "walk",
        "run",
        "upstairs",
        "downstairs",
        "turn",
        "nod",
        "listen",
        "wave",
        "point",
        "look_down",
        "portrait",
    ],
)
def test_screen_tests(kind):
    actor = cast()[1]
    project = ScreenTest(character=actor, kind=kind).build()
    assert project.characters[0] == actor
    assert Project.model_validate_json(project.model_dump_json()) == project
    assert (
        not ScreenTest(character=actor, kind=kind)
        .build(viewport=False)
        .settings.viewport
    )


def test_motion_validation():
    with pytest.raises(ValueError, match="trim"):
        MotionOptions(start=2, stop=1)
    with pytest.raises(ValueError, match="Duplicate"):
        MotionOptions(mapping={"a": "Head", "b": "Head"})
    with pytest.raises(ValueError):
        MotionOptions(speed=float("nan"))


def test_masks_and_hands():
    s = case().scenes[0]
    s.gestures = [Gesture(target="lead", kind="nod", start=5, end=7)]
    assert Scene.model_validate_json(s.model_dump_json()) == s
    s.gestures.append(Gesture(target="lead", kind="wave", start=16, end=18))
    with pytest.raises(ValueError, match="Hands"):
        Scene.model_validate_json(s.model_dump_json())
    s.gestures[-1] = Gesture(target="lead", kind="listen", start=6, end=8)
    with pytest.raises(ValueError, match="Overlapping"):
        Scene.model_validate_json(s.model_dump_json())


def test_interrupt():
    cast = Performance("lead", (0, 0, 0))
    cast.add("walk", 0, 6, distance=6, produces=("at door",))
    cast.interrupt(3, "stand", 5)
    assert cast.point == (3, 0, 0) and not cast.flags
    assert cast.links[0].clip.end == cast.links[1].clip.start
    with pytest.raises(ValueError):
        cast.interrupt(4, "sit", 4.02)
    assert cast.pose == "standing" and cast.cursor == 5


def test_macos_bundle(tmp_path, monkeypatch):
    bundle = (
        tmp_path / "Applications" / "Blender 4.5.app" / "Contents" / "MacOS" / "Blender"
    )
    bundle.parent.mkdir(parents=True)
    bundle.touch(mode=0o755)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("BLENDER_BIN", raising=False)
    monkeypatch.setattr(config.shutil, "which", lambda _: None)
    monkeypatch.setattr(config.platform, "system", lambda: "Darwin")
    assert config.find_blender() == str(bundle)
