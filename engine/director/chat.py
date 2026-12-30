"""Lensborne's offline intent model and optional explicitly selected JSON provider."""

import itertools
import os
import re
from functools import lru_cache
from typing import Literal

import httpx
import numpy as np
from pydantic import BaseModel, ConfigDict

from engine.director.provider import configured


class Intent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    camera: (
        Literal["approach", "rise", "static", "orbit", "backward", "forward"] | None
    ) = None
    light: Literal["morning", "night", "midday", "evening"] | None = None
    activity: Literal["busy", "quiet", "empty"] | None = None


# Small supervised training set for three independent decisions. No network or
# saved weights. Exact measurements and named assets belong to the compiler.
EXAMPLES = {
    "camera": {
        "approach": [
            "glide towards the subject from above",
            "smooth descending camera",
            "aerial descent",
            "swoop down and approach",
            "lower the drone as it flies closer",
        ],
        "rise": [
            "climb higher into the sky",
            "camera ascends slowly",
            "rising crane",
            "lift upwards",
        ],
        "static": [
            "static",
            "tripod locked off",
            "hold the frame still",
            "stationary camera",
            "fixed view",
            "no camera movement",
        ],
        "orbit": ["circle around the subject", "arcing orbit", "sweep around it"],
        "backward": [
            "backwards",
            "retreat away",
            "pull back",
            "camera recedes",
            "dolly out",
        ],
        "forward": ["push forward", "dolly in", "advance straight ahead"],
    },
    "light": {
        "morning": [
            "early morning lighting",
            "first morning light",
            "at daybreak",
            "just after dawn",
        ],
        "night": ["after dark", "midnight", "at night", "nocturnal lights"],
        "midday": ["bright midday", "noon sunshine", "middle of the day"],
        "evening": ["evening light", "late afternoon", "before dusk"],
    },
    "activity": {
        "busy": [
            "busy operations",
            "rush hour",
            "moving ground vehicles",
            "lots of traffic",
            "bustling and crowded",
        ],
        "quiet": [
            "quiet airport",
            "very little traffic",
            "sparse activity",
            "less busy",
        ],
        "empty": ["deserted airfield", "empty airport", "no traffic or aircraft"],
    },
}


def features(text):
    words = re.findall(r"[a-z]+", text.lower())
    skip = {
        "a",
        "or",
        "i",
        "it",
        "we",
        "to",
        "the",
        "is",
        "in",
        "and",
        "as",
        "on",
        "at",
        "of",
        "above",
        "for",
        "from",
        "with",
        "into",
        "camera",
        "lighting",
        "light",
        "view",
        "movement",
        "subject",
        "slowly",
        "aircraft",
        "airport",
    }
    return (set(words) - skip) | {a + " " + b for a, b in itertools.pairwise(words)}


@lru_cache
def train(axis):
    """Fit regularised least squares on unit-normalised word and bigram vectors."""
    samples = [(k, features(t)) for k, rows in EXAMPLES[axis].items() for t in rows]
    labels = list(EXAMPLES[axis])
    vocab = sorted(set.union(*(f for _, f in samples)))
    x = np.array([[w in f for w in vocab] for _, f in samples], dtype=float)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.array([[name == k for name in labels] for k, _ in samples], dtype=float)
    weights = x.T @ np.linalg.solve(x @ x.T + 0.25 * np.eye(len(x)), y)
    return labels, vocab, weights


def infer(text):
    tokens = features(text)
    prediction = {}
    for axis in EXAMPLES:
        labels, vocab, weights = train(axis)
        x = np.array([w in tokens for w in vocab], dtype=float)
        scores = x @ weights / max(np.linalg.norm(x), 1)
        i = int(scores.argmax())
        if scores[i] >= 0.38 and scores[i] - sorted(scores)[-2] > 0.08:
            prediction[axis] = labels[i]
    return Intent.model_validate(prediction)


def providers():
    """Only server-approved model names may be sent to the configured endpoint."""
    if not configured():
        return {}
    default = os.environ["CINEFORGE_DIRECTOR_MODEL"]
    extra = os.getenv("LENSBORNE_MODELS", "").split(",")
    return {
        "provider:" + name: name
        for name in (default, *(x.strip() for x in extra))
        if name
    }


def models():
    options = {"director": "Lensborne Director · Local ML", "rules": "Offline rules"}
    options.update({k: "Configured · " + v for k, v in providers().items()})
    return options


def predict(model, prompt):
    if model == "director":
        return infer(prompt)
    if model == "rules":
        return Intent()
    target = providers().get(model)
    if not target:
        raise ValueError("The selected model is unavailable. Choose a local model.")
    native = os.getenv("CINEFORGE_DIRECTOR_FORMAT") == "ollama"
    schema = Intent.model_json_schema()
    payload = {
        "model": target,
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Extract camera, light and activity changes from filming instructions. "
                    "Use approach for descending towards a subject, rise for ascending, "
                    "orbit for circling and static for a stationary camera. "
                    "Use busy for moving traffic. Omit unspecified fields. "
                    f"Reply only as JSON matching {schema}."
                ),
            },
            {"role": "user", "content": "Glide down to a crowded market at dusk."},
            {
                "role": "assistant",
                "content": '{"camera":"approach","light":"evening","activity":"busy"}',
            },
            {"role": "user", "content": "Make the scene brighter at noon."},
            {"role": "assistant", "content": '{"light":"midday"}'},
            {"role": "user", "content": "Orbit the deserted harbour at dawn."},
            {
                "role": "assistant",
                "content": '{"camera":"orbit","light":"morning","activity":"empty"}',
            },
            {"role": "user", "content": prompt},
        ],
    }
    if native:
        payload["format"] = schema
    elif os.getenv("CINEFORGE_DIRECTOR_FORMAT") == "llamacpp":
        payload.update(
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "direction", "schema": schema, "strict": True},
            },
            temperature=0,
            max_tokens=128,
        )
    else:
        payload["response_format"] = {"type": "json_object"}
    key = os.getenv("CINEFORGE_DIRECTOR_KEY")
    try:
        response = httpx.post(
            os.environ["CINEFORGE_DIRECTOR_URL"],
            json=payload,
            headers={"Authorization": "Bearer " + key} if key else {},
            timeout=90,
        )
        response.raise_for_status()
        data = response.json()
        return Intent.model_validate_json(
            (data if native else data["choices"][0])["message"]["content"]
        )
    except (ValueError, TypeError, KeyError, IndexError, httpx.HTTPError) as exc:
        raise ValueError(
            "Selected provider failed or returned invalid directions. No job submitted."
        ) from exc


def retime(scene, seconds):
    """Keep timed clips, camera cuts and callouts together in a revised take."""
    ratio = seconds / scene.duration_seconds

    def scale(t):
        return min(t * ratio, seconds)

    scene.duration_seconds = seconds
    for i, shot in enumerate(scene.shots):
        shot.start = scale(shot.start)
        end = scale(scene.shots[i + 1].start) if i + 1 < len(scene.shots) else seconds
        shot.duration = end - shot.start
    for act in [*scene.actions, *scene.gestures]:
        act.start, act.end = scale(act.start), scale(act.end)
        act.blend = min(2 if act in scene.gestures else 4, act.blend * ratio)
    for track in scene.tracks:
        for k in track.keys:
            k.time = scale(k.time)
    if scene.direction:
        for g in scene.direction.graphics:
            g.start, g.end = scale(g.start), scale(g.end)


def apply_intent(scene, intent, text, edit):
    """Direct single-scene studies without changing their asset or subject IDs."""
    from engine.director.interpret import camera_directions

    if edit:
        duration = re.search(
            r"\b(\d{1,4}(?:\.\d{1,3})?)[ -]*(seconds?|secs?|s|minutes?|mins?)\b",
            text,
            re.IGNORECASE,
        )
        if duration:
            seconds = float(duration[1]) * (
                60 if duration[2].lower().startswith("m") else 1
            )
            retime(scene, seconds)
    modes = {
        "static": "Static",
        "approach": "Aerial",
        "forward": "Dolly in",
        "rise": "Crane",
        "orbit": "Orbit",
        "backward": "Dolly out",
    }
    preset = modes.get(intent.camera)
    if edit:
        matched = camera_directions(text.casefold())
        if matched:
            preset = matched[0].preset
    lens = re.search(r"\b(\d{2,3})\s*mm\b", text, re.IGNORECASE)
    if len(scene.shots) <= 1:
        for camera in [scene.camera, *(cut.camera for cut in scene.shots)]:
            if preset:
                camera.preset = preset
                camera.position = camera.end_position = camera.control = None
                camera.follow = preset != "Static"
            if lens:
                camera.focal_length_mm = int(lens[1])
    if intent.light:
        tod, preset = {
            "morning": ("sunrise", "Golden hour"),
            "night": ("night", "Night exterior"),
            "midday": ("day", "Daylight"),
            "evening": ("sunset", "Golden hour"),
        }[intent.light]
        scene.environment.time_of_day = tod
        scene.lighting.preset = preset
