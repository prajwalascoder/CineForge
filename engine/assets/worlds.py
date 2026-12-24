"""Append-only world library. Blobs are immutable, projects pin their digest."""

import json
import os
import re
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from zipfile import BadZipFile, ZipFile

from engine.assets.library import sha
from engine.core.config import BLENDER, DATA, ROOT
from engine.core.models import uid

HOME = DATA / "worlds"
LOCK = RLock()
V2 = "4451d27568bb9d98f0ba82b8dd5923ea07c39f562ce0e7efba61a85b0938c499"
V2_NAME = "DXB_Aerial_Shot_01_V2.blend"
SIDECARS = ("Assets.md", "sources.json", "fleet.json", "approach.gz", "checks/0000.png")
V2_FILES = {
    "Assets.md": "62886b6451129c20c8e7cbf860e4537659c0fcddba3173e1ee4f4b1e5e8087d4",
    "sources.json": "d72b4f47bff6c4e483ddec2bb7b3c257c48b7636f455c9cc76535803997c3f29",
    "fleet.json": "5bb9dc780c3e9f0350c04afe6e8566600fa732f8cc4d15cb7be08f7d7d860dc8",
    "approach.gz": "32580a6b029d56be250f87cfea1be463ba31fb4858638050c7a6ce9d48552fd3",
    "checks/0000.png": "1bf715f949846a31fafc30ae0468112e5279afd0be922f8d26a5f2f41fc10fc0",
}
EXT = {
    ".blend",
    ".fbx",
    ".obj",
    ".glb",
    ".gltf",
    ".dae",
    ".bvh",
    ".hdr",
    ".exr",
    ".jpg",
    ".png",
    ".geojson",
    ".gz",
    ".osm",
    ".hgt",
    ".tif",
    ".pbf",
}


def stamp():
    return datetime.now(UTC).isoformat()


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix("." + uid() + ".tmp")
    tmp.write_text(json.dumps(obj, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def folder(digest):
    if not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("Invalid world digest")
    return HOME / "blobs" / digest


def collection(name):
    return sorted(
        (load(f) for f in (HOME / name).glob("*.json")),
        key=lambda r: r["updated"],
        reverse=True,
    )


def record(kind, key):
    if not re.fullmatch("[a-zA-Z0-9_-]{1,80}", key):
        raise ValueError("Invalid identifier")
    path = HOME / kind / (key + ".json")
    if not path.exists():
        raise ValueError("Unknown " + kind)
    return load(path)


def revise(kind, name, payload, key=None, revision=None):
    with LOCK:
        key = key or uid()
        path = HOME / kind / (key + ".json")
        old = record(kind, key) if path.exists() else {"id": key, "revision": 0}
        if revision is not None and old["revision"] != revision:
            raise ValueError("Newer revision on disk. Reload before editing.")
        if not name.strip() or len(name) > 120:
            raise ValueError("Choose a name up to 120 characters")
        item = dict(
            id=key,
            revision=old["revision"] + 1,
            name=name.strip(),
            updated=stamp(),
            **payload,
        )
        save(HOME / "versions" / kind / key / f"{item['revision']}.json", item)
        save(path, item)
        return item


def version(kind, key, n):
    current = record(kind, key)
    if not 1 <= n <= current["revision"]:
        raise ValueError("Missing revision")
    return load(HOME / "versions" / kind / key / f"{n}.json")


def resolve(key, digest, verify=False):
    item = record("worlds", key)
    if item["digest"] != digest and not any(
        version("worlds", key, n)["digest"] == digest
        for n in range(1, item["revision"])
    ):
        raise ValueError("World revision mismatch")
    p = folder(digest)
    if not (p / "master.blend").exists():
        raise ValueError("Missing master. Relink the original file.")
    if verify:
        for name, expected in load(p / "integrity.json").items():
            if (
                name not in (*SIDECARS, "master.blend", "proxy.gz", "scene.json")
                or not (p / name).is_file()
                or sha(p / name) != expected
            ):
                raise ValueError(
                    "Integrity error in " + name + ". Relink the original package."
                )
    return p


def import_world(path, name, key=None, redistribute=False, relink=False):
    if not BLENDER:
        raise ValueError("Install Blender 4.5 LTS or set BLENDER_BIN")
    root = HOME / "blobs"
    root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root) as work:
        temp = Path(work)
        master = temp / "master.blend"
        if path.suffix.lower() == ".zip":
            try:
                with ZipFile(path) as z:
                    src = V2_NAME if V2_NAME in z.namelist() else "master.blend"
                    for member in (src, *SIDECARS):
                        if member not in z.namelist():
                            continue
                        if z.getinfo(member).file_size > 1024**3:
                            raise ValueError("Oversized world package member")
                        dest = master if member == src else temp / member
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        with z.open(member) as f, dest.open("wb") as out:
                            shutil.copyfileobj(f, out)
            except BadZipFile as exc:
                raise ValueError("Invalid world archive") from exc
        else:
            shutil.copyfile(path, master)
        if not master.exists():
            raise ValueError("Expected a packed master.blend or Shot 01 V2 package")
        digest = sha(master)
        dst = folder(digest)
        if relink and (not key or record("worlds", key)["digest"] != digest):
            raise ValueError(
                "Relink requires the exact master. Choose Update for a new version."
            )
        # A raw master may have been discovered before the migration ZIP.
        # Enrich that library entry without losing verified survey or credit files.
        repair = relink
        if digest == V2:
            for member, expected in V2_FILES.items():
                source, prior = temp / member, dst / member
                if source.exists():
                    if sha(source) != expected:
                        raise ValueError(f"DXB V2 package mismatch in {member}")
                    repair |= dst.exists() and not prior.exists()
                elif prior.is_file() and sha(prior) == expected:
                    source.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(prior, source)
        elif (temp / "approach.gz").exists() and sha(temp / "approach.gz") != V2_FILES[
            "approach.gz"
        ]:
            raise ValueError("Unsupported airport route database")
        if not dst.exists() or repair:
            probe = ROOT / "engine/renderer/stage/world_proxy.py"
            with (temp / "inspection.log").open("w") as log:
                result = subprocess.run(
                    [
                        BLENDER,
                        "-b",
                        "--factory-startup",
                        "--disable-autoexec",
                        str(master),
                        "--python-exit-code",
                        "1",
                        "-t",
                        "2",
                        "-P",
                        str(probe),
                        "--",
                        str(temp),
                    ],
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=300,
                    check=False,
                )
            if result.returncode or not (temp / "scene.json").exists():
                raise ValueError(
                    "Blender inspection failed. "
                    + (temp / "inspection.log").read_text(errors="replace")[-450:]
                )
            files = {
                m: sha(temp / m)
                for m in ("master.blend", "scene.json", "proxy.gz", *SIDECARS)
                if (temp / m).is_file()
            }
            save(temp / "integrity.json", files)
            with LOCK:
                if dst.exists() and repair:
                    # Repair matching files only. Never replace a changed master in place.
                    backup = HOME / "backups" / uid()
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    dst.rename(backup)
                    try:
                        temp.rename(dst)
                    except OSError:
                        backup.rename(dst)
                        raise
                if not dst.exists():
                    temp.rename(dst)
        meta = load(dst / "scene.json")
        return revise(
            "worlds",
            name,
            {
                "digest": digest,
                "kind": meta["kind"],
                "redistribute": redistribute or digest == V2,
                "bytes": sum(f.stat().st_size for f in dst.rglob("*") if f.is_file()),
            },
            key,
        )


def export_world(item, dest):
    p = resolve(item["id"], item["digest"], True)
    if not item["redistribute"]:
        raise ValueError("Redistribution rights not confirmed")
    if item["digest"] == V2 and not all((p / m).exists() for m in SIDECARS[:4]):
        raise ValueError("Relink the complete V2 archive for attribution and data")
    with ZipFile(dest, "w") as z:
        for name in ("master.blend", *SIDECARS):
            if (p / name).is_file():
                z.write(p / name, name)
        z.writestr("world.json", json.dumps(item))
    return dest


def discover():
    """Index by reference. Do not open arbitrary newly found Blender files."""
    roots = [
        DATA / "library",
        DATA / "locations",
        DATA / "outputs",
        DATA / "render_cache",
        ROOT / "assets",
        ROOT / "scratch-outputs",
        DATA / "inbox",
    ]
    roots.extend(
        Path(p).expanduser()
        for p in os.environ.get("CINEFORGE_WORLD_DIRS", "").split(os.pathsep)
        if p
    )
    found = {}
    for root in roots:
        if not root.is_dir():
            continue
        for f in root.rglob("*"):
            if (
                not f.is_file()
                or f.is_symlink()
                or f.suffix.lower() not in EXT | {".zip"}
            ):
                continue
            if f.is_relative_to(HOME) or ("frames" in f.parts and f.stem.isdigit()):
                continue
            if f.suffix.lower() in {".png", ".jpg", ".exr"} and f.stem.isdigit():
                continue
            import hashlib

            key = hashlib.sha256(str(f.resolve()).encode()).hexdigest()[:24]
            found[key] = {
                "id": key,
                "name": f.name,
                "path": str(f.resolve()),
                "bytes": f.stat().st_size,
                "ext": f.suffix.lower(),
            }
    save(HOME / "inventory.json", found)
    return found
