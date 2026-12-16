"""Offline reference, versioning and Blender modelling job regressions."""

from io import BytesIO
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from pydantic import ValidationError

from apps.api.main import app
from engine.assets import generation, library, references
from engine.assets.fidelity import model_gaps
from engine.core import config
from engine.director import universal
from engine.director.interpret import Brief


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "LIB", tmp_path)
    monkeypatch.setattr(universal, "devices", lambda: {"cpu": 2, "ram": 8})
    if not config.BLENDER:
        monkeypatch.setattr(config, "BLENDER", "planning-only")


def image(width, height):
    doc = Image.new("RGB", (width + 20, height + 20), "white")
    ImageDraw.Draw(doc).rectangle((10, 10, width + 9, height + 9), "#834922")
    data = BytesIO()
    doc.save(data, format="PNG")
    data.seek(0)
    return library.ingest(data, "Study.png", "Original", "Owner", [], "allowed")


def plan(**world):
    p = universal.propose(Brief(prompt="A timber bench", world=world))
    assert p.project, p.checks
    s = p.project.scenes[0]
    return generation.Build(
        project=p.project, scene_id=s.scene_id, object_id=s.objects[0].id
    )


def test_orthographic_dimensions_provenance_and_immutable_corrections(isolated):
    front, top = image(165, 88), image(165, 60)
    req = {
        "views": [
            {
                "asset_id": front.id,
                "kind": "photo",
                "view": "front",
                "span_m": 1,
                "span_px": 100,
            },
            {
                "asset_id": top.id,
                "kind": "floor_plan",
                "view": "top",
                "span_m": 1,
                "span_px": 100,
            },
        ]
    }
    with TestClient(app) as client:
        initial = client.post("/api/references/analyse", json=req).json()
        assert initial["dimensions"] == [1.65, 0.60, 0.88]
        assert initial["color"] == "#834922" and initial["material"] == "wood"
        assert initial["views"][0]["checksum"] == front.checksum
        assert (
            client.post("/api/references/analyse", json=req).json()["id"]
            == initial["id"]
        )
        req.update(dimensions=[2, None, None], subject="bench", color="#aabbcc")
        corrected = client.post("/api/references/analyse", json=req).json()
        assert corrected["dimensions"] == [2, 0.60, 0.88]
        assert (
            corrected["id"] != initial["id"]
            and len(client.get("/api/references").json()) == 2
        )
    task = plan(edits={"bench1": {"references": [corrected["id"]]}}).snapshot()
    assert task.parameters["width_cm"] == 200 and task.color == "#aabbcc"
    assert references.summaries([initial["id"]])[0]["dimensions"][0] == 1.65
    library.fetch(front.id)[1].write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        references.summaries([corrected["id"]])


def test_unresolved_scale_and_disagreement(isolated):
    view = {
        "asset_id": image(90, 95).id,
        "kind": "technical",
        "span_m": 1,
        "span_px": 100,
    }
    perspective = references.analyse(references.Analysis(views=[view]))
    assert "dimensions" not in perspective and "color" not in perspective
    assert perspective["estimates"] == [None] * 3
    assert perspective["views"][0]["approx_m"] == [0.9, 0.95]
    conflict = references.analyse(
        references.Analysis(
            views=[dict(view, view="front"), dict(view, view="top", span_m=2)]
        )
    )
    assert conflict["estimates"][0] is None
    assert "disagree" in " ".join(conflict["warnings"])
    with pytest.raises(ValidationError):
        references.Analysis(views=[dict(view, span_px=None)])
    with pytest.raises(ValidationError):
        references.Analysis(views=[dict(view, asset_id="../outside")])
    with pytest.raises(ValueError):
        references.summaries(["../outside"])


def test_recipe_is_data_only_and_retry_validates_inputs(isolated):
    request = plan()
    task = request.snapshot()
    assert task.asset_id == plan().snapshot().asset_id
    for update in (
        {"generator": "unknown"},
        {"asset_id": "../../outside"},
        {"script": "untrusted"},
        {"parameters": {"width_cm": 10**6}},
        {"color": "untrusted"},
        {"parameters": {**task.parameters, "finish": 3}},
    ):
        with pytest.raises(ValidationError):
            generation.ModelJob.model_validate({**task.model_dump(), **update})
    request.project.scenes[0].objects[0].scale = 4
    with pytest.raises(ValueError, match="disagree"):
        request.snapshot()


def test_interruption_before_commit_preserves_existing_library(isolated, monkeypatch):
    task = plan().snapshot()

    def interrupt(*args, **kwargs):
        raise InterruptedError

    monkeypatch.setattr(generation, "_run", interrupt)
    with pytest.raises(InterruptedError):
        generation.build(task, lambda *args: None, lambda: None)
    assert not list(library.records())


@pytest.mark.skipif(
    not config.BLENDER, reason="Blender is required for a real static model"
)
def test_generated_model_queue_preview_approval_and_reuse(isolated):
    request = plan()
    task = request.snapshot()

    def interrupt_after_mesh(progress, _):
        if progress == 58:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        generation.build(task, interrupt_after_mesh, lambda: None)
    assert not list(library.records())
    with TestClient(app) as client:

        def wait(response):
            assert response.status_code == 200, response.text
            key = response.json()["id"]
            deadline = monotonic() + 120
            while monotonic() < deadline:
                jobs = client.get("/api/jobs").json()
                job = next(j for j in jobs if j["id"] == key)
                if job["state"] not in ("running", "queued"):
                    assert job["state"] == "complete", job
                    assert job["kind"] == "model" and job["asset_id"] == task.asset_id
                    return job
                sleep(0.2)
            pytest.fail("The model did not finish within 120 seconds")

        job = wait(
            client.post("/api/models/build", json=request.model_dump(mode="json"))
        )
        assert "Resuming" in client.get(f"/api/jobs/{job['id']}/log").text
        asset, path = library.fetch(task.asset_id)
        assert not asset.approved and asset.uv_status == "valid" and asset.materials
        assert asset.generation.attempts <= 2 and not asset.geometry_issues
        assert asset.dimensions == pytest.approx([1.65, 0.60, 0.88], rel=0.005)
        assert path.is_file() and library.sha(path) == asset.checksum
        preview = client.get(f"/api/assets/{asset.id}?thumb=true")
        assert Image.open(BytesIO(preview.content)).size == (480, 270)
        retry = wait(client.post(f"/api/jobs/{job['id']}/retry"))
        assert (
            "Reused" in retry["detail"] and len(library.listing(category="model")) == 1
        )
        assert plan().project.scenes[0].objects[0].asset_id == task.generator
        response = client.put(
            f"/api/assets/{asset.id}/quality",
            json={
                "approved": True,
                "quality": "midground",
                "material_quality": "assigned",
                "rig_quality": "static",
                "attribution": "Test owner",
                "redistribution": "restricted",
            },
        )
        assert response.json()["approved"]
        reviewed = library.fetch(task.asset_id)[0]
        assert "illustrative" in model_gaps(reviewed, "background", 128)[0]
        reused = plan().project.scenes[0].objects[0]
        assert reused.asset_id == asset.id
        assert plan(seed=43).snapshot().asset_id != asset.id
        assert library.sha(path) == asset.checksum
