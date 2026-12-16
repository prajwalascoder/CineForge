"""Local, immutable measurement notes. Source images stay in the asset library."""

import hashlib
import json
import math
import re
from statistics import median
from typing import Annotated, Literal

import numpy as np
from PIL import Image, ImageOps
from pydantic import Field, model_validator

from engine.assets import library
from engine.assets.intelligence import rights
from engine.core.models import ID, Color, Model, uid

Metres = Annotated[float, Field(gt=0, le=100000)]
Estimate = Metres | None


class View(Model):
    asset_id: ID
    kind: Literal["photo", "diagram", "map", "floor_plan", "technical", "model"]
    view: Literal["front", "side", "top", "perspective"] = "perspective"
    span_m: Metres | None = None
    span_px: float | None = Field(None, ge=1)

    @model_validator(mode="after")
    def calibration(self):
        if (self.span_m is None) != (self.span_px is None):
            raise ValueError("Provide both a pixel span and its measured length.")
        return self


class Analysis(Model):
    views: list[View] = Field(min_length=1, max_length=12)
    dimensions: tuple[Estimate, Estimate, Estimate] = (None, None, None)
    subject: str = Field("", max_length=120)
    material: str = Field("", max_length=120)
    color: Color | None = None


def _read(key, expected=None):
    a, path = library.fetch(key)
    if (
        not path.is_file()
        or path.stat().st_size > 128 << 20
        or expected
        and expected != a.checksum
        or library.sha(path) != a.checksum
    ):
        raise ValueError(f"Missing, changed or oversized reference {a.name}")
    return a, path


def _material(rgb):
    r, g, b = map(int, rgb)
    if max(rgb) - min(rgb) < 20:
        return "metal" if r >= 175 else "stone"
    if r > g > b and r - b > 30:
        return "wood"
    if b > r and g > r:
        return "water" if b > g else "vegetation"
    return "unknown"


def _raster(path, view, row):
    notes = row["notes"]
    with Image.open(path) as image:
        if image.width * image.height > 40_000_000:
            raise ValueError("Use a reference of at most 40 megapixels.")
        im = ImageOps.exif_transpose(image)
        width, height = im.size
        if view.span_px and view.span_px > math.hypot(width, height):
            raise ValueError("Pixel span exceeds the image diagonal.")
        row.update(width=width, height=height)
        im.thumbnail((768, 768))
        rgba = np.asarray(im.convert("RGBA"), dtype=np.int16)

    # An alpha silhouette or contrast against a near-uniform border gives a
    # reproducible envelope for isolated objects and orthographic drawings.
    rgb = rgba[:, :, :3]
    alpha = rgba[:, :, 3]
    border = np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]))
    delta = np.abs(rgb - np.median(border, axis=0)).max(axis=2)
    mask = alpha >= 128 if (alpha < 32).any() else delta > 35
    y, x = np.nonzero(mask)
    if len(x) < 4 or mask.mean() > 0.94:
        notes.append("No isolated silhouette. Supply object measurements manually.")
        return
    span_x = (int(x.max() - x.min()) + 1) * width / im.width
    span_y = (int(y.max() - y.min()) + 1) * height / im.height
    row["envelope_px"] = [round(span_x, 2), round(span_y, 2)]
    color = np.median(rgb[mask], axis=0).astype(int)
    row["color"] = "#{:02x}{:02x}{:02x}".format(*color)
    if view.kind == "photo":
        row["material"] = _material(color)
        notes.append("Material guessed from colour alone. Check surface and lighting.")
    aspect = span_x / span_y
    row["subject"] = (
        "tall vertical structure"
        if aspect < 0.5
        else "long horizontal structure"
        if aspect > 2
        else "compact form"
    )
    notes.append(
        "Shape from foreground bounds. Check for cropping and background clutter."
    )
    if view.span_px is not None:
        scale = view.span_m / view.span_px
        row["approx_m"] = [round(q * scale, 6) for q in (span_x, span_y)]
        if view.view == "perspective":
            notes.append(
                "Perspective measurements describe only the calibration plane."
            )
        else:
            notes.append("Assumes an orthographic view and uniform scale.")


def _view(view):
    a, path = _read(view.asset_id)
    row = dict(
        **view.model_dump(),
        width=0,
        height=0,
        checksum=a.checksum,
        source=a.source,
        license=a.license,
        attribution=a.attribution,
        commercial_use=a.commercial_use,
        redistribution=a.redistribution,
        notes=[],
        confidence="low",
    )
    if not rights(a):
        row["notes"].append(
            "Reference only. Confirm rights before using derived details."
        )
    if a.category == "photo" and view.kind != "model":
        _raster(path, view, row)
    elif a.category == "model" and view.kind == "model":
        if view.span_px:
            raise ValueError("Use metric dimensions for an imported mesh.")
        if len(a.dimensions) != 3 or min(a.dimensions) <= 0:
            raise ValueError("A reference model needs three inspected dimensions.")
        row.update(bounds_m=a.dimensions, materials=a.materials, subject=a.name)
        row["notes"].append("Measured mesh bounds. Confirm the author's units.")
    elif a.category == "map" and view.kind == "map":
        if view.span_px:
            raise ValueError("Select a raster map for pixel calibration.")
        row["notes"].append(
            "GeoJSON context only. Supply measured dimensions manually."
        )
    else:
        raise ValueError(
            "Choose a raster image, map or inspected model of the selected type."
        )
    return row


def _digest(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


def analyse(request: Analysis):
    views = [_view(view) for view in request.views]
    axes = {"front": (0, 2), "side": (1, 2), "top": (0, 1)}
    samples = [[], [], []]
    for row in views:
        if "bounds_m" in row:
            for axis, value in enumerate(row["bounds_m"]):
                samples[axis].append(value)
        elif "approx_m" in row and row["view"] in axes:
            for axis, value in zip(axes[row["view"]], row["approx_m"]):
                samples[axis].append(value)
    estimates = list(request.dimensions)
    warnings = [
        "Illustrative bounds only. No depth recovery, historical verification or rights approval."
    ]
    for i, values in enumerate(samples):
        if estimates[i] is not None:
            continue
        if not values or not 0 < min(values) <= max(values) <= 100000:
            warnings.append(f"Missing usable {'XYZ'[i]} measurement.")
        elif max(values) > 1.1 * min(values):
            warnings.append(
                f"Views disagree on {'XYZ'[i]} by over 10%. Supply a correction."
            )
        else:
            estimates[i] = median(values)

    def hint(field):
        return next((v[field] for v in views if v.get(field)), "")

    record = {
        "views": views,
        "estimates": estimates,
        "warnings": warnings,
        "corrections": request.model_dump(exclude={"views"}),
        "subject": request.subject or hint("subject"),
        "material": request.material or hint("material"),
        "capabilities": {"silhouette": True, "photogrammetry": False, "ai": False},
    }
    if all(estimates):
        record["dimensions"] = estimates
    # Ink colour is not a material measurement. Only sample photos.
    sampled = next(
        (v["color"] for v in views if v["kind"] == "photo" and "color" in v), None
    )
    if request.color or sampled:
        record["color"] = request.color or sampled
    key = _digest(record)
    folder = library.LIB / "references"
    folder.mkdir(exist_ok=True)
    tmp = folder / f"{uid()}.tmp"
    tmp.write_text(json.dumps(record), encoding="utf8")
    tmp.replace(folder / f"{key}.json")
    return {"id": key, **record}


def summaries(ids: list[str]) -> list[dict]:
    result = []
    for key in ids:
        if not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("Invalid reference ID.")
        path = library.LIB / "references" / f"{key}.json"
        if not path.is_file():
            raise ValueError("Reference analysis is missing.")
        record = json.loads(path.read_bytes())
        if _digest(record) != key:
            raise ValueError("Reference analysis has changed.")
        for row in record["views"]:
            _read(row["asset_id"], row["checksum"])
        result.append({"id": key, **record})
    return result


def history():
    folder = library.LIB / "references"
    items = sorted(folder.glob("*.json"), key=lambda path: -path.stat().st_mtime)
    # No rehashing potentially large media just to list metadata. Recheck at planning.
    return [{"id": path.stem, **json.loads(path.read_bytes())} for path in items]
