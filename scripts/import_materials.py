"""Check or register an offline material selection in the local CineForge library."""

import argparse
import json
from pathlib import Path

from engine.assets.materials import PACKS, TERRAIN_ROLES, import_materials, verify_maps


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "folder", type=Path, help="Folder containing the reviewed 1K JPEGs."
    )
    parser.add_argument(
        "materials",
        nargs="*",
        help=f"Optional selection from {', '.join(PACKS)} or Poly Haven slugs.",
    )
    parser.add_argument(
        "--terrain",
        action="store_true",
        help="Use just the six cave maps for rock and mud.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate and list sources without registering assets.",
    )
    args = parser.parse_args(argv)
    if args.terrain and args.materials:
        parser.error("Use either --terrain or a material selection.")
    names = ("mud", "rock") if args.terrain else args.materials or None
    roles = TERRAIN_ROLES if args.terrain else None
    try:
        if args.check:
            result = {
                "maps": [
                    dict(
                        item.record.model_dump(),
                        material=item.material,
                        role=item.role,
                        encoding=item.encoding,
                        profile=item.profile or None,
                        color_space=item.color_space,
                        dimensions=[1024, 1024],
                    )
                    for item in verify_maps(args.folder, names, roles)
                ]
            }
        else:
            surfaces = import_materials(args.folder, names, roles)
            result = {
                "surfaces": {name: surface.maps for name, surface in surfaces.items()}
            }
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
