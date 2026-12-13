import time

from fastapi.testclient import TestClient

from apps.api.main import app
from workers.render import unpack


def test_revisions_and_render(tmp_path):
    with TestClient(app) as client:
        project = client.get("/api/projects/alpine-flight").json()
        before = project["revision"]
        project["name"] = "Edited"
        assert (
            client.post("/api/projects", json=project).json()["revision"] == before + 1
        )
        assert client.post("/api/projects", json=project).status_code == 409
        assert (
            client.get("/api/projects/alpine-flight?revision=" + str(before)).json()[
                "name"
            ]
            != "Edited"
        )
        project["settings"].update(profile="Preview", fps=12)
        req = {"project": project, "scene_id": "airport", "first": 4, "last": 8}
        job = client.post("/api/jobs", json=req).json()
        for _ in range(150):
            status = client.get("/api/jobs").json()[0]
            if status["state"] in ("complete", "failed"):
                break
            time.sleep(0.1)
        assert status["state"] == "complete", status
        assert client.get("/api/output/" + job["id"] + ".mp4").content[4:8] == b"ftyp"
        log = client.get("/api/jobs/" + job["id"] + "/log").text
        assert "Checking streams" in log and "5 frames" in log
        assert "00:00:00,417" in client.get("/api/output/" + job["id"] + ".srt").text
        package = tmp_path / "download.zip"
        package.write_bytes(client.get("/api/package/alpine-flight").content)
        assert unpack(package).name == "Edited"


def test_cancel_and_migration():
    from apps.api.db import migrate

    migrate()
    with TestClient(app) as client:
        assert client.post("/api/jobs/unknown/cancel").status_code == 404
        routes = [(m, r.path) for r in app.routes for m in getattr(r, "methods", ())]
        assert len(routes) == len(set(routes))
