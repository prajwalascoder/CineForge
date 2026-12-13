"""Write editable projects or render the three cast portraits, using the ordinary job compiler."""

import sys
from shutil import copyfile

from engine.compositor.movie import render
from engine.core.config import DATA, ROOT
from engine.core.models import Gesture, Project, Render, Settings
from engine.director.humans import ScreenTest, case, cast
from engine.scene_compiler.plan import compile_plan


def build(portraits=False):
    folder = ROOT / "templates/phase4"
    folder.mkdir(exist_ok=True)

    def save(name, doc):
        (folder / f"{name}.json").write_text(
            doc.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )

    save("file07", case())
    for actor in cast():
        save(actor.id, actor)
        if portraits:
            request = Render(
                project=ScreenTest(character=actor, kind="portrait").build(),
                first=0,
                last=0,
            )
            segment = compile_plan(request)[0][0]
            render(request, DATA / "outputs" / f"{actor.id}-portrait.mp4", print)
            copyfile(
                DATA / "render_cache" / segment.key / "0000000.jpg",
                folder / f"{actor.id}.jpg",
            )
    actor = cast()[0]
    save("views", ScreenTest(character=actor).build())
    scenes = []
    for kind in ("run", "upstairs", "downstairs", "walk"):
        scene = ScreenTest(character=actor, kind=kind).build().scenes[0]
        scene.scene_id = kind
        if kind == "walk":
            scene.gestures = [
                Gesture(target="lead", kind="wave", start=0.55, end=2.67, blend=0.59),
                Gesture(target="lead", kind="nod", start=1, end=2.22),
            ]
        scenes.append(scene)
    save(
        "locomotion",
        Project(
            id="atlas-motion",
            name="Movement tests",
            characters=[actor],
            scenes=scenes,
            settings=Settings.preset("Preview", viewport=True),
        ),
    )


if __name__ == "__main__":
    build("--portraits" in sys.argv)
