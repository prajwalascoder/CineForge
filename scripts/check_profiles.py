"""Optional longer encode and resolution checks. Supply a scratch output directory."""

import argparse
from pathlib import Path

from engine.assets.library import seed
from engine.compositor.movie import render
from engine.core.models import Project, Render, Scene, Settings
from engine.director.offline import example


def main(folder):
    seed()
    folder.mkdir(exist_ok=True, parents=True)
    p = example()
    p.settings = Settings(profile="Preview", fps=12)
    p.scenes = [
        s.model_copy(update={"scene_id": f"{i}_{s.scene_id}"})
        for i in range(15)
        for s in p.scenes
    ]
    render(Render(project=p), folder / "duration-test.mp4", print)
    for profile in ["720p", "1080p", "1440p", "4K"]:
        for portrait in (True, False):
            current = Project(
                name="Profile test",
                scenes=[Scene(title="Profile", duration_seconds=0.125)],
                settings=Settings(profile=profile, vertical=portrait),
            )
            render(
                Render(project=current),
                folder
                / (profile + ("-portrait" if portrait else "-landscape") + ".mp4"),
                print,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
