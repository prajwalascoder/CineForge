"""Explicit opt-in, manifest-based download of reviewed CC0 glTF models."""

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from engine.assets.library import LIB, ingest
from engine.assets.models import embed_gltf
from engine.core.config import ROOT


def acquire(key, offline=None):
    entry = json.loads((ROOT / "assets/licences.json").read_text())[key]
    if entry["license"] != "CC0-1.0" or entry["commercial_use"] != "allowed":
        raise ValueError("Review licence before acquisition")
    resources = {}
    folder = LIB / "downloads" / key
    folder.mkdir(exist_ok=True, parents=True)
    for name, item in entry["files"].items():
        path = folder / item["sha256"]
        if path.exists():
            raw = path.read_bytes()
        elif offline:
            raw = (Path(offline) / name).read_bytes()
        else:
            req = Request(item["url"], headers={"User-Agent": "CineForgeStudio/0.2"})
            with urlopen(req, timeout=60) as stream:
                raw = stream.read(item["bytes"] + 1)
        if hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError("Unrecognized file version " + name)
        if not path.exists():
            path.write_bytes(raw)
        resources[name] = raw
    packed = embed_gltf(json.loads(resources.pop("lamp.gltf")), resources)
    return ingest(
        BytesIO(packed),
        key + ".gltf",
        entry["license"],
        entry["source"],
        ["office", "lamp", "CC0"],
        "allowed",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("asset", choices=["desk_lamp_arm_01"])
    ap.add_argument("--from-folder")
    args = ap.parse_args()
    print(acquire(args.asset, args.from_folder).model_dump_json(indent=2))
