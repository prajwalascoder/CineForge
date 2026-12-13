"""Preflight a proposal before it can enter the existing render queue."""

import shutil
from functools import lru_cache
from typing import get_args

from pydantic import Field

from engine.assets.library import records
from engine.assets.resolver import resolve
from engine.core import config
from engine.core.models import Environment, Model, Project, Render
from engine.core.semantic import Board, Finding
from engine.director.capabilities import registry
from engine.director.interpret import Brief, interpret
from engine.scene_compiler.plan import compile_plan
from engine.scene_compiler.storyboard import compile_board


class Proposal(Model):
    board: Board | None = None
    checks: list[Finding] = Field(default_factory=list)
    project: Project | None = None
    transitions: list[dict] = Field(default_factory=list)


@lru_cache(maxsize=1)
def devices():
    return config.capabilities()


def propose(brief: Brief, project_ids=()):
    result = Proposal()

    def issue(subject, message, state="Requires configuration"):
        result.checks.append(Finding(subject=subject, detail=message, state=state))

    try:
        board, result.checks = interpret(brief)
        if board is None:
            return result
        result.board = board
        available = list(records())
        items = {}
        settings = brief.settings.model_copy(deep=True)
        if board.classification in ("Verified event", "Reconstruction") and not any(
            s.reference and (s.verified or board.classification != "Verified event")
            for s in board.sources
        ):
            issue(
                "sources",
                "Attach factual references and verify them for a verified event.",
            )
        allowed = set(get_args(Environment.model_fields["preset"].annotation)) | {"map"}
        subjects = {e.id: e for e in board.entities}
        for beat in board.beats:
            if beat.environment not in allowed:
                issue(
                    beat.id,
                    "No generator for " + beat.environment,
                    "Requires implementation",
                )
            if beat.weather not in ("clear", "clouds", "fog"):
                issue(
                    beat.id,
                    "No weather adapter for " + beat.weather,
                    "Requires implementation",
                )
            if beat.environment == "map" and (
                len(beat.subjects) != 1
                or subjects[beat.subjects[0]].subject not in ("route", "map")
                or len(beat.route) < 2
            ):
                issue(beat.id, "Use a single route entity and supply coordinates.")
            for k in beat.subjects:
                entity = subjects[k]
                if (
                    entity.subject == "bearing"
                    and entity.physics.mode == "rigid"
                    and entity.physics.radius != 0.24 * entity.scale
                ):
                    issue(
                        k,
                        "Collider radius must equal the scaled 0.24 m bearing radius.",
                    )
                if sum(e.actor == k and e.action == "orbit" for e in beat.events) > 1:
                    issue(k, "Use one orbit per beat.")
                if (
                    entity.kind == "human"
                    and entity.position[2] == 0
                    and beat.environment in ("space", "underwater", "ocean")
                ):
                    issue(k, "Provide a supported walkable deck or interior.")
                if entity.kind == "environment" and beat.environment != "map":
                    issue(k, "Routes need a dedicated map beat.")
                if entity.kind == "human" and entity.position[2] != 0:
                    issue(k, "Place the Atlas root on the floor.")
                if (
                    entity.subject in ("ship", "research vessel", "vessel")
                    and beat.environment != "ocean"
                ):
                    issue(k, "A vessel requires the ocean surface.")
                if entity.kind == "human" and entity.skeleton not in (None, "Atlas-1"):
                    issue(k, "Select an Atlas-1 compatible rig.", "Requires asset")
            if (
                not beat.events
                and not beat.cameras
                and not any(subjects[k].tracks for k in beat.subjects)
            ):
                issue(beat.id, "Specify an action, track or camera.")
            if beat.cameras and any(
                c.position and c.follow and c.position == (0, 0, 0)
                for c in beat.cameras
            ):
                issue(beat.id, "Camera collides with its subject. Move the eye.")
        for entity in board.entities:
            operations = {
                e.action
                for beat in board.beats
                for e in beat.events
                if e.actor == entity.id
            }
            if entity.parent and "orbit" not in operations:
                issue(
                    entity.id,
                    "Only orbital parent motion is supported in this adapter.",
                    "Requires implementation",
                )
            if entity.physics.mode == "rigid" and entity.subject == "bearing":
                if (
                    entity.physics.collision != "sphere"
                    or entity.physics.velocity != (0, 0, 0)
                    or entity.geometry
                    or any(
                        e.start or e.end != b.duration
                        for b in board.beats
                        for e in b.events
                        if e.actor == entity.id
                    )
                    or sum(entity.id in b.subjects for b in board.beats) != 1
                ):
                    issue(
                        entity.id,
                        "Use one full studio beat, a spherical collider and zero initial velocity.",
                    )
            elif "drop" in operations or entity.physics.mode != "kinematic":
                issue(
                    entity.id,
                    "No solver for " + entity.physics.mode,
                    "Requires implementation",
                )
            spec, check = registry.resolve(entity, operations)
            if (
                spec
                and spec.id == "prop"
                and entity.geometry
                and check.state == "Requires asset"
            ):
                check.state = "Ready"
            result.checks.append(check)
            if spec and spec.id == "marine_animal":
                issue(
                    entity.id,
                    "Implement a species-specific rig and swim animation adapter.",
                    "Requires implementation",
                )
            if check.state != "Ready":
                continue
            asset, report = resolve(entity, spec, operations, available, project_ids)
            result.checks.append(report)
            items[entity.id] = asset
        cinematic = any(b.environment != "map" for b in board.beats)
        if cinematic and not config.BLENDER:
            issue("Blender", "Install Blender 4.5 LTS or set BLENDER_BIN.")
        for exe in ("ffmpeg", "ffprobe"):
            if not shutil.which(exe):
                issue(exe, "Install " + exe + " and add it to PATH.")
        if settings.backend == "GPU" and not devices()["gpu"]:
            issue("GPU", "No Cycles accelerator detected. Select CPU.")
        frames = sum(int(b.duration * settings.fps + 0.5) for b in board.beats)
        width, height = settings.size
        if shutil.disk_usage(config.DATA).free < frames * width * height * 0.33:
            issue(
                "Storage",
                "Low estimated cache space. Shorten the job or change CINEFORGE_HOME.",
            )
        if any(c.state != "Ready" for c in result.checks):
            return result
        settings.viewport = bool(
            cinematic
            and settings.backend == "CPU"
            and settings.profile == "Preview"
            and (config.ROOT / "engine/renderer/stage/raster.bin").is_file()
        )
        project, changes = compile_board(board, settings, items)
        project.script = brief.prompt
        compile_plan(Render(project=project))
        result.project = project
        result.transitions = changes
        issue(
            "timeline",
            f"{frames} frames at {settings.fps} fps · {width} × {height} · "
            + ("CPU viewport" if settings.viewport else settings.backend),
            "Ready",
        )
    except (ValueError, OSError) as exc:
        issue("Storyboard", str(exc)[:1800])
    return result
