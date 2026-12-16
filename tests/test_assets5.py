import json
from io import BytesIO
from zipfile import ZipFile

import pytest

from engine.assets import library, providers
from engine.assets.intelligence import assess, requirement
from engine.assets.models import archive
from engine.assets.resolver import resolve
from engine.core import config
from engine.core.models import Asset
from engine.director.universal import Brief, propose, registry
from engine.renderer.stage.skeleton import recognize


def test_manifest(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "mock")
    p = propose(
        Brief(prompt="A close-up of a research submersible descending underwater")
    )
    assert p.project, p.checks
    assert [(n.detail, n.selected, n.actions) for n in p.requirements] == [
        ("hero", "cf_submarine", ["dive"])
    ]
    assert p.environments[0]["terrain"] == "seabed"
    p = propose(Brief(prompt="A whale swims underwater"))
    assert not p.project and p.requirements[0].rig == "cetacean"
    assert "swim cycle" in p.requirements[0].evidence[-1]


def test_priority_rights_and_aliases(monkeypatch, tmp_path):
    monkeypatch.setattr(library, "LIB", tmp_path)
    plan = propose(Brief(prompt="A research vessel sails on the ocean"))
    e = plan.board.entities[0]
    n = requirement(plan.board, e)
    assets = []
    for key, tag in [
        ("a", "survey vessel"),
        ("b", "research vessel"),
        ("c", "passenger ship"),
    ]:
        path = tmp_path / (key + ".obj")
        path.write_text(key)
        a = Asset(
            id=key,
            name=tag,
            source="Studio",
            license="Owned",
            commercial_use="allowed",
            category="model",
            location=path.name,
            dimensions=[1, 2, 3],
            checksum=library.sha(path),
            quality="hero",
            polygons=512,
            approved=key != "b",
        )
        library.save(a)
        assets.append(a)

    def choose():
        return resolve(e, registry.providers["maritime"], {"sail"}, assets, {"b"}, n)[0]

    assert choose() == "a"
    assets[0].commercial_use = "restricted"
    assert choose() == "b"
    n.detail = "hero"
    assert choose() == "ship"
    assert not any(v.id == "c" for v in library.listing(query="research vessel"))
    assert assess(assets[0])[0] < assess(assets[1])[0]


def test_bundle_limits_and_sidecars():
    def zip_bytes(name):
        f = BytesIO()
        with ZipFile(f, "w") as z:
            z.writestr("model.gltf", json.dumps({"buffers": [{"uri": "mesh.bin"}]}))
            z.writestr(name, b"mesh")
        return f

    assert b"base64," in archive(zip_bytes("mesh.bin"))[1]
    for bad in ["../mesh.bin", "/mesh.bin", "addon.py", "dir\\mesh.bin"]:
        with pytest.raises(ValueError):
            archive(zip_bytes(bad))


def test_acquisition_policy(monkeypatch, tmp_path):
    monkeypatch.setenv("CINEFORGE_ASSET_CACHE", str(tmp_path))
    item = providers.discover("task lamp")[0]
    assert item["licence"] == "CC0-1.0" and not item["enabled"]
    for kw in [
        {"enabled": False},
        {"licences": []},
        {"providers": []},
        {"max_total_bytes": 3},
        {"max_asset_bytes": 7},
        {"cache": "../bad"},
    ]:
        with pytest.raises(ValueError):
            providers.acquire(
                "polyhaven", item["key"], providers.Policy(**{"enabled": True, **kw})
            )
    monkeypatch.setattr(providers, "download", lambda *_: b"wrong")
    with pytest.raises(ValueError, match="version"):
        providers.acquire("polyhaven", item["key"], providers.Policy(enabled=True))


def test_skeleton_classification():
    assert recognize(
        {"Fin": "Spine", "Tail": "Spine", "Head": "Spine", "Spine": ""}
    ) == ("fish", [])
    assert recognize({"Wing.L": "Spine"})[1]


@pytest.mark.parametrize(
    ("prompt", "expected", "duration"),
    [
        (
            "A 20-second sequence showing a vessel, a descending research submersible and a shipwreck underwater",
            {"ship", "cf_submarine", "cf_wreck"},
            20,
        ),
        (
            "A rocky planet, a natural satellite and a spacecraft moving across the illuminated side of the planet for 7 seconds",
            {"cf_planet", "cf_spacecraft", "cf_moon"},
            7,
        ),
        (
            "A train with 4 cars travels through a mountain valley at sunrise for 8 seconds",
            {"cf_train"},
            8,
        ),
        (
            "A fictional medieval village with 5 houses and moving inhabitants for 10 seconds",
            {"cf_settlement", "cast_0", "cast_1"},
            10,
        ),
        (
            "A rotating electric motor with 12 slots and a cutaway for 2 seconds",
            {"cf_motor"},
            2,
        ),
    ],
)
def test_adaptive_generation(prompt, expected, duration, monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "mock")
    p = propose(Brief(prompt=prompt))
    assert p.project, p.checks
    assert {o.asset_id for scene in p.project.scenes for o in scene.objects} == expected
    assert sum(b["frames"] for b in p.complexity) == duration * 12
    assert all(b["estimated_mib"] > 0 and b["resolved"] for b in p.complexity)
    if "cf_motor" in expected:
        assert p.requirements[0].parameters == {"slots": 12, "cutaway": 1}
    if "cf_train" in expected:
        assert p.project.scenes[0].objects[0].parameters["cars"] == 4
        assert p.project.scenes[0].tracks[0].channel == "location"
    if "cf_settlement" in expected:
        assert p.requirements[-1].period == "medieval"
        assert p.complexity[0]["changes"]


def test_reject_impossible_geometry(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "mock")
    assert not propose(Brief(prompt="A train with 400 cars")).project
    assert not propose(Brief(prompt="An electric motor with 3 cars")).project
    assert not propose(Brief(prompt="A rocky gas giant planet")).project
    assert not propose(Brief(prompt="A whale swims through a snowy desert")).project


def test_cost_and_generated_reuse(monkeypatch, tmp_path):
    from engine.assets.catalogue import catalogue
    from engine.director import budget

    monkeypatch.setattr(budget, "DATA", tmp_path)
    monkeypatch.setattr(config, "BLENDER", "mock")
    p = propose(Brief(prompt="A train travels for 3 seconds"))
    assert p.project and p.complexity[0]["seconds"] is None
    folder = tmp_path / "render_cache" / "old"
    folder.mkdir(parents=True)
    kind = "CPU viewport" if p.project.settings.viewport else "CPU"
    row = {
        "backend": kind,
        "frames": 12,
        "seconds": 5,
        "setup": 2,
        "exit": 0,
        "size": [640, 360],
        "environment": "valley",
        "samples": 2,
    }
    (folder / "runs.jsonl").write_text(json.dumps(row))
    other = propose(Brief(prompt="A train travels for 3 seconds"))
    assert other.complexity[0]["seconds"] == 11
    result = catalogue(
        [
            {"body": doc.project.model_dump_json(), "id": doc.project.id}
            for doc in [p, other]
        ]
    )
    assert (
        len(result["generated"]) == 1 and len(result["generated"][0]["projects"]) == 2
    )


def test_retarget_scope(tmp_path, monkeypatch):
    from engine.renderer.stage.skeleton import CORE

    monkeypatch.setattr(config, "BLENDER", "mock")
    monkeypatch.setattr(library, "LIB", tmp_path)
    raw = tmp_path / "gesture.bvh"
    raw.write_bytes(b"mock")
    a = Asset(
        id="nod",
        name="Nod",
        skeleton="humanoid",
        location=raw.name,
        checksum=library.sha(raw),
        category="animation",
        bones=sorted(CORE),
        animations=["Nod"],
        approved=True,
        commercial_use="allowed",
        license="Original",
        source="Fixture",
        clip_seconds={"Nod": 1},
    )
    library.save(a)

    def actor(text):
        p = propose(Brief(prompt=text))
        assert p.project, p.checks
        return p.project.scenes[0].objects[0]

    assert actor("A person nods for 1 second").clip_id == "nod"
    assert not actor("A person nods for 5 seconds").clip_id
    a.skeleton = "bird"
    library.save(a)
    assert not actor("A person nods for 1 second").clip_id


def test_rail_continuity_and_weather(monkeypatch):
    monkeypatch.setattr(config, "BLENDER", "mock")
    p = propose(
        Brief(
            prompt="Scene 1: 0-3s A train travels through a valley in snow. Scene 2: 3-6s A train travels at sunrise."
        )
    )
    assert p.project, p.checks
    a, b = p.project.scenes
    assert a.tracks[0].keys[-1].value == b.objects[0].position
    assert a.film.weather == "snow" and b.lighting.preset == "Golden hour"
    assert b.environment.time_of_day == "sunrise"


def test_catalogue_requires_opt_in():
    from fastapi.testclient import TestClient

    from apps.api.main import app

    client = TestClient(app)
    url = "/api/acquisition/polyhaven/desk_lamp_arm_01"
    assert client.post(url).status_code == 422
    assert client.post(url + "?approve=true").status_code == 403
    assert client.get("/api/acquisition").json()["policy"]["enabled"] is False
    assert "generated" in client.get("/api/asset-library").json()


@pytest.mark.skipif(not config.BLENDER, reason="Blender required")
def test_real_procedural_export(tmp_path):
    from engine.compositor.movie import render
    from engine.core.models import Render
    from engine.scene_compiler.plan import compile_plan

    p = propose(
        Brief(prompt="A train with 2 cars travels through a valley for 1 second")
    )
    assert p.project, p.checks
    req = Render(project=p.project, first=1, last=2)
    seg = compile_plan(req)[0][0]
    assert render(req, tmp_path / "first.mp4") == 0
    plate = config.DATA / "render_cache" / seg.plate
    assert (plate / "scene.blend").stat().st_size > 1000
    assert render(req, tmp_path / "second.mp4") == 2
    assert len(json.loads((plate / "camera.json").read_text())) == 12


def test_explicit_identity_and_nested_dependencies(tmp_path, monkeypatch):
    from engine.assets.catalogue import catalogue

    monkeypatch.setattr(library, "LIB", tmp_path)
    monkeypatch.setattr(config, "BLENDER", "mock")
    board = propose(Brief(prompt="A desk lamp rotates for 1 second")).board
    board.entities[0].geometry = "model1"
    chain = ["model1", "paint", "grain"]
    for i, key in enumerate(chain):
        file = tmp_path / (key + ".obj")
        file.write_bytes(key.encode())
        item = Asset(
            id=key,
            name="Custom",
            category="model" if i == 0 else "texture",
            source="Artist",
            license="Owned",
            commercial_use="allowed" if i < 2 else "restricted",
            quality="midground",
            checksum=library.sha(file),
            location=file.name,
            dimensions=[1, 1, 1],
            # Exercise nested rights, independently of tiny-mesh rejection.
            polygons=1000 if i == 0 else 0,
            dependencies=chain[i + 1 : i + 2],
        )
        library.save(item)
    brief = Brief(mode="structured", prompt=board.model_dump_json())
    assert not propose(brief).project
    item.commercial_use = "allowed"
    library.save(item)
    p = propose(brief)
    assert p.project, p.checks
    assert p.requirements[0].selected == "model1"
    assert p.requirements[0].dependencies == ["grain", "paint"]
    data = catalogue([{"body": p.project.model_dump_json(), "id": "project1"}])
    assert len(data["assets"]) == 3
    assert all(a["projects"] == ["project1"] for a in data["assets"])
