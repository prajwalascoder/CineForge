import json
import re

from engine.core.config import ROOT
from engine.core.models import (
    Camera,
    Character,
    Lighting,
    Project,
    Scene,
    Timeline,
)


def example():
    scenes = []
    for key, title, duration, words, motion, light in json.loads(
        (ROOT / "templates/alpine.json").read_text()
    ):
        scenes.append(
            Scene(
                scene_id=key,
                title=title,
                duration_seconds=duration,
                asset_id=key,
                narration=words,
                voice=key + "-vo",
                camera=Camera(preset=motion),
                lighting=Lighting(preset=light),
            )
        )
    return Project(
        id="alpine-flight",
        name="The Alpine Crossing",
        scenes=scenes,
        script="\n\n".join(s.narration for s in scenes),
        timeline=Timeline(music="horizon"),
        characters=[Character(id="pilot", name="Pilot", hat=True)],
    )


def direct(script):
    scenes = []
    chapter = ""
    for line in script.splitlines():
        if line.startswith("#"):
            chapter = line.strip("# ")
            continue
        if not line.strip():
            continue
        media = next(
            (
                key
                for key, pattern in [
                    ("cockpit", "cockpit|pilot"),
                    ("runway", "land(ing)?|runway"),
                    ("airport", "departure|airport"),
                    ("storm", "storm|turbulence"),
                    ("engine", "engine"),
                    ("mountains", "mountain|peak"),
                    ("alpine", "flight|aircraft|jet|plane"),
                ]
                if re.search(r"\b(" + pattern + r")\b", line, re.IGNORECASE)
            ),
            None,
        )
        title = " ".join(line.split()[:6])[:100]
        scenes.append(
            Scene(
                title=title,
                chapter=chapter,
                narration=line,
                template="photo" if media else "title",
                asset_id=media,
                duration_seconds=min(
                    1800, max(3, round(len(line.split()) / 2.4 + 0.6, 1))
                ),
                camera=Camera(
                    preset="Dolly in" if len(scenes) % 2 else "Tracking shot"
                ),
            )
        )
    if not scenes:
        raise ValueError("Write a line of narration for each scene")
    return scenes
