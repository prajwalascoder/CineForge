"""Rank compatible installed objects. Explicit selections fail closed."""

from engine.assets import library, providers
from engine.assets.intelligence import (
    classification,
    rank,
    relevance,
    rights,
    source_priority,
)
from engine.core.semantic import Finding
from engine.renderer.stage.recipes import RECIPES, parameters

PROCEDURAL = frozenset(RECIPES) | frozenset(
    {
        "cf_belt",
        "cf_route_line",
        "cf_planet",
        "cf_star",
        "cf_moon",
        "cf_asteroid",
        "cf_motor",
        "cf_rov",
        "cf_submarine",
        "cf_wreck",
        "cf_sculpture",
        "cf_bearing",
        "cf_diver",
        "cf_survey",
    }
)
SOURCES = {
    "Poly Haven": "https://polyhaven.com/models",
    "Kenney": "https://kenney.nl/assets",
    "NASA": "https://science.nasa.gov/3d-resources/",
}


def resolve(entity, spec, actions, assets, project_ids=(), need=None, strict=False):
    reasons = []
    choices = []

    def reject(a, msg):
        reasons.append(f"{a.name} · {msg}")
        if need:
            need.evidence.append(f"{a.id} rejected · {msg}")

    for a in assets:
        if entity.geometry:
            if a.id != entity.geometry:
                continue
        elif not relevance(a, entity.subject):
            continue
        if not entity.geometry and relevance(a, entity.subject) < 90:
            reject(a, "Tag the exact subject before automatic use")
            continue
        if classification(a) in ("rejected", "placeholder"):
            reject(a, f"Replace {classification(a)} asset")
            continue
        if (
            a.category != "model"
            or not a.polygons
            or a.quality not in ("closeup", "hero", "midground", "background")
        ):
            reject(a, "Review model quality and mesh")
            continue
        if strict:
            from engine.assets.fidelity import model_gaps

            gaps = model_gaps(a, "closeup" if need and need.detail == "hero" else "hero", 1024)
            if gaps:
                reject(a, ", ".join(gaps))
                continue
        if not rights(a):
            reject(a, "Confirm source and commercial licence")
            continue
        if (
            a.missing
            or a.scale <= 0
            or len(a.dimensions) != 3
            or min(a.dimensions) <= 0
        ):
            reject(a, "Repair missing textures, scale or bounds")
            continue
        if (
            need
            and not a.approved
            and (
                need.detail == "hero"
                or (need.detail != "background" and a.quality == "background")
            )
        ):
            reject(a, "Explicit production approval required for this shot")
            continue
        if (
            spec.id
            in ("submarine", "wreck", "train", "motor", "spacecraft", "settlement")
            or entity.kind in ("human", "animal", "environment")
            or set(actions) - {"rotate", "sail", "drive", "fly", "dive", "stop"}
        ):
            reject(a, "Rig or component animation needs a dedicated adapter")
            continue
        if entity.skeleton and a.rig != entity.skeleton:
            reject(a, "Rig mismatch")
            continue
        priority = (
            rank(a, need, project_ids, explicit=bool(entity.geometry))
            if need
            else (a.approved, source_priority(a), a.id in project_ids, a.quality == "hero", a.version, a.id)
        )
        if not priority:
            reject(a, "Rig, physical dimensions or period mismatch")
            continue
        choices.append((priority, a))
    selected = None
    for score, a in sorted(choices, reverse=True, key=lambda row: row[0]):
        try:
            pending = [a.id, *entity.dependencies]
            checked = set()
            while pending:
                key = pending.pop()
                if key in checked:
                    continue
                checked.add(key)
                item, file = library.fetch(key)
                if not file.is_file() or library.sha(file) != item.checksum:
                    raise ValueError("Missing or changed " + key)
                pending.extend(item.dependencies)
                if not rights(item):
                    raise ValueError("Unconfirmed dependency rights " + key)
                if classification(item) in ("rejected", "placeholder"):
                    raise ValueError("Replace unsuitable dependency " + key)
                if strict and item.category in ("model", "animation") and classification(item) != "approved":
                    raise ValueError("Review production dependency " + key)
            if need:
                need.alternatives.append(
                    {
                        "id": a.id,
                        "name": a.name,
                        "approved": a.approved,
                        "quality": a.quality,
                        "production_class": classification(a),
                        "score": score[2],
                        "project": a.id in project_ids,
                    }
                )
            if not selected:
                selected = a
                if need:
                    need.dependencies = sorted(checked - {a.id})
        except (OSError, ValueError) as exc:
            reject(a, str(exc))
    if selected:
        a = selected
        if need:
            need.production_class = classification(a)
            need.origin = "generated" if a.generation else a.origin
            need.commercial_use = a.commercial_use
            need.redistribution = a.redistribution
            need.source, need.licence, need.checksum, need.attribution = (
                a.source,
                a.license,
                a.checksum,
                a.attribution,
            )
            need.triangles = a.polygons * 2
            need.texture_bytes = sum(w * h * 4 for w, h in a.texture_sizes.values())
            need.evidence.append(
                "Validated the explicitly selected model"
                if entity.geometry
                else "Ranked by review, provenance, semantic fit, project reuse, detail and version"
            )
        return a.id, Finding(
            subject=entity.id,
            state="Ready",
            detail=f"{a.name} v{a.version} · {a.source} · {a.license} · {a.checksum}",
        )
    if strict or entity.geometry or spec.status == "Requires assets" or entity.dependencies:
        if need:
            need.offers = providers.discover(entity.subject)
        why = (
            ", ".join(dict.fromkeys(reasons))
            or "Import and tag a compatible licensed asset"
        )
        if strict:
            why = "Photorealistic " + entity.subject + " needs reviewed production geometry. " + why
        if entity.kind == "animal":
            why = (
                f"Missing verified {entity.subject} mesh, {need.rig if need else 'species'} rig and compatible swim cycle. "
                + why
            )
        return None, Finding(subject=entity.id, state="Requires asset", detail=why)
    asset = spec.assets[0]
    if need:
        need.production_class = "preview"
        need.origin = "procedural"
        if asset in RECIPES:
            recipe = RECIPES[asset]
            need.parameters = parameters(asset, entity.metadata)
            need.material = recipe.material
            need.triangles = recipe.triangles
        need.source = "CineForge" if asset != "land" else "Natural Earth"
        need.licence = (
            "Original procedural work" if asset != "land" else "Public domain"
        )
        need.evidence.append(
            "No compatible reviewed local model · using registered generator " + asset
        )
    return asset, Finding(
        subject=entity.id,
        state="Ready",
        detail=f"CineForge procedural · {asset} v{RECIPES[asset].version if asset in RECIPES else 1}"
        + (
            " · skipped local match: " + ", ".join(dict.fromkeys(reasons))
            if reasons
            else ""
        ),
    )
