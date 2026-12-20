"""Record a free local model's rights and build opt-in metric static proxies."""

import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from engine.assets.library import fetch, ingest, sha
from engine.core.config import BLENDER, DATA, ROOT


def register(args):
    path = args.model
    if path.suffix.lower() not in {
        ".blend",
        ".glb",
        ".gltf",
        ".fbx",
        ".dae",
        ".obj",
        ".zip",
    }:
        raise ValueError("Unsupported model")
    if args.span is not None and not 0.001 <= args.span <= 5000:
        raise ValueError("Supply a positive longest real-world extent in metres")
    with path.open("rb") as f:
        asset = ingest(
            f, path.name, args.licence, args.source, ["site"], args.rights, args.axis
        )
    asset, stored = fetch(asset.id)
    if (asset.source, asset.license, asset.commercial_use, asset.up_axis) != (
        args.source,
        args.licence,
        args.rights,
        args.axis,
    ):
        raise ValueError(
            f"Duplicate asset {asset.id} has different rights or orientation. Review it in the library."
        )
    if asset.category != "model" or sha(stored) != asset.checksum:
        raise ValueError("Expected a verified library model")
    record = {
        **asset.model_dump(),
        "creator": args.creator,
        "download_url": args.download_url,
        "attribution": args.attribution,
        "validation": "inspected, review required",
    }
    output = DATA / "locations" / "assets" / asset.id
    output.mkdir(parents=True, exist_ok=True)
    info = output / "record.json"
    if info.exists():
        previous = json.loads(info.read_text(encoding="utf8"))
        if any(
            previous.get(k) != record[k]
            for k in ("creator", "download_url", "attribution")
        ):
            raise ValueError("Conflicting provenance for existing asset")
        if previous.get("span_m") is not None:
            if args.span not in (None, previous["span_m"]):
                raise ValueError("Existing metric proxy uses a different scale")
            if all((output / f"{key}.blend").exists() for key in ("mid", "far")):
                return output
    if args.span is not None:
        if asset.bones or asset.animations or asset.shape_keys:
            raise ValueError("Static proxies cannot preserve a rig or animation")
        with TemporaryDirectory(dir=output) as folder:
            tmp = Path(folder)
            subprocess.run(
                [
                    BLENDER,
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(ROOT / "engine/renderer/stage/static_lod.py"),
                    "--",
                    str(stored),
                    asset.up_axis,
                    str(args.span),
                    folder,
                ],
                check=True,
            )
            record["levels"] = json.loads((tmp / "levels.json").read_text())
            record["span_m"] = args.span
            for key in ("mid", "far"):
                (tmp / f"{key}.blend").replace(output / f"{key}.blend")
    info.write_text(json.dumps(record, indent=2), encoding="utf8")
    (output / "credit.txt").write_text(
        f"{asset.name} — {args.creator} · {asset.license} · {asset.source}\n{args.attribution}\n",
        encoding="utf8",
    )
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    for key in ("creator", "source", "licence", "download-url", "attribution"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument(
        "--rights", choices=("allowed", "restricted", "unknown"), default="unknown"
    )
    parser.add_argument("--axis", choices=("Y", "Z", "AUTO"), default="AUTO")
    parser.add_argument(
        "--span",
        type=float,
        help="Generate static LODs with this longest extent in metres",
    )
    print(register(parser.parse_args()))


if __name__ == "__main__":
    main()
