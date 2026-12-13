"""Generate public contracts and standalone editable examples."""

import json
import sys

from engine.core.config import ROOT
from engine.core.models import (
    Asset,
    Character,
    Environment,
    Project,
    Render,
    Scene,
    Settings,
)
from engine.core.semantic import Board
from engine.director.offline import example
from engine.director.story import Story

for model in (Project, Render, Scene, Character, Asset, Story, Board):
    (ROOT / "schemas" / (model.__name__.lower() + ".schema.json")).write_text(
        json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8"
    )
if __name__ == "__main__" and "--schemas-only" in sys.argv:
    sys.exit(0)

p = example()
p.settings.profile = "720p"
(ROOT / "templates/flight.json").write_text(
    p.model_dump_json(indent=2) + "\n", encoding="utf-8"
)
p = Project(
    id="e938e2e2237b4c7b8e94624887ce3f3a",
    name="3D blocking tests",
    settings=Settings(profile="Preview", fps=12, samples=2),
    scenes=[
        Scene(
            scene_id=t,
            template=t,
            title=t,
            asset_id=None,
            duration_seconds=0.5,
            environment=Environment(preset=e),
        )
        for t, e in [
            ("aircraft", "mountains"),
            ("character", "office"),
            ("vehicle", "road"),
        ]
    ],
)
(ROOT / "templates/blocking.json").write_text(
    p.model_dump_json(indent=2) + "\n", encoding="utf-8"
)
