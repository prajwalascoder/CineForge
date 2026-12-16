"""Deterministic semantic search and shot-level requirements. No network access."""

import re
from math import log2

from pydantic import Field

from engine.core.models import Model

ALIASES = (
    ("research submarine", "submarine", "research submersible", "survey submersible"),
    ("shipwreck", "wreck", "sunken freighter"),
    ("electric motor", "motor"),
    ("research vessel", "survey vessel", "research ship"),
    ("lorry", "truck"),
    ("train", "passenger train", "railcar"),
    ("airplane", "passenger aircraft", "aircraft", "plane"),
    ("moon", "natural satellite"),
    ("spacecraft", "space probe", "orbiter"),
    ("desk lamp", "task lamp", "desk lamp arm"),
    ("human", "person", "inhabitant"),
)
RIGS = {
    "whale": "cetacean",
    "dolphin": "cetacean",
    "fish": "fish",
    "shark": "fish",
    "turtle": "reptile",
    "bird": "bird",
    "horse": "quadruped",
    "beetle": "insect",
}
CONTEXT = {
    "cave": (
        "karst chambers",
        "wet limestone, silt, suspended sediment",
        "continuous flooded passage, bank and entrance",
    ),
    "district": (
        "graded ground",
        "paving and structural materials",
        "connected public space",
    ),
    "exhibit": ("exhibit", "molecular colour key", "illustrative molecular structure"),
    "underwater": ("seabed", "rock, silt, water", "suspended particles"),
    "estuary": (
        "mapped shoreline",
        "river, urban surfaces",
        "current, ripples, impact spray and wake",
    ),
    "ocean": ("water surface", "waves, specular water", "swell"),
    "space": ("star field", "emissive points", "vacuum"),
    "valley": (
        "mountain slopes",
        "stone, grass, conifers",
        "rail bed, sleepers, rails",
    ),
    "settlement": ("village lane", "stone, timber, tile", "houses, doors, eaves, path"),
    "office": ("floor", "plaster, wood", "desk and chair"),
    "laboratory": ("floor", "metal, glass", "work surfaces, equipment"),
    "studio": ("floor", "matte", "studio lighting"),
}


class Need(Model):
    entity: str
    subject: str
    kind: str
    role: str
    shots: list[str]
    environments: list[str]
    actions: list[str]
    rig: str
    interaction: list[str]
    physics: str
    period: str
    material: str
    textures: str
    detail: str
    purpose: str
    length_m: float | None = None
    capability: str = ""
    selected: str | None = None
    production_class: str = ""
    origin: str = ""
    commercial_use: str = ""
    redistribution: str = ""
    source: str = ""
    licence: str = ""
    attribution: str = ""
    checksum: str = ""
    evidence: list[str] = Field(default_factory=list)
    alternatives: list[dict] = Field(default_factory=list)
    offers: list[dict] = Field(default_factory=list)
    animation: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    parameters: dict = Field(default_factory=dict)
    triangles: int = 0
    texture_bytes: int = 0


def terms(text):
    return " ".join(re.findall(r"[^\W_]+", text.casefold()))


def synonyms(subject):
    word = terms(subject)
    return next((group for group in ALIASES if word in group), (word,))


def rights(a):
    return a.commercial_use == "allowed" and all(
        x.strip().casefold() not in ("", "unknown", "unspecified", "none")
        for x in [a.license, a.source]
    )


def classification(a):
    """Resolve stored human decisions against current evidence, never promote."""
    if a.production_class == "rejected":
        return "rejected"
    if a.quality == "placeholder" or (a.category == "model" and a.polygons <= 12):
        return "placeholder"
    if a.production_class == "approved" and (
        not a.approved or not a.production_note.strip() or not a.reviewed_checksum
        or a.reviewed_checksum != a.checksum or not rights(a)
        or a.quality in ("proxy", "unrated") or a.generation
    ):
        return "candidate"
    return a.production_class


def source_priority(a):
    """Prefer checked existing geometry to a procedural cache hit."""
    level = classification(a)
    if level in ("rejected", "placeholder"):
        return -1
    origin = {"local": 4, "licensed": 3, "scan": 2, "reconstruction": 1}
    return (10 if level == "approved" else 0) + (0 if a.generation else origin[a.origin])


def assess(a):
    # Measures evidence for detail, never grants review or rights.
    mesh = min(38, round(5 * log2(1 + a.polygons / 40)))
    resolution = max((min(size) for size in a.texture_sizes.values()), default=0)
    texture = min(20, round(5 * log2(1 + resolution / 128)))
    score = (
        mesh
        + texture
        + 12 * bool(a.materials)
        + 10 * a.normal_map
        + 8 * bool(a.bones and a.animations and not a.rig_issues)
        + 12 * rights(a)
    )
    tier = (
        "placeholder"
        if a.polygons <= 12 or a.missing
        else "hero"
        if score >= 78
        else "midground"
        if score >= 42
        else "background"
    )
    return score, tier


def requirement(board, e):
    seen = [b for b in board.beats if e.id in b.subjects]
    events = [x for b in seen for x in b.events if x.actor == e.id]
    focus = [
        c.preset for b in seen for c in b.cameras if (c.target or b.subjects[0]) == e.id
    ]
    close = bool(set(focus) & {"Detail", "Close-up", "Extreme close-up"})
    primary = close or any(b.subjects[0] == e.id for b in seen) or bool(focus)
    detail = "hero" if close else "midground" if primary or events else "background"
    period = e.metadata.get(
        "period", "medieval" if any(b.environment == "settlement" for b in seen) else ""
    )
    length = float(e.metadata["length_m"]) if "length_m" in e.metadata else None
    if length is not None and not 0 < length <= 100000:
        raise ValueError("Invalid required dimensions")
    return Need(
        entity=e.id,
        subject=e.subject,
        kind=e.kind,
        role="primary" if primary else "supporting",
        shots=[b.id for b in seen],
        environments=sorted({b.environment for b in seen}),
        actions=sorted({x.action for x in events}),
        rig=e.skeleton
        or (
            "Atlas-1"
            if e.kind == "human"
            else RIGS.get(e.subject, "species-specific")
            if e.kind == "animal"
            else ""
        ),
        interaction=sorted(set(e.anchors) | {x.anchor for x in events if x.anchor}),
        physics=e.physics.mode,
        period=period,
        material=e.metadata.get("material", e.material),
        textures="high detail or procedural" if close else "standard or procedural",
        detail=detail,
        purpose=e.metadata.get("purpose", e.subject),
        length_m=length,
        dependencies=e.dependencies,
    )


def environments(board):
    return [
        {
            "shot": b.id,
            "environment": b.environment,
            "terrain": row[0],
            "materials": row[1],
            "elements": row[2],
            "lighting": b.lighting,
            "weather": b.weather,
            "seed": b.seed,
        }
        for b in board.beats
        for row in [
            CONTEXT.get(b.environment, (b.environment, "set default", "existing set"))
        ]
    ]


def relevance(a, subject):
    words = [terms(a.name), *(terms(t) for t in a.tags)]
    aliases = synonyms(subject)
    if terms(subject) in words:
        return 100
    if any(alias in words for alias in aliases):
        return 90
    # A name may contain a file version or modifier. Never use category alone.
    if any((" " + alias + " ") in (" " + words[0] + " ") for alias in aliases):
        return 65
    return 0


def rank(a, need, project, *, explicit=False):
    # A user-selected ID supplies identity even if the filename has no subject tag.
    score = 100 if explicit else relevance(a, need.subject)
    if not score or source_priority(a) < 0:
        return None
    if need.period and need.period.casefold() != a.period.casefold():
        return None
    if need.rig and need.rig not in (a.rig, a.skeleton):
        return None
    if need.length_m:
        error = abs(max(a.dimensions, default=0) / need.length_m - 1)
        if error > 0.25:
            return None
        score += round(20 * (1 - error))
    score += 15 * (terms(a.purpose) == terms(need.purpose))
    score += sum(
        5
        for action in need.actions
        if any(action in terms(clip).split() for clip in a.animations)
    )
    score += assess(a)[0] // 5
    return (
        int(a.approved),
        source_priority(a),
        score,
        int(a.id in project),
        {"closeup": 3, "hero": 2, "midground": 1}.get(a.quality, 0),
        a.version,
        a.id,
    )


def search(assets, query):
    rows = []
    for a in assets:
        score = relevance(a, query) or (
            40
            if terms(query)
            in terms(
                " ".join(
                    [
                        a.name,
                        a.category,
                        a.source,
                        a.period,
                        a.purpose,
                        a.skeleton,
                        *a.animations,
                        *a.tags,
                    ]
                )
            )
            else 0
        )
        if score:
            rows.append(((score, rights(a), a.approved, assess(a)[0], a.id), a))
    return [a for _, a in sorted(rows, reverse=True)]
