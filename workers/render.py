"""Run on a local or remote render machine with access to trusted job packages."""

import argparse
import shutil
import time
import uuid
import zipfile
from pathlib import Path


def unpack(path):
    from engine.assets import library
    from engine.core.models import Asset, Project

    library.seed()
    with zipfile.ZipFile(path) as archive:
        p = Project.model_validate_json(archive.read("project.json"))
        for entry in archive.namelist():
            if not entry.startswith("assets/") or not entry.endswith(".json"):
                continue
            a = Asset.model_validate_json(archive.read(entry))
            if a.id in library.BUILTIN:
                if library.sha(library.BUILTIN[a.id]) != a.checksum:
                    raise ValueError("Sample version mismatch")
                continue
            ext = Path(a.location).suffix
            if a.location != a.id + ext or library.TYPES.get(ext[1:]) != a.category:
                raise ValueError("Unexpected asset path")
            target = library.LIB / a.location
            if target.exists() and library.sha(target) != a.checksum:
                raise ValueError("Asset conflict")
            tmp = library.LIB / (uuid.uuid4().hex + ".tmp")
            try:
                with (
                    archive.open("assets/" + a.location) as source,
                    tmp.open("wb") as dest,
                ):
                    shutil.copyfileobj(source, dest)
                if library.sha(tmp) != a.checksum:
                    raise ValueError("Checksum mismatch")
                tmp.replace(target)
                library.save(
                    library.inspect(
                        target,
                        a.id,
                        a.name,
                        a.license,
                        a.source,
                        a.tags,
                        a.commercial_use,
                        a.up_axis,
                    )
                )
            finally:
                tmp.unlink(missing_ok=True)
    library.dependencies(p)
    return p


def process(path, output, profile=None):
    from engine.compositor.movie import render
    from engine.core.models import Render

    p = unpack(path)
    if profile:
        p.settings.profile = profile
    render(
        Render(project=p), output, lambda pct, msg: print(f"{pct}% {msg}", flush=True)
    )


def watch(folder, profile):
    folder.mkdir(exist_ok=True, parents=True)
    while True:
        for item in folder.glob("*.ready.zip"):
            name = item.name[:-10]
            claim = folder / (name + ".working.zip")
            if claim.exists():
                continue
            try:
                item.rename(claim)
            except FileNotFoundError:
                continue
            try:
                process(claim, folder / (name + ".mp4"), profile)
                claim.replace(folder / (name + ".done.zip"))
            except Exception as e:  # noqa: BLE001 - quarantine failed packages
                (folder / (name + ".error.txt")).write_text(str(e), encoding="utf8")
                claim.replace(folder / (name + ".failed.zip"))
        time.sleep(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", nargs="?", type=Path)
    parser.add_argument("--watch", action="store_true")
    parser.add_argument(
        "--profile", choices=["Preview", "720p", "1080p", "1440p", "4K"]
    )
    args = parser.parse_args()
    if args.watch:
        watch(args.input, args.profile)
    elif args.output:
        process(args.input, args.output, args.profile)
    else:
        parser.error("Output filename required")
