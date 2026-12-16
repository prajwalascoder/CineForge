"""Short, continuous, explicitly illustrative regression ranges across stages."""

import argparse
from pathlib import Path

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core.config import ROOT
from engine.core.models import Camera, Project, Render, Settings, Shot
from engine.director.interpret import Brief
from engine.director.universal import propose


def samples():
    templates = ROOT / "templates"
    traffic = Brief(
        prompt="A city street with moving traffic.", duration=4, quality="cycles"
    )
    landscape = Brief.model_validate_json(
        (templates / "phase75/highlands.json").read_bytes()
    )
    landscape.world.detail = "proxy"
    for name, brief in (
        ("street", traffic),
        ("landscape", landscape),
        ("passage", landscape),
    ):
        proposal = propose(brief)
        if not proposal.project:
            raise ValueError(proposal.checks)
        p = proposal.project
        s = p.scenes[0]
        if name == "passage":
            s.world.vista = False
            s.title = "Flooded passage · fictional terrain"
            s.camera = Camera(
                target="survey",
                position=(2.61, -1.22, 2.62),
                end_position=(4.4, -0.91, 2.22),
                offset=(8, 1.22, 2.42),
                end_offset=(9, 1.45, 1.9),
                follow=False,
                focal_length_mm=23,
            )
            s.shots = [Shot(start=0, camera=s.camera)]
        if name != "street":
            p.name = s.title = "Illustrative " + name
            s.purpose = s.title
            s.overlay = ""
            s.direction = None
            s.objects[0].position = (0, 0, 0)
            s.world.objects[0].position = (0, 0, 0)
            s.tracks = []
        yield name, p, 0
    for name, file, first in (
        ("industrial", "phase3/C", 12),
        ("document", "phase4/file07", 181),
    ):
        yield (
            name,
            Project.model_validate_json((templates / (file + ".json")).read_bytes()),
            first,
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--only", nargs="+")
    cli.add_argument("--frames", type=int, default=12)
    cli.add_argument("--plan", action="store_true")
    args = cli.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    seed()
    for name, p, first in samples():
        if args.only and name not in args.only:
            continue
        p.settings = Settings.preset(
            "Preview", fps=12, samples=2, backend="CPU", lod="proxy"
        )
        p = Project.model_validate_json(p.model_dump_json())
        r = Render(project=p, first=first, last=first + args.frames - 1)
        (args.folder / (name + ".json")).write_text(
            r.model_dump_json(indent=2), encoding="utf8"
        )
        if not args.plan:
            render(
                r,
                args.folder / (name + ".mp4"),
                lambda *msg, name=name: print(name, *msg, flush=True),
            )


if __name__ == "__main__":
    main()
