"""Local Studio world collections, revision pinning and non-destructive edits."""

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Annotated, Literal

from fastapi import APIRouter, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import Field
from starlette.background import BackgroundTask

from engine.assets import worlds as lib
from engine.core.config import DATA
from engine.core.models import ID, Model, Name, uid
from engine.director.world import TARGETS, Camera, Plan, aliases, direct, geographic
from engine.renderer import cloud_gpu, gpu_market
from engine.scene_compiler.world_shot import compile_world

router = APIRouter(prefix="/api/worlds")


_scan_lock = Lock()


def init():
    with _scan_lock:
        _discover()


def _discover():
    inv = lib.discover()
    if not any(w["digest"] == lib.V2 for w in lib.collection("worlds")):
        for item in inv.values():
            f = Path(item["path"])
            if (
                f.name in ("DXB-CineForge.world.zip", "DXB-Shot01-V2.zip")
                and f.parent.resolve() == (DATA / "inbox").resolve()
            ):
                lib.import_world(f, "Dubai International · DXB")
                break
            if (
                DATA == lib.ROOT / "data"
                and f.name == "scene.blend"
                and f.parent.name == "reviewed"
                and lib.sha(f) == lib.V2
            ):
                lib.import_world(f, "Dubai International · DXB")
                break


@router.post("/gpu/offers")
def offers():
    return gpu_market.compare()


@router.post("/gpu/check")
def probe_worker(request: dict):
    if request.get("check") is not True:
        raise ValueError("Confirm an SSH check first")
    return cloud_gpu.probe()


@router.get("")
def index():
    inv = lib.HOME / "inventory.json"
    library = lib.collection("worlds")
    return {
        "worlds": library,
        "projects": [
            {k: v[k] for k in ("id", "revision", "name", "updated")}
            for v in lib.collection("projects")
        ],
        "presets": lib.collection("presets"),
        "assets": list(lib.load(inv).values()) if inv.exists() else [],
        "storage": str(DATA),
        "gpu_host": cloud_gpu.host(),
        "usage": sum(
            p.stat().st_size for p in (lib.HOME / "blobs").glob("*/*") if p.is_file()
        ),
        "free": shutil.disk_usage(DATA).free,
        "targets": TARGETS,
    }


@router.post("/scan")
def scan():
    init()
    return index()


@router.post("/import")
def install(
    file: UploadFile,
    name: Annotated[str, Form(min_length=1, max_length=120)],
    key: Annotated[ID | None, Form()] = None,
    redistribute: Annotated[bool, Form()] = False,
    relink: Annotated[bool, Form()] = False,
):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in (".blend", ".zip") or (file.size or 0) > 1024**3:
        raise ValueError("Choose a packed .blend or world ZIP up to 1 GiB")
    with TemporaryDirectory(dir=DATA) as temp:
        f = Path(temp) / ("incoming" + suffix)
        with f.open("wb") as dest:
            shutil.copyfileobj(file.file, dest)
        return lib.import_world(f, name, key, redistribute, relink)


@router.post("/register/{asset}")
def register(asset: ID):
    entry = lib.load(lib.HOME / "inventory.json").get(asset)
    if not entry or entry["ext"] not in (".blend", ".zip"):
        raise ValueError("Choose a packed world")
    path = Path(entry["path"])
    return lib.import_world(path, path.stem[:120])


@router.get("/library/{key}/{digest}/{part}")
def master(
    key: ID,
    digest: ID,
    part: Literal["proxy", "thumbnail", "info", "master", "export", "check"],
):
    path = lib.resolve(key, digest, part in ("check", "master", "export"))
    if part == "check":
        return {"digest": digest, "ok": True}
    if part == "info":
        return lib.load(path / "scene.json")
    if part == "proxy":
        return FileResponse(
            path / "proxy.gz",
            media_type="application/json",
            headers={"Content-Encoding": "gzip"},
        )
    if part == "thumbnail" and (path / "checks/0000.png").exists():
        return FileResponse(path / "checks/0000.png")
    if part == "master":
        return FileResponse(path / "master.blend", filename="CineForge-copy.blend")
    if part == "export":
        item = lib.record("worlds", key)
        if item["digest"] != digest:
            raise ValueError("Select current version to export")
        tmp = lib.export_world(item, DATA / "jobs" / (uid() + ".zip"))
        return FileResponse(
            tmp, filename=key + ".world.zip", background=BackgroundTask(tmp.unlink)
        )
    raise HTTPException(404)


class Operation(Model):
    action: Literal["rename", "duplicate", "restore", "reveal"]
    name: Name | None = None
    version: int = 1


@router.post("/edit/{key}")
def edit(key: ID, op: Operation):
    item = (
        lib.version("worlds", key, op.version)
        if op.action == "restore"
        else lib.record("worlds", key)
    )
    if op.action == "reveal":
        directory = lib.resolve(key, item["digest"])
        if sys.platform == "win32":
            os.startfile(directory)
        else:
            subprocess.Popen(
                ["open" if sys.platform == "darwin" else "xdg-open", str(directory)]
            )
        return {"path": str(directory)}
    return lib.revise(
        "worlds",
        op.name or item["name"],
        {k: item[k] for k in ("digest", "kind", "redistribute", "bytes")},
        None if op.action == "duplicate" else key,
    )


class Direction(Model):
    world: ID | None = None
    plan: Plan | None = None
    text: str = Field(default="", max_length=100000)
    index: int = 0
    offline: bool = False
    refresh: bool = False
    coordinates: tuple[float, float] | None = None


@router.post("/plan")
def direct_shot(request: Direction):
    p = request.plan
    wants_dxb = aliases(request.text)
    if p is None:
        options = lib.collection("worlds")
        item = next(
            (
                o
                for o in options
                if (
                    o["kind"] == "dxb"
                    if wants_dxb
                    else request.world is None or o["id"] == request.world
                )
            ),
            None,
        )
        if not item:
            raise ValueError("Import the matching world first")
        p = Plan(world=item["id"], digest=item["digest"])
        summary = lib.load(lib.resolve(p.world, p.digest) / "scene.json")
        if item["kind"] == "custom":
            p.shots[0].camera.position = tuple(summary["camera"])
            p.shots[0].camera.tracking = True
    if (
        wants_dxb
        and lib.load(lib.resolve(p.world, p.digest) / "scene.json")["kind"] != "dxb"
    ):
        raise ValueError("Select Dubai International first")
    if request.text:
        p = direct(p, request.text, request.index)
    if request.coordinates:
        if not 0 <= request.index < len(p.shots):
            raise ValueError("Invalid shot")
        c = p.shots[request.index].camera
        c.position = (*geographic(p, *request.coordinates), c.position[2])
        p = Plan.model_validate(p.model_dump())
    return dict(plan=p, **compile_world(p, request.offline, request.refresh))


class Save(Model):
    name: Name
    id: ID | None = None
    revision: int | None = None
    plan: Plan | None = None
    camera: Camera | None = None


@router.post("/save")
def save(r: Save):
    if r.plan:
        lib.resolve(r.plan.world, r.plan.digest)
        return lib.revise(
            "projects",
            r.name,
            {"plan": r.plan.model_dump(mode="json")},
            r.id,
            r.revision,
        )
    if r.camera:
        return lib.revise(
            "presets", r.name, {"camera": r.camera.model_dump()}, r.id, r.revision
        )
    raise ValueError("Missing project or camera")


@router.get("/project/{key}")
def project(key: ID, revision: int | None = None):
    return (
        lib.version("projects", key, revision)
        if revision
        else lib.record("projects", key)
    )


@router.get("/result/{key}/{part}")
def result(key: ID, part: Literal["scene", "media", "manifest", "frames", "log"]):
    root = DATA / "outputs" / key
    if not key.startswith("world_") or not (root / "manifest.json").exists():
        raise HTTPException(404)
    info = lib.load(root / "manifest.json")
    if part == "frames":
        temp = DATA / "jobs" / (uid() + ".zip")
        with zipfile.ZipFile(temp, "w") as z:
            for f in sorted((root / "frames").glob("*"), key=lambda f: f.name):
                if f.suffix in (".png", ".exr") and f.with_suffix(".sha").exists():
                    z.write(f, f.name)
            z.write(root / "manifest.json", "manifest.json")
        return FileResponse(
            temp, filename=key + ".zip", background=BackgroundTask(temp.unlink)
        )
    if part == "media":
        if "output" not in info:
            raise HTTPException(404)
        path = root / info["output"]
        if (
            not path.is_relative_to(root)
            or not path.exists()
            or lib.sha(path) != info["sha256"]
        ):
            raise HTTPException(409, "Changed media")
    else:
        path = (
            root
            / {
                "scene": "scene.blend",
                "manifest": "manifest.json",
                "log": "blender.log",
            }[part]
        )
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(
        path,
        headers={"Cache-Control": "no-store"},
        filename=key + path.suffix if part == "scene" else None,
    )
