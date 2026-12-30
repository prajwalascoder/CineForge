"""Local inference, conversation persistence and authorization boundaries."""

import hashlib
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from apps.api import chat
from apps.api.main import app
from engine.assets import worlds
from engine.director import chat as director
from engine.renderer.world import Job


@pytest.fixture
def service(tmp_path, monkeypatch):
    # This suite inspects committed plans before the Blender worker starts.
    monkeypatch.delenv("LENSBORNE_PASSWORD", raising=False)
    monkeypatch.setattr(worlds, "HOME", tmp_path / "worlds")
    digest = hashlib.sha256(b"test world").hexdigest()
    monkeypatch.setattr(worlds, "V2", digest)
    root = worlds.folder(digest)
    root.mkdir(parents=True)
    (root / "master.blend").write_bytes(b"test world")
    worlds.save(root / "integrity.json", {"master.blend": digest})
    worlds.save(root / "scene.json", {"kind": "dxb", "rate": 24, "aircraft": []})
    worlds.revise(
        "worlds",
        "Dubai",
        {"digest": digest, "kind": "dxb", "bytes": 10, "redistribute": False},
    )
    with chat.db.connect() as conn:
        prior = set(conn.scalars(chat.sql.select(chat.turns.c.id)))
    client = TestClient(app)
    yield client
    client.close()
    with chat.db.begin() as conn:
        keys = set(conn.scalars(chat.sql.select(chat.turns.c.id))) - prior
        conn.execute(chat.turns.delete().where(chat.turns.c.id.in_(keys)))
        conn.execute(chat.jobs.delete().where(chat.jobs.c.id.in_(keys)))


def test_inference_and_model_selection(monkeypatch):
    monkeypatch.delenv("CINEFORGE_DIRECTOR_MODEL", raising=False)
    prompt = "Glide towards it at daybreak during rush hour"
    inferred = director.predict("director", prompt)
    assert (
        inferred.camera == "approach"
        and inferred.light == "morning"
        and inferred.activity == "busy"
    )
    assert director.predict("rules", prompt) == director.Intent()
    with pytest.raises(ValueError, match="unavailable"):
        director.predict("provider:test-model", prompt)
    assert not director.infer("Set focal length to 25 mm").camera


def test_configured_provider_uses_chosen_model_and_rejects_code(monkeypatch):
    monkeypatch.setenv("CINEFORGE_DIRECTOR_URL", "http://localhost:11434/api/chat")
    monkeypatch.setenv("CINEFORGE_DIRECTOR_MODEL", "test-model")
    monkeypatch.setenv("CINEFORGE_DIRECTOR_FORMAT", "ollama")
    monkeypatch.setenv("LENSBORNE_MODELS", "alternate")
    post = Mock()
    monkeypatch.setattr(director.httpx, "post", post)
    response = post.return_value.json
    response.return_value = {"message": {"content": '{"camera":"orbit"}'}}
    assert director.predict("provider:test-model", "move").camera == "orbit"
    assert post.call_args.kwargs["json"]["model"] == "test-model"
    director.predict("provider:alternate", "move")
    assert post.call_args.kwargs["json"]["model"] == "alternate"
    with pytest.raises(ValueError, match="unavailable"):
        director.predict("provider:unknown", "move")
    assert post.call_count == 2
    response.return_value = {"message": {"content": '{"python":"pass"}'}}
    with pytest.raises(ValueError, match="invalid directions"):
        director.predict("provider:test-model", "move")


def test_long_chat_and_stale_edits(service):
    text = "Use DXB with quiet traffic. ".ljust(99985, "a") + " Move to night."
    assert len(text) == 100000
    first = service.post("/api/chat", json={"prompt": text})
    assert first.status_code == 200, first.text[:200]
    initial = first.json()
    assert "22:00" in initial["response"]["time"]
    assert service.post("/api/chat", json={"prompt": text + "!"}).status_code == 422
    data = {
        "thread": initial["thread"],
        "revision": 1,
        "prompt": "Change the lens to 32mm",
        "model": "rules",
    }
    second = service.post("/api/chat", json=data)
    assert second.status_code == 200
    assert service.post("/api/chat", json=data).status_code == 409
    # Drop SQLite connections and fetch the original persisted turns.
    chat.db.dispose()
    restored = service.get("/api/chat/" + data["thread"]).json()
    assert len(restored) == 2 and restored[0]["prompt"] == text
    assert restored[1]["response"]["model"] == "rules"

    def plan(i):
        job = chat.rows(
            chat.sql.select(chat.jobs.c.spec).where(chat.jobs.c.id == restored[i]["id"])
        )[0]
        return Job.model_validate_json(job["spec"]).plan

    before, after = plan(0), plan(1)
    assert before.shots[0].camera.lens != after.shots[0].camera.lens == 32
    before.shots[0].camera.lens = 32
    assert before == after


def test_world_and_confirmation_errors(service):
    def submit(text):
        return service.post("/api/chat", json={"prompt": text})

    assert submit("   ").status_code == 422
    assert (
        submit("Make a photorealistic production of Dubai Airport").status_code == 422
    )
    assert submit("Show a cockpit at OMDB").status_code == 422
    assert service.get("/api/chat").json()["threads"] == []


def test_local_auth_covers_media_and_api(service, monkeypatch):
    monkeypatch.setenv("LENSBORNE_PASSWORD", "test only")
    for p in ["chat", "events", "worlds", "jobs", "output/unknown.mp4"]:
        assert service.get("/api/" + p).status_code == 401
    assert service.post("/api/session", json={"password": "wrong"}).status_code == 401
    ok = service.post("/api/session", json={"password": "test only"})
    assert "HttpOnly" in ok.headers["set-cookie"]
    assert service.get("/api/chat").status_code == 200
    service.delete("/api/session")
    assert service.get("/api/chat").status_code == 401


def test_studio_retime_preserves_assets(service, monkeypatch):
    from engine.core import config

    monkeypatch.setattr(config, "BLENDER", "planner-only")
    first = service.post(
        "/api/chat", json={"prompt": "A car drives on the road for 4 seconds."}
    )
    assert first.status_code == 200, first.text
    follow = service.post(
        "/api/chat",
        json={
            "thread": first.json()["thread"],
            "revision": 1,
            "prompt": "Make it 1 second at night, stationary camera.",
        },
    )
    assert follow.status_code == 200, follow.text
    out = follow.json()["response"]
    assert (
        out["frames"] == 12
        and out["camera"] == "Static"
        and out["lighting"] == "Night exterior"
    )
    assert first.json()["response"]["assets"] == out["assets"]


def test_retry_keeps_inline_player(service, monkeypatch):
    from engine.core import config

    monkeypatch.setattr(config, "BLENDER", "planner-only")
    take = service.post(
        "/api/chat", json={"prompt": "A car drives on the road for 2 seconds."}
    ).json()
    path = f"/api/jobs/{take['id']}"
    assert service.post(path + "/cancel").status_code == 200
    assert service.post(path + "/retry").json() == {"id": take["id"]}
    assert service.post(path + "/retry").status_code == 409
    turns = service.get("/api/chat/" + take["thread"]).json()
    assert len(turns) == 1 and turns[0]["state"] == "queued"


def test_explicit_camera_overrides_incompatible_inference(service, monkeypatch):
    monkeypatch.setenv(
        "CINEFORGE_DIRECTOR_URL", "http://localhost:8828/v1/chat/completions"
    )
    monkeypatch.setenv("CINEFORGE_DIRECTOR_MODEL", "local")
    monkeypatch.setenv("CINEFORGE_DIRECTOR_FORMAT", "llamacpp")
    post = Mock()
    monkeypatch.setattr(director.httpx, "post", post)
    post.return_value.json.return_value = {
        "choices": [{"message": {"content": '{"camera":"orbit","light":"morning"}'}}]
    }
    result = service.post(
        "/api/chat",
        json={
            "prompt": "Use a static camera at DXB for 10 seconds.",
            "model": "provider:local",
        },
    )
    assert result.status_code == 200, result.text
    take = result.json()["response"]
    assert take["camera"] == "static" and take["frames"] == 120
    assert take["intent"]["camera"] == "orbit"
    assert "suggested orbit" in take["warnings"][-1]
    assert post.call_args.kwargs["json"]["response_format"]["type"] == "json_schema"
