"""Register an existing, locally reviewed CC0 map set for a diagnostic cave project."""

import argparse
import json
from pathlib import Path

from engine.assets import library
from engine.assets.materials import TERRAIN_ROLES, import_materials, verify_maps
from engine.core.models import Project


def verified_map(file):
    catalogue = Path(__file__).resolve().parents[1] / "assets/phase76-materials.json"
    data = json.loads(catalogue.read_text())
    records = {item["name"]: item for item in data}
    meta = records[file.name]
    if (
        meta["license"] != "CC0-1.0"
        or library.sha(file) != meta["sha256"]
        or file.stat().st_size != meta["bytes"]
    ):
        raise ValueError(f"Review the terms and bytes of {file.name}.")
    return meta


def bind(folder, project, out):
    scene = project.scenes[0]
    if scene.environment.preset != "cave" or scene.film is None:
        raise ValueError("Select an illustrative cave project with a film profile.")
    library.seed()
    resolution = {}
    rights = []
    roles = ("rock", "mud")
    checked = verify_maps(folder, roles, TERRAIN_ROLES)
    surfaces = import_materials(folder, roles, TERRAIN_ROLES)
    scene.film.surfaces.update(surfaces)
    for item in checked:
        key, role = item.material, item.role
        asset_id = surfaces[key].maps[role]
        asset, file = library.fetch(asset_id)
        if (
            asset.checksum != item.record.sha256
            or library.sha(file) != item.record.sha256
        ):
            raise ValueError(f"Stored material changed for {key} {role}")
        resolution.setdefault(key, {})[role] = str(file.resolve())
        rights.append(
            {**item.record.model_dump(mode="json"), "role": role, "asset": asset_id}
        )
    out.mkdir(exist_ok=True, parents=True)
    (out / "terrain_maps.json").write_text(json.dumps(resolution, indent=2))
    (out / "credits.json").write_text(json.dumps(rights, indent=2))
    (out / "project.json").write_text(project.model_dump_json(indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("maps", type=Path)
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    bind(args.maps, Project.model_validate_json(args.project.read_bytes()), args.output)
