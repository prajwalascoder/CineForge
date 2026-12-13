"""Rank compatible installed objects. Explicit selections fail closed."""

from engine.assets import library
from engine.core.semantic import Finding

PROCEDURAL = frozenset(
    {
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
    }
)
SOURCES = {
    "Poly Haven": "https://polyhaven.com/models",
    "Kenney": "https://kenney.nl/assets",
    "NASA": "https://science.nasa.gov/3d-resources/",
}


def resolve(entity, spec, actions, assets, project_ids=()):
    name = entity.subject.casefold()
    candidates = []
    reasons = []
    for a in assets:
        if entity.geometry:
            if a.id != entity.geometry:
                continue
        elif name not in {a.name.casefold(), *[t.casefold() for t in a.tags]}:
            continue
        if (
            a.category != "model"
            or a.quality not in ("hero", "midground")
            or not a.polygons
        ):
            reasons.append("Review model quality and mesh")
            continue
        if (
            a.commercial_use != "allowed"
            or a.license.lower() in ("unknown", "unspecified")
            or a.source.lower() == "unknown"
        ):
            reasons.append("Confirm source and commercial licence")
            continue
        if (
            a.missing
            or a.scale <= 0
            or not a.dimensions
            or not all(d > 0 for d in a.dimensions)
        ):
            reasons.append("Repair missing textures, scale or bounds")
            continue
        if (
            spec.id in ("submarine", "wreck")
            or entity.kind in ("human", "animal")
            or set(actions)
            - {
                "rotate",
                "sail",
                "drive",
                "fly",
                "dive",
                "stop",
            }
        ):
            reasons.append("Rig or component animation needs a dedicated adapter")
            continue
        if entity.skeleton and a.rig != entity.skeleton:
            reasons.append("Rig mismatch")
            continue
        candidates.append(
            (a.id in project_ids, a.quality == "hero", a.version, a.id, a)
        )
    for *_, a in sorted(candidates, reverse=True, key=lambda v: v[:-1]):
        try:
            for key in [a.id, *a.dependencies, *entity.dependencies]:
                item, file = library.fetch(key)
                if not file.is_file() or library.sha(file) != item.checksum:
                    raise ValueError("Missing or changed " + key)
            return a.id, Finding(
                subject=entity.id,
                state="Ready",
                detail=f"{a.name} v{a.version} · {a.source} · {a.license} · {a.checksum}",
            )
        except ValueError as exc:
            reasons.append(str(exc))
    asset = spec.assets[0]
    if entity.geometry or spec.status == "Requires assets" or entity.dependencies:
        reason = (
            ", ".join(dict.fromkeys(reasons))
            or "Import and tag a compatible licensed asset"
        )
        return None, Finding(subject=entity.id, state="Requires asset", detail=reason)
    return asset, Finding(
        subject=entity.id,
        state="Ready",
        detail=f"CineForge procedural · {asset} v1"
        + (
            " · skipped local match: " + ", ".join(dict.fromkeys(reasons))
            if reasons
            else ""
        ),
    )
