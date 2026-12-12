"""Opt-in script suggestions. Neither credentials nor endpoints come from project data."""

import json
import os
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field

from engine.core.models import Camera, Light, Lighting, Motion, Name, Scene


class Suggestion(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    title: Name
    narration: str = Field(max_length=10000)
    purpose: str = Field(max_length=1000)
    duration: float = Field(ge=0.5, le=1800)
    visual: Literal[
        "alpine",
        "airport",
        "cockpit",
        "mountains",
        "engine",
        "storm",
        "runway",
        "title",
        "aircraft",
        "character",
        "vehicle",
    ]
    camera: Motion
    lighting: Light


class Storyboard(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenes: list[Suggestion] = Field(min_length=1, max_length=300)


def configured():
    return bool(
        os.getenv("CINEFORGE_DIRECTOR_URL") and os.getenv("CINEFORGE_DIRECTOR_MODEL")
    )


def suggestions(script):
    if not configured():
        raise ValueError("Configure a director endpoint and model before use.")
    if not script.strip():
        raise ValueError("Add a script first")
    system = (
        "Suggest an illustrative storyboard. Preserve narration verbatim. Do not invent historical details, sources, dialogue or conclusions. Return only JSON matching this schema. "
        + json.dumps(Storyboard.model_json_schema())
    )
    key = os.getenv("CINEFORGE_DIRECTOR_KEY")
    headers = {"Authorization": "Bearer " + key} if key else {}
    try:
        response = httpx.post(
            os.environ["CINEFORGE_DIRECTOR_URL"],
            headers=headers,
            json={
                "model": os.environ["CINEFORGE_DIRECTOR_MODEL"],
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": script},
                ],
            },
            timeout=90,
        )
        response.raise_for_status()
        board = Storyboard.model_validate_json(
            response.json()["choices"][0]["message"]["content"]
        )
    except (KeyError, IndexError, TypeError, ValueError, httpx.HTTPError) as e:
        raise ValueError(
            "Director response unavailable or invalid. No scenes changed."
        ) from e
    result = []
    for row in board.scenes:
        procedural = row.visual in ("title", "aircraft", "character", "vehicle")
        result.append(
            Scene(
                title=row.title,
                narration=row.narration,
                purpose=row.purpose,
                duration_seconds=row.duration,
                template=row.visual if procedural else "photo",
                asset_id=None if procedural else row.visual,
                camera=Camera(preset=row.camera),
                lighting=Lighting(preset=row.lighting),
            )
        )
    return result
