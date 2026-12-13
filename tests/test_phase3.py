import pytest

from engine.core.config import ROOT
from engine.core.models import Camera, Project, Render, Scene, Settings
from engine.director.blocking import Performance
from engine.director.sequence import Beat, sequence
from engine.director.studies import cast, tableau
from engine.scene_compiler.plan import compile_plan
from scripts.phase3 import make


@pytest.mark.parametrize("key,n", [("A", 504), ("B", 288), ("C", 120)])
def test_studies(key, n):
    p = Project.model_validate_json(
        (ROOT / f"templates/phase3/{key}.json").read_bytes()
    )
    assert p == make(key)
    assert p.settings.viewport and p.settings.fps == 24
    segments, _ = compile_plan(Render(project=p))
    assert len(segments) == 1 and segments[0].length == n
    p.scenes[0].film.exposure += 0.5
    assert segments[0].key != compile_plan(Render(project=p))[0][0].key


@pytest.mark.parametrize(
    "name",
    [
        "room",
        "corridor",
        "document",
        "computer",
        "interaction",
        "vehicle",
        "aircraft",
        "industrial",
        "engineering",
        "geography",
    ],
)
def test_tableau(name):
    s = tableau(name)
    p = Project(
        name=name,
        scenes=[s],
        settings=Settings.preset("Preview"),
        characters=[cast("investigator"), cast("archivist")],
    )
    assert len(compile_plan(Render(project=p))[0]) == 1


def test_performance_errors():
    graph = Performance("sam", (0, 0, 0))
    with pytest.raises(ValueError, match="Unaligned"):
        graph.add("sit", 0, 1, contact="chair")
    with pytest.raises(ValueError, match="conditions"):
        graph.add("walk", 1, 4, needs=("door",))
    graph.add("sit", 0, 1)
    with pytest.raises(ValueError, match="entry pose"):
        graph.add("walk", 2, 4)


def test_pacing():
    s = tableau("room")
    beats = [
        Beat("establish", "lead", "Wide"),
        Beat("insert", "lead", "Detail"),
        Beat("explanation", "lead", "Medium"),
    ]
    p = sequence(s, beats)
    assert p.shots[1].duration < p.shots[2].duration
    assert p.actions == s.actions and p.objects == s.objects
    with pytest.raises(ValueError, match="jump cut"):
        sequence(s, beats[:1] * 2)
    with pytest.raises(ValueError, match="direction"):
        sequence(
            s,
            [
                Beat(
                    "action",
                    "lead",
                    "Wide",
                    override=Camera(target="lead", position=(0, side, 2)),
                )
                for side in (-1, 1)
            ],
        )


def test_placeholder_gate_and_maps():
    p = make("B")
    p.settings = Settings.preset("1080p")
    p.scenes[0].objects[0].asset_id = "cube"
    with pytest.raises(ValueError, match="placeholder"):
        compile_plan(Render(project=p))
    with pytest.raises(ValueError, match="override"):
        Scene.model_validate(
            {
                **p.scenes[0].model_dump(),
                "film": {"rig": "product", "surfaces": {"missing": {"roughness": 0.3}}},
            }
        )


def test_grade():
    from PIL import Image

    from engine.compositor.grade import grade

    f = make("B").scenes[0].film
    im = Image.new("RGB", (40, 24), "#fd8f7c")
    assert grade(im, f, 1).tobytes() != im.tobytes()
    f.grain = 1
    assert grade(im, f, 2).tobytes() == grade(im, f, 2).tobytes()


def test_review_and_production_filter(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from apps.api.main import app
    from engine.assets import library
    from engine.core.models import Asset

    monkeypatch.setattr(library, "LIB", tmp_path)
    path = tmp_path / "review.glb"
    path.write_bytes(b"test")
    asset = Asset(
        id="review",
        name="Wing",
        category="model",
        source="Local test",
        license="Own",
        location=path.name,
        checksum=library.sha(path),
        polygons=816,
    )
    library.save(asset)
    payload = {
        "quality": "placeholder",
        "material_quality": "flat",
        "rig_quality": "none",
    }
    client = TestClient(app)
    assert client.put("/api/assets/review/quality", json=payload).status_code == 200
    p = make("B")
    p.settings = Settings.preset("4K")
    p.scenes[0].objects[0].asset_id = "review"
    with pytest.raises(ValueError, match="placeholder"):
        compile_plan(Render(project=p))
    assert (
        client.put(
            "/api/assets/review/quality", json={**payload, "quality": "midground"}
        ).status_code
        == 200
    )
    assert compile_plan(Render(project=p))[0]


def test_turn_and_path_requirements():
    g = Performance("a", (0, 0, 0))
    g.add("turn", 0, 1, angle=90)
    g.add("walk", 1, 3, distance=2)
    assert g.point == pytest.approx((0, 2, 0))
    s = tableau("vehicle").model_dump()
    s["tracks"] = []
    with pytest.raises(ValueError, match="location keys"):
        Scene.model_validate(s)
