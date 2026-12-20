"""Mapped studies share Studio's database queue, SSE and Blender runner."""

import json
from typing import Literal

from engine.core.config import DATA, capabilities
from engine.core.models import ID, Model
from engine.geospatial.site import profile, sha
from scripts import location
from scripts.location_evidence import write
from scripts.verify_location import inspect_scene


class Study(Model):
    project: ID
    profile: Literal["preview", "production", "cinematic"]
    fetch: bool = False
    force: bool = False
    reviewed: ID | None = None
    recover: ID | None = None

    def folder(self, key):
        return DATA / "outputs" / "omdb" / self.profile / key

    def read_review(self):
        folder = self.folder(self.reviewed)
        review = json.loads((folder / "provenance.json").read_text())
        if (
            review["job_id"] != self.reviewed
            or review["status"] != "complete"
            or review["requested_indices"] != [0, 60, 119]
        ):
            raise ValueError("Render the three inspection stills before exporting.")
        for i in review["requested_indices"]:
            if sha(folder / f"frame-{i:03d}.png") != review["frames"][str(i)]["sha256"]:
                raise ValueError("Review still changed. Regenerate the stills.")
        return review


def run(key, study, update, cancel, on_frame):
    dest = study.folder(key)
    dest.mkdir(exist_ok=True, parents=True)
    cfg = profile("omdb")
    width, height, _ = location.PROFILES[study.profile]
    update(0, f"Checking C15 sources · {width} × {height}")
    cancel()
    site, maps = location.prepare(
        cfg,
        DATA / "locations" / cfg["id"],
        study.fetch,
        location.map_resolution(cfg, width),
    )
    if "disp" not in maps and study.profile != "preview":
        raise ValueError(
            "Enable OSM and Poly Haven downloads for the full material set."
        )
    hardware = capabilities()
    reviewed = study.read_review() if study.reviewed else None
    resume = reviewed
    record = dest / "provenance.json"
    if study.recover:
        prior = study.folder(study.recover) / "provenance.json"
        if prior.exists():
            resume = json.loads(prior.read_text())
    if record.exists():
        # Same queue ID after an interrupted host, including forced builds.
        prior = json.loads(record.read_text())
        if prior["status"] == "complete" and study.reviewed:
            if sha(dest / "reconstruction.mp4") != prior["video"]["sha256"]:
                raise ValueError("Published movie changed. Start a new job.")
            update(100, "Recovered verified movie")
            return
        resume = prior
    write(dest / "hardware.json", hardware)
    progress = 0

    def frame(path, count, total):
        nonlocal progress
        progress = round(count * 90 / total, 1)
        on_frame(path)

    result = location.execute(
        site,
        maps,
        study.profile,
        None,
        "GPU" if hardware["gpu"] else "CPU",
        list(range(120)) if study.reviewed else [0, 60, 119],
        dest,
        job_id=key,
        force=study.force and not resume,
        resume=resume,
        blender_version=hardware["blender"],
        cancel=cancel,
        progress=lambda message: update(progress, message),
        on_frame=frame,
        verify=bool(study.reviewed),
        reviewed=reviewed,
    )
    if not study.reviewed:
        update(95, "Checking saved Blender scene")
        inspect_scene(dest)
    update(
        100,
        f"{width} × {height} · {len(result['frames'])} frames · {len(result['reused'])} reused · {key}",
    )
