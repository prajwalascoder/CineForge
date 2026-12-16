"""Lower a bounded world vocabulary to the same Board used for all productions."""

import math
import re
from itertools import combinations
from typing import get_args

from shapely.affinity import rotate
from shapely.geometry import box

from engine.core.modelling import (
    Finish,
    ModelSpec,
    Region,
    Revision,
    WorldPlan,
    WorldRequest,
)
from engine.core.models import Camera, Source
from engine.core.semantic import Beat, Board, Entity, Event
from engine.director.capabilities import registry
from engine.director.screenplay import duration_of
from engine.director.shots import track
from engine.renderer.stage.karst_layout import travel
from engine.renderer.stage.recipes import FINISHES, RECIPES, STRUCTURES, parameters

CAVE = re.compile(r"\b(?:cave|cavern|karst|caves|caverns)\b")
NOUN = re.compile(
    r"\b(?:"
    + "|".join(
        re.escape(n)
        for s in registry.providers.values()
        if s.assets[0] in STRUCTURES
        for n in s.subjects
    )
    + r")\b"
)
SIZE = re.compile(
    r"(?<![-\d.])(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*(cm|m|metres?|meters?)\b"
)
CATEGORIES = {"cave", "district", "exhibit"}
STRUCTURE = {
    "cf_arcade": ["vaults", "piers", "arch stones", "cornice"],
    "cf_tower": ["floor slabs", "glazing", "mullions", "services"],
    "cf_bridge": ["abutments", "deck", "railings"],
    "cf_bench": ["slats", "frame", "fasteners"],
    "cf_suite": ["two furnished rooms", "axial corridor", "aligned doors"],
    "cf_helix": ["backbone", "paired bases"],
    "cf_diver": ["mask", "fins", "breathing equipment", "guide line"],
}


def cave(level, duration, swimmer):
    if not 2 <= duration <= 120:
        raise ValueError("Choose 2–120 seconds for the connected cave route.")
    k = "diver" if swimmer else "survey"
    entity = Entity(
        id=k,
        kind="object",
        subject="diver" if swimmer else "cavern survey",
        position=travel(0, level),
        material="#ecaa2c",
        tracks=[
            track(
                k,
                "location",
                *(
                    (duration * u, travel(u, level), "linear")
                    for u in (0, 0.16, 0.42, 1)
                ),
            )
        ],
    )
    cameras = [
        Camera(
            target=k,
            preset="Establishing",
            follow=False,
            position=(-24, -4, 11),
            end_position=(-11, -3, 4),
            offset=(-5, 0, 6.6 - travel(0, level)[2]),
            end_offset=(-6.68, 0, 3.5 - travel(0.16, level)[2]),
            focal_length_mm=27,
        ),
        Camera(
            target=k,
            position=(-0.6, -2.65, 1.09),
            end_position=(0.7, -2.35, 0.63),
            offset=(0.04, 0, 0.08),
            focal_length_mm=29,
        ),
        Camera(
            target=k,
            position=(-1.74, -1.8, -0.1),
            end_position=(-2.25, -0.84, 0.06),
            focal_length_mm=23,
        ),
    ]
    return entity, cameras, [0, duration * 0.16, duration * 0.42]


def unsupported_words(text, is_cave):
    # Unknown instructions require review. Never treat the presence of a single
    # supported noun as consent to drop an unsupported subject or action.
    common = """a an the through enters entering into and to in from on during of an is
    create build model make show shows film frame design generate for with at by using
    camera cinematic 3d illustration illustrative study as documentary scene view reveal
    reveals shot shots moves moving pan across wide detailed high detail full landscape
    aerial vista panorama panoramic approach environment exterior tracking opening close up daylight light lighting one
    realistic sequence inspired year second seconds s secs minutes fps k p x style output
    format portrait resolution duration settings then along background natural around
    gradual slowly slow towards toward inside outside between over cut animation animated
    video subject perspective materials set under above front behind beside near left
    right facing metre metres meters meter cm m deep long tall model modelling visualization
    stone timber metal concrete glass period historical ancient modern urban district
    structure world floor scale architectural architecture roman medieval""".split()  # noqa: SIM905
    if is_cave:
        common += """mountains mountain mountainous forest forested tropical hills entrance rock rocky
        cave caves cavern caverns karst diver adult swimmer swims swim swimming dives dive
        rescue diver guide guideline line rope practical headlamp lights wet partially
        submerged air chamber chambers flooded limestone passage passages compression
        constriction tight narrow underground underwater route water flooding dark bank
        banks elevated dry ledges tunnel tunnels connected visibility chiang rai thailand
        thai doi nang non tham luang northern equipment diving helmet ridge survey portal
        reach reaches follows follows travel travels geology expedition along pool ledge
        side adapted based fictional anonymous human hand fins sunlight lake muddy""".split()  # noqa: SIM905
    else:
        common += """tower skyscraper office block connected rooms room two apartment suite corridor hallway interior furnished entrance doorway bridge viaduct arcade colonnade cloister
        bench it facade dna double helix molecular bases molecule science scientific
        spins spin spinning rotates rotate rotating structure river sun material colour
        beside across model office street lakeside lake coastline coast shore on waterfront by next""".split()  # noqa: SIM905
    return set(re.findall("[a-z]+", text)) - set(common)


def world_board(brief):
    text = brief.prompt.casefold()
    is_cave = CAVE.search(text)
    nouns = list(NOUN.finditer(text))
    if not (is_cave or nouns):
        return None
    if (
        not is_cave
        and not brief.world
        and re.search(r"\b(?:control tower|flight deck|work bench)\b", text)
        and re.search(r"\b(?:aircraft|plane|pilot|engineer)\b", text)
    ):
        return None
    if not brief.world:
        brief.world = WorldRequest()
    controls = brief.world
    if re.search(r"(?<![\w.])-\s*\d+(?:\.\d+)?\s*(?:m|cm|[x×])", text):
        raise ValueError("Use positive modelling dimensions.")
    if re.search(r"\b(?:exact|accurate|verified|authentic|surveyed)\b", text):
        raise ValueError(
            "An accurate reconstruction needs reviewed survey data and manual review. Request an illustration instead."
        )
    if re.search(r"\bscene\s*\d|\d\s*[-–]\s*\d+\s*s\b", text):
        raise ValueError(
            "Use one continuous modelling brief with automatic cuts, or a structured Board for timed beats."
        )
    unknown = unsupported_words(text, bool(is_cave))
    if unknown:
        raise ValueError(
            "World planner needs manual review for: "
            + ", ".join(sorted(unknown)[:12])
            + ". Use the place and period controls for context."
        )
    if any(len(digits) > 8 for digits in re.findall(r"[0-9]+", text)):
        raise ValueError("Enter dimensions within the generator limits.")
    if len(nouns) > 12:
        raise ValueError("Split districts with more than twelve primary structures.")
    specified = duration_of(text)
    if brief.duration and specified and brief.duration != specified:
        raise ValueError("Duration differs from the prompt.")
    duration = brief.duration or specified or (9 if is_cave else 5)
    times = []
    events = []
    sources = []
    if is_cave:
        if nouns or re.search(
            r"\b(?:dry cave|people|children|boys|divers|swimmers|two|group|vehicle|submarine|walk\w*)\b",
            text,
        ):
            raise ValueError(
                "Flooded cave studies support one anonymous adult swimmer or an empty survey route. Additional actors or structures require review."
            )
        env = "cave"
        actor, cameras, times = cave(
            controls.water_level,
            duration,
            bool(re.search(r"\b(?:diver|dives?|swim\w*)\b", text)),
        )
        if controls.vista or re.search(
            r"\b(?:aerial|vista|panorama|panoramic)\b", text
        ):
            controls.vista = True
            stop = 0.16 if actor.id == "diver" else 1
            first = actor.position
            last = travel(stop, controls.water_level)
            wide = Camera(
                target=actor.id,
                preset="Aerial",
                follow=False,
                position=(-88, -13, 38),
                end_position=(-64, -9, 29),
                offset=(2 - first[0], 0, 31 - first[2]),
                end_offset=(-last[0], 0, 21 - last[2]),
                focal_length_mm=24,
            )
            if actor.id == "survey":
                cameras, times = [wide], [0]
            else:
                cameras[0] = wide
        entities = [actor]
        if re.search(r"\b(?:tham luang|thailand|chiang rai|doi nang non)\b", text):
            controls.place = controls.place or "Chiang Rai, Thailand"
            sources = [
                Source(
                    id="context",
                    citation="Thai Cave Rescue Symposium 2018, p. 8 · karst setting only",
                    reference="https://www.homeaffairs.gov.au/emergency/files/thai-cave-rescue-report-web.pdf#page=8",
                ),
                Source(
                    id="flood",
                    citation="British Cave Rescue Council · 8 July 2018, flooded passages",
                    reference="https://www.caverescue.org.uk/more-as-key-phase-begins-of-the-rescue-operation-to-bring-the-boys-out-of-tham-luang-cave/",
                ),
            ]
    else:
        env = "exhibit" if re.search(r"\b(?:dna|helix)\b", text) else "district"
        shore = re.search(r"\b(lake|lakeside|coast|coastline|river)\b", text)
        if shore:
            controls.shore = (
                "lake"
                if shore[0].startswith("lake")
                else "coast"
                if shore[0].startswith("coast")
                else "river"
            )
        if env == "exhibit" and len(nouns) != 1:
            raise ValueError("Use one molecular exhibit per study.")
        if re.search(
            r"\b(?:people|cars?|pedestrians|trains?|animals?|aircraft|walk\w*|explod\w*|fly\w*)\b",
            text,
        ):
            raise ValueError(
                "Requested activity requires an additional motion or subject adapter in this district."
            )
        entities = []
        cameras = []
        for i, match in enumerate(nouns):
            cap = next(c for c in registry.providers.values() if match[0] in c.subjects)
            asset = cap.assets[0]
            subject, bounds, finish, tint, _ = STRUCTURES[asset]
            key = cap.id + str(i + 1)
            prefix = text[nouns[i - 1].end() if i else 0 : match.start()]
            part = text[
                match.end() : nouns[i + 1].start() if i + 1 < len(nouns) else None
            ]
            measure = SIZE.search(prefix) or (
                SIZE.match(part.lstrip()) if i + 1 == len(nouns) else None
            )
            dims = [b[0] for b in bounds]
            if measure:
                dims = [
                    round(float(v) * (1 if measure[4] == "cm" else 100))
                    for v in measure.groups()[:3]
                ]
            for value, axis in re.findall(
                r"(\d+(?:\.\d+)?)\s*(?:m|metres?|meters?)\s*(tall|high|wide|deep|long)\b",
                prefix,
            ):
                dims[2 if axis in ("high", "tall") else 1 if axis == "deep" else 0] = (
                    round(100 * float(value))
                )
            materials = re.findall(r"\b(" + "|".join(get_args(Finish)) + r")\b", prefix)
            finish = FINISHES.index(materials[-1]) if materials else finish
            relation = next(
                (
                    t
                    for t in (
                        "behind",
                        "in front of",
                        "left of",
                        "right of",
                        "beside",
                        "near",
                    )
                    if t in prefix
                ),
                "beside" if i else "origin",
            )
            e = Entity(
                id=key,
                kind=cap.kind,
                subject=subject,
                material=tint,
                metadata={
                    "relation": relation,
                    "custom_surface": "yes" if materials else "no",
                    "gen_finish": str(finish),
                    **{
                        f"gen_{a}_cm": str(v)
                        for a, v in zip(("width", "depth", "height"), dims)
                    },
                },
            )
            entities.append(e)
            if asset == "cf_helix" and re.search(
                r"\b(?:rotate\w*|rotating|spin\w*)\b", text
            ):
                events.append(
                    Event(
                        id="turn", actor=key, action="rotate", end=duration, amount=0.22
                    )
                )
        cameras = [Camera(target=entities[0].id, preset="Orbit", focal_length_mm=42)]
    if not controls.period and (
        period := re.search(
            r"\b(?:1[0-9]{3}|20[0-9]{2}|historical|medieval|modern|ancient|roman)\b",
            text,
        )
    ):
        controls.period = period[0]
    beat = Beat(
        id="world",
        purpose=brief.prompt[:110],
        duration=duration,
        environment=env,
        subjects=[e.id for e in entities],
        events=events,
        cameras=cameras,
        camera_times=times,
        lighting="Studio" if env == "exhibit" else "Daylight",
        seed=controls.seed,
    )
    return Board(
        objective=beat.purpose,
        style=brief.style,
        entities=entities,
        beats=[beat],
        sources=sources,
    )


def dimensions(values):
    return tuple(values[k + "_cm"] / 100 for k in ("width", "depth", "height"))


def footprint(pos, size, yaw):
    x, y, z = pos
    dx, dy, h = size
    return rotate(box(x - dx / 2, y - dy / 2, x + dx / 2, y + dy / 2), yaw), z, z + h


def regions(board):
    if board.beats[0].environment == "cave":
        path = [
            ("exterior", "karst ridge", (-12, 0, 1.65)),
            ("entrance", "portal", (0, 0, 1.65)),
            ("chamber", "flooded hall", (6, 0, 0)),
            ("sump", "constriction", (15, 0, -0.35)),
            ("bank", "air bell", (22, 0.75, 0)),
        ]
    else:
        path = [
            (f"region{i}", b.environment, (0, 0, 0)) for i, b in enumerate(board.beats)
        ]
    return [
        Region(
            id=k,
            kind=kind,
            parent=path[0][0] if i else None,
            origin=pos,
            links=[path[j][0] for j in (i - 1, i + 1) if 0 <= j < len(path)],
        )
        for i, (k, kind, pos) in enumerate(path)
    ]


def prepare(brief, board):
    if not brief.world and board.world:
        brief.world = board.world
    registered = {
        s
        for cap in registry.providers.values()
        if cap.assets[0] in {*STRUCTURES, "cf_survey", "cf_diver"}
        for s in cap.subjects
    }
    if (
        not brief.world
        and not any(b.environment in CATEGORIES for b in board.beats)
        and not any(e.subject.casefold() in registered for e in board.entities)
    ):
        return None
    w = brief.world or WorldRequest(seed=board.beats[0].seed)
    if w.shore and any(b.environment != "district" for b in board.beats):
        raise ValueError("Shoreline settings require a district.")
    if w.shore in ("lake", "coast") and any(
        e.subject == "bridge" for e in board.entities
    ):
        raise ValueError(
            "This crossing supports a river. Lake and coast bridges require another survey."
        )
    board.world = w
    if board.classification in ("Verified event", "Reconstruction") and any(
        b.environment in CATEGORIES for b in board.beats
    ):
        raise ValueError(
            "These generators support illustrative studies. Historical sign-off requires separate review."
        )
    if len(board.entities) > 64 or len(board.beats) > 128:
        raise ValueError("Limit one world snapshot to 64 subjects and 128 beats.")
    unknown = w.edits.keys() - {e.id for e in board.entities}
    if unknown:
        raise ValueError(
            "Remove edits for missing subjects: " + ", ".join(sorted(unknown))
        )
    if w.detail != "auto":
        brief.settings.lod = w.detail
    districts = [set(b.subjects) for b in board.beats if b.environment == "district"]
    if districts and any(ids != districts[0] for ids in districts):
        raise ValueError(
            "Keep the district subject set fixed between beats to preserve placement. Change cameras instead."
        )
    for b in board.beats:
        if brief.world:
            b.seed = w.seed
    ids = set(w.references)
    for edit in w.edits.values():
        ids.update(edit.references)
    evidence = {}
    if ids:
        from engine.assets.references import summaries

        evidence = {row["id"]: row for row in summaries(sorted(ids))}
    specs = []
    for e in board.entities:
        spec = registry.match(e, [])
        asset = spec.assets[0] if spec else ""
        edit = w.edits.get(e.id, Revision())
        editable = asset in STRUCTURES
        adjustments = edit.model_dump(exclude_none=True, exclude={"references"})
        if asset == "cf_diver":
            e.geometry = adjustments.pop("asset_id", None) or e.geometry
        if not editable and adjustments:
            raise ValueError(
                f"{e.id} has a calibrated rig or set. Change its references only."
            )
        size = None
        relation = e.metadata.get("relation", "authored")
        material = e.metadata.get("material", "unmeasured")
        doubts = []
        environments = sorted(
            {b.environment for b in board.beats if e.id in b.subjects}
        )
        if editable:
            if any(
                env != ("exhibit" if asset == "cf_helix" else "district")
                for env in environments
            ):
                raise ValueError(f"Use the matching district or exhibit for {e.id}.")
            if edit.asset_id and any([edit.dimensions, edit.material, edit.color]):
                raise ValueError(
                    "A library replacement keeps its own materials and dimensions. Clear conflicting overrides."
                )
            e.geometry = edit.asset_id or e.geometry
            refs = [evidence[k] for k in edit.references]
            estimates = [r["dimensions"] for r in refs if r.get("dimensions")]
            if (
                len(estimates) > 1
                and not edit.dimensions
                and any(a != estimates[0] for a in estimates)
            ):
                raise ValueError(
                    "Reference measurements disagree. Confirm the dimensions in the object editor."
                )
            ds = edit.dimensions or (estimates[0] if estimates else None)
            if ds:
                for axis, val in zip(("width", "depth", "height"), ds, strict=True):
                    e.metadata["gen_" + axis + "_cm"] = str(round(100 * val))
            e.material = edit.color or next(
                (r["color"] for r in refs if r.get("color")), e.material
            )
            if edit.material or edit.color:
                e.metadata["custom_surface"] = "yes"
            if edit.material:
                e.metadata["gen_finish"] = str(FINISHES.index(edit.material))
            e.metadata.update(
                gen_seed=str(w.seed), gen_detail=str(int(w.detail != "proxy"))
            )
            if w.period:
                e.metadata["period"] = w.period
            values = parameters(asset, e.metadata)
            size = dimensions(values)
            material = FINISHES[values["finish"]]
            if (
                e.scale != 1
                or any(e.rotation[:2])
                or (asset != "cf_helix" and e.tracks)
            ):
                raise ValueError(
                    "Use metric dimensions and yaw. Animated structural transforms need separate clearance review."
                )
            if edit.position:
                e.position = edit.position
            elif relation not in ("origin", "authored") and specs:
                previous = specs[-1]
                if not previous.dimensions:
                    raise ValueError(
                        "Relative placement needs a measured neighbouring object."
                    )
                axis = int(relation in ("behind", "in front of"))
                direction = -1 if relation in ("left of", "in front of") else 1
                pos = list(previous.position)
                pos[axis] += direction * (
                    (previous.dimensions[axis] + size[axis]) / 2 + 2
                )
                e.position = tuple(pos)
            if edit.yaw is not None:
                e.rotation = (0, 0, math.radians(edit.yaw))
            if not ds:
                doubts.append(
                    "Recipe or prompt dimensions. Verify against measurements."
                )
            if refs and not edit.color and any(r.get("color") for r in refs):
                doubts.append(
                    "Reference-derived colour is a sampled hint. Check lighting and the surface."
                )
            if refs and not ds and not any(r.get("color") for r in refs):
                doubts.append(
                    "Reference linked only. Supply measured dimensions or calibrated views."
                )
            if estimates and not edit.dimensions:
                doubts.append(
                    "Reference-derived extents rounded to centimetres. Check depth and perspective."
                )
        elif asset == "cf_diver":
            size = (2.25, 0.85, 0.65)
            material = "neoprene and cylinder metal"
        else:
            doubts.append("No independently measured bounds.")
        if not editable and set(environments) & {"district", "exhibit"}:
            raise ValueError(f"Missing a structural adapter for {e.id}.")
        if "cave" in environments and asset not in ("cf_diver", "cf_survey"):
            raise ValueError("Use a supported cave rig or survey route.")
        if asset in ("cf_diver", "cf_survey") and environments != ["cave"]:
            raise ValueError("The flooded passage rig requires a cave environment.")
        specs.append(
            ModelSpec(
                id=e.id,
                subject=e.subject,
                asset_id=None,
                kind="human" if asset == "cf_diver" else e.kind,
                dimensions=size,
                position=e.position,
                yaw=math.degrees(e.rotation[2]),
                material=material,
                color=e.material,
                relationship=relation,
                structure=STRUCTURE.get(asset, []),
                environments=environments,
                animations=sorted(
                    {x.action for b in board.beats for x in b.events if x.actor == e.id}
                    | {t.channel for t in e.tracks}
                ),
                triangles_estimate=0,
                detail=w.detail,
                method="manual review",
                confidence=0,
                uncertainty=doubts,
                references=edit.references,
                editable=editable,
            )
        )
    warnings = [
        "Illustrative geometry. Confidence describes the modelling match only. Check every unparsed instruction against the plan."
    ]
    if w.period or w.place:
        warnings.append(
            "Period and location are constraints for review. No surveyed geometry or verified historic match."
        )
    if any(b.environment == "cave" for b in board.beats):
        warnings.append(
            "Invented 28 m flooded route. Light, visibility, motion and water contact are illustrative."
        )
    if w.shore:
        warnings.append(
            "Synthetic water boundary and surface. No georeferencing or hydrological simulation."
        )
    if w.references:
        warnings.append(
            "World references are provenance only. Assign references to an object to use available estimates."
        )
    return WorldPlan(
        **w.model_dump(exclude={"edits"}),
        objects=specs,
        regions=regions(board),
        warnings=warnings,
    )


def candidates(assets, entity, cap, spec):
    if cap.id == "diver":
        # An explicit selection still goes through the resolver's rights,
        # provenance, quality and dependency checks. Never guess a bind pose.
        return [
            a for a in assets
            if a.category == "model"
            and "field-suit" in a.tags
            and len(a.bones) == 163
            and a.skin_audit.get("status") == "pass"
            and (a.id == entity.geometry if entity.geometry else a.approved)
        ]
    if cap.id == "survey":
        return []
    if not spec.editable:
        return assets
    from engine.assets.intelligence import relevance

    values = parameters(cap.assets[0], entity.metadata)
    eligible = []
    for a in assets:
        if not a.approved or a.category != "model":
            continue
        if entity.geometry:
            if a.id == entity.geometry and not (
                a.generation and a.generation.generator != cap.assets[0]
            ):
                eligible.append(a)
            continue
        if relevance(a, entity.subject) < 90:
            continue
        if getattr(a, "generation", None):
            from engine.assets.generation import compatible

            if not compatible(
                a, cap.assets[0], values, entity.material, spec.references
            ):
                continue
        elif (
            entity.metadata.get("custom_surface") == "yes"
            or spec.references
            or len(a.dimensions) != 3
            or any(abs(d / m - 1) > 0.03 for d, m in zip(a.dimensions, spec.dimensions))
        ):
            continue
        eligible.append(a)
    return eligible


def bind(plan, board, needs, installed, issue):
    for obj in plan.objects:
        n = needs[obj.id]
        key = obj.asset_id = n.selected
        obj.triangles_estimate = n.triangles or (
            60000 if obj.kind == "human" else 14000
        )
        if key in installed:
            a = installed[key]
            obj.checksum = a.checksum
            obj.method = "local" if getattr(a, "generation", None) else "licensed"
            if obj.kind == "human" and obj.environments == ["cave"]:
                obj.position = (0, 0, 0)
                obj.dimensions = tuple(a.dimensions)
                obj.animations = ["swim"]
                obj.uncertainty.append(
                    "Fitted diver uses an authored submerged route. Verify contact, speed and equipment before use."
                )
            if obj.editable:
                if max(a.dimensions) > 150:
                    issue(
                        obj.id,
                        "The imported model exceeds the 150 metre district envelope. Review its units.",
                    )
                obj.dimensions = tuple(a.dimensions)
                obj.material = ", ".join(a.materials)[:300] or "source"
            obj.confidence = 0.8
        elif key:
            if key in STRUCTURES:
                obj.generator_version = RECIPES[key].version
            obj.method = "parametric" if key in RECIPES else "procedural"
            obj.confidence = 0.65 if obj.editable else 0.5
            if (
                obj.references
                and obj.editable
                and any("Reference-derived" in d for d in obj.uncertainty)
            ):
                obj.method = "reference-assisted"
                obj.uncertainty.append(
                    "Only dimensions or tint can be inferred. Shape follows the generator."
                )
        else:
            obj.uncertainty.append(
                "Supply a compatible reviewed asset or revise the brief."
            )
    for beat in board.beats:
        if beat.environment not in ("district", "exhibit"):
            continue
        active = [o for o in plan.objects if o.editable and o.id in beat.subjects]
        if not active:
            issue(beat.id, "Choose a supported structure or molecular exhibit.")
            continue
        footprints = [footprint(o.position, o.dimensions, o.yaw) for o in active]
        for i, j in combinations(range(len(active)), 2):
            a, z, top = footprints[i]
            b, floor, end = footprints[j]
            if z < end and floor < top and a.intersection(b).area > 1e-6:
                issue(
                    beat.id,
                    f"Footprint collision between {active[i].id} and {active[j].id}. Move or resize one.",
                )
        if (
            len(active) == 1
            and active[0].subject == "connected rooms"
            and active[0].asset_id == "cf_suite"
        ):
            # A camera can only use this route while the generator owns the door apertures.
            suite = active[0]
            d = suite.dimensions[1]
            angle = math.radians(suite.yaw)

            def axial(y, z, angle=angle):
                return (-math.sin(angle) * y, math.cos(angle) * y, z)

            def point(y, z, suite=suite, axial=axial):
                return tuple(p + v for p, v in zip(suite.position, axial(y, z)))

            path = [
                ("outside", "entry approach", point(-d / 2 - 3, 0)),
                ("front", "front room", point(-0.3 * d, 0.12)),
                ("hall", "corridor", point(0, 0.12)),
                ("back", "rear room", point(0.3 * d, 0.12)),
            ]
            plan.regions = [
                Region(
                    id=key,
                    kind=label,
                    origin=origin,
                    parent="outside" if i else None,
                    links=[path[j][0] for j in (i - 1, i + 1) if 0 <= j < len(path)],
                )
                for i, (key, label, origin) in enumerate(path)
            ]
            if beat.id == "world":
                beat.cameras = [
                    Camera(
                        target=suite.id,
                        position=axial(-d / 2 - 3, 1.62),
                        end_position=axial(0.32 * d, 1.58),
                        offset=axial(0.5 * d - 0.8, 1.36 - suite.dimensions[2] / 2),
                        focal_length_mm=22,
                    )
                ]
        elif beat.id == "world" and beat.environment == "district":
            # Compose around the combined footprint, including off-centre user edits.
            x0 = min(a.bounds[0] for a, _, _ in footprints)
            x1 = max(a.bounds[2] for a, _, _ in footprints)
            y0 = min(a.bounds[1] for a, _, _ in footprints)
            y1 = max(a.bounds[3] for a, _, _ in footprints)
            h = max(z for _, _, z in footprints)
            x, y = (x0 + x1) / 2, (y0 + y1) / 2
            d = max(x1 - x0, (y1 - y0) * 1.3, h * 1.65, 2)
            hero = active[0]
            beat.cameras = [
                Camera(
                    target=hero.id,
                    preset="Establishing",
                    follow=False,
                    position=(x - 0.49 * d, y - 1.36 * d, 0.65 * d),
                    end_position=(x + 0.25 * d, y - 1.25 * d, 0.46 * d),
                    offset=(
                        x - hero.position[0],
                        y - hero.position[1],
                        h * 0.43 - hero.position[2] - hero.dimensions[2] * 0.5,
                    ),
                    focal_length_mm=35,
                )
            ]
