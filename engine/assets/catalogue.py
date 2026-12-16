"""Derive the reusable catalogue from saved revisions. No duplicate geometry database."""

import json
from hashlib import sha256

from engine.assets import library
from engine.assets.resolver import PROCEDURAL
from engine.renderer.stage.recipes import RECIPES


def recipe(asset, parameters, color, seed, scale):
    spec = RECIPES.get(asset)
    values = {
        "generator": asset,
        "version": spec.version if spec else 1,
        "subject": spec.subject if spec else asset.removeprefix("cf_"),
        "material": spec.material if spec else color,
        "color": color,
        "parameters": spec.validate(parameters) if spec else {},
        "channels": list(spec.channels) if spec else [],
        "scale": scale,
        "seed": seed,
        "licence": "Original procedural work",
    }
    values["checksum"] = sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
    return values


def catalogue(revisions):
    assets = {}
    for a in library.records():
        _, path = library.fetch(a.id)
        assets[a.id] = {
            "id": a.id,
            "name": a.name,
            "category": a.category,
            "bytes": path.stat().st_size if path.is_file() else 0,
            "missing": not path.is_file(),
            "dependencies": a.dependencies,
            "projects": set(),
        }
    generated = {}
    for row in revisions:
        doc = json.loads(row["body"])
        music = doc.get("timeline", {}).get("music")
        if music in assets:
            assets[music]["projects"].add(row["id"])
        for scene in doc["scenes"]:
            for obj in scene.get("objects", []):
                asset = obj["asset_id"]
                if asset in PROCEDURAL:
                    r = recipe(
                        asset,
                        obj.get("parameters", {}),
                        obj.get("color"),
                        scene.get("seed", 42),
                        obj.get("scale", 1),
                    )
                    key = r["checksum"]
                    generated.setdefault(key, {**r, "projects": set()})["projects"].add(
                        row["id"]
                    )
                layers = (obj.get("motion") or {}).get("layers", [])
                for k in [asset, obj.get("clip_id"), *(layer["clip_id"] for layer in layers)]:
                    if k in assets:
                        assets[k]["projects"].add(row["id"])
            surface_maps = [
                k
                for surface in (scene.get("film") or {}).get("surfaces", {}).values()
                for k in surface.get("maps", {}).values()
            ]
            for k in (
                *surface_maps,
                *(scene.get("projection") or {}).get("images", []),
                (scene.get("direction") or {}).get("depth_mask"),
                scene.get("asset_id"),
                scene.get("voice"),
                (scene.get("environment") or {}).get("hdri"),
            ):
                if k in assets:
                    assets[k]["projects"].add(row["id"])
    # A dependency belongs to every project that used its parent, transitively.
    pending = [k for k, v in assets.items() if v["projects"]]
    while pending:
        asset = assets[pending.pop()]
        for key in asset["dependencies"]:
            if key in assets and not asset["projects"] <= assets[key]["projects"]:
                assets[key]["projects"].update(asset["projects"])
                pending.append(key)
    for item in [*assets.values(), *generated.values()]:
        item["projects"] = sorted(item["projects"])
    for a in assets.values():
        a["missing_dependencies"] = [
            k for k in a["dependencies"] if k not in assets or assets[k]["missing"]
        ]
    return {
        "generated": list(generated.values()),
        "assets": list(assets.values()),
        "asset_bytes": sum(a["bytes"] for a in assets.values()),
    }
