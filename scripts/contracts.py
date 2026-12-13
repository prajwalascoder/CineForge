"""Generate public contracts and standalone editable examples."""

import json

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
from engine.director.offline import example
from engine.director.story import Story

for model in (Project, Render, Scene, Character, Asset, Story):
    (ROOT / "schemas" / (model.__name__.lower() + ".schema.json")).write_text(
        json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8"
    )
p = example()
p.settings.profile = "720p"
(ROOT / "templates/flight.json").write_text(
    p.model_dump_json(indent=2) + "\n", encoding="utf-8"
)
p = Project(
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
