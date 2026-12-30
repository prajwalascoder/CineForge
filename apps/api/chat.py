"""Chat is an input to the existing two planners and one durable render queue."""

import json
import re
import time
from collections import Counter

import sqlalchemy as sql
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from engine.core.models import ID, Render, uid
from engine.director.chat import apply_intent, models, predict
from engine.director.interpret import Brief
from engine.director.universal import propose
from engine.director.world import aliases
from engine.renderer import world
from engine.scene_compiler.plan import compile_plan

from . import worlds
from .db import db, jobs, meta, rows

router = APIRouter(prefix="/api/chat")
turns = sql.Table("director_turns", meta, autoload_with=db)


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=1, max_length=100000)
    model: str = Field(default="director", min_length=1, max_length=256)
    thread: ID | None = None
    revision: int = Field(default=0, ge=0)
    world_id: ID | None = None


@router.get("")
def index():
    return {
        "models": models(),
        "worlds": [
            {"name": w["name"], "id": w["id"], "kind": w["kind"]}
            for w in worlds.lib.collection("worlds")
        ],
        "threads": rows(
            sql.select(
                turns.c.thread, sql.func.substr(turns.c.prompt, 1, 64).label("title")
            )
            .join(jobs)
            .where(turns.c.revision == 1)
            .order_by(jobs.c.created.desc())
        ),
    }


@router.get("/{key}")
def history(key: ID):
    data = rows(
        sql.select(turns, jobs.c.state, jobs.c.detail, jobs.c.progress, jobs.c.created)
        .join(jobs)
        .where(turns.c.thread == key)
        .order_by(turns.c.revision)
    )
    if not data:
        raise HTTPException(404, "Unknown conversation")
    for row in data:
        row["response"] = json.loads(row["response"])
    return data


def world_request(text, previous, selected, intent):
    if previous:
        p = world.Job.model_validate_json(previous["spec"]).plan
    else:
        options = worlds.lib.collection("worlds")
        dxb = aliases(text)
        matches = (
            [w for w in options if w["kind"] == "dxb" and w["digest"] == worlds.lib.V2]
            if dxb
            else options
        )
        if dxb and not matches:
            worlds.init()
            matches = [
                w
                for w in worlds.lib.collection("worlds")
                if w["kind"] == "dxb" and w["digest"] == worlds.lib.V2
            ]
        item = next((w for w in matches if not selected or w["id"] == selected), None)
        if not item:
            raise ValueError(
                "DXB V2 Master unavailable. Import DXB-CineForge.world.zip in Worlds or place it in the local inbox and retry."
                if dxb
                else "Select an installed world."
            )
        p = worlds.direct_shot(worlds.Direction(world=item["id"], offline=True))["plan"]
        # This explicitly labelled motion study has its own native preview size.
        p.height, p.fps, p.blur = 216, 12, False
    if selected and selected != p.world:
        raise ValueError("Start a new conversation to switch worlds.")
    if re.search(
        r"\b(production|photorealistic|final render|cinematic quality)\b",
        text,
        re.IGNORECASE,
    ):
        raise ValueError(
            "Chat makes illustrative previews. Use Worlds to review assets and configure a production render."
        )
    if intent.camera:
        c = p.shots[0].camera
        c.motion = intent.camera
        c.follow = ""
    if intent.light:
        hour, minute = {
            "morning": (7, 5),
            "night": (22, 0),
            "evening": (17, 30),
            "midday": (12, 0),
        }[intent.light]
        p.local = p.local.replace(hour=hour, minute=minute, second=0)
    if intent.activity == "busy":
        p.activity.service = p.activity.traffic = 100
    elif intent.activity == "quiet":
        p.activity.service = p.activity.traffic = 30
    elif intent.activity == "empty":
        p.activity.service = p.activity.traffic = p.activity.crew = 0
        p.activity.parked = p.activity.taxi = 0
    data = worlds.direct_shot(worlds.Direction(plan=p, text=text, offline=True))
    p = data["plan"]
    if p.quality in {"production", "cinematic"}:
        raise ValueError("Use Worlds for high quality delivery.")
    if not data["weather"]["available"]:
        raise ValueError(
            "Weather unavailable offline. Select manual conditions or cache it first in Worlds."
        )
    if previous and p == world.Job.model_validate_json(previous["spec"]).plan:
        raise ValueError(
            "No supported change detected. Try a different time, duration, lens, camera motion or weather."
        )
    req = world.Job(plan=p, task="movie", offline=True, weather=data["weather"])
    counts = Counter(o["airline"] for o in data["planes"])
    for alias, code in [("Emirates", "EK"), ("FlyDubai", "FZ")]:
        if alias.lower() in text.lower() and not counts[code]:
            raise ValueError(
                f"No {alias} aircraft active. Check the installed world and activity."
            )
    cam = p.shots[0].camera
    if intent.camera and intent.camera != cam.motion:
        data["warnings"].append(
            f"Resolved camera motion to {cam.motion} from explicit shot instructions. "
            f"The model suggested {intent.camera}."
        )
    summary = {
        "world": worlds.lib.record("worlds", p.world)["name"],
        "digest": p.digest,
        "frames": p.count,
        "fps": p.fps,
        "size": p.size,
        "camera": cam.motion,
        "lens": cam.lens,
        "time": p.local.isoformat(),
        "zone": p.timezone,
        "fleet": counts,
        "altitude": [data["shots"][0]["points"][i][3] for i in (0, -1)],
        "sun": data["sun"]["elevation"],
        "warnings": data["warnings"],
        "weather": data["weather"]["classification"],
        "activity": p.activity.model_dump(),
    }
    return "world_" + uid(), p.world, req, summary


def studio_request(text, previous, intent):
    if previous:
        req = Render.model_validate_json(previous["spec"])
        p = req.project
        if len(p.scenes) != 1:
            raise ValueError("Use the editor for multi-scene changes.")
    else:
        result = propose(Brief(prompt=text, quality="cycles"))
        if not result.project:
            raise ValueError(
                " · ".join(c.detail for c in result.checks if c.state != "Ready")[:1200]
                or "No supported scene found"
            )
        req = Render(project=result.project)
    if len(req.project.scenes) == 1:
        apply_intent(req.project.scenes[0], intent, text, bool(previous))
    req = Render.model_validate(req.model_dump())
    if previous and req == Render.model_validate_json(previous["spec"]):
        raise ValueError(
            "No supported change detected. Try changing the duration, light or camera."
        )
    p = req.project
    segments, _ = compile_plan(req)
    return (
        uid(),
        p.id,
        req,
        {
            "world": p.name,
            "fps": p.settings.fps,
            "size": p.settings.size,
            "frames": sum(s.length for s in segments),
            "scenes": [s.title for s in p.scenes],
            "camera": p.scenes[0].camera.preset,
            "lighting": p.scenes[0].lighting.preset,
            "assets": sorted(
                {o.asset_id for s in p.scenes for o in s.objects if o.asset_id}
            ),
        },
    )


@router.post("")
def send(message: Message):
    if not message.prompt.strip():
        raise ValueError("Describe a scene first")
    previous = None
    if message.thread:
        recent = rows(
            sql.select(jobs.c.id, jobs.c.spec, turns.c.revision)
            .join(turns)
            .where(turns.c.thread == message.thread)
            .order_by(turns.c.revision.desc())
            .limit(1)
        )
        if not recent:
            raise HTTPException(404, "Unknown conversation")
        previous = recent[0]
    if message.revision != (previous["revision"] if previous else 0):
        raise HTTPException(409, "Newer message found. Reopen this conversation.")
    intent = predict(message.model, message.prompt)
    route = (
        previous["id"].startswith("world_")
        if previous
        else (message.world_id or aliases(message.prompt))
    )
    if route:
        key, project, req, summary = world_request(
            message.prompt, previous, message.world_id, intent
        )
    else:
        if message.world_id or aliases(message.prompt):
            raise ValueError("Start a new conversation to switch worlds.")
        key, project, req, summary = studio_request(message.prompt, previous, intent)
    summary.update(
        model=message.model,
        label=models()[message.model],
        intent=intent.model_dump(exclude_none=True),
    )
    thread = message.thread or uid()
    try:
        # A concurrent reply cannot leave a second render in the queue.
        with db.begin() as conn:
            conn.execute(
                jobs.insert().values(
                    id=key,
                    created=time.time(),
                    project=project,
                    name="Lensborne · " + summary["world"],
                    state="queued",
                    progress=0,
                    detail="Waiting",
                    spec=req.model_dump_json(),
                )
            )
            conn.execute(
                turns.insert().values(
                    id=key,
                    thread=thread,
                    revision=message.revision + 1,
                    prompt=message.prompt,
                    response=json.dumps(summary),
                )
            )
    except sql.exc.IntegrityError as exc:
        raise HTTPException(
            409, "Conversation changed. Reload it before submitting."
        ) from exc
    return {"thread": thread, "id": key, "response": summary}
