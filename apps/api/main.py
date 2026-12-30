import asyncio
import base64
import json
import subprocess
import time
import zipfile
from contextlib import asynccontextmanager, suppress
from io import BytesIO
from queue import SimpleQueue
from threading import Event, Thread

import sqlalchemy as sql
from fastapi import FastAPI, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field
from starlette.background import BackgroundTask

from engine.assets import characters, generation, library, providers, references
from engine.assets.catalogue import catalogue
from engine.assets.fidelity import blockers, inspect_shots, model_gaps
from engine.assets.intelligence import classification, rights
from engine.assets.resolver import SOURCES
from engine.audio import analysis
from engine.compositor.movie import render
from engine.core.config import DATA, ROOT, capabilities
from engine.core.models import (
    ID,
    AssetOrigin,
    Character,
    ProductionClass,
    Project,
    QualityReview,
    Render,
    Scene,
    uid,
)
from engine.director import provider
from engine.director.capabilities import registry
from engine.director.humans import ScreenTest, case
from engine.director.interpret import Brief
from engine.director.offline import direct, example
from engine.director.story import Story, continuity, direct_story
from engine.director.universal import propose
from engine.geospatial.route import layer
from engine.scene_compiler.plan import compile_plan

from . import locations, worlds, chat, session
from engine.renderer import world as world_render
from .db import history, jobs, projects, read, rows, save, write

OUTPUT = DATA / "outputs"
interrupts = {}
stop = Event()
latest_frames = {}
started = {}


def worker():
    while not stop.is_set():
        queued = rows(
            sql.select(jobs)
            .where(jobs.c.state == "queued")
            .order_by(jobs.c.created)
            .limit(1)
        )
        if not queued:
            stop.wait(0.35)
            continue
        item = queued[0]
        key = item["id"]
        modelling = key.startswith("model_")
        flag = interrupts.setdefault(key, Event())
        q = jobs.update().where(jobs.c.id == key)
        if not write(
            q.where(jobs.c.state == "queued").values(
                state="running",
                progress=0,
                detail="Checking model" if modelling else "Compiling scenes",
            )
        ):
            interrupts.pop(key, None)
            continue

        started[key] = time.time()

        def cancel(flag=flag):
            if flag.is_set() or stop.is_set():
                raise InterruptedError

        def log(progress, detail, key=key):
            # A diagnostic file failure must not terminate the render worker.
            with (
                suppress(OSError),
                (DATA / "jobs" / f"{key}.log").open("a", encoding="utf-8") as out,
            ):
                print(
                    f"{time.strftime('%H:%M:%S')}   {progress:g}%   {detail}", file=out
                )

        last = 0

        def update(progress, detail, q=q, log=log):
            nonlocal last
            last = progress
            log(progress, detail)
            write(q.values(progress=progress, detail=detail))

        try:
            if key.startswith("world_"):
                world_render.run(
                    key, world_render.Job.model_validate_json(item["spec"]), update, cancel,
                    lambda path, key=key: latest_frames.update({key: path}),
                )
            elif key.startswith(("stills_", "site_")):
                locations.run(
                    key, locations.Study.model_validate_json(item["spec"]), update, cancel,
                    lambda path, key=key: latest_frames.update({key: path}),
                )
            elif modelling:
                generation.build(
                    generation.ModelJob.model_validate_json(item["spec"]),
                    update,
                    cancel,
                )
            else:
                render(
                    Render.model_validate_json(item["spec"]),
                    OUTPUT / (key + ".mp4"),
                    update,
                    cancel,
                    on_frame=lambda path, key=key: latest_frames.update({key: path}),
                )
            write(q.values(state="complete"))
        except InterruptedError:
            checkpoint = "Model interrupted" if modelling else "Frames saved"
            log(
                last,
                "Cancelled · " + checkpoint if flag.is_set() else "Paused for recovery",
            )
            write(
                q.values(
                    state="cancelled" if flag.is_set() else "queued",
                    detail=checkpoint,
                )
            )
        except Exception as e:  # noqa: BLE001 - isolate failures to the submitted job
            err = (
                e.stderr.decode(errors="replace")[-700:]
                if isinstance(e, subprocess.CalledProcessError) and e.stderr
                else str(e)
            )
            log(last, "Failed · " + (err or type(e).__name__))
            write(q.values(state="failed", detail=err or type(e).__name__))
        finally:
            started.pop(key, None)
            latest_frames.pop(key, None)
            interrupts.pop(key, None)


@asynccontextmanager
async def lifespan(app):
    library.seed()
    if not (worlds.lib.HOME / "inventory.json").exists():
        Thread(target=worlds.init, daemon=True).start()
    if not read("alpine-flight"):
        save(example())
    # An external transfer must never restart automatically after a crash.
    write(
        jobs.update()
        .where(
            jobs.c.id.startswith("world_ssh_", autoescape=True),
            jobs.c.state.in_(["queued", "running"]),
        )
        .values(state="cancelled", detail="Confirm the remote host to resume. Check provider billing.")
    )
    write(
        jobs.update()
        .where(jobs.c.state == "running")
        .values(state="queued", progress=0, detail="Recovering")
    )
    stop.clear()
    thread = Thread(target=worker, daemon=True)
    thread.start()
    yield
    stop.set()
    thread.join(timeout=6)


app = FastAPI(title="CineForge Studio", lifespan=lifespan)
app.include_router(worlds.router)
app.include_router(chat.router)
app.middleware("http")(session.protect)
app.include_router(session.router)

@app.post("/api/worlds/render")
def render_world(req: world_render.Request):
    job = world_render.prepare(req)
    prefix = "world_ssh_" if req.remote else "world_"
    label = f"Cloud GPU · {req.remote.host}" if req.remote else "World"
    return enqueue(
        prefix + uid(), req.plan.world, f"{label} · {req.task} · {req.plan.count}f", job
    )


@app.exception_handler(ValueError)
async def invalid(request, e):
    return JSONResponse(status_code=422, content={"detail": str(e)})


@app.get("/api/features")
def features():
    return {"director": provider.configured(), "speech": bool(analysis.speech_tool())}


@app.post("/api/suggest")
def suggest(data: dict[str, str]):
    return provider.suggestions(data.get("script", ""))


@app.post("/api/narrate")
def narrate(data: dict[str, str]):
    return analysis.narrate(data.get("text", ""))


@app.get("/api/analyse/{key}")
def analyse(key: ID):
    return analysis.analyse(key)


@app.get("/api/system")
def system():
    return capabilities()


@app.get("/api/characters")
def cast_versions():
    return characters.history()


@app.post("/api/characters")
def save_cast(actor: Character):
    return characters.save(actor)


@app.get("/api/characters/{key}/portrait")
def cast_portrait(key: ID):
    if key not in ("iris", "sol", "june"):
        raise HTTPException(404)
    return FileResponse(ROOT / "templates/phase4" / f"{key}.jpg")


@app.post("/api/screen-test")
def screen_test(req: ScreenTest):
    return req.build(viewport=(ROOT / "engine/renderer/stage/raster.bin").is_file())


@app.get("/api/studies/{key}")
def study(key: ID):
    if key == "departure":
        result = propose(
            Brief.model_validate_json(
                (ROOT / "templates/phase77/departure.json").read_bytes()
            )
        )
        if result.project is None:
            raise ValueError(
                "Departure requires Cycles and the installed study assets. Check director readiness."
            )
        return result.project
    if key == "file07":
        project = case()
        project.settings.viewport = (
            ROOT / "engine/renderer/stage/raster.bin"
        ).is_file()
        return project
    if key == "northwell":
        return Project.model_validate_json(
            (ROOT / "templates/northwell/project.json").read_bytes()
        )
    if key not in ("A", "B", "C", "D"):
        raise HTTPException(404, "Study unavailable")
    return Project.model_validate_json(
        (ROOT / "templates/phase2" / f"{key}.json").read_bytes()
    )


@app.post("/api/preview")
def preview(request: Render):
    if not request.scene_id:
        raise ValueError("Select one scene")
    seg = compile_plan(request)[0][0]
    folder = DATA / "render_cache" / seg.key
    if (
        seg.scene.cinematic
        and not (DATA / "render_cache" / seg.plate / "scene.blend").is_file()
    ) or not all((folder / f"{i:07}.jpg").is_file() for i in range(seg.length)):
        return None
    return {"key": seg.key, "frames": seg.length}


@app.get("/api/frames/{key}/{index}")
def cached_frame(key: ID, index: int):
    frame = DATA / "render_cache" / key / f"{index:07}.jpg"
    if not frame.is_file():
        raise HTTPException(404, "Render this preview first")
    return FileResponse(frame)


@app.get("/api/projects")
def browse():
    return rows(
        sql.select(
            projects.c.id,
            sql.func.json_extract(projects.c.body, "$.name").label("name"),
            sql.func.max(projects.c.updated).label("updated"),
        )
        .group_by(projects.c.id)
        .order_by(sql.desc("updated"))
    )


@app.get("/api/projects/{key}")
def get_project(key: ID, revision: int | None = None):
    p = read(key, revision)
    if not p:
        raise HTTPException(404, "Project unavailable")
    return p


@app.get("/api/projects/{key}/history")
def revisions(key: ID):
    return rows(
        sql.select(projects.c.revision, projects.c.updated)
        .where(projects.c.id == key)
        .order_by(projects.c.revision.desc())
    )


@app.post("/api/projects")
def store(p: Project):
    result = save(p)
    if not result:
        raise HTTPException(409, "A newer revision exists. Reload or save a copy.")
    return result


@app.post("/api/validate")
def validate(p: Project):
    library.dependencies(p)
    return p


@app.post("/api/production-check")
def production_check(request: Render):
    """A read-only explanation. Rendering revalidates every referenced file independently."""
    project = request.project
    if request.scene_id:
        project = project.model_copy(update={
            "scenes": [s for s in project.scenes if s.scene_id == request.scene_id]
        })
    if not project.scenes:
        raise ValueError("Select an existing scene to check.")
    settings = project.settings.model_copy(update={"delivery": "production", "fidelity": "photorealistic"})
    target = project.model_copy(update={"settings": settings})
    issues = []
    assets = {}
    try:
        assets = {key: a for key, (a, _) in library.inputs(target).items()}
        compile_plan(Render(project=target))
    except (OSError, ValueError) as exc:
        issues.append(str(exc))
    issues.extend(blockers(target, assets))
    shots = [
        {"scene": scene.title, **item}
        for scene in target.scenes
        for item in inspect_shots(scene, settings, assets)
    ]
    return {
        "technical_eligibility": not issues,
        "blockers": list(dict.fromkeys(issues)),
        "shots": shots,
        "visual_approval": "pending",
    }


@app.post("/api/route")
def map_preview(s: Scene, vertical: bool = False):
    if s.template != "route":
        raise ValueError("Expected route")
    source = None
    if s.asset_id:
        a, source = library.fetch(s.asset_id)
        if a.category != "map":
            raise ValueError("Expected map asset")
    image, points, color = layer(s, source, (540, 960) if vertical else (960, 540))
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return {
        "points": points,
        "color": color,
        "background": base64.b64encode(buffer.getvalue()).decode(),
    }


@app.post("/api/story")
def plan_story(story: Story):
    return direct_story(story)


@app.post("/api/review")
def review(project: Project):
    from engine.director.cuts import manifest

    # Return small manifests, keeping all encoded frames on disk.
    samples = 3 if any(s.environment.preset == "cave" for s in project.scenes) else 2
    project.settings = project.settings.model_copy(update={
        "profile": "Preview", "fps": 12, "samples": samples,
        "delivery": "preview" if project.settings.delivery else None,
        "fidelity": "illustrative",
    })
    notes = continuity(project)
    segments = compile_plan(Render(project=project))[0]
    evidence = manifest(project, segments)
    rows = []
    for seg in segments:
        path = DATA / "render_cache" / seg.key
        complete = path.is_dir() and all(
            (path / f"{i:07}.jpg").is_file() for i in range(seg.length)
        )
        telemetry = DATA / "render_cache" / seg.plate / "camera.json"
        eyes = []
        if telemetry.is_file():
            try:
                samples = json.loads(telemetry.read_bytes())
                eyes = [x["eye"] for x in samples[:: max(1, len(samples) // 48)]]
            except json.JSONDecodeError:
                pass  # In-flight write, refreshed when the job finishes.
        rows.append(
            {
                "id": seg.scene.scene_id,
                "key": seg.key if complete else None,
                "frames": seg.length,
                "eye": eyes,
                "warnings": notes[seg.scene.scene_id]
                + evidence[seg.scene.scene_id]["warnings"],
                "cuts": evidence[seg.scene.scene_id]["cuts"],
            }
        )
    return rows


@app.get("/api/capabilities")
def registry_info():
    return {"providers": list(registry.providers.values()), "discovery": SOURCES}


@app.post("/api/plan")
def universal(brief: Brief, project_id: ID | None = None, stream: bool = False):
    p = read(project_id) if project_id else None
    references = {o.asset_id for s in p.scenes for o in s.objects} if p else set()
    if not stream:
        return propose(brief, references)

    def messages():
        events = SimpleQueue()

        def plan():
            try:
                result = propose(
                    brief, references, lambda name: events.put({"stage": name})
                )
                payload = result.model_dump(mode="json")
                if result.project:
                    path = DATA / "jobs" / (result.project.id + ".plan.json")
                    path.write_text(
                        json.dumps(
                            {"brief": brief.model_dump(mode="json"), "result": payload}
                        ),
                        encoding="utf8",
                    )
                events.put({"result": payload})
            except Exception as exc:  # noqa: BLE001 - report stream failures after headers are sent
                events.put({"error": str(exc)[:1200]})
            finally:
                events.put(None)

        Thread(target=plan, daemon=True).start()
        while (item := events.get()) is not None:
            yield json.dumps(item) + "\n"

    return StreamingResponse(
        messages(),
        media_type="application/x-ndjson",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"},
    )


@app.get("/api/plans/{key}")
def stored_plan(key: ID):
    path = DATA / "jobs" / (key + ".plan.json")
    if not path.exists():
        return None
    return json.loads(path.read_bytes())


@app.post("/api/direct")
def storyboard(data: dict[str, str]):
    return direct(data.get("script", ""))


@app.get("/api/asset-library")
def asset_library():
    # Include previous use while reading each saved revision only once.
    from .db import db

    with db.connect() as conn:
        return catalogue(
            conn.execute(sql.select(projects.c.id, projects.c.body)).mappings()
        )


@app.get("/api/acquisition")
def acquisition():
    config = providers.policy()
    root = config.folder()
    return {
        "policy": config,
        "cache_bytes": sum(p.stat().st_size for p in root.glob("*") if p.is_file()),
    }


@app.post("/api/acquisition/{provider}/{key}")
def acquire(provider: ID, key: ID, approve: bool = False):
    if not approve:
        raise HTTPException(422, "Approve the individual asset first")
    config = providers.policy()
    if not config.enabled:
        raise HTTPException(403, "External downloads disabled")

    def messages():
        events = SimpleQueue()

        def run():
            try:
                asset = providers.acquire(
                    provider,
                    key,
                    config,
                    notify=lambda name: events.put({"stage": name}),
                )
                events.put({"asset": asset.model_dump()})
            except Exception as exc:  # noqa: BLE001 - report failures to stream consumers
                events.put({"error": str(exc)[:600]})
            finally:
                events.put(None)

        Thread(target=run, daemon=True).start()
        while (item := events.get()) is not None:
            yield json.dumps(item) + "\n"

    return StreamingResponse(messages(), media_type="application/x-ndjson")


@app.get("/api/assets")
def assets(
    offset: int = Query(0, ge=0),
    limit: int | None = Query(None, ge=1, le=500),
    query: str = "",
    category: str | None = None,
):
    return library.listing(offset, limit, query, category)


@app.post("/api/references/analyse")
def analyse_references(request: references.Analysis):
    return references.analyse(request)


@app.get("/api/references")
def reference_history():
    return references.history()


@app.get("/api/licences")
def licences():
    return library.manifest()


@app.post("/api/assets")
def upload(
    file: UploadFile,
    license: str = Form(...),
    source: str = Form(...),
    tags: str = Form(""),
    commercial_use: str = Form("unknown"),
    axis: str = Form("AUTO"),
    sidecars: list[UploadFile] | None = None,
):
    try:
        stream = file.file
        if sidecars and file.filename.lower().endswith(".gltf"):
            from engine.assets.models import LIMIT, embed_gltf

            if (
                len(sidecars) > 128
                or sum(i.size or 0 for i in [file, *sidecars]) > LIMIT
                or len({i.filename for i in sidecars}) != len(sidecars)
            ):
                raise ValueError("Too many, duplicate or oversized dependencies")

            stream = BytesIO(
                embed_gltf(
                    json.load(stream),
                    {item.filename: item.file.read() for item in sidecars},
                )
            )
        return library.ingest(
            stream,
            file.filename,
            license,
            source,
            tags.split(",") if tags else [],
            commercial_use,
            axis,
        )
    except Exception as e:
        raise HTTPException(422, f"Cannot import media. {e}") from e


class AssetReview(QualityReview):
    production_class: ProductionClass | None = None
    origin: AssetOrigin | None = None
    production_note: str = Field("", max_length=2000)
    inspected_checksum: str = ""


@app.put("/api/assets/{key}/quality")
def grade_asset(key: ID, review: AssetReview):
    try:
        asset, path = library.fetch(key)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc
    if asset.category not in ("model", "animation"):
        raise HTTPException(
            422, "Only models and motion clips have stage quality ratings"
        )
    if (
        asset.generation
        and not asset.generation.parameters["detail"]
        and (review.approved or review.quality not in ("proxy", "unrated"))
    ):
        raise HTTPException(
            422, "Rebuild this preview proxy with full geometry before review."
        )
    if review.approved and (
        not rights(asset)
        or asset.missing
        or asset.skin_audit.get("status") == "failed"
        or review.production_class in ("rejected", "placeholder")
        or review.quality not in ("closeup", "hero", "midground", "background")
    ):
        raise HTTPException(
            422, "Approval requires a reviewed model and confirmed rights"
        )
    if "redistribution" in review.model_fields_set:
        asset.redistribution = review.redistribution
    if "attribution" in review.model_fields_set:
        asset.attribution = review.attribution
    asset.approved = review.approved
    asset.period = review.period
    asset.purpose = review.purpose
    asset.quality = review.quality
    asset.material_quality = review.material_quality
    asset.rig_quality = review.rig_quality
    if review.origin and not asset.generation:
        asset.origin = review.origin
    # A legacy tier-only save cannot grant production approval or clear a rejection.
    if review.production_class is None and asset.production_class == "rejected":
        raise ValueError("Re-review the rejected asset explicitly.")
    asset.production_class = review.production_class or (
        "placeholder" if review.quality == "placeholder" else "preview"
    )
    asset.production_note = review.production_note
    asset.reviewed_checksum = ""
    if asset.production_class == "approved":
        if not review.approved or not review.production_note.strip():
            raise ValueError("Confirm detail approval and record the human inspection.")
        if review.inspected_checksum != asset.checksum or not path.is_file() or library.sha(path) != asset.checksum:
            raise ValueError("Inspect the current file before production approval.")
        asset.reviewed_checksum = asset.checksum
        if asset.category == "model":
            problems = model_gaps(asset, asset.quality, 1024)
            if problems:
                raise ValueError(". ".join(problems))
        elif (
            not asset.animations or asset.skeleton != "humanoid" or asset.rig_issues
            or not asset.attribution or asset.redistribution == "unknown"
        ):
            raise ValueError("Confirm motion compatibility, attribution and redistribution terms.")
    else:
        asset.production_class = classification(asset)
    library.save(asset)
    return asset


@app.get("/api/assets/{key}")
def asset(key: ID, thumb: bool = False, download: bool = False):
    a, path = library.fetch(key)
    if thumb and a.thumbnail:
        return FileResponse(library.LIB / a.thumbnail)
    if download or a.category not in ("audio", "video", "photo"):
        return FileResponse(
            path, media_type="application/octet-stream", filename=path.name
        )
    return FileResponse(path)


@app.get("/api/package/{key}")
def package(key: ID):
    p = get_project(key)
    dest = DATA / "jobs" / (uid() + ".zip")
    with zipfile.ZipFile(dest, "w") as z:
        z.writestr("project.json", p.model_dump_json(indent=2))
        for k, (a, file) in library.dependencies(p).items():
            z.write(file, "assets/" + file.name)
            z.writestr("assets/" + k + ".json", a.model_dump_json(indent=2))
            if a.thumbnail:
                z.write(library.LIB / a.thumbnail, "assets/" + a.thumbnail)
    return FileResponse(
        dest, filename="CineForge.zip", background=BackgroundTask(dest.unlink)
    )


@app.get("/api/jobs")
def list_jobs():
    items = history()
    for job in items:
        key = job["id"]
        if key.startswith("world_"):
            job["kind"] = "world"
        if key.startswith("model_"):
            job["kind"] = "model"
        if key.startswith(("stills_", "site_")):
            job["kind"] = key.split("_",1)[0]
        if job.get("kind") != "model" or job["state"] != "complete":
            job.pop("asset_id", None)
        if job["state"] == "running":
            job["started"] = started.get(key)
            job["has_frame"] = key in latest_frames
    return items


@app.get("/api/events")
async def events(request: Request):
    async def changes():
        last = None
        while session.authorized(request):
            payload = json.dumps(await asyncio.to_thread(list_jobs))
            if last != payload:
                yield f"data: {payload}\n\n"
                last = payload
            await asyncio.sleep(0.55)

    return StreamingResponse(
        changes(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def mapped_job(key, complete=True):
    if not key.startswith(("stills_", "site_")):
        raise HTTPException(404)
    found = rows(sql.select(jobs.c.state, jobs.c.spec).where(jobs.c.id == key))
    if not found or (complete and found[0]["state"] != "complete"):
        raise HTTPException(404, "No completed location job")
    return locations.Study.model_validate_json(found[0]["spec"])


@app.post("/api/locations/omdb")
def submit_location(study: locations.Study):
    if not read(study.project):
        raise HTTPException(404, "Unknown project")
    if study.recover:
        prior = mapped_job(study.recover, complete=False)
        if prior.model_copy(update={"recover": study.recover}) != study:
            raise HTTPException(409, "Cannot change settings during recovery")
    if study.reviewed:
        previous = mapped_job(study.reviewed)
        if (
            previous.reviewed
            or previous.project != study.project
            or previous.profile != study.profile
            or study.force
            or study.fetch
        ):
            raise HTTPException(
                409, "Review must match this project and render profile"
            )
    prefix = "site_" if study.reviewed else "stills_"
    name = (
        "C15 · " + study.profile + (" · 5 s" if study.reviewed else " · Three stills")
    )
    return enqueue(prefix + uid(), study.project, name, study)


@app.post("/api/jobs/{key}/film")
def render_reviewed(key: ID):
    study = mapped_job(key)
    return submit_location(
        locations.Study(project=study.project, profile=study.profile, reviewed=key)
    )


@app.get("/api/jobs/{key}/evidence/{name}")
def location_evidence(key: ID, name: str):
    allowed = {
        "provenance.json",
        "blender.log",
        "licences.json",
        "stage.json",
        "scene.blend",
        "frame-000.png",
        "frame-060.png",
        "frame-119.png",
        "take-report.json",
        "runs.jsonl",
    }
    if name not in allowed:
        raise HTTPException(404)
    path = mapped_job(key, complete=name != "blender.log").folder(key) / name
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, headers={"Cache-Control": "no-store"})


@app.post("/api/jobs")
def submit(r: Render):
    segments, _ = compile_plan(r)
    name = segments[0].scene.title if r.scene_id else r.project.name
    cfg = r.project.settings
    intent = (
        "Production · pending visual review"
        if cfg.production
        else "Preview"
        if cfg.delivery == "preview" or not cfg.delivery and cfg.profile == "Preview"
        else "Illustrative study"
    )
    return enqueue(uid(), r.project.id, f"{name} · {cfg.profile} · {intent}", r)


@app.post("/api/models/build")
def build_model(request: generation.Build):
    return submit_model(request.snapshot())


def submit_model(job):
    return enqueue("model_" + uid(), job.project, "Build model · " + job.object_id, job)


def enqueue(key, project, name, request):
    write(
        jobs.insert().values(
            id=key,
            created=time.time(),
            project=project,
            name=name,
            state="queued",
            progress=0,
            detail="Waiting",
            spec=request.model_dump_json(),
        )
    )
    return {"id": key}


@app.get("/api/jobs/{key}/frame")
def latest_frame(key: ID):
    frame = latest_frames.get(key)
    if frame is None or not frame.is_file():
        raise HTTPException(404, "No active frame")
    return FileResponse(frame, headers={"Cache-Control": "no-store"})


@app.get("/api/jobs/{key}/log")
def job_log(key: ID):
    path = DATA / "jobs" / f"{key}.log"
    if not path.is_file():
        raise HTTPException(404, "No render log")
    return FileResponse(path, media_type="text/plain")


@app.post("/api/jobs/{key}/cancel")
def cancel_job(key: ID):
    if not write(
        jobs.update()
        .where(jobs.c.id == key, jobs.c.state == "queued")
        .values(state="cancelled", detail="Cancelled")
    ):
        flag = interrupts.get(key)
        if flag is not None:
            flag.set()
        elif not rows(sql.select(jobs.c.id).where(jobs.c.id == key)):
            raise HTTPException(404, "Unknown job")
    return {"id": key}


@app.post("/api/jobs/{key}/retry")
def retry(key: ID, confirmation: dict | None = None):
    job = rows(sql.select(jobs.c.spec).where(jobs.c.id == key))
    if not job:
        raise HTTPException(404)
    if key.startswith("world_ssh_") and (confirmation or {}).get("confirm_gpu") is not True:
        raise HTTPException(409, "Confirm a new remote transfer and time limit before resuming.")
    # Chat turns keep a stable job ID so recovery updates the same inline player.
    if key.startswith("world_") or rows(
        sql.select(chat.turns.c.id).where(chat.turns.c.id == key)
    ):
        if write(
            jobs.update()
            .where(jobs.c.id == key, jobs.c.state.in_(["failed", "cancelled"]))
            .values(state="queued", detail="Recovering")
        ):
            return {"id": key}
        raise HTTPException(409, "Only interrupted jobs can resume")
    if key.startswith(("stills_", "site_")):
        study = mapped_job(key, complete=False)
        if (study.folder(key) / "provenance.json").exists():
            study = study.model_copy(update={"recover": key})
        return submit_location(study)
    if key.startswith("model_"):
        return submit_model(generation.ModelJob.model_validate_json(job[0]["spec"]))
    return submit(Render.model_validate_json(job[0]["spec"]))


@app.get("/api/output/{key}.{ext}")
def output(key: ID, ext: str, download: bool = False):
    path = OUTPUT / (key + "." + ext)
    if key.startswith(("stills_", "site_")):
        study = mapped_job(key)
        if not study.reviewed or ext != "mp4":
            raise HTTPException(404)
        folder = study.folder(key)
        path = folder / "reconstruction.mp4"
        manifest = json.loads((folder / "provenance.json").read_text())
        if (manifest["status"] != "complete" or manifest["job_id"] != key
                or not path.is_file() or locations.sha(path) != manifest["video"]["sha256"]):
            raise HTTPException(409, "Movie does not match this render job")
    if ext not in ("mp4", "srt") or not path.is_file():
        raise HTTPException(404)
    return FileResponse(
        path, filename=f"CineForge-{key if key.startswith('site_') else key[:6]}.{ext}" if download else None,
        headers={"Cache-Control": "no-store"},
    )


dist = ROOT / "apps/studio/dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="studio")
