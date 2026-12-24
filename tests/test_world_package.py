"""Repeat the migration acceptance check with the externally delivered DXB ZIP."""

import os
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from engine.assets.worlds import BLENDER, DATA, V2, folder, sha


@pytest.mark.skipif(
    not os.getenv("CINEFORGE_TEST_WORLD"), reason="Supply the trusted DXB world ZIP"
)
def test_offline_world_queue_and_reopen():
    from apps.api.main import app

    package = Path(os.environ["CINEFORGE_TEST_WORLD"])
    with TestClient(app) as client:

        def post(path, **data):
            res = client.post("/api/worlds/" + path, json=data)
            assert res.status_code == 200, res.text
            return res.json()

        with package.open("rb") as stream:
            res = client.post(
                "/api/worlds/import",
                data={"name": "DXB"},
                files={"file": (package.name, stream, "application/zip")},
            )
        assert res.status_code == 200, res.text
        world = res.json()
        assert world["digest"] == V2
        clone = post("edit/" + world["id"], action="duplicate", name="Other")
        post("edit/" + clone["id"], action="rename", name="Next")
        assert (
            post("edit/" + clone["id"], action="restore", version=1)["name"] == "Other"
        )
        data = post(
            "plan",
            world=world["id"],
            text="Create a one minute aerial shot of Dubai Airport with manual weather. Add more Emirates A380 aircraft.",
            offline=True,
        )
        assert data["count"] == 1440 and len(data["planes"]) == 25
        assert sum(p["registration"] == "A6-FKF" for p in data["planes"]) == 1
        plan = data["plan"]
        plan["tracks"] = {
            "Exposure": {"keys": [[0, 0], [8, 0.3]]},
            "Clouds": {"keys": [[0, 5], [10, 80]]},
        }
        plan["weather"]["volumetric"] = True
        camera = plan["shots"][0]["camera"]
        camera["follow"] = "Z"
        camera["tracking"] = True
        camera["dof"] = True
        project = post("save", name="Director test", plan=plan)
        preset = post("save", name="Tracking", camera=camera)
        key = post("render", plan=plan, task="scene", offline=True)["id"]
        for _ in range(300):
            job = next(j for j in client.get("/api/jobs").json() if j["id"] == key)
            if job["state"] not in ("running", "queued"):
                break
            time.sleep(1)
        assert job["state"] == "complete", job
        manifest = client.get(f"/api/worlds/result/{key}/manifest").json()
        assert manifest["compiled"]["count"] == 1440
        assert sha(folder(V2) / "master.blend") == V2
        scene = DATA / "outputs" / key / "scene.blend"
        assert sha(scene) == manifest["sha256"] != V2
        # Inspect evaluated animation, not just the planner or a file extension.
        inspect = """
import bpy
s=bpy.context.scene
assert s.frame_start==0 and s.frame_end==1439 and s.render.fps==24
assert s.cycles.device=='CPU'
assert s.render.threads==2 and s.render.resolution_x==1920
assert s.camera.data.dof.use_dof
plane=next(o for o in s.objects if o.get('fleet_position')=='Z')
s.frame_set(0)
a=s.camera.matrix_world.translation.copy()
b=plane.matrix_world.translation.copy()
f=s.camera.data.dof.focus_distance
s.frame_set(720)
assert (a-s.camera.matrix_world.translation).length>50
assert (b-plane.matrix_world.translation).length>100
assert abs(s.camera.data.dof.focus_distance-f)>10
assert abs(s.view_settings.exposure-.3)<.001
assert any(o.name.startswith('Cloud bank') for o in s.objects)
"""
        subprocess.run(
            [
                BLENDER,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                str(scene),
                "--python-exit-code",
                "1",
                "--python-expr",
                inspect,
            ],
            check=True,
            timeout=180,
        )
    with TestClient(app) as client:
        index = client.get("/api/worlds").json()
        assert preset in index["presets"] and world in index["worlds"]
        assert client.get("/api/worlds/project/" + project["id"]).json() == project
