"""Preflight a proposal before it can enter the existing render queue."""

import re
import shutil
from functools import lru_cache
from time import perf_counter
from typing import get_args

from pydantic import Field

from engine.assets import modelling
from engine.assets.fidelity import blockers, inspect_shots
from engine.assets.intelligence import Need, environments, requirement
from engine.assets.library import records
from engine.assets.matching import adapt
from engine.assets.resolver import resolve
from engine.core import config
from engine.core.modelling import WorldPlan
from engine.core.models import Environment, Model, Project, Render
from engine.core.semantic import Board, Finding
from engine.director.budget import assess
from engine.director.capabilities import registry
from engine.director.interpret import Brief, interpret
from engine.director.screenplay import output
from engine.director.simulation import plan
from engine.scene_compiler.plan import compile_plan
from engine.scene_compiler.storyboard import compile_board


class Proposal(Model):
    mapped_site: str | None = Field(None, exclude_if=lambda v: v is None)
    world: WorldPlan | None = Field(None, exclude_if=lambda v: v is None)
    simulations: list[dict] = Field(default_factory=list)
    requirements: list[Need] = Field(default_factory=list)
    environments: list[dict] = Field(default_factory=list)
    resolution_ms: float = 0
    complexity: list[dict] = Field(default_factory=list)
    board: Board | None = None
    stages: list[str] = Field(default_factory=list)
    native: bool = False
    checks: list[Finding] = Field(default_factory=list)
    project: Project | None = None
    transitions: list[dict] = Field(default_factory=list)


@lru_cache(maxsize=1)
def devices():
    return config.capabilities()


def propose(brief: Brief, project_ids=(), notify=None):
    binary = config.ROOT / "engine/renderer/stage/raster.bin"
    result = Proposal(
        native=binary.is_file()
        and binary.stat().st_mtime_ns >= binary.with_suffix(".cpp").stat().st_mtime_ns
    )
    brief = brief.model_copy(deep=True)

    def stage(title):
        result.stages.append(title)
        if notify:
            notify(title)

    def issue(subject, message, state="Requires configuration"):
        result.checks.append(Finding(subject=subject, detail=message, state=state))

    try:
        stage("Interpreting prompt")
        if brief.mode != "structured":
            output(brief)
        if brief.quality == "production":
            brief.settings.fidelity = "photorealistic"
        if brief.mode == "offline":
            from engine.geospatial.site import identify

            site = identify(brief.prompt)
            if site and re.search(
                r"\b(?:airports?|apron|gates?|terminals?|concourse|stands?|jetways?|parked|"
                + re.escape(site["reference"]["gate"]) + r")\b",
                brief.prompt, re.IGNORECASE,
            ):
                result.mapped_site = site["id"]
                issue(
                    site["airport"],
                    "This airport needs the mapped location stage. "
                    f"Run python -m scripts.location {site['id']} --fetch for the illustrative "
                    f"{site['reference']['gate']} study. Other views need surveyed controls.",
                )
                return result
        original_prompt = brief.prompt
        # The legacy expedition screenplay asks for realistic materials on
        # an illustration. Keep that local art direction distinct from delivery.
        fidelity_words = re.compile(
            r"\b(?:photo[- ]?real(?:istic|ism)?|production[- ]quality|"
            r"realistic(?!\s+materials?\b))\b", re.IGNORECASE
        )
        if brief.mode != "structured" and fidelity_words.search(brief.prompt):
            brief.settings.fidelity = "photorealistic"
            if brief.mode == "offline":
                brief.prompt = fidelity_words.sub("", brief.prompt).strip()
                if not brief.prompt:
                    raise ValueError("Describe the subject and action for photorealistic production.")
        strict = brief.settings.production
        if strict:
            brief.settings.delivery = "production"
            brief.settings.fidelity = "photorealistic"
        stage("Planning scenes")
        board, result.checks = interpret(brief)
        if board is None:
            return result
        result.board = board
        if (
            brief.world
            or board.world
            or any(b.environment in modelling.CATEGORIES for b in board.beats)
        ):
            stage("Planning metric geometry and references")
        result.world = modelling.prepare(brief, board)
        models = {o.id: o for o in result.world.objects} if result.world else {}
        cave = any(b.environment == "cave" for b in board.beats)
        travel = any(
            b.environment in ("concourse", "cabin", "sorting", "chartroom", "boulevard")
            for b in board.beats
        )
        if travel and brief.settings.backend == "EEVEE":
            issue(
                "Renderer",
                "Choose Cycles for travel interiors, streets and route charts.",
            )
        if cave or travel:
            result.native = False
        if cave and (brief.quality == "native" or brief.settings.backend == "EEVEE"):
            issue("Renderer", "Choose Cycles for the underwater passage.")
        stage("Asset requirements")
        result.requirements = [requirement(board, e) for e in board.entities]
        needs = {n.entity: n for n in result.requirements}
        result.environments = environments(board)
        stage("Validating capabilities")
        if sum(b.duration for b in board.beats) > 1800:
            issue(
                "Timeline", "Split the timeline into sections of at most 1800 seconds."
            )
        if (
            brief.duration
            and abs(sum(b.duration for b in board.beats) - brief.duration) > 1e-6
        ):
            issue(
                "Timeline", "The proposed scenes do not match the requested duration."
            )
        pending = []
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
            if beat.weather not in ("clear", "clouds", "fog") and not (
                beat.environment in ("settlement", "valley", "road", "airport", "ocean")
                and beat.weather in ("rain", "snow", "dust")
            ):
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
                    entity.subject in ("train", "passenger train", "railcar")
                    and beat.environment != "valley"
                ):
                    issue(k, "Rail vehicles need a valley with tracks.")
                if (
                    entity.subject in ("spacecraft", "orbiter", "space probe")
                    and beat.environment != "space"
                ):
                    issue(k, "Spacecraft require space.")
                if (
                    entity.subject
                    in ("settlement", "village", "stone house", "stone building")
                    and beat.environment != "settlement"
                ):
                    issue(k, "Place buildings on the settlement terrain.")
                if beat.environment == "valley" and any(
                    x.destination
                    and (abs(x.destination[0]) > 525 or x.destination[1:] != (0, 0.25))
                    for x in beat.events
                    if x.actor == k and x.action == "drive"
                ):
                    issue(
                        k,
                        "Keep rail travel on the track within 525 metres of the origin.",
                    )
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
                if (
                    entity.subject
                    in (
                        "research submarine",
                        "research submersible",
                        "submarine",
                        "wreck",
                        "shipwreck",
                        "rov",
                        "submersible",
                    )
                    and beat.environment != "underwater"
                ):
                    issue(k, "Survey submersibles and wrecks need an underwater set.")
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
            needs[entity.id].capability = spec.id if spec else ""
            if not spec or (check.state != "Ready" and check.state != "Requires asset"):
                continue
            pending.append((entity, spec, operations))
        stage("Searching local assets")
        started = perf_counter()
        available = list(records())
        stage("Resolving assets")
        installed = {a.id: a for a in available}
        for entity, spec, operations in pending:
            need = needs[entity.id]
            pool = (
                modelling.candidates(available, entity, spec, models[entity.id])
                if models
                else available
            )
            asset, report = resolve(
                entity, spec, operations, pool, project_ids, need, strict=strict
            )
            result.checks.append(report)
            items[entity.id] = asset
            need.selected = asset
            if (
                asset
                and spec.id == "maritime"
                and asset != "ship"
                and "sail" in operations
            ):
                if entity.physics.wave_response is not None or any(
                    b.ocean and entity.id in b.subjects for b in board.beats
                ):
                    issue(
                        entity.id,
                        "This imported hull lacks waterline probes. Choose the registered survey ship for wave response.",
                        "Requires implementation",
                    )
                else:
                    issue(
                        entity.id,
                        "Imported model follows its path without waterline coupling.",
                        "Ready",
                    )
            if report.state != "Ready":
                need.evidence.append(report.detail)
            if asset and spec.status == "Requires assets":
                for c in result.checks:
                    if c.subject == entity.id and c.state == "Requires asset":
                        c.state = "Ready"
        if result.world:
            modelling.bind(result.world, board, needs, installed, issue)
        if strict:
            for beat in board.beats:
                if beat.environment != "studio":
                    issue(beat.id, f"Photorealistic {beat.environment} set needs review. Select illustration for a study.", "Requires implementation")
            if brief.quality == "native" or settings.viewport:
                issue("Renderer", "Choose full-detail Cycles for photorealistic delivery.")
        result.simulations = list(plan(board, issue, items))
        result.resolution_ms = round((perf_counter() - started) * 1000, 3)
        stage("Validating rigs and matching animations")
        matched = adapt(board, available, needs)
        cinematic = any(b.environment != "map" for b in board.beats)
        if cinematic and not config.BLENDER:
            issue("Blender", "Install Blender 4.5 LTS or set BLENDER_BIN.")
        for exe in ("ffmpeg", "ffprobe"):
            if not shutil.which(exe):
                issue(exe, "Install " + exe + " and add it to PATH.")
        if settings.backend == "GPU" and not devices()["gpu"]:
            issue("GPU", "No Cycles accelerator detected. Select CPU.")
        frames = sum(int(b.duration * settings.fps + 0.5) for b in board.beats)
        if frames != int(sum(b.duration for b in board.beats) * settings.fps + 0.5):
            issue(
                "Timeline",
                "Per-scene rounding changes total frame count. Choose frame-aligned durations.",
            )
        if brief.quality == "native" and not result.native and cinematic and not cave:
            issue(
                "Native renderer",
                "Run python -m scripts.build_viewport or choose Cycles.",
            )
        width, height = settings.size
        if shutil.disk_usage(config.DATA).free < frames * width * height * 0.33:
            issue(
                "Storage",
                "Low estimated cache space. Shorten the job or change CINEFORGE_HOME.",
            )
        if any(c.state != "Ready" for c in result.checks):
            result.complexity = assess(board, needs, settings, None)
            return result
        settings.viewport = bool(
            cinematic
            and settings.backend == "CPU"
            and (
                brief.quality == "native"
                or (brief.quality == "auto" and settings.profile == "Preview")
            )
            and result.native
            and not cave
        )
        stage("Compiling timeline")
        project, changes = compile_board(board, settings, items, matched, result.world)
        if settings.profile == "Preview" and not brief.preview_denoise:
            for scene in project.scenes:
                if scene.film:
                    scene.film.denoise = False
        # Restore the reviewed metric size of directed studio imports.
        if strict:
            for scene in project.scenes:
                for obj in scene.objects:
                    if obj.asset_id in installed and scene.environment.preset == "studio":
                        obj.scale /= installed[obj.asset_id].scale
                        if not 0 < obj.scale <= 1000:
                            raise ValueError("Recheck source units for " + obj.id)
        stage("Checking framing and render budget")
        result.complexity = assess(board, needs, settings, project)
        for message in blockers(project, installed):
            issue("Production review", message)
        for estimate, scene in zip(result.complexity, project.scenes):
            estimate["framing"] = inspect_shots(scene, settings, installed)
            if estimate["memory_blocked"]:
                issue(
                    estimate["scene"],
                    "Estimated memory exceeds available RAM. Choose a smaller profile or a larger worker.",
                )
        if any(c.state != "Ready" for c in result.checks):
            return result
        project.script = original_prompt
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
