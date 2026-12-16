"""Queue trusted static recipes and retain the measured, immutable Blender result."""

import hashlib
import json
import shutil
import subprocess
import tempfile
from time import monotonic
from typing import Literal

from PIL import Image, ImageStat
from pydantic import Field, model_validator

from engine.assets import library, references
from engine.assets.intelligence import rights
from engine.core import config
from engine.core.models import ID, Color, Generation, Model, Project
from engine.renderer.stage.recipes import FINISHES, RECIPES, STRUCTURES


def _digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def _identity(generator, parameters, color, refs):
    recipe = RECIPES[generator]
    return "gen_" + _digest(
        "static-1",
        generator,
        recipe.version,
        recipe.validate(parameters),
        color.lower(),
        sorted(refs),
    )


def _dimensions(parameters):
    return [parameters[k] / 100 for k in ("width_cm", "depth_cm", "height_cm")]


def _matches(measured, parameters):
    return len(measured) == 3 and all(
        abs(d - target) <= max(0.001, target * 0.005)
        for d, target in zip(measured, _dimensions(parameters))
    )


def compatible(asset, generator, parameters, color, references):
    """Exact static reuse only. A related name is insufficient for substitution."""
    meta = asset.generation
    if not (
        generator in STRUCTURES
        and meta
        and asset.approved
        and rights(asset)
        and asset.category == "model"
        and asset.polygons > 12
        and asset.quality in {"background", "midground", "hero", "closeup"}
        and not asset.missing
        and not asset.geometry_issues
        and asset.uv_status == "valid"
        and meta.generator == generator
        and meta.version == RECIPES[generator].version
        and meta.parameters == RECIPES[generator].validate(parameters)
        and meta.color.lower() == color.lower()
        and sorted(meta.references) == sorted(references)
        and _matches(asset.dimensions, meta.parameters)
        and asset.id == _identity(generator, parameters, color, references)
    ):
        return False
    path = library.LIB / asset.location
    return path.is_file() and library.sha(path) == asset.checksum


class ModelJob(Model):
    kind: Literal["model"] = "model"
    project: ID
    object_id: ID
    generator: ID
    parameters: dict[ID, int]
    color: Color
    references: list[ID] = Field(max_length=12)
    asset_id: ID

    @model_validator(mode="after")
    def validate_signature(self):
        if self.generator not in STRUCTURES:
            raise ValueError("Select a registered static structure.")
        if self.asset_id != _identity(
            self.generator, self.parameters, self.color, self.references
        ) or self.parameters != RECIPES[self.generator].validate(self.parameters):
            raise ValueError("The recipe changed. Replan the model before building.")
        return self


class Build(Model):
    project: Project
    scene_id: ID
    object_id: ID

    def snapshot(self):
        scene = next(
            (s for s in self.project.scenes if s.scene_id == self.scene_id), None
        )
        if not scene or not scene.world:
            raise ValueError("Select an existing world scene.")
        obj = next((o for o in scene.objects if o.id == self.object_id), None)
        spec = next((o for o in scene.world.objects if o.id == self.object_id), None)
        if not obj or not spec or obj.asset_id not in STRUCTURES:
            raise ValueError("Choose a static generator in the world.")
        params = RECIPES[obj.asset_id].validate(obj.parameters)
        if (
            obj.scale != 1
            or obj.asset_id != spec.asset_id
            or not spec.dimensions
            or not _matches(spec.dimensions, params)
            or obj.color.lower() != spec.color.lower()
        ):
            raise ValueError(
                "The model and world specification disagree. Replan before building."
            )
        references.summaries(spec.references)
        return ModelJob(
            project=self.project.id,
            object_id=obj.id,
            generator=obj.asset_id,
            parameters=params,
            color=obj.color,
            references=spec.references,
            asset_id=_identity(obj.asset_id, params, obj.color, spec.references),
        )


def _run(args, *, timeout, cancel):
    """Fixed Blender scripts only. Bound runtime and honour queue cancellation."""
    with (
        tempfile.TemporaryFile() as log,
        subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
        ) as process,
    ):
        deadline = monotonic() + timeout
        try:
            while process.poll() is None:
                cancel()
                if monotonic() >= deadline:
                    raise TimeoutError(
                        "Model construction exceeded the Blender time limit."
                    )
                try:
                    process.wait(0.18)
                except subprocess.TimeoutExpired:
                    pass
            if process.returncode:
                log.seek(max(0, log.tell() - 1800))
                raise ValueError(
                    "Model construction failed. " + log.read().decode(errors="replace")
                )
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def _check_preview(path):
    with Image.open(path) as image:
        gray = image.convert("L")
        # Evaluate the centre where the inspection camera places its subject.
        w, h = gray.size
        stats = ImageStat.Stat(gray.crop((w // 4, h // 4, w * 3 // 4, h * 3 // 4)))
    if stats.stddev[0] < 2 or not 4 < stats.mean[0] < 251:
        raise ValueError(
            "Preview is flat or clipped. Revise the material and inspect again."
        )


def build(job: ModelJob, update, cancel):
    start = monotonic()
    key = job.asset_id
    recipe = RECIPES[job.generator]
    # Regenerating a world intentionally creates a new Project. Number each
    # recipe family's distinct versions across those project boundaries.
    lineage = job.generator
    update(5, "Checking reference provenance and previous models")
    reports = references.summaries(job.references)
    previous = None
    for entry in library.records():
        cancel()
        meta = entry.generation
        if entry.id == key:
            path = library.LIB / entry.location
            if (
                not meta
                or not path.is_file()
                or library.sha(path) != entry.checksum
                or not entry.thumbnail
                or not (library.LIB / entry.thumbnail).is_file()
            ):
                raise ValueError(
                    "Existing version is missing or changed. Restore it before reuse."
                )
            update(100, "Reused the stored geometry and preview")
            return entry
        if (
            meta
            and meta.lineage == lineage
            and (not previous or entry.version > previous.version)
        ):
            previous = entry
    if not config.BLENDER:
        raise ValueError("Install Blender 4.5 LTS for model generation.")
    folder = library.LIB / "builds" / key
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{key}.blend"
    checkpoint = folder / "measured.json"
    inputs = folder / "recipe.json"
    inputs.write_text(job.model_dump_json(), encoding="utf8")

    def run(args, *, timeout):
        _run(args, timeout=timeout, cancel=cancel)

    if (
        checkpoint.is_file()
        and path.is_file()
        and (
            (saved := json.loads(checkpoint.read_bytes()))["checksum"]
            == library.sha(path)
        )
    ):
        update(42, "Resuming after the geometry checkpoint")
        evidence = saved["evidence"]
    else:
        update(18, "Constructing static geometry and checking topology")
        run(
            [
                config.BLENDER,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python",
                str(config.ROOT / "engine/renderer/stage/freeze.py"),
                "--",
                str(inputs),
            ],
            timeout=120,
        )
        evidence = json.loads((folder / "mesh.json").read_bytes())
        tmp = checkpoint.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"checksum": library.sha(path), "evidence": evidence})
        )
        tmp.replace(checkpoint)
    cancel()
    update(58, "Inspecting the saved model and rendering the Cycles preview")
    views = [view for report in reports for view in report["views"]]
    permission = (
        "allowed"
        if all(
            v["commercial_use"] == "allowed" and rights(library.fetch(v["asset_id"])[0])
            for v in views
        )
        else "unknown"
    )
    if any(v["commercial_use"] == "restricted" for v in views):
        permission = "restricted"
    asset = library.inspect(
        path,
        key,
        recipe.subject,
        "Original procedural work",
        "CineForge static generator " + job.generator,
        [recipe.subject, FINISHES[job.parameters["finish"]], "generated"],
        permission,
        study_runner=run,
    )
    update(85, "Checking UVs, materials, exposure and measured dimensions")
    if (
        not _matches(asset.dimensions, job.parameters)
        or asset.geometry_issues
        or asset.uv_status != "valid"
        or not asset.materials
        or asset.polygons <= 12
        or asset.missing
        or not asset.thumbnail
    ):
        raise ValueError(
            f"Inspection failed after {evidence['attempts']} mesh pass(es). "
            f"Bounds {asset.dimensions}, UVs {asset.uv_status}, issues {asset.geometry_issues}."
        )
    _check_preview(library.LIB / asset.thumbnail)
    cancel()
    warnings = [
        "Static illustration. Inspect the rendered geometry, scale and rights before approval."
    ]
    if evidence["open_edges"]:
        warnings.append(
            "Open surfaces present. This mesh is unsuitable for solid simulation."
        )
    if permission != "allowed":
        warnings.append("Unconfirmed reference rights prevent approval.")
    asset.attribution = "CineForge original procedural geometry"
    if not job.parameters["detail"]:
        asset.quality = "proxy"
        warnings.append("Proxy for blocking. Build full detail before approval.")
    asset.version = previous.version + 1 if previous else 1
    asset.purpose = recipe.subject
    asset.processing_seconds = round(monotonic() - start, 3)
    asset.generation = Generation(
        generator=job.generator,
        version=recipe.version,
        parameters=job.parameters,
        references=job.references,
        color=job.color,
        warnings=warnings,
        provenance=[
            f"{v['asset_id']} · {v['checksum']} · {v['source']} · {v['license']} · {v['attribution']} "
            f"· commercial use {v['commercial_use']} · redistribution {v['redistribution']}"
            for v in views
        ],
        lineage=lineage,
        previous=previous.id if previous else None,
        **evidence,
    )
    library.install_generated(asset, path)
    shutil.rmtree(folder, ignore_errors=True)
    update(100, "Saved a new version for review in Assets")
    return asset
